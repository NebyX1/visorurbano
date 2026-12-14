"""Ensayo de caja negra con ambas vistas locales. Ver docs/API.md."""

import hashlib
import json
import os
import re
from http.client import HTTPConnection
from io import BytesIO

import pytest
from openapi_schema_validator import OAS30Validator
from pypdf import PdfReader

from contrato import SPEC


def leer(ruta, codigo=200, parametros=None, consulta="", cabeceras=None):
    url = SPEC["servers"][0]["url"] + ruta.format(**(parametros or {})) + consulta
    conexion = HTTPConnection(
        "127.0.0.1", int(os.getenv("HTTP_PORT", "8189")), timeout=12
    )
    try:
        conexion.request("GET", url, headers=cabeceras or {})
        respuesta = conexion.getresponse()
        contenido = respuesta.read()
    finally:
        conexion.close()
    assert respuesta.status == codigo, (ruta, respuesta.status)
    contrato = SPEC["paths"][ruta]["get"]["responses"][str(codigo)]
    if "$ref" in contrato:
        contrato = SPEC["components"]["responses"][contrato["$ref"].split("/")[-1]]
    if codigo == 304:
        assert not contenido
        return None, respuesta.headers
    mime = respuesta.headers.get_content_type()
    esquema = contrato["content"][mime]["schema"]
    if mime == "application/json":
        datos = json.loads(contenido)
        OAS30Validator({**esquema, "components": SPEC["components"]}).validate(datos)
        return datos, respuesta.headers
    return contenido, respuesta.headers


@pytest.fixture(scope="module", autouse=True)
def ensayo():
    datos, _ = leer("/ready")
    assert datos["ensayo"] is True, "Solo se admite el entorno sintético."


def test_salud_y_catalogo():
    assert leer("/live")[0]["estado"] == "activo"
    assert leer("/sesion")[0] == {"csrf": "", "usuario": None}
    capas, _ = leer("/capas")
    assert "Minas" in capas["localidades"]
    capa, _ = leer("/capas/{capa}", parametros={"capa": "padrones"})
    assert capa in capas["items"]
    consulta = f"?value=padrones&order={capa['orden']}"
    assert leer("/capas", consulta=consulta)[0]["items"] == [capa]
    leer("/capas", 400, consulta="?order=-1")
    tramites, _ = leer("/tramites")
    assert any(
        t["nombre"] == "Consulta de viabilidad" and t["activo"] for t in tramites
    )


def identificar():
    datos, _ = leer("/padrones", consulta="?q=1234&localidad=Minas")
    assert datos["total"] == 1
    assert datos["items"][0]["numero"] == "1234"
    return {"id": datos["items"][0]["id"]}


def test_minas():
    catalogo, _ = leer("/capas", consulta="?datos=ide")
    assert catalogo["muestra_minas"]
    assert [c["id"] for c in catalogo["items"]] == ["ide-suelo", "ide-minas"]
    assert leer("/padrones", consulta="?datos=ide")[0]["total"] == 5497
    museo, _ = leer("/padrones", consulta="?datos=ide&q=belloni")
    assert any(p["numero"] == "5880" for p in museo["items"])
    listado, _ = leer("/padrones", consulta="?datos=ide&q=4063")
    punto, _ = leer(
        "/padrones/identificar", consulta="?datos=ide&lon=-55.23762902&lat=-34.37427264"
    )
    assert listado == punto and punto["total"] == 1
    params = {"id": listado["items"][0]["id"]}
    ficha, _ = leer("/padrones/{id}", parametros=params, consulta="?datos=ide")
    assert ficha["minas"]["sitios"] == ["Teatro Lavalleja"]
    assert not ficha["normativa"] and ficha["minas"]["categoria"] == "Urbano"
    leer("/padrones/{id}/geometria", parametros=params, consulta="?datos=ide")
    archivo, _ = leer("/padrones/{id}/ficha.pdf", parametros=params, consulta="?datos=ide")
    texto = " ".join(p.extract_text() for p in PdfReader(BytesIO(archivo)).pages)
    assert "Padrón 4063" in texto and "Teatro Lavalleja" in texto and "ENSAYO" in texto
    leer("/padrones/{id}/ficha.pdf", 404, parametros=params)
    leer("/padrones/{id}", 404, parametros=params)


def test_requisitos_publicos_por_version():
    tramites, _ = leer("/tramites")
    version = next(t for t in tramites if t["requisitos"])
    ruta = "/tramites/{id}/requisitos.pdf"
    pdf, headers = leer(ruta, parametros={"id": version["id"]})
    assert (
        headers.get_filename()
        == f"requisitos-{version['id']}-v{version['version']}.pdf"
    )
    texto = "\n".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)
    assert version["nombre"] in texto
    assert all(requisito in texto for requisito in version["requisitos"])
    assert "ENSAYO" in texto
    leer(ruta, 404, {"id": 2147483647})


def test_consulta_y_geometria_publicas():
    params = identificar()
    ficha, _ = leer("/padrones/{id}", parametros=params, consulta="?actividad=Taller")
    assert ficha["ensayo"] and ficha["revision"] and len(ficha["normativa"]) == 2
    geom, _ = leer("/padrones/{id}/geometria", parametros=params)
    assert geom["type"] == "MultiPolygon"
    lon, lat = geom["coordinates"][0][0][0]
    punto, _ = leer("/padrones/identificar", consulta=f"?lon={lon}&lat={lat}")
    assert params["id"] in {p["id"] for p in punto["items"]}
    error, encabezados = leer("/padrones/identificar", 400, consulta="?lon=NaN&lat=0")
    assert error["solicitud"] == encabezados["X-Request-Id"]


def test_ventana_proxy_y_etag():
    ruta = "/capas/{capa}/elementos"
    params = {"capa": "padrones"}
    consulta = "?bbox=-55.241,-34.381,-55.230,-34.372&zoom=17"
    vista, cabeceras = leer(ruta, parametros=params, consulta=consulta)
    assert len(vista["features"]) == 288
    leer(ruta, 304, params, consulta, {"If-None-Match": cabeceras["ETag"]})
    leer(ruta, 409, params, consulta + "&version=2147483647")
    leer(ruta, 422, params, consulta.replace("zoom=17", "zoom=10"))


def test_ficha_impresa_y_hash_publico():
    params = identificar()
    ruta = "/padrones/{id}/ficha.pdf"
    pdf, _ = leer(ruta, parametros=params)
    assert pdf.startswith(b"%PDF-")
    texto = "\n".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)
    for literal in ("1234", "Minas", "ENSAYO", "sin efecto", "Fuente", "UTM 21S"):
        assert literal in texto
    codigo = re.search(r"\bF-[0-9a-f]{30}\b", texto)
    assert codigo
    datos, _ = leer("/informes/{codigo}", parametros={"codigo": codigo[0]})
    assert set(datos) == {"codigo", "tipo", "fecha", "sha256"}
    assert datos["sha256"] == hashlib.sha256(pdf).hexdigest()
    assert leer(ruta, parametros=params)[0] == pdf
    leer("/informes/{codigo}", 404, {"codigo": "inexistente"})
    leer("/verificar/{codigo}", 404, {"codigo": "inexistente"})


@pytest.mark.parametrize(
    "ruta",
    [
        ruta
        for ruta, operaciones in SPEC["paths"].items()
        if operaciones.get("get", {}).get("security")
    ],
)
def test_lectura_sin_sesion(ruta):
    error, _ = leer(ruta, 404, {"id": 1})
    assert error["error"]
