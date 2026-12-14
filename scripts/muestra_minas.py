"""Extrae la muestra de Minas desde los originales públicos indicados en docs/minas.md."""

import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import fiona
import numpy as np
import pyproj
import rasterio
import shapely as sh
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling, transform_bounds
from rasterio.windows import Window, transform
from shapely.geometry import mapping, shape

BASE = Path(__file__).resolve().parents[1]
DATOS = BASE / "backend" / "datos" / "minas"
WEB = BASE / "frontend" / "public" / "minas"
# Bordes exclusivos este/sur. Las teselas coinciden con la grilla XYZ de Leaflet.
# La fila 78881 ya incluye zonas sin vuelo al suroeste de Minas.
X0, Y0, X1, Y1 = 45421, 78875, 45429, 78881
MUNDO = math.pi * 6378137
PASO = 2 * MUNDO / 2**17
MERCATOR = (
    X0 * PASO - MUNDO,
    MUNDO - Y1 * PASO,
    X1 * PASO - MUNDO,
    MUNDO - Y0 * PASO,
)
HOJA = transform_bounds(3857, 4326, *MERCATOR)
VENTANA = sh.box(*HOJA)
VUELOS = (
    ("G26D4O5", "G26D4O6", "G26D4P4"),
    ("G26D4O8", "G26D4O9", "G26D4P7"),
    ("G27B1M2", "G27B1M3", "G27B1N1"),
)


def original(hoja):
    return f"JPG_Minas_2025_{hoja}.jp2"


def guardar(ruta, datos):
    ruta.parent.mkdir(exist_ok=True, parents=True)
    ruta.write_text(
        json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def geojson(ruta, filas):
    guardar(
        ruta,
        {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": p, "geometry": mapping(g)}
                for p, g in filas
            ],
        },
    )


