"""Transiciones autorizadas. Un solo bloqueo por expediente hasta confirmar los efectos."""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.orm import joinedload

from app.db import db
from app.errors import fail

from .campos import faltantes, validar_respuestas
from .catalog import URUGUAY, vigentes
from .models import (
    Adjunto,
    Area,
    Aviso,
    Documento,
    Evento,
    Expediente,
    Tramite,
    Usuario,
    ahora,
)
from .security import audit, bp, correo, cuerpo, entero, require, texto


@dataclass(frozen=True)
class Paso:
    origen: str
    permiso: str
    destino: str = ""
    fundamentar: bool = True
    interno: bool = False


EN_CURSO = "presentado recibido en_revision observado elevado"

# Las cuatro variantes de ensayo comparten este circuito. No se lee código de la base.
GRAFO = {
    "presentar": Paso("borrador", "ingreso", "presentado", False),
    "recibir": Paso("presentado", "mesa", "recibido", False),
    "derivar": Paso("recibido", "mesa"),
    "asignar": Paso("recibido en_revision observado", "mesa", interno=True),
    "revisar": Paso("recibido", "revisor", "en_revision", False),
    "observar": Paso("en_revision", "revisor", "observado"),
    "subsanar": Paso("observado", "ingreso", "en_revision"),
    "elevar": Paso("en_revision", "revisor", "elevado", interno=True),
    "devolver": Paso("elevado", "director", "en_revision", interno=True),
    "aprobar": Paso("elevado", "director", "aprobado"),
    "rechazar": Paso("elevado", "director", "rechazado"),
    "emitir": Paso("aprobado rechazado", "director", "emitido", False),
    "cerrar": Paso("emitido", "director", "cerrado", False),
    "desistir": Paso(EN_CURSO, "titular", "desistido"),
    "vencer": Paso(EN_CURSO, "director", "vencido"),
    "reabrir": Paso("desistido vencido", "director", "recibido"),
    "nota": Paso(EN_CURSO, "equipo", interno=True),
}


def en_oficina(u, e):
    return u.area == e.area and (not u.localidad or u.localidad == e.localidad)


def ingreso(u, e):
    if e.titular_id == u.id:
        return "solicitante" in u.roles
    return e.funcionario_id == u.id and "ventanilla" in u.roles and en_oficina(u, e)


def permisos(u, e):
    if e.titular_id == u.id:
        return {"titular", "ingreso"} if "solicitante" in u.roles else set()
    roles = set()
    if ingreso(u, e):
        roles.add("ingreso")
    if en_oficina(u, e):
        if "ventanilla" in u.roles or "director" in u.roles:
            roles.add("mesa")
        if "director" in u.roles and u.id not in (e.funcionario_id, e.asignado_id):
            roles.update(("director", "equipo"))
        if "revisor" in u.roles and (
            e.asignado_id == u.id or (e.asignado_id is None and e.estado == "recibido")
        ):
            roles.update(("revisor", "equipo"))
    return roles


def acciones(u, e):
    puede = permisos(u, e)
    return [
        accion
        for accion, paso in GRAFO.items()
        if e.estado in paso.origen.split()
        and paso.permiso in puede
        and (accion != "vencer" or (e.vence and e.vence <= ahora()))
    ]


def visibles(u, solo_internos=False):
    q = Expediente.query.options(joinedload(Expediente.tramite))
    condiciones = []
    if "admin" in u.roles:
        condiciones.append(Expediente.estado != "borrador")
    if not solo_internos and "solicitante" in u.roles:
        condiciones.append(Expediente.titular_id == u.id)
    if u.area:
        oficina = [Expediente.area == u.area]
        if u.localidad:
            oficina.append(Expediente.localidad == u.localidad)
        if "director" in u.roles or "ventanilla" in u.roles:
            condiciones.append(db.and_(*oficina, Expediente.estado != "borrador"))
        if "ventanilla" in u.roles and not solo_internos:
            condiciones.append(db.and_(*oficina, Expediente.funcionario_id == u.id))
        if "revisor" in u.roles and not solo_internos:
            condiciones.append(
                db.and_(
                    *oficina,
                    db.or_(
                        Expediente.asignado_id == u.id,
                        db.and_(
                            Expediente.asignado_id.is_(None),
                            Expediente.estado == "recibido",
                        ),
                    ),
                )
            )
    return q.filter(db.or_(db.false(), *condiciones))


