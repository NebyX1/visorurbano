"""Control sin red del inventario congelado y la evidencia de cada acción."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "docs/paridad.csv"
RESUMEN = ROOT / "docs/PARIDAD.md"
BASE = "7693827c230fc952452dd64dc15d290ea689f3dc8d68790499bb55a9b0b1d25c"
ESTADOS = [
    "pendiente",
    "implementada sin verificar",
    "verificada",
    "bloqueada",
    "diferencia a aprobar",
]
CLASES = ["original", "portal municipal", "variante secundaria", "mejora local"]
REPOS = {
    "BE": "backend",
    "FE": "frontend",
    "LC": "layer-backend",
    "CH": "visor-urbano-frontend",
    "DOC": "docs",
}
REQUERIDOS = {
    "id",
    "clase",
    "fuente",
    "ruta",
    "accion",
    "actor",
    "entrada",
    "reglas",
    "salida",
    "efectos",
    "equivalente",
    "pantalla",
    "endpoint",
    "prueba",
    "resultado",
    "estado",
    "dependencia",
    "evidencia",
}


@lru_cache
def pasaron(ruta):
    """Un nombre ambiguo o una repetición fallida no justifican verificación."""
    if not re.fullmatch(r"docs/pruebas/[\w-]+\.xml", ruta):
        raise ValueError(f"Informe JUnit fuera de docs/pruebas · {ruta}")
    archivo = (ROOT / ruta).resolve()
    if archivo.parent != (ROOT / "docs/pruebas").resolve():
        raise ValueError("El informe debe pertenecer al árbol de pruebas")
    casos = list(ElementTree.parse(archivo).iter("testcase"))
    totales = Counter(c.get("name") for c in casos)
    return {
        c.get("name")
        for c in casos
        if totales[c.get("name")] == 1
        and not any(c.find(tag) is not None for tag in ("failure", "error", "skipped"))
    }


def validar(filas, fuentes=None):
    vistos = set()
    contratos = json.loads((ROOT / "docs/openapi.json").read_text(encoding="utf8"))[
        "paths"
    ]
    for r in filas:
        clave = r["id"]
        if clave in vistos:
            raise ValueError(f"ID duplicado · {clave}")
        vistos.add(clave)
        for k in REQUERIDOS:
            if (
                not r.get(k)
                or not r[k].strip()
                or (
                    k != "evidencia"
                    and r[k].strip().lower() in {"—", "-", "?", "pendiente", "n/a"}
                    and k != "estado"
                )
            ):
                raise ValueError(f"{clave} · falta {k}")
        if r["estado"] not in ESTADOS or r["clase"] not in CLASES:
            raise ValueError(f"{clave} · estado o clase desconocidos")
        if r["estado"] == "verificada" and (
            r["prueba"] not in pasaron(r["evidencia"])
            or r["resultado"]
            in {
                "Sin ejecutar",
                "Sin aceptación",
                "Pendiente comprobar este caso",
            }
        ):
            raise ValueError(f"{clave} · sin evidencia satisfactoria de {r['prueba']}")
        if r["estado"] == "verificada":
            destino = r["endpoint"]
            if destino.startswith("Recurso web /"):
                archivo = destino.removeprefix("Recurso web /")
                if (
                    not re.fullmatch(r"[\w.-]+", archivo)
                    or not (ROOT / "frontend/public" / archivo).is_file()
                ):
                    raise ValueError(f"{clave} · recurso ausente en {destino}")
            elif not destino.startswith(("Interacción local", "CLI ")):
                metodo, _, ruta = destino.partition(" ")
                operacion = contratos.get(ruta.partition("?")[0], {}).get(
                    metodo.lower()
                )
                if not operacion:
                    raise ValueError(f"{clave} · sin contrato OpenAPI para {destino}")
        if fuentes is not None and r["fuente"] in REPOS:
            archivo, linea = r["ruta"].split(" · ")[0].split(":")
            origen = fuentes / REPOS[r["fuente"]] / archivo
            if int(linea.split("-")[0]) > len(
                origen.read_text(encoding="utf8").splitlines()
            ):
                raise ValueError(f"{clave} · línea ausente en {archivo}")
    if fuentes is not None:
        origen = (fuentes / "backend/routes/web.php").read_text(encoding="utf8")
        for i, linea in enumerate(origen.splitlines(), 1):
            if (
                re.match(r"\s*\$router->(get|post|put|delete)\(", linea)
                and f"BE-{i:03d}" not in vistos
            ):
                raise ValueError(f"Ruta Lumen sin destino en línea {i}")
    firma = "\n".join(sorted(r["id"] + " " + r["ruta"] for r in filas))
    huella = hashlib.sha256(firma.encode()).hexdigest()
    if huella != BASE:
        raise ValueError(
            f"Cambió el inventario de ID y orígenes. Revisar el diff · {huella}"
        )


def tabla(filas):
    lineas = [
        "# Matriz de paridad",
        "",
        (
            "La [matriz completa](paridad.csv) contiene una fila por operación, ruta, filtro "
            "o escenario inventariado. Incluye actor, entrada, reglas, salida, efectos, "
            "equivalente IDL, pantalla, endpoint, dependencia, caso y resultado. "
            "Ver [revisiones](FUENTES.md) y [operaciones cartográficas](GEOSERVER.md)."
        ),
        "",
        "## Alcance",
        "",
        "| Procedencia | " + " | ".join(ESTADOS) + " | Total |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for clase in CLASES + ["Total"]:
        c = Counter(r["estado"] for r in filas if clase in (r["clase"], "Total"))
        lineas.append(
            f"| {clase} | "
            + " | ".join(str(c[e]) for e in ESTADOS)
            + f" | {sum(c.values())} |"
        )
    lineas.extend(
        [
            "",
            (
                "El denominador incluye controles locales, contrastes y distintas vistas de una "
                "misma capacidad. No es un porcentaje de funcionalidades terminadas. Una ruta "
                "declarada puede no estar disponible en un despliegue. En particular la consulta "
                "pública del portal fue parcial. Queda pendiente contrastar instalaciones y datos autorizados."
            ),
            "",
            (
                "Una fila verificada acredita el resultado local indicado en el caso vinculado. "
                "La prueba de API de una búsqueda no acredita su pantalla. La navegación, las "
                "variantes jurídicas y los proveedores se evalúan por separado. SMTP se ensayó "
                "con un sustituto de prueba. No hubo pagos, firmas, homologación ni actos oficiales."
            ),
            "",
            (
                "En las filas no verificadas, pantalla y endpoint indican el destino propuesto o "
                "la pieza más cercana. No garantizan la existencia del contrato. Para las operaciones "
                "disponibles consultar la [API](API.md). Una diferencia necesita decisión de IDL "
                "aunque la adaptación técnica exista. Los números de BE hasta 360 coinciden con "
                "la línea del enrutador. Las demás rutas indican su archivo y línea en el CSV."
            ),
            "",
            "## Reconciliación",
            "",
            (
                "En pruebas se sustituyen folio por número de expediente, prevención por observación "
                "y solventación por subsanación. Se comparan roles, transiciones, cantidades y hashes "
                "del ensayo, sin exigir coincidencia de identificadores, horas o campos exclusivos de "
                "México. Las opiniones de dependencias simultáneas, la numeración histórica y la "
                "equivalencia de categorías y territorios siguen abiertas."
            ),
            "",
            (
                "Los hitos de BE en ReporteController.php:21-48 cuentan consultas sin trámite, filas "
                "sin envío a revisores, enviadas sin PDF y licencias relacionadas por folio. Algunas "
                "categorías se superponen. Las líneas 50-93 agrupan emisiones por mes y decisiones "
                "por rol y estado. Las 141-207 agrupan por municipio, mes y rango y exponen detalle. "
                "El resumen IDL cuenta eventos y expedientes en el ámbito del actor. Falta reconciliar "
                "series y exportaciones históricas, con especial atención a bajas lógicas y fechas."
            ),
            "",
            (
                "Para FE-091 a FE-093 y DOC-028 se contrasta el filtro por fecha de creación local, "
                "versión del procedimiento y canal de ingreso. El mes de emisión se calcula por "
                "separado sobre el evento de emisión. El estado cerrado se incluye al elegir "
                "expedientes con resultado. La equivalencia entre municipio y localidad queda "
                "abierta. Ver [parámetros y exportaciones](API.md)."
            ),
            "",
            (
                "Los casos de LC sobre escrituras anónimas solo acreditan la denegación sobre el "
                "recurso local indicado. El ensayo de impacto y actividades protege parámetros de "
                "la zona, sin acreditar un catálogo municipal independiente ni su modelo jurídico."
            ),
            "",
            "## Control reproducible",
            "",
            (
                "Ejecutar `python scripts/paridad.py`. Para cotejar las copias fijadas añadir "
                "`--fuentes RUTA` apuntando a la carpeta padre de los repositorios. Para añadir evidencia, "
                "registrar en el CSV el nombre exacto y único del testcase JUnit, su archivo relativo "
                "en docs/pruebas y el resultado observado. Después ejecutar "
                "`python scripts/paridad.py --escribir`. La verificación falla si falta un destino, "
                "si se elimina una fila, si la prueba no pasó o si este resumen queda desactualizado. "
                "Para casos verificados también coteja el método y la ruta con OpenAPI "
                "o la existencia del archivo web, cuando corresponde. "
                "Al actualizar el inventario revisar sus cambios antes de sustituir la huella BASE."
            ),
        ]
    )
    for clase in CLASES:
        lineas.extend(
            [
                "",
                "## " + clase.capitalize(),
                "",
                "| ID | Acción de origen o control | Destino | Estado | Caso aprobado |",
                "|---|---|---|---|---|",
            ]
        )
        for r in filas:
            if r["clase"] != clase:
                continue
            caso = (
                f"[`{r['prueba']}`]({r['evidencia'][5:]})"
                if r["estado"] == "verificada"
                else "—"
            )
            lineas.append(
                f"| {r['id']} | {r['accion']} | {r['pantalla']} | {r['estado']} | {caso} |"
            )
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument("--escribir", action="store_true")
    opciones.add_argument("--fuentes", type=Path)
    args = opciones.parse_args()
    with CSV.open(encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    validar(filas, args.fuentes)
    resumen = tabla(filas)
    if args.escribir:
        RESUMEN.write_text(resumen, encoding="utf8", newline="\n")
    elif RESUMEN.read_text(encoding="utf8") != resumen:
        raise SystemExit(
            "Resumen desactualizado. Ejecutar python scripts/paridad.py --escribir"
        )
    print(len(filas), dict(Counter(r["estado"] for r in filas)))
