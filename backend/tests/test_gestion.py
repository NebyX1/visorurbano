"""Ejercicios de gestión sobre visor_test en el PostGIS del proyecto."""

import hashlib
import re
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from threading import Barrier
from unittest.mock import patch

import pyotp
import pytest
from openpyxl import load_workbook
from PIL import Image

from app import geo
from app.db import db
from app.gestion import seed
from app.gestion.commands import crear_usuario, envio
from app.gestion.models import (
    Auditoria,
    Aviso,
    Documento,
    Evento,
    Expediente,
    Usuario,
    ahora,
)
from app.gestion.reports import seguro
from app.gestion.security import COOKIE

API = "/api/v1"


def formulario_admin(client):
    r = client.get("/admin/login")
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    data = {"csrf_token": re.search(r'name="csrf_token" value="([^"]+)"', html)[1]}
    if suma := re.search(r"(\d) \+ (\d)", html):
        data["captcha"] = str(int(suma[1]) + int(suma[2]))
    return data


class Actor:
    def __init__(self, app, rol="solicitante", area="Urbanismo", localidad=""):
        self.app = app
        self.c = app.test_client()
        self.email = f"{secrets.token_hex(8)}@ensayo.invalid"
        self.password = secrets.token_urlsafe(24)
        semilla = pyotp.random_base32() if rol != "solicitante" else None
        u = crear_usuario(
            rol,
            self.email,
            self.password,
            [rol],
            area=area,
            otp=semilla,
            is_superuser=rol == "admin",
        )
        u.localidad = localidad
        db.session.commit()
        self.id = u.id
        self.login = dict(
            email=self.email,
            password=self.password,
            otp=pyotp.TOTP(semilla).now() if semilla else "",
        )
        if rol == "admin":
            r = self.c.post(
                "/admin/login",
                data={
                    **formulario_admin(self.c),
                    "email": self.email,
                    "password": self.password,
                },
            )
            assert r.status_code == 303
            segundo = self.c.post(
                "/admin/login",
                data={**formulario_admin(self.c), "code": self.login["otp"]},
            )
            assert segundo.status_code == 303
            respuesta = self.c.get(API + "/sesion")
        else:
            respuesta = self.c.post(API + "/sesion", json=self.login)
        assert respuesta.status_code == 200, respuesta.json
        self.headers = {"X-CSRF-Token": respuesta.json["csrf"]}

    def api(self, ruta, metodo="GET", codigo=200, **kwargs):
        r = self.c.open(API + ruta, method=metodo, headers=self.headers, **kwargs)
        assert r.status_code == codigo, (r.status_code, r.json, ruta, metodo)
        return r.json if r.is_json else r.data

    def accion(self, eid, accion, codigo=200, **data):
        data.setdefault("motivo", "Fundamento de prueba")
        return self.api(
            f"/expedientes/{eid}/acciones",
            "POST",
            codigo,
            json=dict(accion=accion, **data),
        )

    def adjuntar(self, eid, color, requisito="Anexo", codigo=201):
        out = BytesIO()
        Image.new("RGB", (6, 4), color=color).save(out, "PNG")
        out.seek(0)
        return self.api(
            f"/expedientes/{eid}/adjuntos",
            "POST",
            codigo,
            data=dict(requisito=requisito, archivo=(out, "prueba.png")),
        )


@pytest.fixture
def caso(app, client):
    geo.seed()
    seed()
    campo = client.get(API + "/padrones?q=1234&localidad=Minas").json["items"][0]
    ficha = geo.ficha(campo["id"])
    return dict(
        tramite_id=client.get(API + "/tramites").json[0]["id"],
        padron_id=ficha["id"],
        version_padron=ficha["version"],
        detalle="Descripción inicial",
    )


def simultaneas(actor, eid, *acciones):
    barrera = Barrier(len(acciones))
    cookie = actor.c.get_cookie(COOKIE, path="/").value
    db.session.remove()

    def enviar(accion):
        c = actor.app.test_client()
        c.set_cookie(COOKIE, cookie, path="/")
        barrera.wait(timeout=10)
        return c.post(
            f"{API}/expedientes/{eid}/acciones",
            json={"accion": accion, "motivo": "Informe técnico"},
            headers=actor.headers,
        )

    with ThreadPoolExecutor(max_workers=len(acciones)) as pool:
        return list(pool.map(enviar, acciones))


