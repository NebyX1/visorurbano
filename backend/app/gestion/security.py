"""Sesiones opacas, segundo factor, administración y controles compartidos por GIS."""

import base64
import hashlib
import hmac
import re
import secrets
import time
from datetime import timedelta

import pyotp
from cryptography.fernet import Fernet
from flask import Blueprint, current_app, g, has_request_context, jsonify, request
from sqlalchemy.dialects.postgresql import JSONB, insert
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import db
from app.errors import fail

from .models import Area, Auditoria, DesafioAdmin, Intentos, Sesion, Usuario, ahora

bp = Blueprint("gestion", __name__)
COOKIE = "vu_id"
ROLES = {
    "solicitante",
    "ventanilla",
    "revisor",
    "director",
    "admin",
    "capas",
    "normativa",
}
INTERNOS = {"ventanilla", "revisor", "director"}
VACIA = generate_password_hash(secrets.token_hex(24))


def cuerpo():
    data = request.get_json()
    if not isinstance(data, dict):
        fail(400, "Se espera un objeto JSON.")
    return data


def texto(data, campo, limite=200, obligatorio=True):
    valor = data.get(campo, "")
    if (
        not isinstance(valor, str)
        or len(valor) > limite
        or "\x00" in valor
        or (obligatorio and not valor.strip())
    ):
        fail(400, f"Revisá el campo {campo} (máximo {limite} caracteres).")
    return valor.strip()


def entero(valor):
    if type(valor) is not int or not 1 <= valor <= 2147483647:
        fail(400, "Identificador fuera de rango.")
    return valor


def correo(email):
    if (
        not isinstance(email, str)
        or len(email) > 254
        or not re.fullmatch(r"[^@\s\x00]+@[^@\s\x00]+\.[^@\s\x00]+", email)
    ):
        fail(400, "Ingresá un correo válido.")
    return email.lower()


def password_valida(valor):
    return (
        isinstance(valor, str) and 12 <= len(valor) <= 256 and len(valor.strip()) >= 12
    )


def huella(token):
    return hashlib.sha256(token.encode()).hexdigest()


def otp_cipher():
    key = hmac.digest(
        str(current_app.config["SECRET_KEY"]).encode(), b"TOTP v1", "sha256"
    )
    return Fernet(base64.urlsafe_b64encode(key))


def audit(accion, objeto, motivo="", cambios=None):
    actor = getattr(g, "usuario", None) if has_request_context() else None
    db.session.add(
        Auditoria(
            usuario_id=actor.id if actor else None,
            roles=actor.roles if actor else [],
            area=actor.area if actor else "",
            accion=accion,
            objeto=objeto,
            motivo=motivo,
            solicitud=getattr(g, "solicitud", None) or secrets.token_hex(16),
            cambios=cambios or {},
        )
    )


def require(rol=None):
    actor = getattr(g, "usuario", None)
    if actor is None:
        fail(404, "Recurso no encontrado")
    if rol and rol not in actor.roles and "admin" not in actor.roles:
        fail(403, "Tu perfil no permite esta operación.")
    return actor


def csrf(token):
    return hmac.new(
        str(current_app.config["SECRET_KEY"]).encode(),
        ("csrf:" + token).encode(),
        "sha256",
    ).hexdigest()


# Solo consultas del visor y acceso de ciudadanos. El resto es privado por defecto.
PUBLICOS = {
    "geo.capas",
    "geo.descriptor",
    "geo.elementos",
    "geo.tesela",
    "geo.buscar",
    "geo.contorno",
    "geo.detalle",
    "informes.ficha_pdf",
    "informes.requisitos_pdf",
    "informes.verificar",
    "gestion.listar",
    "gestion.verificar",
    "gestion.sesion",
    "gestion.login",
    "gestion.registrar",
    "gestion.recuperar",
}


