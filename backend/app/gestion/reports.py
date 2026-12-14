"""Una sola consulta de alcance para bandeja, conteos y exportaciones."""

import csv
import re
from datetime import datetime, time
from io import BytesIO, StringIO

from flask import request, send_file
from openpyxl import Workbook
from sqlalchemy import func

from app.db import db
from app.errors import fail

from .catalog import URUGUAY, anio_dia
from .models import Evento, Expediente, Tramite, ahora
from .security import audit, bp, entero, require, texto
from .workflow import EN_CURSO, resumen, visibles

LIMITE = 5000
CANALES = {"web": "web", "ventanilla": "ventanilla", "presencial": "ventanilla"}
CON_RESULTADO = ("emitido", "cerrado")


def mes_emision():
    return func.to_char(func.timezone("America/Montevideo", Evento.fecha), "YYYY-MM")


def numero_arg(clave, defecto=None):
    valor = request.args.get(clave)
    if not valor:
        return defecto
    if not valor.isascii() or not valor.isdigit() or len(valor) > 10:
        fail(400, f"Revisá el filtro {clave}.")
    return entero(int(valor))


def filtros(u, interna=False):
    args = request.args
    q = visibles(u, interna)
    buscar = texto(args, "q", 100, False)
    if buscar:
        q = q.filter(
            db.or_(
                Expediente.numero.icontains(buscar, autoescape=True),
                Expediente.padron.icontains(buscar, autoescape=True),
            )
        )
    # La bandeja, el reporte y las dos descargas comparten este alcance.
    if "canal" in args:
        canal = args["canal"]
        if len(args.getlist("canal")) != 1 or canal not in CANALES:
            fail(400, "Elegí un único canal, en línea o presencial.")
        q = q.filter(Expediente.canal == CANALES[canal])
    if "emitidos" in args:
        if len(args.getlist("emitidos")) != 1 or args["emitidos"] not in ("0", "1"):
            fail(400, "El filtro de emisiones admite un único valor 0 o 1.")
        if args["emitidos"] == "1":
            q = q.filter(Expediente.estado.in_(CON_RESULTADO))
    for clave in ("estado", "area", "localidad"):
        dato = texto(args, clave, 120, False)
        if dato:
            if clave == "localidad" and dato == "__rural__":
                dato = ""
            q = q.filter(getattr(Expediente, clave) == dato)
    if args.get("estado") == "pendientes":
        # El estado especial se ofrece también mediante pendientes=1.
        fail(400, "Para consultar pendientes usá pendientes=1.")
    if args.get("pendientes") == "1":
        q = q.filter(Expediente.estado.in_(EN_CURSO.split()))
    if args.get("vencidos") == "1":
        q = q.filter(
            Expediente.vence <= ahora(), Expediente.estado.in_(EN_CURSO.split())
        )
    if tipo := numero_arg("tipo"):
        q = q.filter(Expediente.tramite_id == tipo)
    if asignado := numero_arg("asignado"):
        q = q.filter(Expediente.asignado_id == asignado)
    if mes := texto(args, "mes_emision", 7, False):
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", mes):
            fail(400, "Revisá el mes de emisión (AAAA-MM).")
        q = q.filter(
            Expediente.id.in_(
                db.select(Evento.expediente_id).where(
                    Evento.accion == "emitir", mes_emision() == mes
                )
            )
        )
    desde = anio_dia(args.get("desde"))
    hasta = anio_dia(args.get("hasta"))
    if desde and hasta and hasta < desde:
        fail(400, "Período inválido.")
    if desde:
        q = q.filter(
            Expediente.fecha >= datetime.combine(desde, time.min, tzinfo=URUGUAY)
        )
    if hasta:
        q = q.filter(
            Expediente.fecha <= datetime.combine(hasta, time.max, tzinfo=URUGUAY)
        )
    return q


@bp.get("/expedientes")
def bandeja():
    u = require()
    pagina = numero_arg("pagina", 1)
    q = filtros(u)
    filas = q.order_by(Expediente.id.desc()).limit(20).offset(20 * (pagina - 1)).all()
    return dict(items=[resumen(u, e) for e in filas], total=q.count(), pagina=pagina)


