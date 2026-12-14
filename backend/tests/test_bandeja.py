"""Selección de expedientes de ensayo, vigencia y separación de permisos."""

from datetime import datetime, timedelta

from test_gestion import Actor
from test_gestion import caso as caso

from app.db import db
from app.gestion.catalog import URUGUAY
from app.gestion.models import Expediente, ahora


def ids(actor, **filtros):
    pagina = actor.api("/expedientes", query_string=filtros)
    assert pagina["total"] == len(pagina["items"])
    return [fila["id"] for fila in pagina["items"]]


def test_bandeja_retiro_requisito_con_historia(app, caso):
    admin = Actor(app, "admin")
    titular = Actor(app)
    catalogo = "/admin/tramites"
    inicial = next(
        t for t in admin.api(catalogo) if t["nombre"] == "Permiso de construcción"
    )
    assert inicial["requisitos"] == ["Plano de ensayo"]
    datos = dict(caso, tramite_id=inicial["id"])
    previo = titular.api("/expedientes", "POST", 201, json=datos)
    assert previo["tramite"]["requisitos"] == inicial["requisitos"]
    edicion = dict(
        inicial, requisitos=[], motivo="Retiro de requisito de ensayo", costo_uyu=420.75
    )
    titular.api(catalogo, "POST", 403, json=edicion)
    vigente = admin.api(catalogo, "POST", 201, json=edicion)
    assert vigente["version"] == inicial["version"] + 1
    assert vigente["id"] != inicial["id"]
    for ruta in (catalogo, "/tramites"):
        filas = [t for t in admin.api(ruta) if t["nombre"] == inicial["nombre"]]
        assert filas == [vigente]
        assert filas[0]["requisitos"] == [] and filas[0]["costo_uyu"] == 420.75
    historia = titular.api(f"/expedientes/{previo['id']}")
    assert historia["tramite"] == inicial
    titular.accion(previo["id"], "presentar", 409)
    actual = titular.api(
        "/expedientes", "POST", 201, json=dict(caso, tramite_id=vigente["id"])
    )
    assert titular.accion(actual["id"], "presentar")["estado"] == "presentado"


def test_bandeja_filtros_y_representacion(app, caso):
    titular = Actor(app)
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor")
    direccion = Actor(app, "director")
    datos = dict(caso, titular_email=titular.email, representado="Persona de ensayo")
    asistido = mesa.api("/expedientes", "POST", 201, json=datos)["id"]
    solicitud = db.session.get(Expediente, asistido)
    assert (solicitud.funcionario_id, solicitud.titular_id) == (mesa.id, titular.id)
    assert (
        titular.api(f"/expedientes/{asistido}")["representado"] == datos["representado"]
    )
    mesa.accion(asistido, "presentar")
    mesa.accion(asistido, "recibir")
    mesa.accion(asistido, "derivar", area="Obras")

    web = titular.api("/expedientes", "POST", 201, json=caso)["id"]
    url = f"/expedientes/{web}"
    detalle = titular.api(url)
    assert detalle["tipo"] == detalle["tramite"]["nombre"] == "Consulta de viabilidad"
    assert detalle["tramite"]["id"] == caso["tramite_id"]
    titular.api(url, "PATCH", json={"detalle": "Reforma de ensayo"})
    assert titular.api(url)["detalle"] == "Reforma de ensayo"
    titular.accion(web, "presentar")
    titular.api(url, "PATCH", 403, json={"detalle": "Nueva reforma"})
    mesa.accion(web, "recibir")
    mesa.accion(web, "asignar", asignado_id=revisor.id)
    revisor.accion(web, "revisar")
    revisor.accion(web, "observar", motivo="Precisá el alcance de la reforma")
    assert ids(titular, estado="observado") == [web]
    assert ids(titular, area="Obras") == [asistido]
    assert ids(titular, asignado=revisor.id) == [web]
    assert ids(titular, canal="ventanilla") == [asistido]
    assert ids(titular, canal="web", area="Obras") == []
    assert ids(direccion, area="Obras") == []
    assert ids(mesa, area="Obras") == []
    assert ids(direccion, localidad="Minas", pendientes=1) == [web]
    assert ids(direccion, localidad="José Pedro Varela") == []
    assert direccion.api("/reportes?canal=web")["total"] == 1
    assert direccion.api("/reportes?canal=ventanilla")["total"] == 0
    assert (
        titular.api(url)["historial"][-1]["motivo"]
        == "Precisá el alcance de la reforma"
    )
    titular.api(url, "PATCH", json={"detalle": "Reforma interior de ensayo"})
    titular.accion(web, "subsanar")
    assert ids(titular, estado="observado") == []