def buscar(u, eid, bloquear=False):
    q = visibles(u).filter(Expediente.id == entero(eid))
    if bloquear:
        q = q.with_for_update(of=Expediente).populate_existing()
    e = q.first()
    if e is None:
        fail(404, "Expediente no disponible.")
    return e


def editable(u, e):
    return ingreso(u, e) and e.estado in ("borrador", "observado")


def resumen(u, e):
    return dict(
        id=e.id,
        numero=e.numero,
        estado=e.estado,
        canal=e.canal,
        area=e.area,
        padron_id=e.padron_id,
        padron=e.padron,
        localidad=e.localidad,
        tipo=e.tramite.nombre,
        asignado_id=e.asignado_id,
        fecha=e.fecha.isoformat(),
        vence=e.vence.isoformat() if e.vence else None,
        acciones=acciones(u, e),
    )


def detalle(u, e):
    datos = resumen(u, e)
    interno = e.titular_id != u.id and (
        "equipo" in permisos(u, e) or "admin" in u.roles
    )
    eventos = Evento.query.filter_by(expediente_id=e.id)
    historial = []
    for ev in eventos.order_by(Evento.id):
        if ev.interno and not interno:
            if ev.accion not in ("elevar", "devolver"):
                continue
            motivo = ""
        else:
            motivo = ev.motivo
        renglon = dict(
            fecha=ev.fecha.isoformat(),
            accion=ev.accion,
            estado=ev.estado,
            motivo=motivo,
        )
        if interno:
            renglon.update(usuario_id=ev.usuario_id, cambios=ev.cambios)
        historial.append(renglon)
    adjuntos = Adjunto.query.filter_by(expediente_id=e.id).order_by(Adjunto.id)
    documentos = Documento.query.filter_by(expediente_id=e.id).order_by(Documento.id)
    titular = db.session.get(Usuario, e.titular_id)
    bloqueo = ""
    if not datos["acciones"]:
        bloqueo = (
            "Expediente cerrado."
            if e.estado == "cerrado"
            else "La próxima acción corresponde a otro perfil o área."
        )
    faltan = sorted(set(e.tramite.requisitos) - {a.requisito for a in adjuntos})
    if editable(u, e):
        pendientes = faltantes(e.tramite.campos, e.respuestas)
        if faltan:
            bloqueo = "Falta adjuntar " + ", ".join(faltan) + "."
        if pendientes:
            bloqueo = (bloqueo + " Completá " + ", ".join(pendientes) + ".").strip()
    return dict(
        **datos,
        tramite=e.tramite.publico(),
        version_padron=e.version_padron,
        titular=titular.nombre,
        detalle=e.detalle,
        respuestas=e.respuestas,
        representado=e.representado,
        editable=editable(u, e),
        historial=historial,
        observado=e.observado,
        version_normativa=e.ficha.get("version_normativa"),
        adjuntos=[
            dict(
                id=a.id,
                nombre=a.nombre,
                requisito=a.requisito,
                version=a.version,
                sha256=a.sha256,
                fecha=a.fecha.isoformat(),
            )
            for a in adjuntos
        ],
        documentos=[dict(id=d.id, **d.verificar()) for d in documentos],
        bloqueo=bloqueo,
    )


def registrar_evento(
    u, e, accion, motivo="", interno=False, cambios=None, avisar=False
):
    ev = Evento(
        expediente_id=e.id,
        usuario_id=u.id,
        accion=accion,
        estado=e.estado,
        motivo=motivo,
        interno=interno,
        cambios=cambios or {},
    )
    db.session.add(ev)
    audit(accion, f"expediente:{e.id}", motivo, {"estado": e.estado, **(cambios or {})})
    if avisar:
        db.session.flush()
        destino = (
            e.asignado_id
            if accion in ("asignar", "devolver", "subsanar")
            else e.titular_id
        )
        if destino:
            db.session.add(
                Aviso(
                    usuario_id=destino,
                    expediente_id=e.id,
                    evento_id=ev.id,
                    mensaje=f"{e.numero} · {e.estado.replace('_', ' ')}. Revisá el historial del expediente.",
                )
            )


