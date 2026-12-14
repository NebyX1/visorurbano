"""Configuración y captura de formularios de ensayo. No contiene datos de titulares reales."""

import json
from io import BytesIO

from pypdf import PdfReader
from test_gestion import Actor
from test_gestion import caso as caso

from app.db import db
from app.gestion.models import Auditoria, Expediente

ADMIN = "/admin/tramites"
MOTIVO = "Formulario sintético de ensayo"


def campo(clave, etiqueta, tipo="texto", requisito="", obligatorio=True):
    return dict(
        clave=clave,
        etiqueta=etiqueta,
        obligatorio=obligatorio,
        tipo=tipo,
        requisito=requisito,
    )


def localizar(lista, nombre):
    return next(item for item in lista if item["nombre"] == nombre)


def test_formulario_renovacion_versionado(app, client, caso):
    admin, persona = Actor(app, "admin"), Actor(app)
    mesa, tecnico = Actor(app, "ventanilla"), Actor(app, "revisor")
    tipo = "Renovación de habilitación"
    previo = localizar(admin.api(ADMIN), tipo)
    assert previo["campos"] == []
    requisito = previo["requisitos"][0]
    definicion = [
        campo("anterior", "Referencia anterior", requisito=requisito),
        campo("fecha", "Fecha de referencia", "fecha"),
        campo("cambios", "Cambió la actividad", "si_no", obligatorio=False),
    ]
    datos = dict(previo, campos=definicion, motivo=MOTIVO)
    tecnico.api(ADMIN, "POST", 403, json=datos)
    t = admin.api(ADMIN, "POST", 201, json=datos)
    assert t["version"] == 2 and t["campos"] == definicion
    assert localizar(admin.api(ADMIN), tipo) == t
    publico = localizar(client.get("/api/v1/tramites").json, tipo)
    assert publico == t
    por_clave = {c["clave"]: c for c in publico["campos"]}
    assert por_clave["anterior"]["requisito"] == requisito
    ruta = f"/api/v1/tramites/{t['id']}/requisitos.pdf"
    anterior = "REF-SINTETICA-PRIVADA-372"
    res = dict(anterior=anterior, fecha="2024-02-29", cambios="no")
    inicio = dict(caso, tramite_id=t["id"], respuestas={"anterior": anterior})
    borrador = persona.api("/expedientes", "POST", 201, json=inicio)
    eid = borrador["id"]
    url = f"/expedientes/{eid}"
    assert persona.api(url)["respuestas"] == inicio["respuestas"]
    persona.adjuntar(eid, "green", requisito)
    persona.accion(eid, "presentar", 409)
    assert not db.session.get(Expediente, eid).numero
    persona.api(url, "PATCH", json={"respuestas": res})
    assert (
        persona.api(url, "PATCH", json={"detalle": "Rubro previo"})["respuestas"] == res
    )
    persona.accion(eid, "presentar")
    pdf = PdfReader(BytesIO(client.get(ruta).data)).pages[0].extract_text()
    assert "Referencia anterior" in pdf and "obligatorio" in pdf and "opcional" in pdf
    assert f"Adjunto: {requisito}" in pdf and anterior not in pdf
    assert anterior not in client.get("/api/v1/tramites").get_data(as_text=True)
    assert anterior not in json.dumps(persona.api("/expedientes"))
    assert not any(anterior in json.dumps(a.cambios) for a in Auditoria.query.all())

    # Dos ediciones posteriores cambian etiqueta y luego retiran el campo opcional.
    cambio = [dict(definicion[0], etiqueta="Número anterior"), *definicion[1:]]
    v3 = admin.api(ADMIN, "POST", 201, json=dict(t, campos=cambio, motivo=MOTIVO))
    assert v3["version"] == 3 and v3["campos"] == cambio
    v4 = admin.api(ADMIN, "POST", 201, json=dict(v3, campos=cambio[:2], motivo=MOTIVO))
    assert localizar(admin.api("/tramites"), tipo)["campos"] == cambio[:2]
    assert v4["version"] == 4 and client.get(ruta).status_code == 404
    admin.api(ADMIN, "POST", 409, json=dict(t, campos=[], motivo=MOTIVO))
    mesa.accion(eid, "recibir")
    tecnico.accion(eid, "revisar")
    original = tecnico.api(url)
    assert original["tramite"] == t and original["respuestas"] == res
    tecnico.accion(eid, "observar")
    persona.api(url, "PATCH", json={"respuestas": res})
    persona.accion(eid, "subsanar", 409)
    persona.api(url, "PATCH", json={"respuestas": {"fecha": "2024-03-01"}})
    persona.accion(eid, "subsanar", 409)
    corregido = dict(res, cambios="si")
    persona.api(url, "PATCH", json={"respuestas": corregido})
    persona.accion(eid, "subsanar")
    assert tecnico.api(url)["respuestas"] == corregido
    assert tecnico.api(url)["tramite"] == t