def test_tra_01_02_concurrencia_y_subsanacion(app, client, caso):
    """TRA-01, TRA-02. Una constancia, una decisión y dos versiones del archivo."""
    persona = Actor(app)
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor")
    director = Actor(app, "director")
    ciudadana = Actor(app)
    id = persona.api("/expedientes", "POST", 201, json=caso)["id"]
    ruta = f"/expedientes/{id}"
    persona.api(ruta, "PATCH", 400, json={"estado": "aprobado"})
    primero = persona.adjuntar(id, "red")["adjuntos"][0]
    persona.adjuntar(id, "red", codigo=200)
    assert persona.api(ruta)["editable"]
    assert mesa.api("/expedientes")["total"] == 0
    r1, r2 = simultaneas(persona, id, "presentar", "presentar")
    assert r1.status_code == r2.status_code == 200
    assert r1.json["numero"] == r2.json["numero"]
    assert Documento.query.count() == 1
    assert Evento.query.filter_by(accion="presentar").count() == 1
    assert persona.accion(id, "presentar")["estado"] == "presentado"
    assert persona.api("/notificaciones")[0]["expediente_id"] == id
    mesa.accion(id, "recibir")
    mesa.accion(id, "asignar", asignado_id=revisor.id)
    revisor.accion(id, "revisar")
    revisor.accion(id, "nota", motivo="Reservada para el equipo")
    revisor.accion(id, "observar", requisito="Anexo")
    assert "Reservada" not in str(persona.api(ruta))
    persona.accion(id, "subsanar", 409)
    corregida = persona.adjuntar(id, "blue")
    assert [a["version"] for a in corregida["adjuntos"]] == [1, 2]
    assert (
        hashlib.sha256(persona.api(f"/adjuntos/{primero['id']}")).hexdigest()
        == primero["sha256"]
    )
    persona.accion(id, "subsanar")
    revisor.accion(id, "elevar")
    director.accion(id, "devolver")
    revisor.accion(id, "elevar")
    revisor.accion(id, "aprobar", 403)
    decisiones = simultaneas(director, id, "aprobar", "aprobar")
    assert sorted(r.status_code for r in decisiones) == [200, 409]
    assert Evento.query.filter_by(accion="aprobar").count() == 1
    salida = director.accion(id, "emitir")
    assert len(salida["documentos"]) == 2
    doc = salida["documentos"][1]
    verificado = client.get(API + "/verificar/" + doc["codigo"]).json
    assert set(verificado) == {"codigo", "fecha", "tipo", "sha256"}
    pdf = persona.api(f"/documentos/{doc['id']}")
    assert (
        pdf.startswith(b"%PDF-")
        and hashlib.sha256(pdf).hexdigest() == verificado["sha256"]
    )
    director.accion(id, "cerrar")
    ciudadana.api(ruta, codigo=404)
    ciudadana.api(f"/adjuntos/{primero['id']}", codigo=404)
    ciudadana.api(f"/documentos/{doc['id']}", codigo=404)
    ciudadana.api("/reportes.csv", codigo=403)
    ciudadana.api("/auditoria", codigo=403)
    persona.api("/sesion", "DELETE")
    persona.api(f"/adjuntos/{primero['id']}", codigo=404)
    persona.api(f"/documentos/{doc['id']}", codigo=404)
    resumen = director.api("/reportes")
    assert resumen["total"] == resumen["estados"]["cerrado"] == 1
    assert resumen["emitidos_por_localidad"] == {"Minas": 1}
    assert len(director.api("/reportes.csv?q=1234").splitlines()) == 2
    assert load_workbook(BytesIO(director.api("/reportes.xlsx"))).active.max_row == 2
    assert app.test_cli_runner().invoke(args=["verificar-adjuntos"]).exit_code == 0


