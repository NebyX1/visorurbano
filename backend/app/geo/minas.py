"""Instantánea de Minas para consultas y trámites de ensayo sin normativa ficticia."""

from pathlib import Path

from flask import current_app
from sqlalchemy.dialects.postgresql import insert

from app.db import db

from .ingesta import actual, exigir, leer, publicar
from .models import Capa

RUTA = Path(__file__).resolve().parents[2] / "datos" / "minas"


def cargar_minas():
    exigir(current_app.config["DEMO"], "Muestra disponible solo en ensayo.")
    for clave, archivo, nombre, fuente, fecha, color, orden in [
        (
            "ide-suelo",
            "suelo.geojson",
            "Categorías de suelo",
            "IDL · Directrices departamentales vía IDE",
            "2026-03-25",
            "#34ba84",
            1,
        ),
        (
            "ide-minas",
            "padrones.geojson",
            "Padrones de Minas",
            "Dirección Nacional de Catastro · Parcelario urbano",
            "2026-12-11",
            "#ffdf83",
            2,
        ),
    ]:
        db.session.execute(
            insert(Capa)
            .values(
                id=clave,
                nombre=nombre,
                color=color,
                orden=orden,
                opacidad=0.86 if orden == 2 else 0.42,
                zoom_min=15 if orden == 2 else 12,
                visible=orden == 2,
            )
            .on_conflict_do_nothing()
        )
        informe = leer(
            clave, archivo, (RUTA / archivo).read_bytes(), fuente, fecha, 4326
        )
        exigir(informe["valida"], str(informe["errores"]))
        if actual(clave) != informe["version"]:
            publicar(
                clave, informe["version"], "cli", "Muestra de datos abiertos de Minas"
            )
