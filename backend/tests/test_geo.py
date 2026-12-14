"""Pruebas contra PostgreSQL + PostGIS real, con geometrías sintéticas."""

import io
import json
import secrets
from zipfile import ZipFile

import fiona
import pyotp
import pyproj
import pytest
from shapely import transform
from shapely.geometry import Polygon, box, mapping
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from app.db import db
from app.geo import ficha, geometria, seed
from app.geo.demo import FECHA, FUENTE, predio, punto
from app.geo.ingesta import actual, leer, preparar, publicar
from app.geo.models import Publicacion
from app.gestion.models import Usuario
from app.gestion.security import otp_cipher

API = "/api/v1"


def geojson(*filas):
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "geometry": mapping(g), "properties": p}
                for p, g in filas
            ],
        }
    ).encode()


def obtener(client, ruta, estado=200):
    respuesta = client.get(API + ruta)
    assert respuesta.status_code == estado, respuesta.json
    return respuesta.json


def test_gis_01_busqueda_y_ficha(client):
    seed()
    repetidos = obtener(client, "/padrones?q=1234")
    assert repetidos["total"] == 2
    assert {p["localidad"] for p in repetidos["items"]} == {
        "Minas",
        "José Pedro Varela",
    }
    identificador = obtener(client, "/padrones?q=1234&localidad=Minas")["items"][0][
        "id"
    ]
    assert (
        obtener(client, "/padrones?q=Treinta%20y%20Tres%20500")["items"][0]["id"]
        == identificador
    )
    registro = obtener(client, f"/padrones/{identificador}")
    assert registro["numero"] == "1234" and registro["localidad"] == "Minas"
    assert registro["ensayo"] and registro["superficie_oficial_m2"] is None
    assert registro["superficie_m2"] > 0
    assert registro["bbox"][2] < -55
    assert (
        obtener(client, f"/padrones/{identificador}/geometria")["type"]
        == "MultiPolygon"
    )
    assert obtener(client, "/padrones?q=%25")["total"] == 0
    assert obtener(client, "/padrones?pagina=2&limite=1")["pagina"] == 2
    obtener(client, "/padrones?limite=101", 400)
    obtener(client, "/padrones/999999", 404)


def test_gis_02_borde_hueco_y_multipoligono(client):
    seed()

    def identificar(x, y):
        return [
            p["numero"]
            for p in obtener(client, f"/padrones/identificar?lon={x}&lat={y}")["items"]
        ]

    # Vértice sobre la línea que comparten 1234 y 1235.
    assert identificar(*punto(0.26, 0.1)) == ["1234", "1235"]
    assert identificar(-55.185, -34.245) == []
    assert identificar(-55.189, -34.245) == ["0091"]
    assert identificar(-55.169, -34.248) == ["0091"]
    obtener(client, "/padrones/identificar?lon=NaN&lat=-34", 400)
    obtener(client, "/padrones/identificar?lon=0&lat=-91", 400)


def test_ventana_version_escala_y_cache(client):
    seed()
    capas = obtener(client, "/capas")
    assert capas["ensayo"] and len(capas["items"]) == 5
    url = "/capas/padrones/elementos?bbox=-55.241,-34.381,-55.230,-34.372"
    vista = client.get(API + url + "&zoom=17")
    filas = vista.json["features"]
    assert len(filas) == len({fila["id"] for fila in filas}) == 288
    assert set(filas[0]["properties"]) == {"id", "nombre"}
    assert (
        client.get(
            API + url + "&zoom=17", headers={"If-None-Match": vista.headers["ETag"]}
        ).status_code
        == 304
    )
    assert not obtener(client, "/capas/padrones/elementos?bbox=1,1,1.01,1.01&zoom=17")[
        "features"
    ]
    obtener(client, url + "&zoom=14", 422)
    obtener(client, url + "&zoom=17&version=999", 409)
    obtener(client, "/capas/padrones/elementos?bbox=-180,-90,180,90&zoom=17", 422)
    obtener(client, "/capas/padrones/elementos?bbox=inf,0,1,1&zoom=17", 400)


