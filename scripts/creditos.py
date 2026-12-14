"""Regenera los avisos de las dependencias de producción de la SPA, sin red."""

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FE = ROOT / "frontend"
MANUAL = {
    ("@fluentui/react-icons", "2.0.348"): "fluent.txt",
    ("embla-carousel", "8.6.0"): "embla.txt",
    ("embla-carousel-autoplay", "8.6.0"): "embla.txt",
    ("embla-carousel-fade", "8.6.0"): "embla.txt",
}


def generar():
    datos = json.loads((FE / "package-lock.json").read_text(encoding="utf8"))
    grupos = defaultdict(list)
    for ruta, paquete in sorted(datos["packages"].items()):
        if not ruta or paquete.get("dev"):
            continue
        carpeta = FE / ruta
        meta = json.loads((carpeta / "package.json").read_text(encoding="utf8"))
        nombre, version = meta["name"], meta["version"]
        if version != paquete["version"]:
            raise SystemExit(f"{nombre} difiere de package-lock.json. Ejecutar npm ci.")
        textos = sorted(
            p
            for p in carpeta.iterdir()
            if p.is_file()
            and p.stem.lower() in {"license", "licence", "copying", "notice"}
        )
        if not textos:
            copia = MANUAL.get((nombre, version))
            if not copia:
                raise SystemExit(f"Revisar licencia de {nombre} {version}")
            textos = [ROOT / "docs" / "licencias" / copia]
        licencia = "\n\n".join(
            p.read_text(encoding="utf-8-sig").strip() for p in textos
        )
        grupos[licencia].append(
            f"{nombre}@{version} — {paquete.get('license', 'ver texto')}"
        )
    partes = [
        "Visor Urbano Lavalleja · Avisos de terceros",
        (
            "Datos de referencia © OpenStreetMap contributors · https://www.openstreetmap.org/copyright\n"
            "ODbL 1.0 · https://opendatacommons.org/licenses/odbl/1-0/\n"
            "Extracto Uruguay · https://download.geofabrik.de/south-america/uruguay.html"
        ),
        (
            "Se incluyen las dependencias npm de producción, aunque el compilador omita "
            "partes sin uso. Se agrupan los textos de aviso idénticos."
        ),
    ]
    for licencia, nombres in grupos.items():
        partes.extend(["-" * 60, "\n".join(nombres), licencia])
    return "\n\n".join(partes) + "\n"


if __name__ == "__main__":
    ruta = FE / "public" / "avisos.txt"
    texto = generar()
    if "--escribir" in sys.argv:
        ruta.write_text(texto, encoding="utf8", newline="\n")
    elif ruta.read_text(encoding="utf8") != texto:
        raise SystemExit(
            "Avisos desactualizados. Ejecutar python scripts/creditos.py --escribir"
        )
    print("Avisos npm de producción comprobados")