def autorizado():
    u = require()
    if not set(u.roles) & {"admin", "director"}:
        fail(403, "No tenés permiso de reportes.")
    return filtros(u, True)


def agrupar(q, campo):
    return {
        str(k if k is not None else "Sin asignar"): v
        for k, v in q.with_entities(campo, func.count()).group_by(campo)
    }


@bp.get("/reportes")
def reportes():
    q = autorizado()
    mes = mes_emision().label("mes")
    emisiones = (
        q.join(Evento, Evento.expediente_id == Expediente.id)
        .filter(Evento.accion == "emitir")
        .with_entities(mes, Expediente.localidad, func.count())
        .group_by(mes, Expediente.localidad)
        .order_by(mes.desc(), Expediente.localidad)
    )
    cambios = Evento.query.filter(
        Evento.expediente_id.in_(q.with_entities(Expediente.id).statement),
        Evento.accion.in_(
            ("crear", "presentar", "revisar", "emitir", "aprobar", "rechazar")
        ),
    )
    return dict(
        total=q.count(),
        canales={"web": 0, "ventanilla": 0, **agrupar(q, Expediente.canal)},
        emisiones_mensuales=[
            dict(mes=periodo, localidad=lugar, cantidad=n)
            for periodo, lugar, n in emisiones
        ],
        estados=agrupar(q, Expediente.estado),
        equipo=agrupar(q, Expediente.asignado_id),
        tipos=agrupar(q.join(Tramite), Tramite.nombre),
        localidades=agrupar(q, Expediente.localidad),
        hitos=agrupar(cambios, Evento.accion),
        emitidos_por_localidad=agrupar(
            q.filter(Expediente.estado.in_(CON_RESULTADO)),
            Expediente.localidad,
        ),
    )


def seguro(valor):
    s = str(valor or "")
    if s.startswith(("\t", "\r", "\n")) or s.lstrip().startswith(
        ("=", "+", "-", "@", "＝", "＋", "－", "＠")
    ):
        return "'" + s
    return s


@bp.get("/reportes.csv")
@bp.get("/reportes.xlsx")
def exportar():
    q = autorizado()
    # No materializar fichas, anexos ni requisitos en una exportación tabular.
    filas = (
        q.join(Tramite)
        .with_entities(
            Expediente.numero,
            Expediente.fecha,
            Expediente.padron,
            Expediente.localidad,
            Expediente.area,
            Tramite.nombre,
            Expediente.canal,
            Expediente.estado,
        )
        .order_by(Expediente.id)
        .limit(LIMITE + 1)
        .all()
    )
    if len(filas) > LIMITE:
        fail(422, f"Acotá la consulta a {LIMITE} expedientes.")
    salida = [
        [
            "Expediente",
            "Creación UY",
            "Padrón",
            "Localidad",
            "Área",
            "Trámite",
            "Canal",
            "Estado",
        ]
    ]
    for e in filas:
        salida.append(
            [
                seguro(v)
                for v in (
                    e.numero,
                    e.fecha.astimezone(URUGUAY).isoformat(),
                    e.padron,
                    e.localidad,
                    e.area,
                    e.nombre,
                    e.canal,
                    e.estado,
                )
            ]
        )
    formato = "csv" if request.path.endswith(".csv") else "xlsx"
    if formato == "csv":
        tabular = StringIO(newline="")
        csv.writer(tabular, delimiter=";", quoting=csv.QUOTE_ALL).writerows(salida)
        stream = BytesIO(tabular.getvalue().encode("utf-8-sig"))
        mime = "text/csv"
    else:
        stream = BytesIO()
        wb = Workbook(write_only=True)
        ws = wb.create_sheet("Expedientes")
        for fila in salida:
            ws.append(fila)
        wb.save(stream)
        stream.seek(0)
        mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    audit("exportar", f"reportes:{formato}", cambios={"filas": len(filas)})
    db.session.commit()
    resp = send_file(
        stream,
        mimetype=mime,
        as_attachment=True,
        download_name=f"expedientes.{formato}",
    )
    resp.headers["Cache-Control"] = "private, no-store"
    return resp
