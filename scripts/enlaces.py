"""Comprueba enlaces, imágenes y referencias locales en las guías Markdown."""

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PATRON = re.compile(
    r"\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+[\"'][^\"']*[\"'])?\s*\)"
    r"|^\s*\[[^\]]+\]:\s*<?([^>\s]+)>?"
)


def referencias(archivo):
    bloque = ""
    for n, linea in enumerate(archivo.read_text(encoding="utf-8-sig").splitlines(), 1):
        inicio = linea.lstrip()[:3]
        if bloque:
            if inicio == bloque:
                bloque = ""
            continue
        if inicio in ("~~~", chr(96) * 3):
            bloque = inicio
            continue
        for m in PATRON.finditer(linea):
            url = next(grupo for grupo in m.groups() if grupo)
            partes = urlsplit(url)
            if not partes.scheme and not partes.netloc and partes.path:
                yield n, unquote(partes.path)


def comprobar():
    errores = []
    archivos = [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]
    total = 0
    for archivo in archivos:
        for n, ruta in referencias(archivo):
            total += 1
            objetivo = (archivo.parent / ruta).resolve()
            if not objetivo.is_relative_to(ROOT) or not objetivo.exists():
                errores.append(f"{archivo.relative_to(ROOT)}:{n} · {ruta}")
    if errores:
        raise SystemExit("Enlaces locales sin destino\n" + "\n".join(errores))
    print(f"{total} referencias locales correctas en {len(archivos)} documentos.")


if __name__ == "__main__":
    comprobar()