def test_tra_03_presencial_y_acl_01(app, caso):
    """TRA-03 y ACL-01. La derivación revoca la lectura del área anterior."""
    persona = Actor(app)
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor", "Obras")
    director = Actor(app, "director", "Obras")
    externo = Actor(app, "director", "Urbanismo")
    localidad = Actor(app, "director", "Obras", "Otra")
    caso.update(titular_email=persona.email, representado="Titular de ensayo")
    id = mesa.api("/expedientes", "POST", 201, json=caso)["id"]
    assert mesa.accion(id, "presentar")["canal"] == "ventanilla"
    fila = db.session.get(Expediente, id)
    assert fila.titular_id == persona.id and fila.funcionario_id == mesa.id
    mesa.accion(id, "recibir")
    assert mesa.accion(id, "derivar", area="Obras") == {"id": id, "derivado": True}
    for ajeno in (externo, localidad):
        ajeno.api(f"/expedientes/{id}", codigo=404)
        assert ajeno.api("/reportes")["total"] == 0
        assert len(ajeno.api("/reportes.csv").splitlines()) == 1
    revisor.accion(id, "revisar")
    revisor.accion(id, "elevar")
    director.accion(id, "rechazar", 400, motivo="")
    director.accion(id, "rechazar", motivo="Faltó aclarar el destino.")
    director.accion(id, "emitir")
    director.accion(id, "cerrar")
    assert "Faltó aclarar" in str(persona.api(f"/expedientes/{id}")["historial"])


def test_smtp_indisponible_y_reintento(app, caso):
    persona = Actor(app)
    id = persona.api("/expedientes", "POST", 201, json=caso)["id"]
    app.config.update(SMTP_HOST="ensayo.invalid", SMTP_FROM="prueba@ensayo.invalid")
    with patch("app.gestion.commands.smtplib.SMTP", side_effect=OSError()) as correo:
        persona.accion(id, "presentar")
        correo.assert_not_called()
        assert envio() == (0, 1)
        assert envio() == (0, 0)
    aviso = Aviso.query.one()
    assert aviso.intentos == 1 and aviso.enviado is None
    aviso.proximo = ahora() - timedelta(seconds=1)
    db.session.commit()
    with patch("app.gestion.commands.smtplib.SMTP") as correo:
        assert envio() == (1, 0)
        assert envio() == (0, 0)
        correo.return_value.__enter__.return_value.send_message.assert_called_once()


def test_identidad_csrf_revocacion_recuperacion(app, client):
    seed()
    admin = Actor(app, "admin")
    rev = Actor(app, "revisor")
    assert client.post(API + "/sesion", json=rev.login).status_code == 401
    assert rev.c.delete(API + "/sesion").status_code == 403
    assert rev.c.get(API + "/sesion").json["usuario"]["id"] == rev.id
    admin.api(
        f"/usuarios/{rev.id}",
        "PATCH",
        json=dict(
            roles=["revisor"], activo=False, area="Urbanismo", motivo="Fin del turno"
        ),
    )
    rev.api("/expedientes", codigo=404)
    entrada = dict(
        nombre="Solicitud",
        password=secrets.token_urlsafe(24),
        email="prueba@ensayo.invalid",
    )
    respuesta = client.post(API + "/registro", json=entrada)
    assert respuesta.status_code == 201
    assert "HttpOnly" in respuesta.headers["Set-Cookie"]
    resultado = app.test_cli_runner().invoke(
        args=["recuperar-cuenta", entrada["email"]]
    )
    assert resultado.exit_code == 0
    cambio = dict(password=secrets.token_urlsafe(24), token=resultado.output.strip())
    assert client.post(API + "/recuperar", json=cambio).status_code == 200
    assert client.post(API + "/recuperar", json=cambio).status_code == 400
    assert client.get(API + "/sesion").json["usuario"] is None
    assert client.post(API + "/sesion", json=entrada).status_code == 401
    assert Auditoria.query.filter_by(accion="recuperar").count() == 1
    assert "password" not in str(admin.api("/auditoria"))


def test_version_requisitos_adjuntos_incorrectos(app, caso):
    persona = Actor(app)
    admin = Actor(app, "admin")
    tipo = admin.api("/admin/tramites")[0]
    antes = persona.api("/expedientes", "POST", 201, json=caso)
    tipo.update(
        requisitos=["Plano"], motivo="Nueva regla de ensayo", costo_uyu=0, plazo_dias=4
    )
    nuevo = admin.api("/admin/tramites", "POST", 201, json=tipo)
    assert nuevo["version"] == 2
    admin.api("/admin/tramites", "POST", 409, json=tipo)
    persona.accion(antes["id"], "presentar", 409)
    assert persona.api(f"/expedientes/{antes['id']}")["tramite"]["version"] == 1
    caso["tramite_id"] = nuevo["id"]
    id = persona.api("/expedientes", "POST", 201, json=caso)["id"]
    persona.accion(id, "presentar", 409)
    persona.api(
        f"/expedientes/{id}/adjuntos",
        "POST",
        400,
        data=dict(archivo=(BytesIO(b"no es un PDF"), "archivo.pdf")),
    )
    persona.adjuntar(id, "green", "Plano")
    assert persona.accion(id, "presentar")["vence"]
    persona.accion(id, "desistir")
    director = Actor(app, "director")
    assert director.accion(id, "reabrir")["estado"] == "recibido"
    for valor in ("=1", "+1", "-1", "@a", " =1", "\t=1"):
        assert seguro(valor).startswith("'")


