"""Medición HTTP local de sólo lectura. Ejecutar dentro del backend de ensayo."""

import gzip
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import urlopen

BASE = "http://127.0.0.1:8000/api/v1/"


def pedir(ruta):
    inicio = perf_counter()
    try:
        with urlopen(BASE + ruta, timeout=30) as respuesta:
            datos = respuesta.read()
            estado = respuesta.status
    except HTTPError as error:
        datos, estado = error.read(), error.code
    return (perf_counter() - inicio) * 1000, estado, datos


def medir():
    if os.environ.get("DEMO") != "1":
        raise SystemExit("Sólo para el entorno de ensayo.")
    total = json.loads(pedir("padrones?limite=1")[2])["total"]
    if total not in (10000, 100000):
        raise SystemExit("Primero preparar el conjunto sintético.")
    numero = "padrones?q=600123"
    inicial, _, datos = pedir(numero)
    padron = json.loads(datos)["items"][0]
    print(
        "Elementos",
        total,
        "versión",
        padron["version"],
        "primera búsqueda ms",
        round(inicial, 1),
    )
    ventana = "capas/padrones/elementos?zoom=17&bbox="
    casos = [
        ("buscar", numero, 200),
        ("ficha", f"padrones/{padron['id']}", 200),
        ("ventana", ventana + "-55.299,-34.299,-55.297,-34.297", 200),
        ("vacía", ventana + "-55.2,-34.2,-55.199,-34.199", 200),
        ("exceso", ventana + "-55.30,-34.30,-55.28,-34.28", 422),
    ]
    with ThreadPoolExecutor(max_workers=10) as equipo:
        for nombre, ruta, esperado in casos:
            primero, estado, cuerpo = pedir(ruta)
            if estado != esperado:
                raise RuntimeError((nombre, estado, cuerpo[:100]))
            list(equipo.map(pedir, [ruta] * 10))
            resultados = list(equipo.map(pedir, [ruta] * 100))
            tiempos = sorted(t for t, _, _ in resultados)
            errores = sum(s != esperado for _, s, _ in resultados)
            print(
                nombre,
                "primer_ms",
                round(primero, 1),
                "p50_ms",
                round(tiempos[49], 1),
                "p95_ms",
                round(tiempos[math.ceil(len(tiempos) * 0.95) - 1], 1),
                "bytes",
                len(cuerpo),
                "gzip_6",
                len(gzip.compress(cuerpo, 6)),
                "errores",
                errores,
            )


if __name__ == "__main__":
    medir()
