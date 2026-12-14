"""Lectura local y acotada. La vista previa sólo escribe versiones inactivas."""

import csv
import hashlib
import io
import json
import math
import re
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse
from zipfile import BadZipFile, ZipFile

import fiona
import pyproj
import shapely
from flask import current_app
from shapely.geometry import MultiPolygon, mapping, shape
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from app.db import db

from .consulta import normalizar
from .kml import kml
from .models import Capa, Elemento, Identidad, Publicacion, Version, catalogo, utcnow

MAX_BYTES = 32 * 1024 * 1024
MAX_ELEMENTOS = 120_000
LOTE = 750


def exigir(condicion, mensaje):
    if not condicion:
        raise ValueError(mensaje)


def fecha_iso(valor):
    try:
        return date.fromisoformat(str(valor))
    except ValueError:
        raise ValueError("Se requiere una fecha ISO válida.") from None


def cadena(valor, limite, obligatoria=False):
    exigir(
        isinstance(valor, (str, int)) and not isinstance(valor, bool),
        "Campo de texto inválido.",
    )
    texto = str(valor).strip()
    exigir(
        (texto or not obligatoria) and len(texto) <= limite and "\x00" not in texto,
        "Campo requerido ausente o demasiado largo.",
    )
    return texto


def objeto(valor):
    if isinstance(valor, str):
        valor = json.loads(valor)
    exigir(
        isinstance(valor, dict) and len(valor) <= 50,
        "Se requiere objeto de hasta 50 campos.",
    )
    return valor


def atributos(capa, props, desde):
    originales = objeto(props)
    exigir(
        len({str(k).lower() for k in originales}) == len(originales),
        "No se permiten campos homónimos.",
    )
    p = {str(k).lower(): v for k, v in originales.items() if v is not None}
    referencia = cadena(p.get("referencia", ""), 120, True)
    datos = {"referencia": referencia}
    localidad = ""
    if capa in ("padrones", "ide-minas"):
        nombre = cadena(p.get("numero", ""), 50, True)
        zona = p.get("zona")
        exigir(zona in ["Urbana", "Rural"], "Zona desconocida.")
        localidad = cadena(p.get("localidad", ""), 100, zona == "Urbana")
        oficial = p.get("superficie_oficial_m2", p.get("oficial"))
        if oficial not in (None, ""):
            exigir(not isinstance(oficial, bool), "Superficie oficial inválida.")
            oficial = float(oficial)
            exigir(0 < oficial < 1e11, "Superficie oficial inválida.")
        datos.update(
            zona=zona,
            division=cadena(p.get("division", ""), 100, True),
            seccion=cadena(p.get("seccion", ""), 50, capa == "padrones"),
            unidad=cadena(p.get("unidad", ""), 50),
            direccion=cadena(p.get("direccion", ""), 200),
            alias=cadena(p.get("alias", ""), 240),
            superficie_oficial_m2=oficial or None,
        )
        if capa == "ide-minas":
            for campo in ("direcciones", "sitios"):
                valores = p[campo]
                exigir(
                    isinstance(valores, list) and len(valores) <= 50, "Lista inválida."
                )
                datos[campo] = [cadena(v, 140, True) for v in valores]
            datos.update(
                manzana=cadena(p["manzana"], 24, True),
                regimen=cadena(p["regimen"], 12, True),
                direccion=" · ".join(datos["direcciones"][:2]),
                alias=" · ".join(datos["sitios"] + datos["direcciones"][2:]),
            )
    else:
        nombre = cadena(p.get("nombre", ""), 140, True)
    if capa == "zonas":
        inicio = fecha_iso(p.get("desde") or desde)
        fin = fecha_iso(p["hasta"]) if p.get("hasta") else None
        exigir(not fin or fin >= inicio, "Vigencia de norma invertida.")
        enlace = p.get("documento") or None
        if enlace:
            partes = urlparse(cadena(enlace, 500))
            exigir(
                partes.scheme == "https" and partes.hostname and not partes.username,
                "Documento sin URL pública HTTPS.",
            )
        parametros = objeto(p.get("parametros") or {})
        for clave, valor in parametros.items():
            cadena(clave, 50, True)
            exigir(
                (type(valor) in (float, int) and math.isfinite(valor))
                or (
                    isinstance(valor, str) and len(valor) <= 200 and "\x00" not in valor
                ),
                "Parámetro inválido.",
            )
        actividades = {}
        for actividad, condicion in objeto(
            p.get("actividades") or p.get("actividad") or {}
        ).items():
            exigir(
                condicion in ["Permitida", "Condicionada", "Prohibida"],
                "Clasificación desconocida.",
            )
            actividades[normalizar(cadena(actividad, 100, True))] = condicion
        prioridad = str(p.get("prioridad", 0))
        exigir(
            re.fullmatch("[0-9]{1,5}", prioridad) and int(prioridad) <= 10000,
            "Prioridad inválida.",
        )
        datos.update(
            desde=inicio.isoformat(),
            hasta=fin.isoformat() if fin else None,
            articulo=cadena(p.get("articulo", ""), 120, True),
            prioridad=int(prioridad),
            documento=enlace,
            parametros=parametros,
            actividades=actividades,
            excepcion=cadena(p.get("excepcion", ""), 300),
        )
    # No se interpreta municipio_id como localidad. Es obligatorio conciliarlo antes.
    exigir(
        "municipio_id" not in p and "municipio_" not in p,
        "Referencia municipal sin conciliar.",
    )
    return nombre, localidad, datos


