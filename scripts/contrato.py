"""Contrasta la especificación local con las rutas de Flask recibidas por stdin."""

import json
import re
import sys
from pathlib import Path

SPEC = json.loads(
    (Path(__file__).resolve().parents[1] / "docs/openapi.json").read_text(
        encoding="utf8"
    )
)


def normalizar(ruta):
    # El nombre interno del argumento de Flask es independiente de la URL.
    return re.sub(r"<[^>]+>|\{[^}]+\}", "{}", ruta)


def contrastar(lineas):
    registradas = set()
    for linea in lineas:
        coincidencia = re.search(r"\s([A-Z, ]+)\s+(/api/v1/\S+)", linea)
        if coincidencia:
            metodos, ruta = coincidencia.groups()
            registradas.update(
                (metodo.strip(), normalizar(ruta)) for metodo in metodos.split(",")
            )
    if not registradas:
        raise SystemExit(
            "Usar docker compose exec -T backend flask routes | python scripts/contrato.py"
        )
    base = SPEC["servers"][0]["url"]
    contrato = {
        (metodo.upper(), normalizar(base + ruta))
        for ruta, operaciones in SPEC["paths"].items()
        for metodo in operaciones
    }
    if registradas != contrato:
        raise SystemExit(
            f"Faltan en OpenAPI {sorted(registradas - contrato)}. "
            f"Faltan en Flask {sorted(contrato - registradas)}."
        )
    print(f"{len(contrato)} operaciones Flask coinciden con OpenAPI.")


if __name__ == "__main__":
    contrastar(sys.stdin)
