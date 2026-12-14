import json
import re
from pathlib import Path

import click
from flask import current_app, request
from flask.cli import AppGroup
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db import db
from app.errors import fail

from .consulta import bp, describir, entero
from .demo import FECHA, FUENTE, seed, sinteticos
from .ingesta import MAX_BYTES, actual, cadena, leer, preparar, publicar
from .minas import cargar_minas
from .models import MUESTRA, Capa, Version, catalogo

geo = AppGroup("geo")


def permitido(capa, usuario):
    if capa in MUESTRA:
        return False  # Los recortes publicados se actualizan juntos desde la CLI.
    permiso = "normativa" if capa == "zonas" else "capas"
    return (
        "admin" in usuario.roles or permiso in usuario.roles
    ) and not usuario.localidad


def autorizar(capa):
    from app.gestion import require

    usuario = require()
    if not permitido(capa, usuario):
        fail(403, "Se requiere autorización departamental para esta capa.")
    return usuario


@bp.get("/admin/capas")
def listar():
    from app.gestion import require

    usuario = require()
    if not permitido("padrones", usuario) and not permitido("zonas", usuario):
        fail(403, "Se requiere autorización cartográfica.")
    items = []
    for capa in db.session.scalars(select(Capa).order_by(Capa.orden, Capa.id)):
        if not permitido(capa.id, usuario):
            continue
        versiones = list(
            db.session.scalars(
                select(Version)
                .where(
                    Version.capa == capa.id,
                    Version.ensayo == current_app.config["DEMO"],
                )
                .order_by(Version.id.desc())
            )
        )
        versiones = [v for v in versiones if "legado" not in v.informe]
        activa = next((v for v in versiones if v.activa), None)
        items.append(
            dict(
                **describir(capa, activa),
                habilitada=capa.habilitada,
                versiones=[
                    {
                        "id": v.id,
                        "fecha": v.fecha.isoformat(),
                        "fuente": v.fuente,
                        "total": v.informe["total"],
                        "publicada": v.activa,
                        "srid": v.srid,
                        "informe": v.informe,
                    }
                    for v in versiones
                ],
            )
        )
    return {"items": items, "puede_crear": permitido("padrones", usuario)}


@bp.post("/admin/capas")
def crear():
    from app.gestion import audit

    autorizar("padrones")
    datos, motivo = cambios()
    identificador = datos.get("id")
    if (
        set(datos) != {"id", "nombre"}
        or not isinstance(identificador, str)
        or not re.fullmatch("tema-[a-z0-9]+(-[a-z0-9]+)*", identificador)
        or len(identificador) > 48
    ):
        fail(
            400,
            "Usá un identificador como tema-espacios-verdes, de hasta 48 caracteres.",
        )
    try:
        nombre = cadena(datos["nombre"], 120, True)
    except ValueError:
        fail(400, "Ingresá un nombre de hasta 120 caracteres.")
    sentencia = (
        insert(Capa)
        .values(
            id=identificador,
            nombre=nombre,
            color="#396D9F",
            orden=6,
            opacidad=0.6,
            zoom_min=12,
            visible=False,
        )
        .on_conflict_do_nothing()
        .returning(Capa.id)
    )
    if not db.session.scalar(sentencia):
        fail(409, "Ese identificador de capa ya existe.")
    audit("crear_capa", "capa/" + identificador, motivo, cambios=datos)
    db.session.commit()
    return {"id": identificador}, 201


@bp.post("/admin/capas/<capa>/importar")
def importar(capa):
    from app.gestion import audit

    autorizar(capa)
    archivo = request.files.get("archivo")
    if not archivo:
        fail(400, "Seleccioná un archivo geográfico.")
    f = request.form
    try:
        info = leer(
            capa,
            archivo.filename,
            archivo.stream.read(MAX_BYTES + 1),
            f.get("fuente"),
            f.get("fecha"),
            f.get("srid"),
            f.get("hasta"),
        )
    except ValueError:
        db.session.rollback()
        fail(400, "Revisá formato, extensión, SRID, fuente y fechas de la carga.")
    audit("previsualizar", "capa/" + capa, "Carga cartográfica", cambios=info)
    db.session.commit()
    return info


def cambios():
    datos = request.get_json()
    if not isinstance(datos, dict):
        fail(400, "Se esperaba un objeto JSON.")
    try:
        motivo = cadena(datos.pop("motivo", ""), 500, True)
    except ValueError:
        fail(400, "Ingresá un motivo de hasta 500 caracteres.")
    return datos, motivo