def proteger():
    if not request.blueprint:
        return
    g.usuario = None
    g.solicitud = getattr(g, "request_id", None) or secrets.token_hex(16)
    token = request.cookies.get(COOKIE, "")
    if token and len(token) < 100:
        sesion = db.session.get(Sesion, huella(token))
        if sesion and not sesion.recuperar and sesion.vence > ahora():
            actor = db.session.get(Usuario, sesion.usuario_id)
            if actor and actor.activo:
                g.usuario = actor
    if request.blueprint == "admin":
        if request.endpoint != "admin.login" and (
            not g.usuario or "admin" not in g.usuario.roles
        ):
            fail(404, "Recurso no encontrado")
        return
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        if request.endpoint not in PUBLICOS:
            require()
        return
    if request.endpoint in {"gestion.login", "gestion.registrar", "gestion.recuperar"}:
        if not request.is_json or (
            request.headers.get("Sec-Fetch-Site") == "cross-site"
            and not request.headers.get("Origin")
        ):
            fail(403, "Se requiere una petición JSON de un origen permitido.")
        return
    require()
    if not hmac.compare_digest(
        request.headers.get("X-CSRF-Token", "").encode(), csrf(token).encode()
    ):
        fail(403, "Sesión inválida. Volvé a ingresar.")


def limitar(identificador):
    # Una fila por cuenta e IP, compartida entre procesos y acotada en tiempo.
    ventana = int(time.time()) // 600
    bloqueado = False
    for clave, tope in [
        ("ip:" + str(request.remote_addr), 100),
        ("cuenta:" + identificador, 10),
    ]:
        stmt = insert(Intentos).values(clave=huella(clave), ventana=ventana, cantidad=1)
        cantidad = db.session.scalar(
            stmt.on_conflict_do_update(
                index_elements=["clave"],
                set_={
                    "ventana": ventana,
                    "cantidad": db.case(
                        (Intentos.ventana == ventana, Intentos.cantidad + 1), else_=1
                    ),
                },
            ).returning(Intentos.cantidad)
        )
        bloqueado |= cantidad > tope
    db.session.commit()
    if bloqueado:
        fail(429, "Demasiados intentos. Volvé a probar en unos minutos.")


def iniciar(usuario, resp=None):
    token = secrets.token_urlsafe(32)
    db.session.add(
        Sesion(
            huella=huella(token),
            usuario_id=usuario.id,
            vence=ahora() + timedelta(hours=2),
        )
    )
    if request.cookies.get(COOKIE):
        Sesion.query.filter_by(huella=huella(request.cookies[COOKIE])).delete()
    g.usuario = usuario
    audit("inicio_sesion", f"usuario:{usuario.id}")
    db.session.commit()
    if resp is None:
        resp = jsonify(usuario=usuario.publico(), csrf=csrf(token))
    resp.set_cookie(
        COOKIE,
        token,
        max_age=7200,
        httponly=True,
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        path="/",
    )
    # Retirar la cookie heredada al compartir la sesión entre /admin y /api.
    resp.delete_cookie(COOKIE, path="/api")
    return resp


@bp.get("/sesion")
def sesion():
    if g.usuario is None:
        return dict(usuario=None, csrf="")
    return dict(usuario=g.usuario.publico(), csrf=csrf(request.cookies[COOKIE]))


@bp.post("/sesion")
def login():
    data = cuerpo()
    email = correo(data.get("email"))
    limitar(email)
    usuario = Usuario.query.filter_by(email=email).with_for_update().first()
    password = data.get("password")
    correcta = (
        isinstance(password, str)
        and len(password) <= 256
        and check_password_hash(usuario.password_hash if usuario else VACIA, password)
    )
    if not correcta or not usuario or not usuario.activo or "admin" in usuario.roles:
        fail(401, "Correo, contraseña o código incorrectos.")
    comprobar_otp(usuario, data.get("otp", ""), 401)
    return iniciar(usuario)