@bp.post("/expedientes")
def crear():
    from app.geo import ficha_tramite

    u = require()
    data = cuerpo()
    tramite = vigentes().filter(Tramite.id == entero(data.get("tramite_id"))).first()
    if not tramite:
        fail(409, "El trámite no está habilitado o cambió de versión.")
    padron = ficha_tramite(entero(data.get("padron_id")))
    if entero(data.get("version_padron")) != padron["version"]:
        fail(409, "La ficha cambió. Volvé a consultar el padrón.")
    funcionario = None
    titular = u
    if data.get("titular_email"):
        if (
            "ventanilla" not in u.roles
            or u.area != tramite.area
            or (u.localidad and u.localidad != padron["localidad"])
        ):
            fail(403, "Sin permiso de ingreso presencial en esta oficina o localidad.")
        titular = Usuario.query.filter_by(
            email=correo(data["titular_email"]), activo=True
        ).first()
        if not titular or "solicitante" not in titular.roles or titular.id == u.id:
            fail(
                400,
                "Se requiere una cuenta solicitante activa diferente de la de ventanilla.",
            )
        funcionario = u.id
    elif "solicitante" not in u.roles:
        fail(
            403,
            "Indicá el correo de la persona solicitante para el ingreso por ventanilla.",
        )
    e = Expediente(
        tramite=tramite,
        titular_id=titular.id,
        funcionario_id=funcionario,
        area=tramite.area,
        canal="ventanilla" if funcionario else "web",
        padron_id=padron["id"],
        version_padron=padron["version"],
        padron=str(padron["numero"]),
        localidad=padron["localidad"],
        ficha=padron,
        detalle=texto(data, "detalle", 5000, False),
        respuestas=validar_respuestas(tramite.campos, data.get("respuestas", {})),
        representado=texto(data, "representado", 200, False),
    )
    db.session.add(e)
    db.session.flush()
    registrar_evento(
        u, e, "crear", cambios={"canal": e.canal, "version_padron": e.version_padron}
    )
    db.session.commit()
    return detalle(u, e), 201


@bp.get("/expedientes/<int:eid>")
def obtener(eid):
    u = require()
    e = buscar(u, eid)
    audit("consulta_interna", f"expediente:{eid}")
    db.session.commit()
    return detalle(u, e)


@bp.patch("/expedientes/<int:eid>")
def editar(eid):
    u = require()
    e = buscar(u, eid, True)
    data = cuerpo()
    if not editable(u, e):
        fail(403, "El expediente no admite edición en este estado.")
    if set(data) - {"detalle", "representado", "respuestas"}:
        fail(
            400,
            "Solo se permite modificar el detalle, las respuestas y la representación.",
        )
    nuevo = texto(data, "detalle", 5000, False) if "detalle" in data else e.detalle
    respuestas = validar_respuestas(
        e.tramite.campos, data.get("respuestas", e.respuestas)
    )
    # Omitir una clave vacía no cuenta como corrección. Nunca auditar los valores.
    cambio = any(
        respuestas.get(k, "") != e.respuestas.get(k, "")
        for k in respuestas.keys() | e.respuestas.keys()
    )
    if (nuevo != e.detalle or cambio) and e.estado == "observado" and not e.observado:
        e.corregido = True
    e.detalle = nuevo
    e.respuestas = respuestas
    if "representado" in data:
        e.representado = texto(data, "representado", 200, False)
    registrar_evento(u, e, "guardar")
    db.session.commit()
    return detalle(u, e)


def controlar_requisitos(e):
    respuestas = validar_respuestas(e.tramite.campos, e.respuestas)
    if faltantes(e.tramite.campos, respuestas):
        fail(409, "Completá todos los campos obligatorios de esta versión del trámite.")
    cargados = {a.requisito for a in Adjunto.query.filter_by(expediente_id=e.id)}
    if not e.detalle or not set(e.tramite.requisitos) <= cargados:
        fail(409, "Completá el detalle y todos los adjuntos requeridos.")


def resolver_asignacion(e, data):
    revisor = db.session.get(Usuario, entero(data.get("asignado_id")))
    if (
        not revisor
        or not revisor.activo
        or "revisor" not in revisor.roles
        or not en_oficina(revisor, e)
        or revisor.id == e.titular_id
    ):
        fail(400, "Indicá un revisor habilitado en el área y la localidad.")
    e.asignado_id = revisor.id