def transformar(srid):
    try:
        crs = pyproj.CRS.from_epsg(int(srid))
        if crs.to_epsg() == 4326:
            return None
        return pyproj.Transformer.from_crs(
            crs, 4326, always_xy=True, allow_ballpark=False
        )
    except (TypeError, ValueError, pyproj.exceptions.ProjError):
        raise ValueError("SRID desconocido o transformación no disponible.") from None


def validar_geometria(valor, proyeccion):
    if isinstance(valor, shapely.Geometry):
        geom = valor
    else:
        exigir(isinstance(valor, dict), "Geometría ausente.")
        tipo = valor.get("type")
        exigir(tipo in ("Polygon", "MultiPolygon"), "Sólo se admiten polígonos.")
        coords = valor["coordinates"]
        for poligono in [coords] if tipo == "Polygon" else coords:
            for anillo in poligono:
                exigir(len(anillo) >= 4 and anillo[0] == anillo[-1], "Anillo abierto.")
        geom = shape(valor)
    exigir(
        geom.geom_type in ("Polygon", "MultiPolygon")
        and not geom.is_empty
        and shapely.get_coordinate_dimension(geom) == 2
        and shapely.get_num_coordinates(geom) <= 50000
        and geom.is_valid,
        "Geometría vacía, inválida, 3D o de más de 50.000 vértices.",
    )
    if proyeccion:
        geom = shapely.transform(geom, proyeccion.transform, interleaved=False)
        exigir(geom.is_valid, "Geometría inválida tras la transformación.")
    o, s, e, n = geom.bounds
    exigir(
        -59 <= o < e <= -53 and -36 <= s < n <= -30,
        "Coordenadas fuera del ámbito de carga.",
    )
    return geom if geom.geom_type == "MultiPolygon" else MultiPolygon([geom])


def cargar_lote(capa, version, filas):
    referencias = [fila["datos"]["referencia"] for fila in filas]
    db.session.execute(
        insert(Identidad)
        .values([{"capa": capa, "referencia": ref} for ref in referencias])
        .on_conflict_do_nothing()
    )
    ids = dict(
        db.session.execute(
            select(Identidad.referencia, Identidad.id).where(
                Identidad.capa == capa, Identidad.referencia.in_(referencias)
            )
        ).all()
    )
    for fila in filas:
        fila["identidad"] = ids[fila["datos"]["referencia"]]
        fila["version"] = version.id
    db.session.execute(Elemento.__table__.insert(), filas)


def diferencias(nueva, anterior):
    cantidades = db.session.execute(
        text("""
        SELECT count(*) FILTER (WHERE a.identidad IS NULL) AS altas,
               count(*) FILTER (WHERE n.identidad IS NULL) AS bajas,
               count(*) FILTER (WHERE n.firma <> a.firma) AS cambios
        FROM (SELECT identidad,firma FROM geo_elemento WHERE version=:nueva) n
        FULL JOIN (SELECT identidad,firma FROM geo_elemento WHERE version=:anterior) a
        USING (identidad)
    """),
        {"nueva": nueva, "anterior": anterior or -1},
    ).one()
    return dict(cantidades._mapping)


def bloquear(capa, vector=True):
    fila = db.session.scalar(select(Capa).where(Capa.id == capa).with_for_update())
    exigir(fila and not (vector and fila.raster), "Capa desconocida.")
    return fila


def actual(capa):
    return db.session.scalar(
        select(Version.id).where(Version.capa == capa, Version.activa)
    )