def test_gis_04_repeticion_fallos_version_reversion(client):
    seed()
    base = actual("padrones")
    inicial = obtener(client, "/padrones?q=1234&localidad=Minas")["items"][0]
    solar = box(-55.20, -34.33, -55.19, -34.32)
    datos = predio(1234, propietario="Reservado", oficial=400)

    def cargar(*filas):
        return leer("padrones", "datos.geojson", geojson(*filas), FUENTE, FECHA, 4326)

    invalido = cargar(
        (datos, solar),
        (datos, solar),
        (
            predio(999),
            Polygon([(-55, -34), (-55.1, -34.1), (-55, -34.1), (-55.1, -34)]),
        ),
        (predio(1000, municipio_id=45), solar),
    )
    assert not invalido["valida"]
    assert (
        invalido["duplicados"]
        == invalido["invalidas"]
        == invalido["referencias_rotas"]
        == 1
    )
    assert actual("padrones") == base
    edicion = cargar((datos, solar))
    assert edicion["cambios"] == 1 and edicion["bajas"] == 289
    nueva = edicion["version"]
    assert nueva == cargar((datos, solar))["version"]
    assert actual("padrones") == base
    publicar("padrones", nueva, "prueba", "Publicación controlada")
    db.session.commit()
    actualizada = ficha(inicial["id"])
    assert actualizada["version"] == nueva
    assert actualizada["superficie_oficial_m2"] == 400
    assert "Reservado" not in json.dumps(actualizada)
    assert geometria(inicial["id"], base) != geometria(inicial["id"])
    publicar("padrones", base, "prueba", "Reversión")
    db.session.commit()
    assert ficha(inicial["id"])["bbox"] == inicial["bbox"]
    assert len(list(db.session.scalars(select(Publicacion)))) == 7


def test_nor_01_conflicto_union_y_actividad(client):
    seed()
    identificador = obtener(client, "/padrones?q=1234&localidad=Minas")["items"][0][
        "id"
    ]
    caso = obtener(client, f"/padrones/{identificador}?actividad=Taller")
    assert caso["revision"] and len(caso["normativa"]) == 2
    assert caso["estado_normativa"] == "Requiere revisión técnica"
    assert {r["actividad"] for r in caso["normativa"]} == {
        "Condicionada",
        "Sin clasificación",
    }
    assert sum(r["area_m2"] for r in caso["normativa"]) > caso["area_afectada_m2"]
    assert caso["area_afectada_m2"] == pytest.approx(caso["superficie_m2"], abs=0.01)
    rural = obtener(client, "/padrones?q=0091")["items"][0]["id"]
    assert ficha(rural)["estado_normativa"] == "Sin afectaciones en la capa consultada"
    zona = {
        "nombre": "Histórica",
        "referencia": "1",
        "articulo": "Art. 5",
        "parametros": {"FOS": "60 %"},
    }
    previa = preparar(
        "zonas",
        [
            (
                {**zona, "desde": "2000-01-01", "hasta": "2001-01-01"},
                box(-55.20, -34.26, -55.16, -34.23),
            ),
            ({**zona, "referencia": "2"}, box(-55.18, -34.25, -55.175, -34.24)),
        ],
        "normas de ensayo",
        4326,
        FUENTE,
        FECHA,
    )
    publicar("zonas", previa["version"], "prueba", "Vigencia y contacto")
    reglas = ficha(rural)["normativa"]
    assert len(reglas) == 2 and sum(r["borde"] for r in reglas) == 1
    assert any(not r["vigente"] for r in reglas) and not any(
        r["parametros"] for r in reglas
    )