def test_bandeja_fechas_y_paginacion(app, caso):
    titular = Actor(app)
    # 21 filas con la misma fecha permiten detectar la pérdida del desempate por ID.
    registros = [
        titular.api("/expedientes", "POST", 201, json=caso)["id"] for _ in range(21)
    ]
    dia = datetime(2026, 8, 31, tzinfo=URUGUAY)
    Expediente.query.update({"fecha": dia})
    db.session.get(Expediente, registros[0]).fecha = dia - timedelta(microseconds=1)
    db.session.get(Expediente, registros[-1]).fecha = dia + timedelta(days=1)
    db.session.commit()
    pagina1 = titular.api("/expedientes?pagina=1")
    pagina2 = titular.api("/expedientes?pagina=2")
    assert pagina1["total"] == pagina2["total"] == 21
    assert len(pagina1["items"]) == 20 and len(pagina2["items"]) == 1
    assert [x["id"] for x in pagina1["items"] + pagina2["items"]] == registros[::-1]
    assert ids(titular, desde="2026-09-01") == [registros[-1]]
    assert ids(titular, hasta="2026-08-30") == [registros[0]]
    assert ids(titular, desde="2026-08-31", hasta="2026-08-31") == registros[-2:0:-1]
    titular.api("/expedientes?desde=2026-09-01&hasta=2026-08-31", codigo=400)
    for consulta in ("pagina=0", "tipo=a", "asignado=-1", "estado=pendientes"):
        titular.api("/expedientes?" + consulta, codigo=400)


def test_bandeja_vencimiento_y_reapertura(app, caso):
    titular = Actor(app)
    direccion = Actor(app, "director")
    expediente = titular.api("/expedientes", "POST", 201, json=caso)["id"]
    titular.accion(expediente, "presentar")
    registro = db.session.get(Expediente, expediente)
    registro.vence = ahora() + timedelta(days=1)
    db.session.commit()
    assert ids(direccion, vencidos=1) == []
    direccion.accion(expediente, "vencer", 403)
    registro.vence = ahora() - timedelta(days=1)
    db.session.commit()
    assert ids(direccion, vencidos=1) == [expediente]
    titular.accion(expediente, "vencer", 403)
    assert direccion.accion(expediente, "vencer")["estado"] == "vencido"
    assert ids(direccion, vencidos=1) == []
    assert ids(titular, estado="vencido") == [expediente]
    assert direccion.accion(expediente, "reabrir")["estado"] == "recibido"


def test_bandeja_renovacion_y_ambito(app, caso):
    titular = Actor(app)
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor")
    direccion = Actor(app, "director")
    otra_localidad = Actor(app, "revisor", localidad="José Pedro Varela")
    otra_direccion = Actor(app, "director", localidad="José Pedro Varela")
    tramite = next(
        x
        for x in titular.api("/tramites")
        if x["nombre"] == "Renovación de habilitación"
    )
    otro = titular.api("/expedientes", "POST", 201, json=caso)["id"]
    datos = dict(caso, tramite_id=tramite["id"])
    eid = titular.api("/expedientes", "POST", 201, json=datos)["id"]
    ruta = f"/expedientes/{eid}"
    assert ids(titular, tipo=tramite["id"]) == [eid]
    assert ids(titular, tipo=caso["tramite_id"]) == [otro]
    titular.api(ruta, "PATCH", json={"detalle": "Renovación de ensayo"})
    assert titular.api(ruta)["detalle"] == "Renovación de ensayo"
    requisito = tramite["requisitos"][0]
    titular.adjuntar(eid, "green", requisito)
    titular.accion(eid, "presentar")
    mesa.accion(eid, "recibir")
    otra_localidad.api(ruta, codigo=404)
    otra_localidad.accion(eid, "revisar", 404)
    revisor.accion(eid, "revisar")
    revisor.accion(eid, "observar", requisito=requisito)
    assert titular.api(ruta)["observado"] == requisito
    titular.adjuntar(eid, "blue", requisito)
    adjuntos = titular.api(ruta)["adjuntos"]
    assert [(a["requisito"], a["version"]) for a in adjuntos] == [
        (requisito, 1),
        (requisito, 2),
    ]
    titular.accion(eid, "subsanar")
    revisor.accion(eid, "elevar")
    otra_direccion.accion(eid, "aprobar", 404)
    direccion.accion(eid, "aprobar", motivo="Se acepta la renovación de ensayo")
    assert (
        revisor.api(ruta)["historial"][-1]["motivo"]
        == "Se acepta la renovación de ensayo"
    )
    revisor.accion(eid, "emitir", 403)
    assert direccion.accion(eid, "emitir")["estado"] == "emitido"
    assert ids(titular, estado="emitido") == [eid]