def preparar(capa, elementos, huella, srid, fuente, fecha, hasta=None):
    """Iterator de (atributos, geometría) a staging en lotes. El llamador confirma."""
    proyeccion = transformar(srid)
    catalogo()
    bloquear(capa)
    fuente = cadena(fuente, 240, True)
    inicio, fin = fecha_iso(fecha), fecha_iso(hasta) if hasta else None
    exigir(not fin or fin >= inicio, "Vigencia invertida.")
    ensayo = current_app.config["DEMO"]
    checksum = hashlib.sha256(
        json.dumps([ensayo, huella, srid, fuente, str(inicio), str(fin)]).encode()
    ).hexdigest()
    previa = actual(capa)
    existente = db.session.scalar(
        select(Version).where(Version.capa == capa, Version.checksum == checksum)
    )
    if existente:
        return {
            **existente.informe,
            **diferencias(existente.id, previa),
            "repetida": True,
        }
    transaccion = db.session.begin_nested()
    version = Version(
        capa=capa,
        fuente=fuente,
        fecha=inicio,
        hasta=fin,
        srid=srid,
        checksum=checksum,
        ensayo=ensayo,
        informe={},
    )
    db.session.add(version)
    db.session.flush()
    informe = {
        "srid_origen": srid,
        "srid_destino": 4326,
        "transformacion": proyeccion.description if proyeccion else "Identidad",
        "ejes": "XY",
        "total": 0,
        "validas": 0,
        "duplicados": 0,
        "invalidas": 0,
        "referencias_rotas": 0,
        "errores": [],
        "extension": None,
        "version": None,
        "valida": False,
        "altas": 0,
        "bajas": 0,
        "cambios": 0,
    }
    vistos = set()
    lote = []
    for i, (propiedades, valor) in enumerate(elementos, start=1):
        exigir(i <= MAX_ELEMENTOS, "Se superó el límite de elementos.")
        informe["total"] = i
        clase_error = "referencias_rotas"
        try:
            nombre, localidad, datos = atributos(capa, propiedades, inicio)
            ref = datos["referencia"]
            if ref in vistos:
                clase_error = "duplicados"
                raise ValueError("Referencia repetida.")
            vistos.add(ref)
            clase_error = "invalidas"
            geom = validar_geometria(valor, proyeccion)
            o, s, e, n = geom.bounds
            a, b, c, d = informe["extension"] or (o, s, e, n)
            informe["extension"] = [min(o, a), min(s, b), max(e, c), max(n, d)]
            firma = hashlib.sha256(
                geom.wkb
                + json.dumps([nombre, localidad, datos], sort_keys=True).encode()
            )
            busqueda = normalizar(
                " ".join(
                    [nombre, ref, datos.get("direccion", ""), datos.get("alias", "")]
                )
            )
            lote.append(
                {
                    "nombre": nombre,
                    "localidad": localidad,
                    "datos": datos,
                    "busqueda": busqueda,
                    "geom": "SRID=4326;" + shapely.to_wkt(geom, rounding_precision=-1),
                    "firma": firma.hexdigest(),
                }
            )
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            OverflowError,
            shapely.errors.ShapelyError,
        ):
            informe[clase_error] += 1
            if len(informe["errores"]) < 25:
                informe["errores"].append(
                    f"Elemento {i} · {clase_error.replace('_', ' ')}"
                )
            continue
        informe["validas"] += 1
        if len(lote) >= LOTE:
            cargar_lote(capa, version, lote)
            lote.clear()
    if lote:
        cargar_lote(capa, version, lote)
    if not informe["total"]:
        informe["errores"].append("No hay elementos.")
    if informe["errores"]:
        transaccion.rollback()
        return informe
    informe.update(valida=True, version=version.id, **diferencias(version.id, previa))
    version.informe = informe
    transaccion.commit()
    return informe


def publicar(capa, identificador, actor, motivo):
    estilo = bloquear(capa, vector=False)
    version = db.session.get(Version, identificador)
    exigir(
        version
        and version.capa == capa
        and version.informe["valida"]
        and "legado" not in version.informe
        and version.ensayo == current_app.config["DEMO"],
        "Versión inaplicable.",
    )
    motivo = cadena(motivo, 500, True)
    if not version.activa:
        db.session.execute(
            db.update(Version)
            .where(Version.capa == capa, Version.activa)
            .values(activa=False)
        )
        version.activa = True
        version.publicada = utcnow()
        estilo.revision += 1
        db.session.add(Publicacion(version=version.id, actor=actor, motivo=motivo))
        db.session.flush()


