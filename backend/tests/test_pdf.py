import hashlib
import re
from io import BytesIO

from pypdf import PdfReader

from app.geo import seed
from app.pdf import Informe


def test_pdf_01_evidencia(client):
    seed()
    prefijo = "/api/v1"
    padron = client.get(prefijo + "/padrones?q=1234&localidad=Minas").json["items"][0]
    ruta = f"{prefijo}/padrones/{padron['id']}/ficha.pdf"
    resp = client.get(ruta)
    assert resp.mimetype == "application/pdf"
    doc = PdfReader(BytesIO(resp.data))
    text = " ".join(p.extract_text() for p in doc.pages)
    assert "ENSAYO" in text and "Padrón 1234" in text and "revisión técnica" in text
    code = re.search(r"F-[a-f0-9]{30}", text).group(0)
    result = client.get(prefijo + "/informes/" + code).json
    assert result["sha256"] == hashlib.sha256(resp.data).hexdigest()
    assert client.get(ruta).data == resp.data
    assert Informe.query.count() == 1
    assert client.get(prefijo + "/informes/F-invalid").status_code == 404


def test_live_api_errors(client):
    assert client.get("/api/v1/live").json["estado"] == "activo"
    assert client.get("/api/v1/no-existe").is_json
    assert client.get("/api/v1/padrones?limite=0").status_code == 400


def test_requisitos_pdf_publico(client):
    from app.db import db
    from app.gestion import seed
    from app.gestion.models import Tramite

    seed()
    items = client.get("/api/v1/tramites").json
    t = next(tramite for tramite in items if tramite["requisitos"])
    url = f"/api/v1/tramites/{t['id']}/requisitos.pdf"
    res = client.get(url)
    assert res.mimetype == "application/pdf"
    text = PdfReader(BytesIO(res.data)).pages[0].extract_text()
    assert t["nombre"] in text and t["requisitos"][0] in text
    assert "Costo sin definir" in text and "ENSAYO" in text
    db.session.get(Tramite, t["id"]).activo = False
    db.session.commit()
    assert client.get(url).status_code == 404
    assert all(v["id"] != t["id"] for v in client.get("/api/v1/tramites").json)
