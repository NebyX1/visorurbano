"""Campos declarativos de una versión y valores privados de cada expediente."""

import re
from datetime import date

from app.errors import fail

ATRIBUTOS = {"clave", "etiqueta", "tipo", "obligatorio", "requisito"}
TIPOS = ("texto", "numero", "fecha", "si_no")
CLAVE = re.compile(r"[a-z][a-z0-9_]{0,39}")
NUMERO = re.compile(r"[0-9]{1,10}(?:\.[0-9]{1,2})?")
FECHA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
# El formulario admite texto plano, sin marcado, controles invisibles ni sustitutos UTF-16.
NO_PERMITIDO = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ud800-\udfff]|<[!/?]?[A-Za-z]"
)


def validar_campos(campos, requisitos):
    if not isinstance(campos, list) or len(campos) > 30:
        fail(400, "Indicá una lista de hasta 30 campos.")
    resultado = []
    claves = set()
    for campo in campos:
        if not isinstance(campo, dict) or set(campo) != ATRIBUTOS:
            fail(
                400,
                "La definición de un campo es incompleta o tiene atributos desconocidos.",
            )
        clave = campo["clave"]
        if (
            not isinstance(clave, str)
            or not CLAVE.fullmatch(clave)
            or clave in {"constructor", "prototype"}
            or clave in claves
        ):
            fail(400, "Cada campo requiere una clave válida y única.")
        claves.add(clave)
        etiqueta = campo["etiqueta"]
        if (
            not isinstance(etiqueta, str)
            or not etiqueta.strip()
            or len(etiqueta) > 120
            or NO_PERMITIDO.search(etiqueta)
            or not etiqueta.isprintable()
        ):
            fail(
                400,
                "Cada etiqueta debe contener entre 1 y 120 caracteres de texto plano.",
            )
        if campo["tipo"] not in TIPOS or type(campo["obligatorio"]) is not bool:
            fail(400, "Revisá el tipo y la obligatoriedad de cada campo.")
        requisito = campo["requisito"]
        if not isinstance(requisito, str) or (
            requisito and requisito not in requisitos
        ):
            fail(
                400,
                "El adjunto asociado debe estar entre los requisitos de esta versión.",
            )
        resultado.append({**campo, "etiqueta": etiqueta.strip()})
    return resultado


def validar_valor(tipo, valor):
    if not isinstance(valor, str):
        fail(400, "Las respuestas deben ser cadenas de texto.")
    if valor == "":
        return ""
    if tipo == "texto":
        if len(valor) > 500 or NO_PERMITIDO.search(valor):
            fail(400, "Usá texto plano de hasta 500 caracteres por respuesta.")
        return valor.strip()
    if tipo == "numero":
        if not NUMERO.fullmatch(valor):
            fail(
                400,
                "Usá un número no negativo de hasta diez cifras y dos decimales con punto.",
            )
    elif tipo == "fecha":
        if not FECHA.fullmatch(valor):
            fail(400, "Usá la fecha en formato AAAA-MM-DD.")
        try:
            date.fromisoformat(valor)
        except ValueError:
            fail(400, "La fecha indicada no existe.")
    elif tipo == "si_no":
        if valor not in ("si", "no"):
            fail(400, "Elegí una respuesta afirmativa o negativa.")
    else:
        fail(400, "Tipo de campo desconocido.")
    return valor


def validar_respuestas(campos, respuestas):
    tipos = {campo["clave"]: campo["tipo"] for campo in campos}
    if not isinstance(respuestas, dict) or respuestas.keys() - tipos.keys():
        fail(400, "Las respuestas deben corresponder a los campos de esta versión.")
    return {k: validar_valor(tipos[k], valor) for k, valor in respuestas.items()}


def faltantes(campos, respuestas):
    return [
        campo["etiqueta"]
        for campo in campos
        if campo["obligatorio"] and not respuestas.get(campo["clave"])
    ]
