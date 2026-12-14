"""Controles de escritura sobre recursos existentes y una ficha sin cobertura."""

import io
import json
import secrets

import pyotp
from pypdf import PdfReader
from shapely.geometry import mapping
from werkzeug.security import generate_password_hash

from app.db import db
from app.geo import seed
from app.geo.demo import FECHA, FUENTE, rectangulo
from app.geo.models import Publicacion, Version
from app.gestion import seed as tramites_demo
from app.gestion.models import Expediente, Usuario
from app.gestion.security import otp_cipher

API = "/api/v1"


def cantidad(modelo):
    return db.session.scalar(db.select(db.func.count(modelo.id)))


def sesion_interna(app, permiso):
    cliente = app.test_client()
    clave = secrets.token_hex(24)
    otp = pyotp.random_base32()
    cuenta = Usuario(
        nombre="Responsable de ensayo",
        email="cartografia@ensayo.invalid",
        password_hash=generate_password_hash(clave),
        roles=[permiso],
        secreto_otp=otp_cipher().encrypt(otp.encode()),
    )
    db.session.add(cuenta)
    db.session.commit()
    sesion = cliente.post(
        API + "/sesion",
        json={"email": cuenta.email, "password": clave, "otp": pyotp.TOTP(otp).now()},
    )
    assert sesion.status_code == 200
    return cliente, {"X-CSRF-Token": sesion.json["csrf"]}


def comprobar_proteccion(visitante, autorizado, cabeceras, capa, propiedades):
    """El mismo lote debe funcionar con permiso y no crear ni siquiera un borrador sin él."""
    ruta = API + "/admin/capas/" + capa
    descriptor = API + "/capas/" + capa
    anterior = visitante.get(descriptor).json
    assert anterior["id"] == capa
    ediciones = cantidad(Version)
    publicaciones = cantidad(Publicacion)
    elemento = {
        "type": "Feature",
        "geometry": mapping(rectangulo(-2, -2, 3, 3)),
        "properties": propiedades,
    }
    contenido = json.dumps(
        {"type": "FeatureCollection", "features": [elemento]}
    ).encode()

    def cargar(cliente, headers):
        return cliente.post(
            ruta + "/importar",
            data={
                "archivo": (io.BytesIO(contenido), "sintetico.geojson"),
                "fuente": FUENTE,
                "fecha": FECHA,
                "srid": "4326",
            },
            headers=headers,
        )

    assert cargar(visitante, {}).status_code == 404
    assert cantidad(Version) == ediciones
    vista = cargar(autorizado, cabeceras)
    assert (
        vista.status_code == 200 and vista.json["valida"] and vista.json["total"] == 1
    )
    assert cantidad(Version) == ediciones + 1
    cambio = {"version": vista.json["version"], "motivo": "Prueba de paridad"}
    assert visitante.post(ruta + "/publicar", json=cambio).status_code == 404
    assert cantidad(Publicacion) == publicaciones
    assert visitante.get(descriptor).json == anterior
    respuesta = autorizado.post(ruta + "/publicar", json=cambio, headers=cabeceras)
    assert respuesta.status_code == 200
    assert visitante.get(descriptor).json["version"] == cambio["version"]
    assert cantidad(Publicacion) == publicaciones + 1
    ventana = visitante.get(
        descriptor + "/elementos",
        query_string={"bbox": "-55.241,-34.381,-55.230,-34.372", "zoom": 17},
    )
    assert ventana.status_code == 200
    assert len(ventana.json["features"]) == 1
    assert ventana.json["features"][0]["properties"]["nombre"] == propiedades["nombre"]


def test_limites_sin_sesion(app, client):
    seed()
    autorizado, cabeceras = sesion_interna(app, "capas")
    # La división administrativa y la localidad catastral siguen siendo capas distintas.
    for capa, nombre in [
        ("limites", "División de ensayo"),
        ("localidades", "Localidad de ensayo"),
    ]:
        comprobar_proteccion(
            client,
            autorizado,
            cabeceras,
            capa,
            {"nombre": nombre, "referencia": "REF-02"},
        )


def test_normativa_y_actividad_sin_sesion(app, client):
    seed()
    autorizado, cabeceras = sesion_interna(app, "normativa")
    regla = {
        "referencia": "Z-ENSAYO",
        "nombre": "Regla de ensayo",
        "articulo": "Art. 7 de ensayo",
        "parametros": {"Altura": "7 m", "Nivel de impacto": 2},
        "actividades": {"Taller": "Condicionada"},
    }
    comprobar_proteccion(client, autorizado, cabeceras, "zonas", regla)
    padron = client.get(API + "/padrones?q=1234&localidad=Minas").json["items"][0]
    detalle = client.get(API + f"/padrones/{padron['id']}?actividad=Taller").json
    assert len(detalle["normativa"]) == 1
    publicada = detalle["normativa"][0]
    assert publicada["actividad"] == "Condicionada" and detalle["revision"]
    assert publicada["parametros"] == regla["parametros"]
    assert publicada["area_m2"] > 0


def test_expediente_georreferenciado_sin_sesion(app, client):
    seed()
    tramites_demo()
    padron = client.get(API + "/padrones?q=1234&localidad=Minas").json["items"][0]
    tramite = client.get(API + "/tramites").json[0]
    entrada = {
        "padron_id": padron["id"],
        "version_padron": padron["version"],
        "tramite_id": tramite["id"],
        "detalle": "Expediente de ensayo georreferenciado",
    }
    ruta = API + "/expedientes"
    assert client.post(ruta, json=entrada).status_code == 404
    assert cantidad(Expediente) == 0
    titular = app.test_client()
    sesion = titular.post(
        API + "/registro",
        json={
            "nombre": "Titular sintético",
            "email": "prueba@ensayo.invalid",
            "password": secrets.token_hex(20),
        },
    )
    assert sesion.status_code == 201
    creado = titular.post(
        ruta, json=entrada, headers={"X-CSRF-Token": sesion.json["csrf"]}
    )
    assert creado.status_code == 201
    assert cantidad(Expediente) == 1
    registro = db.session.get(Expediente, creado.json["id"])
    assert (
        registro.padron_id == padron["id"]
        and registro.version_padron == padron["version"]
    )
    assert registro.ficha["bbox"] == padron["bbox"]
    assert (
        client.patch(f"{ruta}/{registro.id}", json={"detalle": "Cambio"}).status_code
        == 404
    )
    db.session.refresh(registro)
    assert registro.detalle == entrada["detalle"]


def test_ficha_sin_zonificacion(client):
    seed()
    predio = client.get(API + "/padrones?q=0091").json["items"][0]
    ruta = API + f"/padrones/{predio['id']}"
    ficha = client.get(ruta)
    assert ficha.status_code == 200 and ficha.json["version_normativa"] is not None
    assert ficha.json["normativa"] == [] and ficha.json["area_afectada_m2"] == 0
    assert ficha.json["estado_normativa"] == "Sin afectaciones en la capa consultada"
    informe = client.get(ruta + "/ficha.pdf")
    assert informe.status_code == 200 and informe.mimetype == "application/pdf"
    pdf = PdfReader(io.BytesIO(informe.data))
    texto = " ".join(" ".join(p.extract_text() for p in pdf.pages).split())
    assert "Padrón 0091" in texto and ficha.json["estado_normativa"] in texto
