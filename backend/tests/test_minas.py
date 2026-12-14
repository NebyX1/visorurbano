"""Consultas y trámites de ensayo sobre el parcelario de Minas."""

from io import BytesIO

from pypdf import PdfReader
from sqlalchemy import func, select
from test_gestion import Actor

from app.db import db
from app.geo import seed
from app.geo.minas import cargar_minas
from app.geo.models import Identidad, Version
from app.gestion import seed as tramites
from app.gestion.models import Expediente


def test_minas_real_aislada(app, client):
    def get(ruta, estado=200):
        r = client.get("/api/v1" + ruta)
        assert r.status_code == estado, r.json
        return r.json

    seed()
    assert not get("/capas")["muestra_minas"]
    cargar_minas()
    db.session.commit()
    versiones = select(func.count()).select_from(Version)
    total = db.session.scalar(versiones)
    cargar_minas()
    db.session.commit()
    assert db.session.scalar(versiones) == total
    assert len(get("/capas")["items"]) == 5
    assert [c["id"] for c in get("/capas?datos=ide")["items"]] == [
        "ide-suelo",
        "ide-minas",
    ]
    assert get("/padrones")["total"] == 290
    assert get("/padrones?datos=ide")["total"] == 5497
    for numero in ("1234", "461", "5648", "5725"):
        assert get(f"/padrones?datos=ide&q={numero}")["total"] == 0
    get("/padrones?datos=desconocido", 400)
    for numero, lon, lat, area, manzana in [
        ("4063", -55.23762902, -34.37427264, 1212, "43"),
        ("5053", -55.23665243, -34.37862828, 2466, "10"),
        ("5342", -55.23821478, -34.37916336, 968, "2"),
        ("5880", -55.24544359, -34.37742118, 627, "128"),
    ]:
        q = get(f"/padrones?datos=ide&q={numero}")
        r = get(f"/padrones/identificar?datos=ide&lon={lon}&lat={lat}")
        assert q == r and r["total"] == 1
        ruta = "/padrones/" + str(q["items"][0]["id"])
        ficha = get(ruta + "?datos=ide")
        assert ficha["numero"] == numero and ficha["superficie_oficial_m2"] == area
        assert ficha["minas"]["categoria"] == "Urbano"
        assert ficha["minas"]["manzana"] == manzana and ficha["minas"]["sitios"]
        assert ficha["normativa"] == [] and ficha["version_normativa"] is None
        assert get(ruta + "/geometria?datos=ide")["type"] == "MultiPolygon"
        get(ruta, 404)
        get(ruta + "/geometria", 404)
        get(ruta + "/ficha.pdf", 404)
        pdf = client.get("/api/v1" + ruta + "/ficha.pdf?datos=ide")
        assert pdf.status_code == 200 and pdf.mimetype == "application/pdf"
        texto = " ".join(p.extract_text() for p in PdfReader(BytesIO(pdf.data)).pages)
        assert f"Padrón {numero}" in texto and f"Manzana catastral: {manzana}" in texto
        assert "ENSAYO" in texto and "Categoría de suelo: Urbano" in texto
        assert "Sin normativa validada" in texto and "Residencial" not in texto
    assert get("/padrones?datos=ide&q=lavalleja%20572")["items"][0]["numero"] == "5342"
    assert (
        get("/padrones?datos=ide&q=sarandi%20780%20bis")["items"][0]["numero"] == "3726"
    )
    assert (
        get("/padrones/identificar?datos=ide&lon=-55.23819406&lat=-34.37764383")[
            "total"
        ]
        == 0
    )
    app.config["DEMO"] = False
    assert not get("/capas")["muestra_minas"]
    get("/capas?datos=ide", 404)
    get("/padrones?datos=ide", 404)
    get("/capas/ide-minas", 404)
    get(ruta + "/ficha.pdf?datos=ide", 404)


def test_tramite_conserva_identidad_de_minas(app, client):
    seed()
    cargar_minas()
    tramites()
    db.session.commit()
    vecino = Actor(app)
    padron = vecino.api("/padrones?datos=ide&q=4063")["items"][0]
    tramite = next(
        t for t in vecino.api("/tramites") if t["nombre"] == "Consulta de viabilidad"
    )
    datos = dict(
        padron_id=padron["id"],
        version_padron=padron["version"],
        tramite_id=tramite["id"],
        detalle="Consulta de ensayo sobre el Teatro Lavalleja",
    )
    otro = vecino.api("/padrones?localidad=Minas&q=1234")["items"][0]
    vecino.api(
        "/expedientes", "POST", 409, json={**datos, "version_padron": otro["version"]}
    )
    suelo = db.session.scalar(select(Identidad.id).where(Identidad.capa == "ide-suelo"))
    vecino.api("/expedientes", "POST", 404, json={**datos, "padron_id": suelo})
    exp = vecino.api("/expedientes", "POST", 201, json=datos)
    eid = exp["id"]
    assert exp["padron"] == "4063" and exp["padron_id"] == padron["id"]
    ficha = db.session.get(Expediente, eid).ficha
    assert ficha["minas"]["manzana"] == "43" and ficha["normativa"] == []
    assert ficha["version"] == padron["version"]
    vecino.accion(eid, "presentar")
    mesa = Actor(app, "ventanilla")
    revisor = Actor(app, "revisor")
    director = Actor(app, "director")
    mesa.accion(eid, "recibir")
    mesa.accion(eid, "asignar", asignado_id=revisor.id)
    revisor.accion(eid, "revisar")
    revisor.accion(eid, "elevar")
    assert director.accion(eid, "aprobar")["estado"] == "aprobado"
    assert len(director.accion(eid, "emitir")["documentos"]) == 2