def descomprimir(archivo, carpeta):
    with ZipFile(io.BytesIO(archivo)) as paquete:
        partes = paquete.infolist()
        exigir(
            3 <= len(partes) <= 5 and sum(p.file_size for p in partes) <= MAX_BYTES,
            "ZIP incompleto o demasiado grande.",
        )
        base = Path(partes[0].filename).stem
        extensiones = set()
        for parte in partes:
            nombre = parte.filename
            extension = Path(nombre).suffix.lower()
            exigir(
                re.fullmatch(
                    r"[\w-]{1,100}\.(shp|dbf|shx|prj|cpg)", nombre, re.IGNORECASE
                )
                and Path(nombre).stem == base
                and extension not in extensiones
                and parte.file_size <= 100 * parte.compress_size,
                "ZIP no permitido.",
            )
            extensiones.add(extension)
            (carpeta / ("capa" + extension)).write_bytes(paquete.read(parte))
        exigir({".shp", ".shx", ".dbf"} <= extensiones, "SHP incompleto.")
    return carpeta / "capa.shp"


def leer(capa, nombre, contenido, fuente, fecha, srid, hasta=None):
    exigir(0 < len(contenido) <= MAX_BYTES, "Archivo vacío o mayor de 32 MiB.")
    formato = Path(nombre).suffix.lower()
    huella = hashlib.sha256(contenido).hexdigest()

    def sin_duplicados(pares):
        objeto = dict(pares)
        exigir(len(pares) == len(objeto), "Hay claves de objeto duplicadas.")
        return objeto

    def procesar(elementos, crs=None):
        if srid and crs:
            exigir(int(srid) == crs, "SRID distinto del declarado en el archivo.")
        exigir(srid or crs, "Debe declarar un SRID conocido.")
        return preparar(capa, elementos, huella, int(srid or crs), fuente, fecha, hasta)

    try:
        if formato in [".kml", ".kmz"]:
            return procesar(kml(contenido, formato == ".kmz"), 4326)
        if formato in [".json", ".geojson"]:
            coleccion = json.loads(contenido, object_pairs_hook=sin_duplicados)
            exigir(
                coleccion["type"] == "FeatureCollection"
                and isinstance(coleccion["features"], list)
                and all(f["type"] == "Feature" for f in coleccion["features"]),
                "Se requiere FeatureCollection.",
            )
            crs = None
            if "crs" in coleccion:
                nombre_crs = coleccion["crs"]["properties"]["name"]
                if nombre_crs == "urn:ogc:def:crs:OGC:1.3:CRS84":
                    crs = 4326
                else:
                    encontrado = re.fullmatch(
                        r"(?:EPSG:|urn:ogc:def:crs:EPSG::)(\d{3,6})", nombre_crs
                    )
                    exigir(encontrado, "SRID del GeoJSON desconocido.")
                    crs = int(encontrado.group(1))
            return procesar(
                ((f["properties"], f["geometry"]) for f in coleccion["features"]), crs
            )
        if formato == ".csv":
            filas = csv.DictReader(io.StringIO(contenido.decode("utf-8-sig")))
            exigir(
                filas.fieldnames
                and len(filas.fieldnames) == len(set(filas.fieldnames)),
                "Encabezado CSV vacío o repetido.",
            )
            return procesar(
                (fila, shapely.from_wkt(fila.pop("wkt"), on_invalid="ignore"))
                for fila in filas
            )
        exigir(
            formato in (".gpkg", ".zip"),
            "Se admite GeoJSON, GPKG, CSV WKT, KML, KMZ o SHP en ZIP.",
        )
        with TemporaryDirectory() as temporal:
            carpeta = Path(temporal)
            if formato == ".zip":
                ruta, driver = descomprimir(contenido, carpeta), "ESRI Shapefile"
            else:
                ruta, driver = carpeta / "capa.gpkg", "GPKG"
                exigir(
                    contenido.startswith(b"SQLite format 3\x00"), "GeoPackage inválido."
                )
                ruta.write_bytes(contenido)
            with (
                fiona.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"),
                fiona.open(ruta, mode="r", enabled_drivers=[driver]) as datos,
            ):
                exigir(
                    datos.driver == driver and len(datos) <= MAX_ELEMENTOS,
                    "Formato o tamaño inválido.",
                )
                crs = datos.crs.to_epsg() if datos.crs else None
                exigir(not datos.crs or crs, "Sistema de coordenadas no identificado.")
                return procesar(
                    (
                        (
                            dict(f.properties),
                            mapping(f.geometry) if f.geometry else None,
                        )
                        for f in datos
                    ),
                    crs,
                )
    except (
        KeyError,
        TypeError,
        IndexError,
        BadZipFile,
        OSError,
        RuntimeError,
        csv.Error,
        fiona.errors.FionaError,
        pyproj.exceptions.ProjError,
        RecursionError,
        OverflowError,
    ):
        raise ValueError(
            "No se pudo interpretar el archivo y sus referencias."
        ) from None
