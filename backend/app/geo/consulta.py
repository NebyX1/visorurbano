"""Lecturas públicas. SQL estático y proyecciones explícitas, también en GeoJSON."""

import json
import math
import re
import unicodedata
from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import func, literal_column, select, text

from app.db import db
from app.errors import fail

from .models import MUESTRA, Capa, Elemento, Identidad, Version

bp = Blueprint("geo", __name__)


def hoy():
    return datetime.now(ZoneInfo("America/Montevideo")).date()


def normalizar(cadena):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", cadena.casefold())
        if not unicodedata.combining(c)
    )


def vigente(version):
    return version.fecha <= hoy() <= (version.hasta or date.max)


def activa(capa):
    if capa in MUESTRA and not current_app.config["DEMO"]:
        return None
    return db.session.scalar(
        select(Version)
        .join(Capa)
        .where(
            Version.capa == capa,
            Version.activa,
            Capa.habilitada,
            Version.ensayo == current_app.config["DEMO"],
        )
    )


def parcelario_publico():
    datos = request.args.get("datos", "")
    if datos == "ide":
        if not current_app.config["DEMO"]:
            fail(404, "Muestra no disponible.")
        return "ide-minas"
    if datos:
        fail(400, "Origen de datos desconocido.")
    return "padrones"


def describir(capa, version):
    return {
        "id": capa.id,
        "nombre": capa.nombre,
        "color": capa.color,
        "orden": capa.orden,
        "opacidad": capa.opacidad,
        "visible": capa.visible,
        "leyenda": capa.nombre,
        "zoom_min": capa.zoom_min,
        "atribucion": version.fuente if version else "",
        "fecha": version.fecha.isoformat() if version else None,
        "version": version.id if version else None,
        "vigente": bool(version and vigente(version)),
        "revision": capa.revision,
        "tipo": "xyz" if capa.raster else "vector",
    }


@bp.get("/capas")
def capas():
    items, localidades = [], []
    parcelario = parcelario_publico()
    muestra = parcelario == "ide-minas"
    consulta = (
        select(Capa, Version)
        .join(Version)
        .where(
            Capa.habilitada,
            Version.activa,
            Version.ensayo == current_app.config["DEMO"],
            Capa.id.in_(MUESTRA) if muestra else Capa.id.not_in(MUESTRA),
        )
        .order_by(Capa.orden, Capa.id)
    )
    if "value" in request.args:
        valor = request.args["value"]
        if not re.fullmatch("[a-z0-9-]{1,48}", valor):
            fail(400, "Identificador de capa inválido.")
        consulta = consulta.where(Capa.id == valor)
    if "order" in request.args:
        consulta = consulta.where(Capa.orden == entero(request.args["order"], 0, 1000))
    for capa, version in db.session.execute(consulta):
        items.append(describir(capa, version))
        if capa.id == parcelario:
            localidades = [
                loc or "Área rural"
                for loc in db.session.scalars(
                    select(Elemento.localidad)
                    .where(Elemento.version == version.id)
                    .distinct()
                    .order_by(Elemento.localidad)
                )
            ]
    return {
        "items": items,
        "localidades": localidades,
        "ensayo": current_app.config["DEMO"],
        "muestra_minas": bool(activa("ide-minas")),
    }


@bp.get("/capas/<capa>")
def descriptor(capa):
    version = activa(capa)
    if not version:
        fail(404, "Capa sin publicación.")
    return describir(db.session.get(Capa, capa), version)


def entero(valor, minimo=1, maximo=2**31 - 1):
    if (
        isinstance(valor, bool)
        or not str(valor).isascii()
        or not str(valor).isdigit()
        or len(str(valor)) > 10
    ):
        fail(400, "Se esperaba un número entero.")
    n = int(valor)
    if not minimo <= n <= maximo:
        fail(400, "Valor fuera de rango.")
    return n


def coord(valor, limite):
    try:
        n = float(valor)
    except (ValueError, TypeError):
        fail(400, "Falta una coordenada válida.")
    if not math.isfinite(n) or abs(n) > limite:
        fail(400, "Coordenada fuera de rango.")
    return n