@pytest.mark.parametrize(
    "indice", [1, 2, 3], ids=["habilitacion", "construccion", "renovacion"]
)
def test_variantes_con_requisitos(app, client, caso, indice):
    persona = Actor(app)
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor")
    director = Actor(app, "director")
    tramite = client.get(API + "/tramites").json[indice]
    caso["tramite_id"] = tramite["id"]
    eid = persona.api("/expedientes", "POST", 201, json=caso)["id"]
    persona.accion(eid, "presentar", 409)
    requisito = tramite["requisitos"][0]
    persona.adjuntar(eid, "green", requisito)
    persona.accion(eid, "presentar")
    mesa.accion(eid, "recibir")
    revisor.accion(eid, "revisar")
    revisor.accion(eid, "observar", requisito=requisito)
    persona.adjuntar(eid, "red", "Anexo")
    persona.accion(eid, "subsanar", 409)
    persona.adjuntar(eid, "blue", requisito)
    persona.accion(eid, "subsanar")
    revisor.accion(eid, "elevar")
    director.accion(eid, "aprobar")
    director.accion(eid, "emitir")
    assert director.accion(eid, "cerrar")["estado"] == "cerrado"
    docs = persona.api(f"/expedientes/{eid}")["documentos"]
    assert len(docs) == 2
    assert (
        client.get(API + "/verificar/" + docs[1]["codigo"]).json["sha256"]
        == docs[1]["sha256"]
    )


def test_normativa_vinculada_al_expediente(app, caso):
    from app.geo.demo import normas
    from app.geo.ingesta import preparar, publicar

    persona = Actor(app)
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor")
    director = Actor(app, "director")
    inicial = persona.api("/expedientes", "POST", 201, json=caso)
    eid = inicial["id"]
    persona.accion(eid, "presentar")
    mesa.accion(eid, "recibir")
    revisor.accion(eid, "revisar")
    revisor.accion(eid, "elevar")
    nuevas = list(normas())
    nuevas[0][0]["parametros"]["FOS"] = "30 %"
    lote = preparar("zonas", nuevas, "ensayo-2", 4326, "Ensayo normativo", "2026-01-02")
    publicar("zonas", lote["version"], "ensayo", "Cambio de norma durante el trámite")
    db.session.commit()
    director.accion(eid, "aprobar", 409)
    decidido = director.accion(eid, "aprobar", aceptar_cambios=True)
    assert decidido["version_normativa"] == inicial["version_normativa"]
    assert decidido["historial"][-1]["cambios"]["version_actual"] == lote["version"]


def test_doc_011_ingreso_por_revisor_con_doble_rol(app, caso):
    persona = Actor(app)
    revisor = Actor(app, "revisor")
    administrador = Actor(app, "admin")
    db.session.get(Usuario, administrador.id).roles = ["solicitante", "admin"]
    db.session.commit()
    propio = administrador.api("/expedientes", "POST", 201, json=caso)
    assert administrador.api(f"/expedientes/{propio['id']}")["editable"]
    assert administrador.api("/reportes")["total"] == 0
    persona.api(f"/expedientes/{propio['id']}", codigo=404)
    caso["titular_email"] = persona.email
    revisor.api("/expedientes", "POST", 403, json=caso)
    cuenta = db.session.get(Usuario, revisor.id)
    cuenta.roles = ["revisor", "ventanilla"]
    db.session.commit()
    borrador = revisor.api("/expedientes", "POST", 201, json=caso)
    assert borrador["canal"] == "ventanilla"
    assert revisor.accion(borrador["id"], "presentar")["estado"] == "presentado"
    assert persona.api("/expedientes")["total"] == 1


