import hashlib
import io
import json
from pathlib import Path
from shutil import copytree

import pytest
from PIL import Image

from app.db import db
from app.geo import seed
from app.geo.ingesta import actual, publicar
from app.geo.legado import deposito, migrar
from app.geo.models import Version
from app.gestion.models import Expediente


def test_migracion_anterior_sin_mutar_origen_y_retiro(app, tmp_path):
    seed()
    base = actual("padrones")
    fuente = copytree(Path(__file__).parent / "datos" / "legado", tmp_path / "origen")
    original = fuente / "origen.json"
    datos = json.loads(original.read_text(encoding="utf8"))
    memoria = io.BytesIO()
    Image.new("RGB", (4, 4), "gray").save(memoria, "PNG")
    imagen = memoria.getvalue()
    digest = hashlib.sha256(imagen).hexdigest()
    (fuente / "adjuntos").mkdir()
    adjunto = fuente / "adjuntos" / digest
    adjunto.write_bytes(imagen)
    datos["adjuntos"].append({"id": 901, "tramite_id": 901, "sha256": digest})
    contenido = json.dumps(datos).encode()
    original.write_bytes(contenido)
    previo = migrar(fuente)
    assert previo["incidencias"] == 0 and not previo["aplicada"]
    assert previo["por_estado"] == {"en_revision": 1, "rechazado": 1}
    assert previo["conciliados"]["adjuntos"] == 1 and not deposito().exists()
    assert db.session.scalar(db.select(db.func.count(Version.id))) == 5
    adjunto.write_bytes(b"incorrecto")
    assert migrar(fuente, aplicar=True)["incidencias"] == 1
    adjunto.write_bytes(imagen)
    aplicado = migrar(fuente, aplicar=True)
    assert aplicado["aplicada"] and aplicado["origen"] == aplicado["conciliados"]
    version = aplicado["version"]
    assert migrar(fuente, aplicar=True)["version"] == version
    assert (
        actual("padrones") == base
        and db.session.scalar(db.select(db.func.count(Expediente.id))) == 0
    )
    assert adjunto.read_bytes() == imagen and original.read_bytes() == contenido
    with pytest.raises(ValueError):
        publicar("padrones", version, "prueba", "No corresponde")
    cli = app.test_cli_runner()
    args = ["geo", "conciliar", str(version)]
    assert cli.invoke(args=args).exit_code == 0
    retiro = cli.invoke(args=[*args, "--retirar", "Fin de ensayo"])
    assert retiro.exit_code == 0 and json.loads(retiro.output)["retirada"]
    assert actual("padrones") == base
    (deposito() / aplicado["lote"] / "adjuntos" / digest).write_bytes(b"alterado")
    assert cli.invoke(args=args).exit_code != 0


def test_migracion_mapeo_incompleto_y_produccion(app, tmp_path):
    fuente = copytree(Path(__file__).parent / "datos" / "legado", tmp_path / "origen")
    original = fuente / "origen.json"
    datos = json.loads(original.read_text(encoding="utf8"))
    datos["predios"][1]["municipio_id"] = 777
    datos["tramite"][0]["status"] = 909
    original.write_text(json.dumps(datos), encoding="utf8")
    fallido = migrar(fuente, aplicar=True)
    assert not fallido["aplicada"] and fallido["incidencias"] >= 2
    assert any("último evento" in item["motivo"] for item in fallido["descartes"])
    app.config["DEMO"] = False
    with pytest.raises(ValueError):
        migrar(fuente, aplicar=True)
    assert not deposito().exists()
