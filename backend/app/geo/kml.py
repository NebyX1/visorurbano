"""Subconjunto poligonal KML 2.2. Nunca se resuelven enlaces o estilos externos."""

import io
import re
from xml.etree import ElementTree
from zipfile import ZipFile


def validar(condicion):
    if not condicion:
        raise ValueError("KML fuera del perfil admitido.")


def anillo(borde):
    texto = borde.findtext("{*}LinearRing/{*}coordinates")
    validar(texto)
    puntos = []
    for punto in texto.split():
        valores = [float(valor) for valor in punto.split(",")]
        validar(len(valores) == 2 or (len(valores) == 3 and valores[2] == 0))
        puntos.append(valores[:2])
    return puntos


def kml(contenido, comprimido):
    if comprimido:
        with ZipFile(io.BytesIO(contenido)) as archivo:
            validar(len(archivo.infolist()) == 1)
            unico = archivo.infolist()[0]
            validar(
                re.fullmatch(r"[\w-]{1,100}\.kml", unico.filename, re.IGNORECASE)
                and unico.file_size <= 8 * 1024**2
                and unico.file_size <= unico.compress_size * 100
            )
            contenido = archivo.read(unico)
    validar(len(contenido) <= 8 * 1024**2)
    texto = contenido.decode("utf-8-sig")
    validar(
        "<!DOCTYPE" not in texto and "<!ENTITY" not in texto and "\x00" not in texto
    )
    try:
        raiz = ElementTree.fromstring(texto)
    except ElementTree.ParseError:
        raise ValueError("KML inválido.") from None
    validar(raiz.tag in {"kml", "{http://www.opengis.net/kml/2.2}kml"})
    for elemento in raiz.iter():
        validar(
            elemento.tag.split("}")[-1]
            not in {
                "NetworkLink",
                "GroundOverlay",
                "Model",
                "Track",
                "Point",
                "LineString",
                "href",
            }
        )
    for marca in raiz.iterfind(".//{*}Placemark"):
        propiedades = {}
        for dato in marca.iterfind("{*}ExtendedData/{*}Data"):
            propiedades[dato.attrib["name"]] = dato.findtext("{*}value")
        for dato in marca.iterfind("{*}ExtendedData/{*}SchemaData/{*}SimpleData"):
            propiedades[dato.attrib["name"]] = dato.text
        propiedades.setdefault("nombre", marca.findtext("{*}name"))
        propiedades.setdefault("referencia", marca.get("id"))
        formas = []
        for poligono in marca.iterfind(".//{*}Polygon"):
            exteriores = poligono.findall("{*}outerBoundaryIs")
            validar(len(exteriores) == 1)
            formas.append(
                [
                    anillo(exteriores[0]),
                    *map(anillo, poligono.findall("{*}innerBoundaryIs")),
                ]
            )
        yield propiedades, {"type": "MultiPolygon", "coordinates": formas}