def cache(respuesta):
    respuesta.cache_control.public = True
    respuesta.cache_control.no_cache = True
    respuesta.add_etag()
    return respuesta.make_conditional(request)


@bp.get("/capas/<capa>/elementos")
def elementos(capa):
    version = activa(capa)
    if not version:
        fail(404, "Capa sin publicación.")
    estilo = db.session.get(Capa, capa)
    if estilo.raster:
        fail(400, "La ortofoto utiliza teselas XYZ.")
    if "version" in request.args and entero(request.args["version"]) != version.id:
        fail(409, "La capa cambió. Actualizá el catálogo.")
    zoom = entero(request.args.get("zoom"), 0, 23)
    valores = request.args.get("bbox", "").split(",")
    if len(valores) != 4:
        fail(400, "Indicá oeste, sur, este y norte.")
    o, s, e, n = [
        coord(v, lim) for v, lim in zip(valores, [180, 90, 180, 90], strict=True)
    ]
    if not o < e or not s < n:
        fail(400, "La extensión no es válida.")
    if zoom < estilo.zoom_min or max(e - o, n - s) > min(90, 8000 / (2**zoom)):
        fail(422, "Acercá el mapa para consultar esta capa.")
    # Geometría fuente e índice en el mismo SRID de la envolvente. No recortar.
    filas = db.session.execute(
        text("""
        WITH candidatos AS MATERIALIZED (
          SELECT identidad, nombre, geom FROM geo_elemento
          WHERE version=:version AND ST_Intersects(geom, ST_MakeEnvelope(:o,:s,:e,:n,4326))
          ORDER BY identidad LIMIT 1501
        ), limites AS (
          SELECT count(*) <= 1500 AND sum(ST_NPoints(geom)) <= 150000 AS ok FROM candidatos
        )
        SELECT identidad, nombre, CASE WHEN ok THEN ST_AsGeoJSON(
          CASE WHEN :tol > 0 THEN ST_SimplifyPreserveTopology(geom,:tol) ELSE geom END,9)
          END AS geometria
        FROM candidatos CROSS JOIN limites ORDER BY identidad
    """),
        {
            "version": version.id,
            "o": o,
            "s": s,
            "e": e,
            "n": n,
            "tol": 0.3 / 2**zoom if zoom < 15 else 0.0,
        },
    ).all()
    if filas and filas[0].geometria is None:
        fail(422, "Demasiados elementos. Acercá el mapa.")
    return cache(
        jsonify(
            type="FeatureCollection",
            version=version.id,
            features=[
                {
                    "type": "Feature",
                    "id": r.identidad,
                    "geometry": json.loads(r.geometria),
                    "properties": {"id": r.identidad, "nombre": r.nombre},
                }
                for r in filas
            ],
        )
    )


def resumen(fila):
    datos = fila.datos
    return {
        "id": fila.identidad,
        "numero": fila.nombre,
        "localidad": fila.localidad or "Área rural",
        "seccion": datos["seccion"],
        "zona": datos["zona"],
        "direccion": datos["direccion"],
        "referencia": datos["referencia"],
        "unidad": datos["unidad"],
        "version": fila.version,
        "bbox": [fila.o, fila.s, fila.e, fila.n],
    }


campos = (
    Elemento.identidad,
    Elemento.version,
    Elemento.nombre,
    Elemento.localidad,
    Elemento.datos,
    func.ST_XMin(Elemento.geom).label("o"),
    func.ST_YMin(Elemento.geom).label("s"),
    func.ST_XMax(Elemento.geom).label("e"),
    func.ST_YMax(Elemento.geom).label("n"),
)


