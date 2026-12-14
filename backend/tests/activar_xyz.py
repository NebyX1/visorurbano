"""Fixture de integración XYZ. Solo en una instalación de prueba local."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import rasterio
from rasterio.transform import from_bounds

from app import create_app
from app.db import db
from app.geo.ingesta import publicar
from app.geo.models import Capa
from app.geo.ortofotos import generar

ID = "orto-e2e-xyz"
NOMBRE = "Cobertura de prueba XYZ"


def activar():
    with TemporaryDirectory() as temp:
        path = Path(temp) / "xyz.tif"
        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            width=32,
            height=32,
            count=3,
            dtype="uint8",
            crs="EPSG:4326",
            transform=from_bounds(-55.3, -34.43, -55.17, -34.32, 32, 32),
        ) as geo:
            for i, value in enumerate((64, 121, 205), 1):
                geo.write(np.full((32, 32), value, dtype="uint8"), i)
        v = generar(path, ID, NOMBRE, "Prueba E2E XYZ", "2026-01-01", 15, 15)
        publicar(ID, v, "E2E", "Validar activación de fondo XYZ")
        db.session.get(Capa, ID).habilitada = True
        db.session.commit()


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        if not app.config["DEMO"]:
            raise RuntimeError("Se requiere DEMO")
        layer = db.session.get(Capa, ID)
        if layer and (layer.nombre != NOMBRE or not layer.raster):
            raise RuntimeError("ID reservado por otra capa")
        if sys.argv[1] == "activar":
            activar()
        elif sys.argv[1] == "ocultar" and layer:
            layer.habilitada = False
            db.session.commit()