def transicion(e, u, accion, motivo, data):
    from .files import emitir_documento

    desde = e.estado
    antes = {
        "desde": desde,
        "area_anterior": e.area,
        "asignado_anterior": e.asignado_id,
    }
    paso = GRAFO[accion]
    if accion == "presentar":
        controlar_requisitos(e)
        if not vigentes().filter(Tramite.id == e.tramite_id).first():
            fail(
                409,
                "El trámite cambió. Comenzá un borrador con los requisitos vigentes.",
            )
        e.numero = f"VU-{ahora().astimezone(URUGUAY).year}-{e.id:07d}"
        if e.tramite.plazo_dias:
            e.vence = ahora() + timedelta(days=e.tramite.plazo_dias)
        emitir_documento(
            e,
            u,
            "Constancia de recepción",
            ["Presentación registrada", f"Canal: {e.canal}"],
        )
    elif accion == "derivar":
        destino = texto(data, "area", 100)
        if (
            destino == e.area
            or not Area.query.filter_by(nombre=destino, activa=True).first()
        ):
            fail(400, "Seleccioná otra área habilitada.")
        e.area = destino
        e.asignado_id = None
    elif accion == "asignar":
        resolver_asignacion(e, data)
    elif accion == "revisar":
        e.asignado_id = u.id
    elif accion == "observar":
        e.observado = texto(data, "requisito", 150, False) or None
        if e.observado and e.observado not in [*e.tramite.requisitos, "Anexo"]:
            fail(400, "El requisito no pertenece al trámite.")
        e.corregido = False
    elif accion == "subsanar":
        controlar_requisitos(e)
        if not e.corregido:
            fail(
                409,
                "Antes de responder, guardá una corrección o adjuntá la versión requerida.",
            )
        e.observado = None
    elif accion in ("aprobar", "rechazar"):
        from app.geo import ficha_tramite

        actual = ficha_tramite(e.padron_id)
        antes.update(
            version_inicial=e.ficha.get("version_normativa"),
            version_actual=actual.get("version_normativa"),
            padron_inicial=e.version_padron,
            padron_actual=actual["version"],
        )
        if (
            antes["version_inicial"] != antes["version_actual"]
            or antes["padron_inicial"] != antes["padron_actual"]
        ) and data.get("aceptar_cambios") is not True:
            fail(
                409,
                "El padrón o la normativa cambiaron. Revisá la ficha y confirmá los cambios para resolver.",
            )
    elif accion == "emitir":
        resolucion = (
            Evento.query.filter_by(expediente_id=e.id)
            .filter(Evento.accion.in_(("aprobar", "rechazar")))
            .one()
        )
        emitir_documento(
            e,
            u,
            "Resultado de trámite",
            [f"Decisión: {desde}", f"Fundamento: {resolucion.motivo}"],
        )
    elif accion == "reabrir":
        e.asignado_id = None
        if e.tramite.plazo_dias:
            e.vence = ahora() + timedelta(days=e.tramite.plazo_dias)
    e.estado = paso.destino or desde
    registrar_evento(
        u,
        e,
        accion,
        motivo,
        paso.interno,
        {**antes, "area": e.area, "asignado": e.asignado_id},
        avisar=accion != "nota",
    )


@bp.post("/expedientes/<int:eid>/acciones")
def actuar(eid):
    u = require()
    data = cuerpo()
    e = buscar(u, eid, True)
    accion = texto(data, "accion", 40)
    if accion not in GRAFO:
        fail(400, "Acción desconocida.")
    if accion == "presentar" and e.numero and ingreso(u, e):
        return detalle(u, e)
    if accion not in acciones(u, e):
        if e.estado not in GRAFO[accion].origen.split():
            fail(409, "La acción no corresponde al estado actual.")
        fail(403, "No podés realizar esa acción.")
    motivo = texto(data, "motivo", 2000, GRAFO[accion].fundamentar)
    transicion(e, u, accion, motivo, data)
    # Tras derivar o reasignar, el actor puede perder acceso al expediente.
    salida = (
        detalle(u, e)
        if visibles(u).filter(Expediente.id == eid).first()
        else {"id": eid, "derivado": True}
    )
    db.session.commit()
    return salida


@bp.get("/notificaciones")
def avisos():
    u = require()
    consulta = (
        Aviso.query.filter_by(usuario_id=u.id)
        .join(Expediente)
        .filter(Expediente.id.in_(visibles(u).with_entities(Expediente.id).statement))
    )
    return [
        dict(
            id=a.id,
            expediente_id=a.expediente_id,
            fecha=a.fecha.isoformat(),
            mensaje=a.mensaje,
        )
        for a in consulta.order_by(Aviso.id.desc()).limit(100)
    ]