@bp.get("/padrones")
@bp.get("/padrones/identificar")
def buscar():
    parcelario = parcelario_publico()
    pagina = entero(request.args.get("pagina", "1"), 1, 1000000)
    limite = entero(request.args.get("limite", "10"), 1, 100)
    filtros = []
    orden = [Elemento.localidad, Elemento.nombre, Elemento.identidad]
    if request.path.endswith("/identificar"):
        x = coord(request.args.get("lon"), 180)
        y = coord(request.args.get("lat"), 90)
        filtros.append(
            func.ST_Covers(
                Elemento.geom, func.ST_SetSRID(func.ST_MakePoint(x, y), 4326)
            )
        )
    else:
        q = normalizar(request.args.get("q", "").strip())
        loc = request.args.get("localidad", "").strip()
        if max(len(q), len(loc)) > 120 or "\x00" in (q + loc):
            fail(400, "Revisá el texto de búsqueda.")
        if q:
            if parcelario == "ide-minas" and q.isdecimal():
                filtros.append(Elemento.nombre == q)
            else:
                filtros.append(Elemento.busqueda.contains(q, autoescape=True))
            orden.insert(0, (Elemento.nombre == q).desc())
        if loc:
            filtros.append(Elemento.localidad == ("" if loc == "Área rural" else loc))
    version = activa(parcelario)
    if not version:
        return {"items": [], "total": 0, "pagina": pagina, "limite": limite}
    filtros.append(Elemento.version == version.id)
    total = db.session.scalar(
        select(func.count()).select_from(Elemento).where(*filtros)
    )
    consulta = (
        select(*campos)
        .where(*filtros)
        .order_by(*orden)
        .limit(limite)
        .offset((pagina - 1) * limite)
    )
    return {
        "items": [resumen(f) for f in db.session.execute(consulta)],
        "total": total,
        "pagina": pagina,
        "limite": limite,
    }


def consultar_zonas(id_padron, version, actividad):
    zonas = activa("zonas")
    resultado = {
        "normativa": [],
        "revision": True,
        "estado_normativa": "Sin datos de normativa",
        "version_normativa": None,
        "area_afectada_m2": 0.0,
    }
    if zonas is None:
        return resultado
    resultado["version_normativa"] = zonas.id
    # Se intersecta antes de medir. La unión disuelve solapes de las reglas vigentes.
    filas = db.session.execute(
        text("""
        WITH cruces AS MATERIALIZED (
          SELECT z.identidad, z.nombre, z.datos,
                 ST_CollectionExtract(ST_Intersection(z.geom,p.geom),3) AS recorte,
                 CAST(z.datos->>'desde' AS date) <= :hoy AND
                 COALESCE(CAST(z.datos->>'hasta' AS date), :hoy) >= :hoy AND :valida AS aplica
          FROM geo_elemento z JOIN geo_elemento p ON ST_Intersects(z.geom,p.geom)
          WHERE p.identidad=:id AND p.version=:version AND z.version=:zonas
        )
        SELECT identidad,nombre,datos,aplica,ST_IsEmpty(recorte) AS borde,
               ST_Area(CAST(recorte AS geography)) AS area,
               (SELECT ST_Area(CAST(ST_Union(recorte) AS geography)) FROM cruces WHERE aplica) AS total
        FROM cruces ORDER BY CAST(datos->>'prioridad' AS integer) DESC, identidad
    """),
        {
            "id": id_padron,
            "version": version.id,
            "zonas": zonas.id,
            "hoy": hoy(),
            "valida": vigente(zonas),
        },
    ).all()
    criterios = set()
    revision = not vigente(version) or not vigente(zonas)
    for fila in filas:
        d = fila.datos
        activa_regla = fila.aplica and not fila.borde
        clasificacion = (
            d["actividades"].get(normalizar(actividad), "Sin clasificación")
            if actividad
            else ""
        )
        resultado["normativa"].append(
            {
                "id": fila.identidad,
                "nombre": fila.nombre,
                "articulo": d["articulo"],
                "fuente": zonas.fuente,
                "fecha": d["desde"],
                "hasta": d["hasta"],
                "version": zonas.id,
                "area_m2": round(fila.area, 2),
                "borde": fila.borde,
                "vigente": fila.aplica,
                "parametros": d["parametros"] if activa_regla else {},
                "documento": d["documento"],
                "prioridad": d["prioridad"],
                "excepcion": d["excepcion"],
                "actividad": clasificacion if activa_regla else "",
            }
        )
        if activa_regla:
            criterios.add(json.dumps([d["parametros"], clasificacion], sort_keys=True))
            if (
                d["excepcion"]
                or not d["parametros"]
                or (actividad and clasificacion != "Permitida")
            ):
                revision = True
    resultado["area_afectada_m2"] = round(filas[0].total or 0, 2) if filas else 0.0
    resultado["revision"] = revision or len(criterios) != 1
    if resultado["revision"]:
        resultado["estado_normativa"] = "Requiere revisión técnica"
    else:
        resultado["estado_normativa"] = "Normativa de referencia"
    if not filas and vigente(zonas):
        resultado["estado_normativa"] = "Sin afectaciones en la capa consultada"
    return resultado


