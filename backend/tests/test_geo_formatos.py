import io
from zipfile import ZipFile

import numpy as np
import pytest
import rasterio
from PIL import Image
from rasterio.transform import from_bounds

from app.db import db
from app.geo.demo import FECHA, FUENTE
from app.geo.ingesta import actual, leer, publicar
from app.geo.models import Version
from app.geo.ortofotos import baldosas

KML = b"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <Placemark id="limite1"><name>Prueba</name>
      <ExtendedData><Data name="referencia"><value>ABC</value></Data></ExtendedData>
      <MultiGeometry>
        <Polygon><outerBoundaryIs><LinearRing>
          <coordinates>-55,-34,0 -55.1,-34,0 -55.1,-34.1,0 -55,-34,0</coordinates>
        </LinearRing></outerBoundaryIs></Polygon>
      </MultiGeometry>
    </Placemark>
  </Document>
</kml>"""


def test_kml_y_kmz_sin_enlaces(app):
    info = leer("limites", "datos.kml", KML, FUENTE, FECHA, None)
    assert info["valida"] and info["total"] == 1
    memoria = io.BytesIO()
    with ZipFile(memoria, "w") as comprimido:
        comprimido.writestr("doc.kml", KML)
    assert leer("limites", "datos.kmz", memoria.getvalue(), FUENTE, FECHA, None)[
        "valida"
    ]
    with pytest.raises(ValueError):
        leer(
            "limites",
            "datos.kml",
            KML.replace(b"<Document>", b"<Document><NetworkLink/>"),
            FUENTE,
            FECHA,
            None,
        )
    with pytest.raises(ValueError):
        leer("limites", "datos.kml", b"<!DOCTYPE kml>" + KML, FUENTE, FECHA, None)
    with pytest.raises(ValueError):
        leer("limites", "datos.kml", KML, FUENTE, FECHA, 3857)
    assert actual("limites") is None


def test_ortofoto_xyz(app, client, tmp_path):
    extension = (-55.24, -34.38, -55.235, -34.375)
    ruta = tmp_path / "ensayo.tif"
    with rasterio.open(
        ruta,
        mode="w",
        driver="GTiff",
        count=3,
        width=64,
        height=64,
        crs="EPSG:4326",
        transform=from_bounds(*extension, 64, 64),
        dtype="uint8",
    ) as foto:
        foto.write(np.full((3, 64, 64), [120], dtype=np.uint8))
    args = [
        "geo",
        "ortofoto",
        str(ruta),
        "--capa",
        "orto-2018",
        "--nombre",
        "Ensayo",
        "--fuente",
        FUENTE,
        "--fecha",
        "2018-02-02",
        "--minimo",
        "14",
        "--maximo",
        "15",
    ]
    cli = app.test_cli_runner()
    carga = cli.invoke(args=args)
    assert carga.exit_code == 0, str(carga.exception)
    version = db.session.scalar(db.select(Version.id))
    z, x, y, _ = next(baldosas(extension, 14, 15))
    url = f"/api/v1/capas/orto-2018/xyz/{version}/{z}/{x}/{y}.png"
    assert client.get(url).status_code == 404
    publicar("orto-2018", version, "prueba", "Ensayo")
    db.session.commit()
    foto = client.get(url)
    assert foto.mimetype == "image/png" and foto.status_code == 200
    with Image.open(io.BytesIO(foto.data)) as imagen:
        assert imagen.size == (256, 256) and imagen.getbbox()
    assert client.get(url.replace(f"/{version}/", "/9999/")).status_code == 404
    assert cli.invoke(args=args).exit_code == 0
    assert db.session.scalar(db.select(db.func.count(Version.id))) == 1