def comprobar_otp(usuario, codigo, estado):
    if set(usuario.roles) - {"solicitante"} or usuario.secreto_otp:
        paso = int(time.time()) // 30
        if (
            not usuario.secreto_otp
            or not isinstance(codigo, str)
            or not re.fullmatch("[0-9]{6}", codigo)
        ):
            fail(estado, "Ingresá el código de seis dígitos de tu aplicación.")
        otp = pyotp.TOTP(otp_cipher().decrypt(usuario.secreto_otp).decode())
        paso_valido = next(
            (
                p
                for p in (paso, paso - 1)
                if p > (usuario.ultimo_otp or 0) and otp.verify(codigo, for_time=p * 30)
            ),
            None,
        )
        if paso_valido is None:
            fail(estado, "Código inválido o ya utilizado.")
        usuario.ultimo_otp = paso_valido


@bp.get("/perfil")
def perfil():
    usuario = require()
    return {**usuario.publico(), "segundo_factor": bool(usuario.secreto_otp)}


@bp.post("/perfil/contrasena")
def cambiar_clave():
    usuario = require()
    data = cuerpo()
    actual, nueva = data.get("actual"), data.get("nueva")
    if not password_valida(nueva) or actual == nueva:
        fail(400, "Elegí otra contraseña de entre 12 y 256 caracteres.")
    limitar(usuario.email)
    usuario = (
        Usuario.query.filter_by(id=usuario.id, activo=True)
        .with_for_update()
        .populate_existing()
        .first()
    )
    sesion = db.session.get(
        Sesion, huella(request.cookies[COOKIE]), populate_existing=True
    )
    if not usuario or not sesion or sesion.vence <= ahora():
        fail(404, "Recurso no encontrado")
    if (
        not isinstance(actual, str)
        or len(actual) > 256
        or not check_password_hash(usuario.password_hash, actual)
    ):
        fail(403, "La contraseña actual no es correcta.")
    if usuario.secreto_otp or "admin" not in usuario.roles:
        comprobar_otp(usuario, data.get("otp", ""), 403)
    usuario.password_hash = generate_password_hash(nueva)
    Sesion.query.filter_by(usuario_id=usuario.id).delete()
    DesafioAdmin.query.filter_by(usuario_id=usuario.id).delete()
    audit("cambiar_contrasena", f"usuario:{usuario.id}")
    db.session.commit()
    resp = jsonify(ok=True, csrf="")
    resp.delete_cookie(COOKIE, path="/api")
    resp.delete_cookie(COOKIE, path="/")
    return resp


@bp.delete("/sesion")
def logout():
    actor = require()
    Sesion.query.filter_by(huella=huella(request.cookies[COOKIE])).delete()
    audit("cierre_sesion", f"usuario:{actor.id}")
    db.session.commit()
    resp = jsonify(ok=True)
    resp.delete_cookie(COOKIE, path="/api")
    resp.delete_cookie(COOKIE, path="/")
    return resp


@bp.post("/registro")
def registrar():
    data = cuerpo()
    email = correo(data.get("email"))
    limitar(email)
    if not password_valida(data.get("password")):
        fail(400, "La contraseña debe tener entre 12 y 256 caracteres.")
    nombre = texto(data, "nombre", 120)
    uid = db.session.scalar(
        insert(Usuario)
        .values(
            email=email,
            nombre=nombre,
            password_hash=generate_password_hash(data["password"]),
            roles=["solicitante"],
        )
        .on_conflict_do_nothing(index_elements=["email"])
        .returning(Usuario.id)
    )
    if not uid:
        fail(409, "No fue posible registrar este correo.")
    return iniciar(db.session.get(Usuario, uid)), 201


@bp.post("/recuperar")
def recuperar():
    data = cuerpo()
    digest = huella(texto(data, "token", 100))
    limitar(digest)
    if not password_valida(data.get("password")):
        fail(400, "La contraseña debe tener entre 12 y 256 caracteres.")
    token = (
        Sesion.query.filter_by(huella=digest, recuperar=True).with_for_update().first()
    )
    if not token or token.vence <= ahora():
        fail(400, "Código de recuperación inválido o vencido.")
    usuario = db.session.get(Usuario, token.usuario_id)
    usuario.password_hash = generate_password_hash(data["password"])
    Sesion.query.filter_by(usuario_id=usuario.id).delete()
    DesafioAdmin.query.filter_by(usuario_id=usuario.id).delete()
    audit("recuperar", f"usuario:{usuario.id}")
    db.session.commit()
    return {"ok": True}