def datos_minas(fila):
    # Una categoría territorial solo se informa cuando cubre el predio completo.
    suelo = activa("ide-suelo")
    categoria = None
    if suelo and vigente(suelo):
        predio = (
            select(Elemento.geom)
            .where(
                Elemento.version == fila.version, Elemento.identidad == fila.identidad
            )
            .scalar_subquery()
        )
        categoria = db.session.execute(
            select(Elemento.nombre).where(
                Elemento.version == suelo.id, func.ST_Covers(Elemento.geom, predio)
            )
        ).scalar_one_or_none()
    return {
        "minas": {
            **{
                k: fila.datos[k]
                for k in ("manzana", "regimen", "direcciones", "sitios")
            },
            "categoria": categoria,
        },
        "normativa": [],
        "revision": True,
        "estado_normativa": "Sin normativa validada para este padrón",
        "version_normativa": None,
        "area_afectada_m2": 0.0,
    }


def ficha(id_padron, actividad="", *, capa="padrones"):
    identificador = entero(id_padron)
    version = activa(capa)
    fila = (
        version
        and db.session.execute(
            select(
                *campos,
                literal_column("ST_Area(CAST(geom AS geography))").label("area"),
            ).where(Elemento.version == version.id, Elemento.identidad == identificador)
        ).first()
    )
    if not fila:
        fail(404, "Padrón sin publicación activa.")
    return dict(
        **resumen(fila),
        fuente=version.fuente,
        fecha=version.fecha.isoformat(),
        division=fila.datos["division"],
        vigente=vigente(version),
        ensayo=version.ensayo,
        superficie_m2=round(fila.area, 2),
        superficie_oficial_m2=fila.datos["superficie_oficial_m2"],
        **(
            datos_minas(fila)
            if capa == "ide-minas"
            else consultar_zonas(identificador, version, actividad)
        ),
    )


def ficha_tramite(id_padron):
    # El identificador estable pertenece a un único parcelario. El número de
    # padrón puede repetirse entre localidades o entre el ensayo y Catastro.
    identidad = db.session.get(Identidad, id_padron)
    if not identidad or identidad.capa not in ("padrones", "ide-minas"):
        fail(404, "Padrón sin publicación activa.")
    # ficha() exige una publicación activa y excluye la muestra fuera de DEMO.
    return ficha(id_padron, capa=identidad.capa)


@bp.get("/padrones/<int:id_padron>")
def detalle(id_padron):
    actividad = request.args.get("actividad", "").strip()
    if len(actividad) > 100:
        fail(400, "Actividad demasiado larga.")
    return ficha(id_padron, actividad, capa=parcelario_publico())


def geometria(id_padron, version=None, *, capa="padrones"):
    # Una versión explícita se admite solo entre módulos, nunca desde la URL pública.
    actual = activa(capa) if version is None else db.session.get(Version, version)
    fila = (
        actual
        and actual.capa == capa
        and db.session.execute(
            select(
                func.ST_AsGeoJSON(Elemento.geom, 15), func.ST_NPoints(Elemento.geom)
            ).where(
                Elemento.version == actual.id, Elemento.identidad == entero(id_padron)
            )
        ).first()
    )
    if not fila:
        fail(404, "Padrón sin geometría disponible.")
    if fila[1] > 50000:
        fail(422, "Geometría demasiado compleja para el visor.")
    return json.loads(fila[0])


@bp.get("/padrones/<int:id_padron>/geometria")
def contorno(id_padron):
    return cache(jsonify(geometria(id_padron, capa=parcelario_publico())))