def test_perfil_y_cambio_clave(app, client):
    persona = Actor(app)
    otro_dispositivo = app.test_client()
    assert otro_dispositivo.post(API + "/sesion", json=persona.login).status_code == 200
    assert client.get(API + "/perfil").status_code == 404
    perfil = persona.api("/perfil")
    assert perfil["email"] == persona.email and not perfil["segundo_factor"]
    assert "password_hash" not in perfil and "secreto_otp" not in perfil
    nueva = secrets.token_urlsafe(24)
    ruta = "/perfil/contrasena"
    persona.api(
        ruta, "POST", 400, json={"actual": persona.password, "nueva": persona.password}
    )
    persona.api(ruta, "POST", 403, json={"actual": "incorrecta", "nueva": nueva})
    assert persona.api(
        ruta, "POST", json={"actual": persona.password, "nueva": nueva}
    ) == {"ok": True, "csrf": ""}
    assert persona.api("/sesion")["usuario"] is None
    assert otro_dispositivo.get(API + "/sesion").json["usuario"] is None
    assert client.post(API + "/sesion", json=persona.login).status_code == 401
    assert (
        client.post(
            API + "/sesion", json={**persona.login, "password": nueva}
        ).status_code
        == 200
    )
    admin = Actor(app, "admin")
    assert admin.api("/perfil")["segundo_factor"]
    admin.api(ruta, "POST", 403, json={"actual": admin.password, "nueva": nueva})
    registro = admin.api("/auditoria")
    assert any(r["accion"] == "cambiar_contrasena" for r in registro)
    assert nueva not in str(registro) and persona.password not in str(registro)


def test_perfiles_admin(app):
    seed()
    admin = Actor(app, "admin")
    agente = Actor(app, "revisor")
    persona = Actor(app)
    ruta = f"/usuarios/{agente.id}"
    for path in ("/roles", "/usuarios", ruta):
        persona.api(path, codigo=403)
    assert set(admin.api("/roles")) == {
        "admin",
        "solicitante",
        "ventanilla",
        "director",
        "revisor",
        "capas",
        "normativa",
    }
    assert admin.api(ruta)["roles"] == ["revisor"]
    assert admin.api("/usuarios?rol=ventanilla") == []
    admin.api("/usuarios?rol=desconocido", codigo=400)
    datos = dict(
        nombre="Nombre de ensayo",
        activo=True,
        area="Obras",
        localidad="Minas",
        roles=["revisor", "ventanilla"],
        motivo="Cambio documentado",
    )
    actualizado = admin.api(ruta, "PATCH", json=datos)
    agente.api("/perfil", codigo=404)
    assert actualizado == admin.api(ruta)
    assert (
        actualizado["area"] == "Obras"
        and actualizado["localidad"] == "Minas"
        and actualizado["nombre"] == datos["nombre"]
    )
    for rol in ("revisor", "ventanilla"):
        assert admin.api("/usuarios?rol=" + rol) == [actualizado]
    final = admin.api(ruta, "PATCH", json={**datos, "roles": ["revisor"]})
    assert final["roles"] == ["revisor"]
    assert admin.api("/usuarios?rol=ventanilla") == []
    assert (
        len([r for r in admin.api("/auditoria") if r["accion"] == "editar_usuario"])
        == 2
    )


def test_emisiones_por_mes(app, caso):
    from datetime import datetime, timezone

    titular = Actor(app)
    mesa = Actor(app, "ventanilla")
    tecnico = Actor(app, "revisor")
    director = Actor(app, "director")
    externo = Actor(app, "director", "Obras")
    ids = []
    for hora in (2, 3):
        eid = titular.api("/expedientes", "POST", 201, json=caso)["id"]
        ids.append(eid)
        titular.accion(eid, "presentar")
        mesa.accion(eid, "recibir")
        tecnico.accion(eid, "revisar")
        tecnico.accion(eid, "elevar")
        director.accion(eid, "aprobar")
        director.accion(eid, "emitir")
        director.accion(eid, "cerrar")
        # 02:00 UTC aún pertenece a diciembre en Uruguay, 03:00 ya es enero.
        ev = Evento.query.filter_by(expediente_id=eid, accion="emitir").one()
        ev.fecha = datetime(2026, 1, 1, hora, tzinfo=timezone.utc)
        db.session.commit()
    assert director.api("/reportes")["emisiones_mensuales"] == [
        dict(mes="2026-01", localidad="Minas", cantidad=1),
        dict(mes="2025-12", localidad="Minas", cantidad=1),
    ]
    assert externo.api("/reportes")["emisiones_mensuales"] == []
    for mes, eid in zip(("2025-12", "2026-01"), ids, strict=True):
        query = f"?localidad=Minas&mes_emision={mes}"
        filas = director.api("/expedientes" + query)
        assert filas["total"] == 1 and filas["items"][0]["id"] == eid
        assert director.api("/reportes" + query)["total"] == 1
    assert director.api("/reportes?localidad=__rural__")["total"] == 0
    director.api("/reportes?mes_emision=2025-13", codigo=400)


