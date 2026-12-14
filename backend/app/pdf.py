"""Constancias e informes. Un informe conserva la geometría y los parámetros emitidos."""

import hashlib
import json
import math
from datetime import datetime
from io import BytesIO
from textwrap import wrap
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, send_file
from pyproj import Transformer
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from shapely import transform
from shapely.geometry import shape
from sqlalchemy.dialects.postgresql import insert

from .db import db
from .errors import fail

bp = Blueprint("informes", __name__)
AZUL = "#113858"
TINTA = "#27435c"
VERDE = "#007966"


class Informe(db.Model):
    __tablename__ = "informe"
    codigo = db.Column(db.String(40), primary_key=True)
    fecha = db.Column(db.DateTime(timezone=True), nullable=False)
    evidencia = db.Column(db.JSON, nullable=False)
    pdf = db.Column(db.LargeBinary, nullable=False)
    sha256 = db.Column(db.String(64), nullable=False)


def plano(c, geometry, top):
    projection = Transformer.from_crs(4326, 32721, always_xy=True)
    geo = transform(shape(geometry), projection.transform, interleaved=False)
    left, bottom, right, upper = geo.bounds
    scale = min(390 / (right - left), 160 / (upper - bottom))
    c.setFillColor(HexColor("#f2f7f6"))
    c.rect(40, top - 218, 515, 218, fill=1, stroke=0)
    c.setStrokeColor(HexColor(VERDE))
    c.setFillColor(HexColor("#a6deda"))
    for polygon in getattr(geo, "geoms", [geo]):
        path = c.beginPath()
        for ring in [polygon.exterior, *polygon.interiors]:
            for i, (x, y, *_) in enumerate(ring.coords):
                (path.lineTo if i else path.moveTo)(
                    297 + (x - (left + right) / 2) * scale,
                    top - 95 + (y - (bottom + upper) / 2) * scale,
                )
            path.close()
        c.drawPath(path, fill=1, fillMode=0)
    unit = 10 ** int(math.floor(math.log10(90 / scale)))
    c.setFillColor(HexColor(TINTA))
    c.setFont("Helvetica", 9)
    c.drawString(57, top - 194, f"{unit:g} m")
    c.setLineWidth(2)
    c.line(57, top - 201, 57 + unit * scale, top - 201)
    c.drawString(510, top - 23, "N")
    c.line(513, top - 48, 513, top - 28)
    c.line(509, top - 34, 513, top - 28)
    c.line(517, top - 34, 513, top - 28)
    c.drawRightString(535, top - 199, "Verde: padrón consultado   /   UTM 21S")