def test_gpkg_shp_csv_y_rechazos(app, tmp_path):
    esquina = box(-55.35, -34.61, -55.12, -34.30)
    proyeccion = pyproj.Transformer.from_crs(4326, 32721, always_xy=True)
    metros = transform(esquina, proyeccion.transform, interleaved=False)
    lote = geojson((predio(110), metros))
    ficha_metrica = leer("padrones", "prueba.geojson", lote, FUENTE, FECHA, 32721)
    assert ficha_metrica["srid_origen"] == 32721
    assert ficha_metrica["srid_destino"] == 4326
    assert ficha_metrica["extension"] == pytest.approx(esquina.bounds)
    assert not leer("padrones", "prueba.geojson", lote, FUENTE, FECHA, 4326)["valida"]
    esquema = {
        "geometry": "Polygon",
        "properties": {"referencia": "str", "nombre": "str"},
    }
    for nombre, driver in [("capa.gpkg", "GPKG"), ("capa.shp", "ESRI Shapefile")]:
        with fiona.open(
            tmp_path / nombre, "w", driver=driver, schema=esquema, crs="EPSG:4326"
        ) as origen:
            origen.write(
                {
                    "geometry": mapping(box(-55.3, -34.6, -55.1, -34.3)),
                    "properties": {"referencia": "R1", "nombre": "Prueba"},
                }
            )
    gpkg = (tmp_path / "capa.gpkg").read_bytes()
    assert leer("limites", "ensayo.gpkg", gpkg, FUENTE, FECHA, None)["valida"]
    archivo = io.BytesIO()
    with ZipFile(archivo, "w") as paquete:
        for ext in ["shp", "shx", "dbf", "prj"]:
            paquete.write(tmp_path / f"capa.{ext}", f"capa.{ext}")
    assert leer("limites", "ensayo.zip", archivo.getvalue(), FUENTE, FECHA, 4326)[
        "valida"
    ]
    with ZipFile(archivo, "a") as paquete:
        paquete.writestr("../otra.cpg", "UTF-8")
    with pytest.raises(ValueError):
        leer("limites", "ensayo.zip", archivo.getvalue(), FUENTE, FECHA, 4326)
    csv = b'referencia,nombre,wkt\nA,Ensayo,"POLYGON ((-55 -34,-55.1 -34,-55.1 -34.1,-55 -34))"'
    assert leer("limites", "datos.csv", csv, FUENTE, FECHA, 4326)["valida"]
    for srid in [None, -1, 99999999]:
        with pytest.raises(ValueError):
            leer("limites", "datos.csv", csv, FUENTE, FECHA, srid)
    with pytest.raises(ValueError):
        leer("limites", "ensayo.gpkg", gpkg, FUENTE, FECHA, 3857)


def autenticar(client, rol="capas"):
    clave = secrets.token_hex(20)
    otp = pyotp.random_base32()
    usuario = Usuario(
        nombre="Prueba GIS",
        email="prueba@ensayo.invalid",
        roles=[rol],
        password_hash=generate_password_hash(clave),
        secreto_otp=otp_cipher().encrypt(otp.encode()),
    )
    db.session.add(usuario)
    db.session.commit()
    login = client.post(
        API + "/sesion",
        json={"email": usuario.email, "password": clave, "otp": pyotp.TOTP(otp).now()},
    )
    return usuario, {"X-CSRF-Token": login.json["csrf"]}


def test_denegar_escrituras_anonimas(client):
    obtener(client, "/admin/capas", 404)
    assert client.post(API + "/admin/capas", json={}).status_code == 404
    assert client.post(API + "/expedientes", json={}).status_code == 404
    for capa in (
        "limites",
        "localidades",
        "manzanas",
        "padrones",
        "zonas",
        "tema-ensayo",
        "orto-2018",
    ):
        ruta = API + "/admin/capas/" + capa
        assert client.patch(ruta, json={"habilitada": False}).status_code == 404
        assert client.post(ruta + "/importar", data={}).status_code == 404
        assert client.post(ruta + "/publicar", json={"version": 1}).status_code == 404


