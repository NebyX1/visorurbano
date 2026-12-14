"""Pirámides XYZ desde GeoTIFF RGB local. Se escribe en staging antes de publicar."""

import hashlib
import math
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import click
from flask import current_app, send_file
from flask.cli import with_appcontext
from sqlalchemy import select

from app.db import db
from app.errors import fail

from .consulta import activa, bp
from .ingesta import cadena, exigir, fecha_iso
from .models import Capa, Version

EXTREMO = 20037508.342789244


def carpeta():
    return Path(current_app.config["PRIVATE_DIR"]) / "xyz"


def baldosas(extension, minimo, maximo):
    oeste, sur, este, norte = extension
    exigir(
        -59 <= oeste < este <= -53 and -36 <= sur < norte <= -30,
        "El ráster está fuera de la región.",
    )
    for z in range(minimo, maximo + 1):

        def coordenada(lon, lat, zoom=z):
            return (
                math.floor((lon + 180) / 360 * 2**zoom),
                math.floor(
                    (1 - math.asinh(math.tan(math.radians(lat))) / math.pi)
                    * 2 ** (zoom - 1)
                ),
            )

        x1, y1 = coordenada(oeste, norte)
        x2, y2 = coordenada(este, sur)
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                lado = 2 * EXTREMO / 2**z
                izq = -EXTREMO + x * lado
                arriba = EXTREMO - y * lado
                yield z, x, y, (izq, arriba - lado, izq + lado, arriba)


def generar(ruta, capa, nombre, fuente, fecha, minimo, maximo):
    import rasterio
    from PIL import Image
    from rasterio.transform import from_bounds
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import transform_bounds

    exigir(re.fullmatch(r"orto-[a-z0-9-]{1,40}", capa), "Usá un ID como orto-2020.")
    exigir(5 <= minimo <= maximo <= 21, "Niveles de zoom inválidos.")
    fuente = cadena(fuente, 240, True)
    nombre = cadena(nombre, 120, True)
    fecha = fecha_iso(fecha)
    ensayo = current_app.config["DEMO"]
    with ruta.open("rb") as fichero:
        digest = hashlib.file_digest(fichero, "sha256")
    digest.update(str((fuente, fecha, minimo, maximo, ensayo)).encode())
    checksum = digest.hexdigest()
    estilo = db.session.get(Capa, capa, with_for_update=True)
    if estilo:
        exigir(estilo.raster, "Capa reservada.")
        previa = db.session.scalar(
            select(Version).where(Version.capa == capa, Version.checksum == checksum)
        )
        if previa:
            return previa.id
    else:
        db.session.add(
            Capa(
                id=capa,
                nombre=nombre,
                raster=True,
                color="#64748B",
                orden=0,
                opacidad=1,
                zoom_min=minimo,
                visible=False,
            )
        )
        db.session.flush()
    carpeta().mkdir(exist_ok=True, parents=True)
    with (
        rasterio.open(ruta, driver="GTiff") as origen,
        TemporaryDirectory(dir=carpeta()) as temp,
    ):
        srid = origen.crs.to_epsg() if origen.crs else None
        exigir(
            srid and origen.dtypes == ("uint8",) * 3,
            "Se requiere GeoTIFF RGB de 8 bits con EPSG.",
        )
        extension = transform_bounds(origen.crs, 4326, *origen.bounds)
        total = 0
        for total, _ in enumerate(baldosas(extension, minimo, maximo), 1):
            exigir(
                total <= 20000, "Particioná el ráster. Se exceden las 20.000 teselas."
            )
        version = Version(
            capa=capa,
            fuente=fuente,
            fecha=fecha,
            srid=srid,
            checksum=checksum,
            ensayo=ensayo,
            informe={
                "valida": True,
                "total": total,
                "extension": extension,
                "zoom_min": minimo,
                "zoom_max": maximo,
            },
        )
        db.session.add(version)
        db.session.flush()
        for z, x, y, limites in baldosas(extension, minimo, maximo):
            destino = Path(temp) / str(z) / str(x)
            destino.mkdir(parents=True, exist_ok=True)
            with WarpedVRT(
                origen,
                crs="EPSG:3857",
                width=256,
                height=256,
                add_alpha=True,
                transform=from_bounds(*limites, 256, 256),
            ) as vrt:
                Image.fromarray(vrt.read().transpose(1, 2, 0)).save(
                    destino / f"{y}.png"
                )
        Path(temp).rename(carpeta() / str(version.id))
        return version.id


@click.command("ortofoto")
@click.argument("ruta", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--capa", required=True)
@click.option("--nombre", required=True)
@click.option("--fuente", required=True)
@click.option("--fecha", required=True)
@click.option("--minimo", type=int, default=11)
@click.option("--maximo", type=int, default=16)
@with_appcontext
def ortofoto(**opciones):
    try:
        version = generar(**opciones)
        db.session.commit()
    except (ValueError, OSError) as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"Versión preparada {version}. Publicala con geo publicar.")


@bp.get("/capas/<capa>/xyz/<int:version>/<int:z>/<int:x>/<int:y>.png")
def tesela(capa, version, z, x, y):
    edicion = activa(capa)
    if (
        not edicion
        or edicion.id != version
        or not db.session.get(Capa, capa).raster
        or z > 21
        or x >= 2**z
        or y >= 2**z
    ):
        fail(404, "Tesela sin cobertura.")
    ruta = carpeta() / str(version) / str(z) / str(x) / f"{y}.png"
    if not ruta.is_file():
        fail(404, "Tesela sin cobertura.")
    return send_file(ruta, mimetype="image/png", conditional=True, max_age=3600)