@bp.post("/admin/capas/<capa>/publicar")
def activar(capa):
    from app.gestion import audit

    usuario = autorizar(capa)
    datos, motivo = cambios()
    identificador = entero(datos.get("version"))
    try:
        publicar(capa, identificador, str(usuario.id), motivo)
    except ValueError:
        fail(400, "No se puede publicar esa versión.")
    audit("publicar", "capa/" + capa, motivo, cambios={"version": identificador})
    db.session.commit()
    return {"version": identificador}


@bp.patch("/admin/capas/<capa>")
def estilo(capa):
    from app.gestion import audit

    autorizar(capa)
    fila = db.session.get(Capa, capa, with_for_update=True)
    if not fila:
        fail(404, "Capa desconocida.")
    datos, motivo = cambios()
    reglas = {
        "nombre": lambda x: (
            isinstance(x, str)
            and 0 < len(x.strip()) <= len(x) <= 120
            and "\x00" not in x
        ),
        "color": lambda x: isinstance(x, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", x),
        "opacidad": lambda x: type(x) in [float, int] and 0 <= x <= 1,
        "orden": lambda x: type(x) is int and 0 <= x <= 1000,
        "zoom_min": lambda x: type(x) is int and 0 <= x <= 22,
        "visible": lambda x: type(x) is bool,
        "habilitada": lambda x: type(x) is bool,
    }
    if not datos or not all(k in reglas and reglas[k](v) for k, v in datos.items()):
        fail(400, "Cambios de estilo inválidos.")
    antes = {k: getattr(fila, k) for k in datos}
    for k, v in datos.items():
        setattr(fila, k, v)
    fila.revision += 1
    audit("estilo", "capa/" + capa, motivo, cambios={"antes": antes, "despues": datos})
    db.session.commit()
    return {"id": capa, "revision": fila.revision}


@geo.command("inicializar")
def inicializar():
    catalogo()
    db.session.commit()


@geo.command("demo")
def demo():
    if not current_app.config["DEMO"]:
        raise click.ClickException("El entorno no admite datos sintéticos.")
    seed()


@geo.command("minas")
def minas():
    """Publica la muestra de Catastro e IDE sin cambiar expedientes ni normas."""
    if not current_app.config["DEMO"]:
        raise click.ClickException("Solo disponible en modo ensayo")
    cargar_minas()
    db.session.commit()
    click.echo("Muestra de Minas publicada")


@geo.command("importar")
@click.argument("capa")
@click.argument("ruta", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--fuente", required=True)
@click.option("--fecha", required=True)
@click.option("--hasta")
@click.option("--srid", type=int)
@click.option("--dry-run", is_flag=True)
def cargar(capa, ruta, fuente, fecha, hasta, srid, dry_run):
    if not current_app.config["DEMO"] and ruta.resolve().is_relative_to(
        Path(__file__).resolve().parents[2] / "tests"
    ):
        raise click.ClickException(
            "Los archivos de prueba sólo pueden usarse en ensayo."
        )
    try:
        with ruta.open("rb") as archivo:
            info = leer(
                capa, ruta.name, archivo.read(MAX_BYTES + 1), fuente, fecha, srid, hasta
            )
    except ValueError as error:
        db.session.rollback()
        raise click.ClickException(str(error)) from error
    if dry_run:
        db.session.rollback()
        info["version"] = None
    else:
        db.session.commit()
    click.echo(json.dumps(info, ensure_ascii=False))
    if not info["valida"]:
        raise click.ClickException("La edición no pasó el control de calidad.")


@geo.command("publicar")
@click.argument("capa")
@click.argument("version", type=int)
@click.option("--motivo", required=True)
@click.option("--responsable", default="cli")
def cambiar(capa, version, motivo, responsable):
    if responsable == "cli" and not current_app.config["DEMO"]:
        raise click.ClickException(
            "Indicá --responsable para registrar la publicación."
        )
    try:
        publicar(capa, version, cadena(responsable, 80, True), motivo)
    except ValueError as error:
        raise click.ClickException(str(error)) from error
    db.session.commit()
    click.echo(f"{capa} · versión {version}")


@geo.command("benchmark")
@click.argument("total", type=int)
def benchmark(total):
    if not current_app.config["DEMO"] or total not in [10000, 100000]:
        raise click.ClickException("Sólo DEMO, 10000 o 100000 elementos.")
    anterior = actual("padrones")
    info = preparar(
        "padrones", sinteticos(total), f"rendimiento-v1-{total}", 4326, FUENTE, FECHA
    )
    if not info["valida"]:
        raise click.ClickException(str(info))
    publicar("padrones", info["version"], "cli", "Ensayo de rendimiento")
    db.session.commit()
    click.echo(json.dumps(dict(anterior=anterior, **info)))