def emitir(titulo: str, lineas: list[str], codigo: str, geometry=None):
    salida = BytesIO()
    c = canvas.Canvas(salida, pagesize=A4, invariant=True)
    c.setTitle(titulo)

    def cabecera():
        c.setFillColor(HexColor(AZUL))
        c.rect(0, 758, 596, 84, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(40, 797, "Visor Urbano   /   Lavalleja")
        c.setFont("Helvetica", 10)
        c.drawString(
            40,
            777,
            "ENSAYO  -  Documento informativo sin validez oficial"
            if current_app.config["DEMO"]
            else "Información territorial y gestión de solicitudes",
        )
        c.setFillColor(HexColor(TINTA))
        c.drawString(
            40,
            39,
            f"Código de verificación: {codigo}"
            if codigo
            else "Guía de requisitos vigente al momento de la consulta",
        )
        c.drawRightString(555, 39, str(c.getPageNumber()))
        c.setFont("Helvetica-Bold", 16)
        c.drawString(40, 716, titulo[:58])

    cabecera()
    y = 683
    if geometry:
        plano(c, geometry, y)
        y -= 246
    for linea in lineas:
        for texto in wrap(str(linea), 84) or [""]:
            if y < 78:
                c.showPage()
                cabecera()
                y = 683
            c.setFillColor(HexColor(TINTA))
            c.setFont("Helvetica", 10)
            c.drawString(40, y, texto)
            y -= 15
        y -= 6
    c.save()
    return salida.getvalue()


@bp.get("/padrones/<int:identidad>/ficha.pdf")
def ficha_pdf(identidad):
    from .geo import ficha, geometria, parcelario_publico

    capa = parcelario_publico()
    d = ficha(identidad, capa=capa)
    geom = geometria(identidad, d["version"], capa=capa)
    fecha = datetime.now(ZoneInfo("America/Montevideo"))
    evidencia = dict(ficha=d, geometria=geom, dia=fecha.date().isoformat(), formato=2)
    codigo = (
        "F-"
        + hashlib.sha256(json.dumps(evidencia, sort_keys=True).encode()).hexdigest()[
            :30
        ]
    )
    row = db.session.get(Informe, codigo)
    if not row:
        lineas = [
            f"Fecha de emisión: {fecha:%d/%m/%Y}. Informe informativo, sin efecto de resolución o certificado.",
            f"{d['localidad']} / {d['zona']} / Sección {d['seccion'] or '-'} / Unidad {d.get('unidad') or '-'}",
            f"Referencia: {d['referencia']}",
            f"Dirección: {d['direccion'] or 'Sin datos'}",
            f"Superficie calculada: {d['superficie_m2']} m². Oficial: {d['superficie_oficial_m2'] or 'Sin datos'}",
            f"Fuente: {d['fuente']} / v{d['version']} / {d['fecha']}",
        ]
        if minas := d.get("minas"):
            lineas += [
                f"Manzana catastral: {minas['manzana']} / Régimen: {minas['regimen']}",
                f"Categoría de suelo: {minas['categoria'] or 'Sin datos'}",
                f"Normativa: {d['estado_normativa']}.",
                "La categoría de suelo no determina la viabilidad de una actividad.",
            ]
            lineas += [f"Geositio: {lugar}" for lugar in minas["sitios"]]
            lineas += [
                f"Dirección IDE: {direccion}"
                for direccion in minas["direcciones"]
                if direccion != d["direccion"]
            ]
        else:
            lineas.append(
                f"Normativa: {d['estado_normativa']}. Área cubierta sin duplicar: {d['area_afectada_m2']} m²."
            )
        for n in d["normativa"]:
            lineas += [
                f"{n['nombre']} / {n['articulo']} / {n['area_m2']} m² / {'Vigente' if n['vigente'] else 'Fuera de vigencia'}",
                f"{n['fuente']} / v{n['version']} / {n['fecha']}",
                ", ".join(f"{k}: {v}" for k, v in n["parametros"].items())
                if n["vigente"] and not n["borde"]
                else "Sin parámetros aplicables",
            ]
        data = emitir(
            f"Ficha informativa  /  Padrón {d['numero']}", lineas, codigo, geom
        )
        db.session.execute(
            insert(Informe)
            .values(
                codigo=codigo,
                fecha=fecha,
                evidencia=evidencia,
                pdf=data,
                sha256=hashlib.sha256(data).hexdigest(),
            )
            .on_conflict_do_nothing()
        )
        db.session.commit()
        row = db.session.get(Informe, codigo)
    return send_file(
        BytesIO(row.pdf),
        mimetype="application/pdf",
        download_name=f"padron-{identidad}.pdf",
        as_attachment=True,
    )


@bp.get("/informes/<codigo>")
def verificar(codigo):
    row = db.session.get(Informe, codigo)
    if not row:
        fail(404, "No encontramos ese informe")
    return dict(
        codigo=codigo,
        fecha=row.fecha.isoformat(),
        tipo="Ficha informativa",
        sha256=row.sha256,
    )


@bp.get("/tramites/<int:identidad>/requisitos.pdf")
def requisitos_pdf(identidad):
    from .gestion.catalog import vigentes
    from .gestion.models import Tramite
    from .gestion.security import entero

    item = vigentes().filter(Tramite.id == entero(identidad)).first()
    if item is None:
        fail(404, "Trámite sin versión pública vigente.")
    fecha = datetime.now(ZoneInfo("America/Montevideo"))
    campos = []
    tipos = {"texto": "texto", "numero": "número", "fecha": "fecha", "si_no": "sí o no"}
    for campo in item.campos:
        condicion = "obligatorio" if campo["obligatorio"] else "opcional"
        adjunto = f" / Adjunto: {campo['requisito']}" if campo["requisito"] else ""
        campos.append(
            f"{campo['etiqueta']} ({tipos[campo['tipo']]}, {condicion}){adjunto}"
        )
    lineas = [
        item.nombre,
        f"Área: {item.area} / Versión: {item.version} / Consulta: {fecha:%d/%m/%Y}",
        f"Vigencia: {item.desde or 'Sin fecha inicial'} - {item.hasta or 'Sin fecha final'}",
        "Adjuntos requeridos",
        *(
            [f"{i}. {nombre}" for i, nombre in enumerate(item.requisitos, 1)]
            or ["Sin adjuntos configurados"]
        ),
        *(["Datos del formulario", *campos] if campos else []),
        "Etapas de referencia",
        *[f"{i}. {nombre}" for i, nombre in enumerate(item.pasos, 1)],
        "Plazo sin definir"
        if item.plazo_dias is None
        else f"Plazo: {item.plazo_dias} días corridos",
        "Costo sin definir"
        if item.costo_uyu is None
        else f"Costo: UYU {item.costo_uyu}",
        "Para iniciar la solicitud, buscá el padrón en el visor y abrí su ficha.",
        "Guía informativa. Revisá la versión vigente antes de presentar.",
    ]
    data = emitir("Requisitos del trámite", lineas, "")
    return send_file(
        BytesIO(data),
        mimetype="application/pdf",
        download_name=f"requisitos-{item.id}-v{item.version}.pdf",
        as_attachment=True,
    )
