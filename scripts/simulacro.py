"""OPS-01. Ensayo local de persistencia, solo en la instalación sintética."""

import json
import os
import subprocess as sp
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from respaldo import APP, COMPOSE, backup, census, restore


def read(url):
    port = int(os.environ.get("HTTP_PORT", "8189"))
    with urllib.request.urlopen(
        f"http://127.0.0.1:{port}/api/v1/{url}", timeout=5
    ) as resp:
        return json.load(resp)


def main():
    if (
        sp.check_output([*APP, "printenv", "DEMO"]).strip() != b"1"
        or read("ready").get("ensayo") is not True
    ):
        raise RuntimeError("Se requiere ensayo local")
    if sorted(
        sp.check_output([*COMPOSE, "config", "--services"], text=True).split()
    ) != ["backend", "database", "frontend"]:
        raise RuntimeError("Se requieren tres servicios")
    before = census("visor")
    if not before["adjuntos"] or not before["documentos"] or before["sin_vinculo"]:
        raise RuntimeError(
            "Ejecutar E2E con dos trámites, adjuntos e informes antes del simulacro"
        )
    with tempfile.TemporaryDirectory(prefix="vu-ops-") as temp:
        folder = Path(temp) / "copia"
        backup(folder)
        sp.run([*COMPOSE, "restart"], check=True)
        for _ in range(70):
            try:
                if read("ready")["ensayo"]:
                    break
            except (OSError, ValueError):
                pass
            time.sleep(1)
        else:
            raise RuntimeError("No recuperó disponibilidad")
        sp.run([*APP, "flask", "db", "upgrade"], check=True)
        sp.run([*APP, "flask", "verificar-adjuntos"], check=True)
        if census("visor") != before or read("padrones?q=1234")["total"] != 2:
            raise RuntimeError("Datos inconsistentes tras reinicio")
        restore(folder)
        health = sp.check_output(
            [*COMPOSE, "ps", "--status", "running", "--format", "{{.Health}}"],
            text=True,
        ).split()
        if health != ["healthy"] * 3:
            raise RuntimeError("Salud de Compose pendiente")
        return before


if __name__ == "__main__":
    target = Path("docs/pruebas/ops.xml")
    suite = ET.Element(
        "testsuite", name="operacion", tests="1", errors="0", failures="0"
    )
    case = ET.SubElement(suite, "testcase", name="OPS-01", classname="simulacro")
    started = time.monotonic()
    try:
        ET.SubElement(case, "system-out").text = json.dumps(main(), ensure_ascii=False)
    except Exception as exc:
        suite.set("errors", "1")
        ET.SubElement(case, "error", message=type(exc).__name__)
        raise
    finally:
        case.set("time", str(round(time.monotonic() - started, 2)))
        ET.ElementTree(suite).write(target, encoding="utf-8", xml_declaration=True)