def test_capas_tematicas_alta_filtros_estilo_retiro(client):
    seed()
    _, headers = autenticar(client)
    base = API + "/admin/capas"
    nueva = {"id": "tema-prueba", "nombre": "Áreas verdes", "motivo": "Ensayo"}
    assert (
        client.post(base, json={**nueva, "id": "padrones"}, headers=headers).status_code
        == 400
    )
    assert client.post(base, json=nueva, headers=headers).status_code == 201
    assert client.post(base, json=nueva, headers=headers).status_code == 409
    ruta = base + "/tema-prueba"
    obtener(client, "/capas/tema-prueba", 404)
    datos = geojson(
        ({"referencia": "AV-1", "nombre": "Plaza"}, box(-55.20, -34.33, -55.19, -34.32))
    )
    preview = client.post(
        ruta + "/importar",
        data={
            "archivo": (io.BytesIO(datos), "plaza.geojson"),
            "fuente": FUENTE,
            "fecha": FECHA,
            "srid": "4326",
        },
        headers=headers,
    )
    version = preview.json["version"]
    assert (
        client.post(
            ruta + "/publicar",
            json={"version": version, "motivo": "Control"},
            headers=headers,
        ).status_code
        == 200
    )
    cambios = {
        "orden": 16,
        "visible": True,
        "opacidad": 0.35,
        "zoom_min": 11,
        "nombre": "Espacios verdes",
        "color": "#337744",
        "habilitada": True,
        "motivo": "Nueva simbología",
    }
    assert client.patch(ruta, json=cambios, headers=headers).status_code == 200
    detalle = obtener(client, "/capas/tema-prueba")
    assert all(
        detalle[k] == cambios[k]
        for k in ["nombre", "color", "zoom_min", "opacidad", "orden", "visible"]
    )
    assert obtener(client, "/capas?order=16")["items"] == [detalle]
    assert obtener(client, "/capas?value=tema-prueba")["items"] == [detalle]
    assert obtener(client, "/capas?value=tema-prueba&order=17")["items"] == []
    obtener(client, "/capas?order=-1", 400)
    assert (
        client.patch(
            ruta, json={"motivo": "Retirar", "habilitada": False}, headers=headers
        ).status_code
        == 200
    )
    obtener(client, "/capas/tema-prueba", 404)
    assert obtener(client, "/capas?value=tema-prueba")["items"] == []
    assert actual("tema-prueba") == version


def test_administrar_publicacion_y_permisos(client):
    seed()
    usuario, cabecera = autenticar(client)
    items = obtener(client, "/admin/capas")["items"]
    assert all(e["id"] != "zonas" for e in items)
    cambios = {"motivo": "Contraste", "color": "#0C3344"}
    assert (
        client.patch(
            API + "/admin/capas/zonas", json=cambios, headers=cabecera
        ).status_code
        == 403
    )
    ruta = API + "/admin/capas/padrones"
    assert client.patch(ruta, json=cambios, headers=cabecera).status_code == 200
    assert client.patch(ruta, json=cambios).status_code == 403
    solar = box(-55.20, -34.33, -55.19, -34.32)
    datos = geojson((predio(888), solar))
    preview = client.post(
        ruta + "/importar",
        data={
            "archivo": (io.BytesIO(datos), "datos.geojson"),
            "fuente": FUENTE,
            "fecha": FECHA,
            "srid": "4326",
        },
        headers=cabecera,
    )
    assert preview.json["valida"] and preview.json["total"] == 1
    assert actual("padrones") != preview.json["version"]
    respuesta = client.post(
        ruta + "/publicar",
        json={"version": preview.json["version"], "motivo": "Ensayo"},
        headers=cabecera,
    )
    assert (
        respuesta.status_code == 200 and actual("padrones") == preview.json["version"]
    )
    usuario.localidad = "Minas"
    db.session.commit()
    assert client.patch(ruta, json=cambios, headers=cabecera).status_code == 403