def vuelo(root):
    # Un píxel de la ortofoto equivale a unos 20 cm en el suelo. Cortar después
    # de reproyectar evita duplicar los solapes que traen los JP2 en UTM.
    lado = 640
    ancho, alto = (X1 - X0) * lado * 2, (Y1 - Y0) * lado * 2
    grilla = from_bounds(*MERCATOR, ancho, alto)
    oeste, sur, este, norte = HOJA
    columnas = [oeste, -55.24, -55.23, este]
    filas = [norte, -34.3725, -34.38, sur]
    proy = pyproj.Transformer.from_crs(4326, 3857, always_xy=True)
    xs = [round((~grilla * proy.transform(lon, sur))[0]) for lon in columnas]
    ys = [round((~grilla * proy.transform(oeste, lat))[1]) for lat in filas]
    mosaico = np.empty((3, alto, ancho), dtype=np.uint8)
    with rasterio.Env(GDAL_NUM_THREADS="2", GDAL_PAM_ENABLED="NO"):
        for j, fila in enumerate(VUELOS):
            for i, hoja in enumerate(fila):
                nombre = original(hoja)
                parte = Window.from_slices((ys[j], ys[j + 1]), (xs[i], xs[i + 1]))
                with rasterio.open(root / nombre, overview_level=1) as src:
                    if src.crs.to_epsg() != 32721 or src.count != 3:
                        raise ValueError(f"Verificar proyección y bandas de {nombre}")
                    with WarpedVRT(
                        src,
                        crs="EPSG:3857",
                        width=parte.width,
                        height=parte.height,
                        transform=transform(parte, grilla),
                        resampling=Resampling.bilinear,
                        warp_mem_limit=128,
                    ) as vrt:
                        datos = vrt.read()
                        if not np.any(datos):
                            raise ValueError(f"Sin cobertura en {nombre}")
                        mosaico[:, ys[j] : ys[j + 1], xs[i] : xs[i + 1]] = datos
                print(f"Reproyectada {hoja}", flush=True)
        for z in (17, 18):
            escala = 2 ** (z - 17)
            paso = lado * 2 // escala
            for x in range(X0 * escala, X1 * escala):
                destino = WEB / "vuelo-2025" / str(z) / str(x)
                destino.mkdir(parents=True, exist_ok=True)
                for y in range(Y0 * escala, Y1 * escala):
                    u, v = (x - X0 * escala) * paso, (y - Y0 * escala) * paso
                    tile = mosaico[:, v : v + paso, u : u + paso]
                    if z == 17:
                        tile = (
                            tile.reshape(3, paso // 4, 4, paso // 4, 4)
                            .mean((2, 4), dtype=np.float32)
                            .round()
                            .astype(np.uint8)
                        )
                    if np.mean(tile.max(axis=0) < 5) > 0.01:
                        raise ValueError(
                            f"Verificar cobertura del vuelo en {z}/{x}/{y}"
                        )
                    with rasterio.open(
                        destino / f"{y}.jpg",
                        "w",
                        driver="JPEG",
                        count=3,
                        width=tile.shape[2],
                        height=tile.shape[1],
                        quality=86,
                        dtype="uint8",
                    ) as dst:
                        dst.write(tile)


def huella(ruta):
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def extraer(root):
    def capa(nombre):
        return json.loads((root / (nombre + ".json")).read_text(encoding="utf8"))[
            "features"
        ]

    suelo = [
        (
            {"referencia": f["id"], "nombre": f["properties"]["categoria"]},
            shape(f["geometry"]),
        )
        for f in capa("uyla_dir_categsuelo")
        if shape(f["geometry"]).intersects(VENTANA)
    ]
    if any(not g.is_valid for _, g in suelo) or not sh.union_all(
        [g for _, g in suelo]
    ).covers(VENTANA):
        raise ValueError(
            "Cambió la cobertura de categorías de suelo. Revisar antes de publicar."
        )
    partes = defaultdict(list)
    sh.prepare(VENTANA)
    with fiona.open(root / "PaisUrbano.shp") as src:
        if src.crs.to_epsg() != 5381:
            raise ValueError("Revisar proyección del parcelario")
        transformador = pyproj.Transformer.from_crs(
            5381, 4326, always_xy=True, allow_ballpark=False
        )
        # El número puede aparecer en varias filas. Considerar la localidad entera
        # evita publicar solo la parte de un padrón que caiga dentro del recorte.
        for f in src.filter(where="NOMDEPTO = 'LAVALLEJA' AND NOMLOCCAT = 'MINAS'"):
            p = f.properties
            geom = sh.transform(
                shape(f.geometry), transformador.transform, interleaved=False
            )
            partes[p["PADRON"]].append((geom, dict(p)))
    centros = []
    for numero, registros in sorted(partes.items()):
        if not all(VENTANA.covers(g) for g, _ in registros):
            continue
        p = registros[0][1]
        if not numero or any(atributos != p for _, atributos in registros):
            raise ValueError(f"Revisar atributos del padrón {numero}")
        if not p["AREA"] or not p["REGIMEN"] or not p["NUMMANCAT"]:
            print(f"Excluido {numero} por atributos incompletos")
            continue
        if any(g.is_empty or not g.is_valid for g, _ in registros):
            print(f"Excluido {numero} por geometría inválida")
            continue
        geom = (
            registros[0][0]
            if len(registros) == 1
            else sh.union_all([g for g, _ in registros])
        )
        if not geom.is_valid or geom.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Revisar las partes del padrón {numero}")
        centros.append((numero, geom, p))
    if not centros:
        raise ValueError("Sin padrones dentro de la cobertura")
    indice = sh.STRtree([g for _, g, _ in centros])

    def interior(punto):
        ids = indice.query(punto, predicate="within")
        return centros[ids[0]][0] if len(ids) == 1 else None

    sitios = []
    nombres = defaultdict(list)
    for f in capa("uyla_geositios"):
        props = f["properties"]
        for pt in sh.get_parts(shape(f["geometry"])):
            if VENTANA.covers(pt):
                numero = interior(pt)
                sitios.append(
                    {
                        "nombre": props["nombre"],
                        "lat": pt.y,
                        "lon": pt.x,
                        "numero": numero,
                    }
                )
                if numero:
                    nombres[numero].append(props["nombre"])

    direcciones = defaultdict(set)
    puertas = set()
    with (root / "lavalleja.csv").open(encoding="latin1", newline="") as archivo:
        for r in csv.DictReader(archivo):
            if (
                r["localidad"] != "MINAS"
                or not r["num_puerta"].isdigit()
                or int(r["num_puerta"]) == 0
                or r["letra_puerta"] == "S/N"
                or not r["nombre_via"]
            ):
                continue
            lon, lat = float(r["longitud"]), float(r["latitud"])
            numero = interior(sh.Point(lon, lat))
            if numero:
                puerta = r["num_puerta"]
                letra = r["letra_puerta"].strip()
                if letra and letra != "N/A":
                    puerta += " " + letra
                direcciones[numero].add(r["nombre_via"].title() + " " + puerta)
                puertas.add((round(lat, 8), round(lon, 8), puerta))

    filas = []
    for numero, geom, p in centros:
        filas.append(
            (
                {
                    "numero": str(numero),
                    "referencia": f"{p['CODDEPTO']}-{p['CODLOCCAT']}-{numero}",
                    "localidad": "Minas",
                    "zona": "Urbana",
                    "division": "Lavalleja",
                    "manzana": str(int(p["NUMMANCAT"])),
                    "regimen": p["REGIMEN"],
                    "superficie_oficial_m2": p["AREA"],
                    "direcciones": sorted(direcciones[numero]),
                    "sitios": nombres[numero],
                },
                geom,
            )
        )
    geojson(DATOS / "padrones.geojson", filas)
    geojson(DATOS / "suelo.geojson", suelo)
    guardar(WEB / "puertas.json", sorted(puertas))
    guardar(
        BASE / "frontend" / "src" / "minas.json",
        {
            "hoja": HOJA,
            "sitios": sitios,
            "total": len(filas),
        },
    )
    print(
        len(filas),
        "padrones,",
        sum(bool(d) for d in direcciones.values()),
        "con dirección,",
        sum(map(len, direcciones.values())),
        "direcciones,",
        len(puertas),
        "puntos de puerta,",
        len(sitios),
        "sitios.",
    )
    guardar(
        DATOS / "sha256.json",
        {
            nombre: huella(root / nombre)
            for nombre in (
                "paisurbano_shp.zip",
                "lavalleja.csv",
                "uyla_geositios.json",
                "uyla_dir_categsuelo.json",
                *(original(hoja) for fila in VUELOS for hoja in fila),
            )
        },
    )


if __name__ == "__main__":
    origen = Path(sys.argv[1])
    extraer(origen)
    vuelo(origen)
