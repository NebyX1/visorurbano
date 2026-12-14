"""Datos ficticios. Ninguna de estas formas representa una situación jurídica."""

from flask import current_app
from shapely.geometry import MultiPolygon, Polygon, box

from app.db import db

from .ingesta import actual, exigir, preparar, publicar

FUENTE = "Datos sintéticos de prueba · Lavalleja"
FECHA = "2026-01-01"


def punto(x, y):
    # Grilla ortogonal aproximada, 25 de Mayo y Treinta y Tres.
    return (
        round(-55.237431 + 0.000840 * x + 0.000663 * y, 9),
        round(-34.377565 - 0.000542 * x + 0.000681 * y, 9),
    )


def rectangulo(x, y, x1, y1):
    return Polygon([punto(x, y), punto(x1, y), punto(x1, y1), punto(x, y1)])


def predio(
    numero, localidad="Minas", prefijo="MIN", direccion="", seccion="01", **opciones
):
    return dict(
        numero=str(numero),
        localidad=localidad,
        seccion=seccion,
        zona="Urbana" if localidad else "Rural",
        division="Lavalleja",
        referencia=f"{prefijo}-{numero}",
        direccion=direccion,
        **opciones,
    )


def manzanas():
    yield 0, 0
    for x in range(-2, 3):
        for y in range(-2, 3):
            if (x, y) not in [(0, 0), (-1, -1)]:
                yield x, y


def solares():
    numero = 1234
    calles = [
        "Treinta y Tres",
        "18 de Julio",
        "Washington Beltrán",
        "José Batlle y Ordóñez",
        "Lavalleja",
        "Roosevelt",
    ]
    for i, (x, y) in enumerate(manzanas()):
        for fila in (0, 1):
            cantidad = 5 + ((i + fila) % 3)
            sur = y + 0.1 + 0.4 * fila
            for j in range(cantidad):
                oeste = x + 0.1 + 0.8 * j / cantidad
                este = x + 0.1 + 0.8 * (j + 1) / cantidad
                calle = calles[(y + fila) % len(calles)]
                direccion = f"{calle} {500 + 100 * x + j * 4 + fila}"
                yield (
                    predio(numero, direccion=direccion),
                    rectangulo(oeste, sur, este, sur + 0.4),
                )
                numero += 1
    yield (
        predio(1234, "José Pedro Varela", "JPV", "Calle de ensayo 18", "02"),
        box(-54.5340, -33.4541, -54.5336, -33.4537),
    )
    # Un padrón rural con hueco y dos polígonos inconexos.
    rural = Polygon(
        box(-55.19, -34.25, -55.18, -34.24).exterior,
        [box(-55.187, -34.247, -55.183, -34.243).exterior],
    )
    yield (
        predio("0091", "", "RUR", "Camino de prueba km 7", "09"),
        MultiPolygon([rural, box(-55.17, -34.25, -55.168, -34.246)]),
    )


def normas():
    yield (
        {
            "referencia": "A",
            "nombre": "Residencial · ensayo",
            "articulo": "Art. A",
            "prioridad": 1,
            "parametros": {"FOS": "60 %", "Altura": "8 m"},
            "actividades": {"Vivienda": "Permitida", "Taller": "Condicionada"},
        },
        rectangulo(-2, -2, 3, 3),
    )
    yield (
        {
            "referencia": "B",
            "nombre": "Protección · ensayo",
            "articulo": "Art. B",
            "prioridad": 2,
            "parametros": {"FOS": "40 %", "Altura": "6 m"},
            "excepcion": "Consulta técnica de prueba",
        },
        rectangulo(0.18, -1, 0.9, 2),
    )
    yield (
        {
            "referencia": "C",
            "nombre": "Regla vencida · ensayo",
            "articulo": "Art. C",
            "desde": "2020-01-01",
            "hasta": "2024-12-31",
            "parametros": {"FOT": 2},
        },
        rectangulo(-2, -2, -1, 3),
    )


def ejemplo():
    yield "padrones", solares()
    yield "zonas", normas()
    yield (
        "manzanas",
        (
            (
                {"nombre": f"Manzana {i}", "referencia": f"M{i}"},
                rectangulo(x + 0.1, y + 0.1, x + 0.9, y + 0.9),
            )
            for i, (x, y) in enumerate(manzanas(), 1)
        ),
    )
    yield (
        "localidades",
        [
            ({"referencia": "MIN", "nombre": "Minas"}, rectangulo(-13, -13, 16, 15)),
            (
                {"referencia": "JPV", "nombre": "José Pedro Varela"},
                box(-54.541, -33.46, -54.523, -33.445),
            ),
        ],
    )
    yield (
        "limites",
        [
            (
                {"referencia": "LAV", "nombre": "Área de ensayo"},
                Polygon(
                    [
                        (-55.72, -34.41),
                        (-55.48, -34.11),
                        (-55.47, -33.61),
                        (-55.18, -33.36),
                        (-54.47, -33.4),
                        (-54.65, -33.72),
                        (-54.46, -34.12),
                        (-54.84, -34.47),
                        (-55.3, -34.57),
                    ]
                ),
            )
        ],
    )


def seed():
    exigir(current_app.config["DEMO"], "Semilla exclusiva para DEMO.")
    for capa, filas in ejemplo():
        if actual(capa):
            continue
        informe = preparar(capa, filas, "semilla-1", 4326, FUENTE, FECHA)
        exigir(informe["valida"], str(informe["errores"]))
        publicar(capa, informe["version"], "cli", "Datos de ensayo")
    db.session.commit()


def sinteticos(total):
    for i in range(total):
        x, y = -55.30 + (i % 320) * 0.000125, -34.30 + (i // 320) * 0.000125
        yield predio(600000 + i, prefijo="TEST"), box(x, y, x + 0.00011, y + 0.00011)