@bp.get("/usuarios")
def usuarios():
    require("admin")
    rol = texto(request.args, "rol", 50, False)
    consulta = Usuario.query
    if rol:
        if rol not in ROLES:
            fail(400, "Rol desconocido.")
        consulta = consulta.filter(db.cast(Usuario.roles, JSONB).contains([rol]))
    return [u.publico() for u in consulta.order_by(Usuario.id)]


@bp.get("/roles")
def roles():
    require("admin")
    return sorted(ROLES)


@bp.get("/usuarios/<int:uid>")
def consultar_usuario(uid):
    require("admin")
    usuario = db.session.get(Usuario, entero(uid))
    if not usuario:
        fail(404, "No se encontró la cuenta.")
    audit("consultar_usuario", f"usuario:{uid}")
    db.session.commit()
    return usuario.publico()


@bp.patch("/usuarios/<int:uid>")
def cambiar_usuario(uid):
    admin = require("admin")
    if admin.id == uid:
        fail(403, "Otra cuenta administradora debe cambiar tu perfil.")
    data = cuerpo()
    roles = data.get("roles")
    if {"username", "is_superuser"} & data.keys():
        fail(403, "Las cuentas administrativas se gestionan desde la consola.")
    if (
        not isinstance(roles, list)
        or not roles
        or any(not isinstance(r, str) or r not in ROLES for r in roles)
        or type(data.get("activo")) is not bool
    ):
        fail(400, "Roles o estado inválidos.")
    usuario = Usuario.query.filter_by(id=entero(uid)).with_for_update().first()
    if not usuario:
        fail(404, "No se encontró la cuenta.")
    if "admin" in roles or "admin" in usuario.roles or usuario.is_superuser:
        fail(403, "Las cuentas administrativas se gestionan desde la consola.")
    if not usuario.secreto_otp and set(roles) - {"solicitante"}:
        fail(
            409, "Configurá el segundo factor interno por CLI antes de asignar el rol."
        )
    area = texto(data, "area", 100, False)
    if (area or set(roles) & INTERNOS) and not Area.query.filter_by(
        nombre=area, activa=True
    ).first():
        fail(400, "Indicá un área habilitada.")
    cambios = {
        "antes": [usuario.roles, usuario.area, usuario.localidad, usuario.activo]
    }
    if "nombre" in data:
        nombre = texto(data, "nombre", 120)
        cambios["nombre_modificado"] = usuario.nombre != nombre
        usuario.nombre = nombre
    usuario.roles = sorted(set(roles))
    usuario.area = area
    usuario.localidad = texto(data, "localidad", 120, False)
    usuario.activo = data["activo"]
    cambios["despues"] = [
        usuario.roles,
        usuario.area,
        usuario.localidad,
        usuario.activo,
    ]
    Sesion.query.filter_by(usuario_id=uid).delete()
    audit("editar_usuario", f"usuario:{uid}", texto(data, "motivo", 500), cambios)
    db.session.commit()
    return usuario.publico()


@bp.get("/auditoria")
def auditoria():
    if not require("admin").is_superuser:
        fail(403, "Se requiere un superadministrador.")
    return [
        dict(
            id=a.id,
            usuario_id=a.usuario_id,
            roles=a.roles,
            area=a.area,
            fecha=a.fecha.isoformat(),
            accion=a.accion,
            objeto=a.objeto,
            motivo=a.motivo,
            solicitud=a.solicitud,
            cambios=a.cambios,
        )
        for a in Auditoria.query.order_by(Auditoria.id.desc()).limit(200)
    ]