def test_canales_y_emitidos_en_bandeja_reportes_y_exportaciones(app, caso):
    """Mismo filtro para tabla, resumen y descargas; cada canal tiene testigos excluidos."""
    import csv
    from io import StringIO

    titular = Actor(app)
    otro = Actor(app)
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor")
    director = Actor(app, "director")
    externo = Actor(app, "director", "Obras")
    admin = Actor(app, "admin")

    def nuevo(presencial):
        actor = mesa if presencial else titular
        datos = dict(caso, titular_email=titular.email) if presencial else caso
        borrador = actor.api("/expedientes", "POST", 201, json=datos)
        return actor.accion(borrador["id"], "presentar")

    esperados = {}
    for canal in ("web", "ventanilla"):
        presencial = canal == "ventanilla"
        expediente = nuevo(presencial)
        esperados[canal] = expediente["numero"]
        eid = expediente["id"]
        mesa.accion(eid, "recibir")
        revisor.accion(eid, "revisar")
        revisor.accion(eid, "elevar")
        director.accion(eid, "rechazar" if presencial else "aprobar")
        director.accion(eid, "emitir")
        if presencial:
            director.accion(eid, "cerrar")
        nuevo(presencial)
        fuera = nuevo(presencial)["id"]
        mesa.accion(fuera, "recibir")
        mesa.accion(fuera, "derivar", area="Obras")

    assert admin.api("/reportes")["canales"] == {"web": 3, "ventanilla": 3}
    assert director.api("/reportes?emitidos=0")["canales"] == {
        "web": 2,
        "ventanilla": 2,
    }
    assert director.api("/reportes?emitidos=1")["canales"] == {
        "web": 1,
        "ventanilla": 1,
    }
    for seleccion in ("web", "ventanilla", "presencial"):
        canonico = "web" if seleccion == "web" else "ventanilla"
        consulta = {"canal": seleccion, "emitidos": "1", "tipo": caso["tramite_id"]}
        filas = director.api("/expedientes", query_string=consulta)
        assert filas["total"] == 1
        assert filas["items"][0]["numero"] == esperados[canonico]
        assert filas["items"][0]["canal"] == canonico
        assert otro.api("/expedientes", query_string=consulta)["total"] == 0
        assert externo.api("/reportes", query_string=consulta)["total"] == 0
        informe = director.api("/reportes", query_string=consulta)
        assert informe["total"] == informe["canales"][canonico] == 1
        assert sum(informe["canales"].values()) == 1
        assert informe["emitidos_por_localidad"] == {"Minas": 1}
        assert sum(r["cantidad"] for r in informe["emisiones_mensuales"]) == 1
        for actor, total in ((director, 1), (externo, 0)):
            datos = actor.api("/reportes.csv", query_string=consulta)
            lineas = list(
                csv.reader(StringIO(datos.decode("utf-8-sig")), delimiter=";")
            )
            libro = load_workbook(
                BytesIO(actor.api("/reportes.xlsx", query_string=consulta))
            )
            assert lineas == [list(f) for f in libro.active.values]
            assert len(lineas) == total + 1
            assert lineas[0][6] == "Canal"
            if total:
                assert lineas[1][0] == esperados[canonico] and lineas[1][6] == canonico
        for ruta in ("/reportes.csv", "/reportes.xlsx"):
            titular.api(ruta, query_string=consulta, codigo=403)


def test_validar_filtros_canal_y_emision(app):
    direccion = Actor(app, "director")
    for ruta in ("/expedientes", "/reportes", "/reportes.csv", "/reportes.xlsx"):
        for invalida in (
            "canal=",
            "canal=otro",
            "canal=web&canal=ventanilla",
            "emitidos=si",
            "emitidos=0&emitidos=1",
        ):
            direccion.api(ruta + "?" + invalida, codigo=400)
