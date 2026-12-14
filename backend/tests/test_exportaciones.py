"""Tamaño máximo de exportación y tiempos en el cliente Flask con PostgreSQL."""

import csv
from io import BytesIO, StringIO
from statistics import median
from time import perf_counter

from openpyxl import load_workbook
from sqlalchemy import insert
from test_gestion import Actor
from test_gestion import caso as caso

from app.db import db
from app.gestion.models import Expediente


def leer_numeros(datos, formato):
    if formato == "csv":
        filas = csv.reader(StringIO(datos.decode("utf-8-sig")), delimiter=";")
        assert next(filas)[0] == "Expediente"
        return [fila[0] for fila in filas]
    libro = load_workbook(BytesIO(datos), read_only=True)
    try:
        filas = libro.active.values
        assert next(filas)[0] == "Expediente"
        return [fila[0] for fila in filas]
    finally:
        libro.close()


def test_exportar_5000_y_rechazar_exceso(app, caso, request):
    """La descarga debe ser completa o fallar sin entregar un subconjunto."""
    persona = Actor(app)
    direccion = Actor(app, "director")
    base = dict(
        **caso,
        titular_id=persona.id,
        area="Urbanismo",
        estado="presentado",
        canal="web",
        padron="1234",
        localidad="Minas",
        ficha={"fuente": "Ensayo de exportación"},
    )
    numeros = [f"VU-TEST-{i:05}" for i in range(1, 5001)]
    db.session.execute(insert(Expediente), [dict(base, numero=n) for n in numeros])
    db.session.commit()
    for formato in ("csv", "xlsx"):
        ruta = f"/reportes.{formato}"
        tiempos = []
        for _ in range(21):
            inicio = perf_counter()
            datos = direccion.api(ruta)
            tiempos.append((perf_counter() - inicio) * 1000)
        assert leer_numeros(datos, formato) == numeros
        # Se conserva el primer pedido por separado, sin presuponer caché fría.
        muestras = tiempos[1:]
        indicadores = {
            "primero_ms": round(tiempos[0], 1),
            "mediana_ms": round(median(muestras), 1),
            "p95_ms": round(sorted(muestras)[18], 1),
            "bytes": len(datos),
        }
        request.node.user_properties.extend(
            (f"{formato}_{clave}", valor) for clave, valor in indicadores.items()
        )
    db.session.add(Expediente(**base, numero="VU-TEST-05001"))
    db.session.commit()
    for formato in ("csv", "xlsx"):
        error = direccion.api(f"/reportes.{formato}", codigo=422)
        assert "5000" in error["error"]

