"""Catálogo versionado: una solicitud no cambia de reglas cuando se publica otra edición."""

import uuid
from datetime import date, timedelta, timezone
from decimal import Decimal, InvalidOperation

from flask import current_app

from app.db import db
from app.errors import fail

from .campos import validar_campos
from .models import Area, Tramite, Usuario, ahora
from .security import INTERNOS, audit, bp, cuerpo, entero, require, texto

URUGUAY = timezone(timedelta(hours=-3))

# Equivalencias provisionales. Los nombres, pasos y requisitos son de prueba.
DEMO = [
    ("Consulta de viabilidad", "Consulta de requisitos y compatibilidad", []),
    ("Habilitación comercial", "Licencia de giro", ["Descripción de actividad"]),
    ("Permiso de construcción", "Licencia de construcción", ["Plano de ensayo"]),
    ("Renovación de habilitación", "Refrendo de licencia", ["Antecedente de ensayo"]),
]
PASOS = ["Presentación", "Recepción", "Revisión", "Resolución", "Emisión"]


def seed():
    if not (current_app.config["DEMO"] or current_app.testing):
        raise RuntimeError("No se admite el catálogo de ensayo en producción.")
    for area in ("Urbanismo", "Obras"):
        if not db.session.get(Area, area):
            db.session.add(Area(nombre=area))
    db.session.flush()
    for i, (nombre, origen, requisitos) in enumerate(DEMO, 1):
        serie = f"ensayo-{i}"
        if not Tramite.query.filter_by(serie=serie).first():
            db.session.add(
                Tramite(
                    serie=serie,
                    version=1,
                    origen=origen,
                    nombre=nombre,
                    area="Urbanismo",
                    requisitos=requisitos,
                    pasos=PASOS,
                    activo=True,
                )
            )
    db.session.commit()


def vigentes():
    hoy = ahora().astimezone(URUGUAY).date()
    q = Tramite.query.join(Area).filter(
        Area.activa.is_(True),
        Tramite.actual.is_(True),
        Tramite.activo.is_(True),
        db.or_(Tramite.desde.is_(None), Tramite.desde <= hoy),
        db.or_(Tramite.hasta.is_(None), Tramite.hasta >= hoy),
    )
    if not (current_app.config["DEMO"] or current_app.testing):
        q = q.filter(~Tramite.serie.startswith("ensayo-"))
    return q


@bp.get("/tramites")
def listar():
    return [t.publico() for t in vigentes().order_by(Tramite.id)]


@bp.get("/admin/tramites")
def catalogo_completo():
    require("admin")
    return [
        t.publico() for t in Tramite.query.filter_by(actual=True).order_by(Tramite.id)
    ]


def anio_dia(valor):
    if valor in (None, ""):
        return None
    try:
        return date.fromisoformat(valor)
    except (ValueError, TypeError):
        fail(400, "Fecha inválida. Usá AAAA-MM-DD.")


def validar_lista(data, nombre, defecto):
    lista = data.get(nombre, defecto)
    if (
        not isinstance(lista, list)
        or len(lista) > 40
        or any(
            not isinstance(t, str)
            or not t.strip()
            or len(t) > 150
            or "\x00" in t
            or t.strip() == "Anexo"
            for t in lista
        )
    ):
        fail(400, f"Revisá {nombre}.")
    lista = [t.strip() for t in lista]
    if len({t.casefold() for t in lista}) != len(lista):
        fail(400, f"Hay valores repetidos en {nombre}.")
    return lista


@bp.post("/admin/tramites")
def nuevo_tramite():
    require("admin")
    data = cuerpo()
    motivo = texto(data, "motivo", 500)
    serie, version = str(uuid.uuid4()), 1
    previo = None
    if data.get("id") is not None:
        previo = (
            Tramite.query.filter_by(id=entero(data["id"]), actual=True)
            .with_for_update()
            .first()
        )
        if not previo:
            fail(409, "La versión ya cambió. Actualizá el catálogo.")
        previo.actual = False
        serie, version = previo.serie, previo.version + 1
    activa = data.get("activo")
    plazo = data.get("plazo_dias")
    if type(activa) is not bool or (
        plazo is not None and (type(plazo) is not int or not 1 <= plazo <= 3650)
    ):
        fail(400, "Indicá estado y, si corresponde, plazo de 1 a 3650 días.")
    costo = data.get("costo_uyu")
    if costo is not None:
        try:
            costo = Decimal(str(costo))
            if (
                not costo.is_finite()
                or not (0 <= costo < 10**10)
                or costo.quantize(Decimal("0.01")) != costo
            ):
                raise InvalidOperation()
        except InvalidOperation:
            fail(400, "Costo en UYU inválido.")
    desde = anio_dia(data.get("desde"))
    hasta = anio_dia(data.get("hasta"))
    if desde and hasta and hasta < desde:
        fail(400, "Revisá la vigencia.")
    area = texto(data, "area", 100)
    if not Area.query.filter_by(nombre=area, activa=True).first():
        fail(400, "Primero habilitá el área.")
    requisitos = validar_lista(data, "requisitos", previo.requisitos if previo else [])
    campos = validar_campos(
        data.get("campos", previo.campos if previo else []), requisitos
    )
    tramite = Tramite(
        serie=serie,
        version=version,
        nombre=texto(data, "nombre", 150),
        origen=texto(data, "origen", 150),
        area=area,
        requisitos=requisitos,
        campos=campos,
        pasos=validar_lista(data, "pasos", previo.pasos if previo else PASOS),
        activo=activa,
        plazo_dias=plazo,
        costo_uyu=costo,
        desde=desde,
        hasta=hasta,
    )
    db.session.add(tramite)
    db.session.flush()
    audit(
        "publicar_tramite",
        f"tramite:{tramite.id}",
        motivo,
        {"antes": previo.publico() if previo else None, "despues": tramite.publico()},
    )
    db.session.commit()
    return tramite.publico(), 201


@bp.get("/areas")
def areas():
    actor = require()
    if not set(actor.roles) & (INTERNOS | {"admin"}):
        fail(403, "Sin permiso para consultar áreas.")
    return [
        dict(nombre=a.nombre, activa=a.activa) for a in Area.query.order_by(Area.nombre)
    ]


@bp.post("/areas")
def guardar_area():
    require("admin")
    data = cuerpo()
    nombre = texto(data, "nombre", 100)
    activa = data.get("activa")
    if type(activa) is not bool:
        fail(400, "Indicá si el área debe estar activa.")
    area = db.session.get(Area, nombre)
    if not area:
        area = Area(nombre=nombre)
        db.session.add(area)
    area.activa = activa
    audit(
        "editar_area", f"area:{nombre}", texto(data, "motivo", 500), {"activa": activa}
    )
    db.session.commit()
    return dict(nombre=nombre, activa=activa)


@bp.get("/equipos")
def equipo():
    actor = require()
    if not set(actor.roles) & {"director", "ventanilla", "admin"}:
        fail(403, "Sin permiso para consultar equipos.")
    q = Usuario.query.filter_by(activo=True)
    if "admin" not in actor.roles:
        q = q.filter_by(area=actor.area)
        if actor.localidad:
            q = q.filter(Usuario.localidad.in_(["", actor.localidad]))
    return [
        dict(id=u.id, nombre=u.nombre, area=u.area)
        for u in q.order_by(Usuario.id)
        if "revisor" in u.roles
    ]
