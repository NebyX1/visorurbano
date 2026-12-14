"""Importa una exportación acotada de una instalación previa, siempre en cuarentena.

No hay conexión al servidor original ni activación de trámites. La cartografía
anterior queda vinculada a las referencias estables para la conciliación.
"""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import click
from flask import current_app
from flask.cli import with_appcontext
from shapely.errors import ShapelyError
from sqlalchemy import select
from werkzeug.exceptions import HTTPException

from app.db import db

from .ingesta import (
    MAX_BYTES,
    atributos,
    cadena,
    exigir,
    fecha_iso,
    preparar,
    transformar,
    validar_geometria,
)
from .models import Elemento, Identidad, Version, utcnow

ESTADOS = {
    "borrador",
    "presentado",
    "recibido",
    "en_revision",
    "observado",
    "elevado",
    "aprobado",
    "rechazado",
    "emitido",
    "cerrado",
    "desistido",
    "vencido",
}
SECCIONES = ("municipios", "predios", "tramite", "eventos", "adjuntos")


def serializar(objeto):
    return json.dumps(
        objeto, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def huella(contenido):
    return hashlib.sha256(contenido).hexdigest()


def unico(pares):
    objeto = dict(pares)
    exigir(len(pares) == len(objeto), "El JSON contiene claves duplicadas.")
    return objeto


def archivo_local(carpeta, nombre, limite=MAX_BYTES):
    ruta = carpeta / nombre
    exigir(
        ruta.is_file() and not ruta.is_symlink() and not carpeta.is_symlink(),
        "Falta un archivo regular del lote.",
    )
    with ruta.open("rb") as origen:
        contenido = origen.read(limite + 1)
    exigir(0 < len(contenido) <= limite, "Tamaño de archivo no admitido.")
    return contenido


def cargar(carpeta):
    origen = json.loads(archivo_local(carpeta, "origen.json"), object_pairs_hook=unico)
    mapa = json.loads(
        archivo_local(carpeta, "equivalencias.json"), object_pairs_hook=unico
    )
    exigir(
        set(origen) == {*SECCIONES, "formato", "srid", "fecha", "fuente"}
        and origen["formato"] == 1,
        "Perfil de origen incompatible.",
    )
    exigir(
        set(mapa) == {"divisiones", "padrones", "estados", "usuarios", "tramites"}
        and all(isinstance(valores, dict) for valores in mapa.values()),
        "Equivalencias incompletas.",
    )
    exigir(
        all(isinstance(origen[k], list) for k in SECCIONES),
        "Se esperan listas en el origen.",
    )
    exigir(origen["predios"] and type(origen["srid"]) is int, "Faltan predios o SRID.")
    fecha_iso(origen["fecha"])
    cadena(origen["fuente"], 240, True)
    return origen, mapa


def fecha(valor):
    momento = datetime.fromisoformat(valor)
    exigir(momento.tzinfo, "Fecha sin zona horaria.")
    return momento


def clave(valor):
    exigir(type(valor) is int and 0 < valor < 2**63, "Clave numérica inválida.")
    return valor


def equivalencia(mapa, tabla, identificador):
    destino = mapa[tabla].get(str(identificador))
    if tabla == "padrones":
        exigir(isinstance(destino, dict), "Falta mapeo del predio.")
        return destino
    exigir(
        isinstance(destino, str) and destino.strip() and len(destino) <= 100,
        "Equivalencia no acreditada.",
    )
    if tabla == "estados":
        exigir(destino in ESTADOS, "Estado de destino desconocido.")
    return destino


def adjunto(carpeta, sha):
    from app.gestion.files import MAX_BYTES as LIMITE_ADJUNTO
    from app.gestion.files import validar

    exigir(
        isinstance(sha, str) and re.fullmatch("[a-f0-9]{64}", sha), "SHA-256 inválido."
    )
    datos = archivo_local(carpeta / "adjuntos", sha, LIMITE_ADJUNTO)
    exigir(huella(datos) == sha, "El adjunto no coincide con su checksum.")
    validar(datos)
    return datos


def conciliar(carpeta, origen, mapa):
    """Devuelve incidencia por fila sin volcar su contenido en la consola."""
    destino = {tabla: {} for tabla in SECCIONES}
    errores = []
    proyeccion = transformar(origen["srid"])
    referencias, folios = set(), set()
    ultimo = {}
    solares = []
    for tabla in SECCIONES:
        for indice, fila in enumerate(origen[tabla], 1):
            try:
                exigir(isinstance(fila, dict), "Registro inválido.")
                identificador = clave(fila["id"])
                exigir(identificador not in destino[tabla], "Identificador duplicado.")
                if tabla == "municipios":
                    valor = equivalencia(mapa, "divisiones", identificador)
                elif tabla == "predios":
                    division = destino["municipios"][clave(fila["municipio_id"])]
                    props = equivalencia(mapa, "padrones", identificador)
                    exigir(
                        props["division"] == division,
                        "La división del predio no coincide.",
                    )
                    _, _, datos = atributos("padrones", props, origen["fecha"])
                    referencia = datos["referencia"]
                    exigir(
                        referencia not in referencias, "Referencia catastral ambigua."
                    )
                    validar_geometria(fila["geom"], proyeccion)
                    referencias.add(referencia)
                    solares.append((props, fila["geom"]))
                    valor = {
                        "referencia": referencia,
                        "municipio_id": fila["municipio_id"],
                    }
                elif tabla == "tramite":
                    folio = cadena(fila["folio"], 255, True)
                    exigir(folio not in folios, "Folio duplicado.")
                    predio = destino["predios"][clave(fila["predio_id"])]
                    exigir(
                        predio["municipio_id"] == clave(fila["municipio_id"]),
                        "Municipio inconsistente.",
                    )
                    usuario = equivalencia(mapa, "usuarios", clave(fila["id_usuario"]))
                    funcionario = fila.get("id_usuario_ventanilla")
                    valor = {
                        "folio": folio,
                        "predio_id": fila["predio_id"],
                        "titular": usuario,
                        "funcionario": equivalencia(
                            mapa, "usuarios", clave(funcionario)
                        )
                        if funcionario is not None
                        else None,
                        "estado": equivalencia(mapa, "estados", fila["status"]),
                        "tramite": equivalencia(mapa, "tramites", fila["tipo"]),
                    }
                    folios.add(folio)
                else:
                    tramite = clave(fila["tramite_id"])
                    exigir(tramite in destino["tramite"], "Trámite inexistente.")
                    valor = {"tramite_id": tramite}
                    if tabla == "eventos":
                        momento = fecha(fila["fecha"])
                        estado = equivalencia(mapa, "estados", fila["status"])
                        exigir(
                            tramite not in ultimo or momento >= ultimo[tramite][0],
                            "Eventos fuera de orden.",
                        )
                        ultimo[tramite] = (momento, estado)
                        valor.update(estado=estado, fecha=momento.isoformat())
                    else:
                        contenido = adjunto(carpeta, fila["sha256"])
                        valor.update(sha256=fila["sha256"], tamano=len(contenido))
                destino[tabla][identificador] = valor
            except (
                KeyError,
                TypeError,
                ValueError,
                OSError,
                HTTPException,
                IndexError,
                ShapelyError,
            ):
                errores.append(
                    {
                        "tabla": tabla,
                        "fila": indice,
                        "motivo": "Validar clave, mapeo, geometría o archivo.",
                    }
                )
    for ident, (_, estado) in ultimo.items():
        if destino["tramite"][ident]["estado"] != estado:
            errores.append(
                {
                    "tabla": "tramite",
                    "id": ident,
                    "motivo": "Estado distinto del último evento.",
                }
            )
    reporte = {
        "origen": {k: len(origen[k]) for k in SECCIONES},
        "conciliados": {k: len(destino[k]) for k in SECCIONES},
        "por_estado": dict(Counter(t["estado"] for t in destino["tramite"].values())),
        "incidencias": len(errores),
        "descartes": errores[:50],
        "sin_historial": len(destino["tramite"]) - len(ultimo),
    }
    return destino, solares, reporte


def deposito():
    return Path(current_app.config["PRIVATE_DIR"]) / "legado"


def vincular(version, destino):
    ids = dict(
        db.session.execute(
            select(Identidad.referencia, Identidad.id)
            .join(Elemento, Elemento.identidad == Identidad.id)
            .where(Elemento.version == version)
        ).all()
    )
    for predio in destino["predios"].values():
        predio["id_interno"] = ids[predio["referencia"]]
    exigir(len(ids) == len(destino["predios"]), "Conteos incompatibles con el destino.")


def comprobar(version):
    leg = version.informe["legado"]
    carpeta = deposito() / leg["lote"]
    origen, mapa = cargar(carpeta)
    exigir(
        huella(serializar([origen, mapa])) == leg["lote"],
        "El origen preservado cambió.",
    )
    destino, _, reporte = conciliar(carpeta, origen, mapa)
    exigir(not reporte["incidencias"], "Falló la conciliación del archivo histórico.")
    vincular(version.id, destino)
    exigir(
        archivo_local(carpeta, "destino.json", MAX_BYTES * 2) == serializar(destino),
        "Las equivalencias cambiaron.",
    )
    return reporte


def migrar(carpeta, aplicar=False):
    exigir(current_app.config["DEMO"], "Migración histórica habilitada sólo en ensayo.")
    origen, mapa = cargar(carpeta)
    destino, solares, reporte = conciliar(carpeta, origen, mapa)
    lote = huella(serializar([origen, mapa]))
    reporte.update(lote=lote, aplicada=False)
    if not aplicar or reporte["incidencias"]:
        return reporte
    info = preparar(
        "padrones",
        solares,
        "legado:" + lote,
        origen["srid"],
        origen["fuente"],
        origen["fecha"],
    )
    exigir(info["valida"], "No se pudo preparar la edición.")
    version = db.session.get(Version, info["version"])
    if info.get("repetida"):
        exigir(
            not version.informe["legado"].get("retiro"),
            "Lote retirado. Requiere nueva conciliación.",
        )
        comprobar(version)
        db.session.commit()
        return {**reporte, "version": version.id, "aplicada": True, "repetida": True}
    vincular(version.id, destino)
    deposito().mkdir(parents=True, mode=0o700, exist_ok=True)
    final = deposito() / lote
    exigir(
        not final.exists(), "Depósito pendiente de conciliación tras una interrupción."
    )
    with TemporaryDirectory(dir=deposito()) as entrada:
        temp = Path(entrada)
        for nombre, datos in [
            ("origen", origen),
            ("equivalencias", mapa),
            ("destino", destino),
        ]:
            (temp / (nombre + ".json")).write_bytes(serializar(datos))
        (temp / "adjuntos").mkdir()
        for fila in destino["adjuntos"].values():
            sha = fila["sha256"]
            ruta = temp / "adjuntos" / sha
            if not ruta.exists():
                ruta.write_bytes(adjunto(carpeta, sha))
        temp.rename(final)
    version.informe = {
        **info,
        "legado": {"lote": lote, "conteos": reporte["conciliados"]},
    }
    comprobar(version)
    db.session.commit()
    return {**reporte, "version": version.id, "aplicada": True, "repetida": False}


@click.command("legado")
@click.argument(
    "carpeta", type=click.Path(exists=True, file_okay=False, path_type=Path)
)
@click.option("--aplicar/--dry-run", default=False)
@with_appcontext
def legado(carpeta, aplicar):
    try:
        reporte = migrar(carpeta, aplicar)
    except (
        ValueError,
        KeyError,
        TypeError,
        RecursionError,
        OSError,
        OverflowError,
    ) as error:
        db.session.rollback()
        raise click.ClickException(
            "Revisá origen, equivalencias y depósito de ensayo."
        ) from error
    click.echo(json.dumps(reporte, ensure_ascii=False))
    if reporte["incidencias"]:
        raise click.ClickException("Hay incidencias. No se aplicó el lote.")


@click.command("conciliar")
@click.argument("version", type=int)
@click.option("--retirar", help="Motivo del retiro lógico de la versión histórica.")
@with_appcontext
def reconciliar(version, retirar):
    if not current_app.config["DEMO"]:
        raise click.ClickException("Sólo disponible en ensayo.")
    registro = db.session.get(Version, version, with_for_update=True)
    if not registro or "legado" not in registro.informe or registro.activa:
        raise click.ClickException("No es una versión histórica inactiva.")
    try:
        reporte = comprobar(registro)
        leg = registro.informe["legado"]
        if retirar is not None and "retiro" not in leg:
            motivo = cadena(retirar, 500, True)
            leg = {**leg, "retiro": {"fecha": utcnow().isoformat(), "motivo": motivo}}
            registro.informe = {**registro.informe, "legado": leg}
            db.session.commit()
    except (ValueError, KeyError, TypeError, OSError, RecursionError) as error:
        raise click.ClickException(
            "Revisá integridad del archivo y datos conciliados."
        ) from error
    click.echo(json.dumps({**reporte, "retirada": "retiro" in leg}, ensure_ascii=False))