def test_formulario_por_ventanilla(app, caso):
    admin, persona, mesa = Actor(app, "admin"), Actor(app), Actor(app, "ventanilla")
    anterior = localizar(admin.api(ADMIN), "Habilitación comercial")
    campos = [
        campo("actividad", "Actividad declarada", requisito=anterior["requisitos"][0]),
        campo("superficie", "Superficie solicitada en m²", "numero"),
        campo("ocupacion", "Calidad de ocupación"),
        campo("establecimiento", "Descripción del establecimiento"),
    ]
    t = admin.api(ADMIN, "POST", 201, json=dict(anterior, campos=campos, motivo=MOTIVO))
    respuestas = dict(
        actividad="Taller de ensayo",
        superficie="42.75",
        ocupacion="Arrendamiento de prueba",
        establecimiento="Local ficticio en planta baja",
    )
    data = dict(
        caso, tramite_id=t["id"], titular_email=persona.email, respuestas=respuestas
    )
    borrador = mesa.api("/expedientes", "POST", 201, json=data)
    eid = borrador["id"]
    mesa.adjuntar(eid, "blue", t["requisitos"][0])
    mesa.accion(eid, "presentar")
    fila = db.session.get(Expediente, eid)
    assert fila.titular_id == persona.id and fila.funcionario_id == mesa.id
    assert fila.canal == "ventanilla"
    assert fila.respuestas == respuestas
    assert persona.api(f"/expedientes/{eid}")["respuestas"] == respuestas
    Actor(app).api(f"/expedientes/{eid}", codigo=404)


def test_definiciones_y_respuestas_invalidas(app, caso):
    admin, persona = Actor(app, "admin"), Actor(app)
    base = localizar(admin.api(ADMIN), "Consulta de viabilidad")
    uno = campo("actividad", "Actividad")
    for campos in (
        None,
        {},
        [uno, uno],
        [dict(uno, tipo="javascript")],
        [dict(uno, requisito="Ausente")],
        [dict(uno, clave="0rubro")],
        [dict(uno, etiqueta=" ")],
        [dict(uno, obligatorio="false")],
        [campo("dato_" + str(i), str(i)) for i in range(31)],
    ):
        admin.api(ADMIN, "POST", 400, json=dict(base, campos=campos, motivo=MOTIVO))
    assert localizar(admin.api(ADMIN), base["nombre"]) == base
    definicion = [
        uno,
        campo("superficie", "Superficie", "numero"),
        campo("fecha", "Fecha", "fecha"),
        campo("local", "Local", "si_no"),
    ]
    t = admin.api(ADMIN, "POST", 201, json=dict(base, campos=definicion, motivo=MOTIVO))
    datos = dict(caso, tramite_id=t["id"])
    persona.api(
        "/expedientes", "POST", 400, json=dict(datos, respuestas={"otro": "Sí"})
    )
    inicio = persona.api("/expedientes", "POST", 201, json=datos)
    ruta = f"/expedientes/{inicio['id']}"
    for valor in (
        [],
        None,
        {"otro": "sin declarar"},
        {"actividad": "a" * 501},
        {"actividad": 21},
        {"superficie": "-1"},
        {"superficie": "1.234"},
        {"superficie": "1e2"},
        {"fecha": "2025-02-29"},
        {"fecha": "20250228"},
        {"local": "tal vez"},
    ):
        persona.api(ruta, "PATCH", 400, json={"respuestas": valor})
    assert persona.api(ruta)["respuestas"] == {}
