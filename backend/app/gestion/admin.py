"""Ingreso de administración. El segundo paso usa la misma URL pública."""

import hmac
import secrets
import smtplib
from datetime import timedelta
from email.message import EmailMessage

from flask import Blueprint, current_app, g, redirect, render_template, request, session
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash

from app.db import db
from app.errors import fail

from .commands import enviar_correo
from .models import DesafioAdmin, Usuario, ahora
from .security import COOKIE, VACIA, comprobar_otp, csrf, huella, iniciar, limitar
from .security import logout as salir

admin = Blueprint("admin", __name__)


@admin.after_request
def privado(resp):
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; "
        "frame-ancestors 'none'; base-uri 'none'"
    )
    return resp


def formulario(error="", status=200):
    session["csrf"] = secrets.token_urlsafe(32)
    if "paso" not in session:
        session["suma"] = [secrets.randbelow(9) + 1, secrets.randbelow(9) + 1]
    return render_template("admin/login.html", error=error), status


def firma(token, codigo):
    return hmac.digest(
        current_app.secret_key.encode(), f"admin:{token}:{codigo}".encode(), "sha256"
    ).hex()


def primer_paso():
    correo = request.form.get("email", "").strip().lower()
    limitar("admin:" + correo[:254])
    suma = session.pop("suma", None)
    if not suma or str(sum(suma)) != request.form.get("captcha"):
        return formulario("Revisá el resultado de la suma.", 400)
    usuario = (
        Usuario.query.filter_by(email=correo).first()
        if len(correo) <= 254 and "\0" not in correo
        else None
    )
    clave = request.form.get("password", "")
    valida = len(clave) <= 256 and check_password_hash(
        usuario.password_hash if usuario else VACIA, clave
    )
    if not valida or not usuario or not usuario.activo or "admin" not in usuario.roles:
        return formulario("No pudimos validar los datos de acceso.", 401)

    token = secrets.token_urlsafe(32)
    codigo = None
    if not usuario.secreto_otp:
        codigo = f"{secrets.randbelow(1000000):06d}"
        mensaje = EmailMessage()
        mensaje["From"] = current_app.config["SMTP_FROM"]
        mensaje["To"] = usuario.email
        mensaje["Subject"] = "Visor Urbano Lavalleja · Código de acceso"
        mensaje.set_content(
            f"Tu código es {codigo}. Vence en cinco minutos. No lo compartas."
        )
        try:
            enviar_correo(mensaje)
        except (OSError, smtplib.SMTPException, ValueError):
            return formulario(
                "No se pudo enviar el código. Revisá el correo del servicio.", 503
            )
    DesafioAdmin.query.filter_by(usuario_id=usuario.id).delete()
    db.session.add(
        DesafioAdmin(
            huella=huella(token),
            usuario_id=usuario.id,
            vence=ahora() + timedelta(minutes=5),
            codigo=firma(token, codigo) if codigo else None,
        )
    )
    db.session.commit()
    session.clear()
    session.update(paso=token, correo=bool(codigo))
    return redirect("/admin/login", code=303)


def segundo_paso():
    token = session["paso"]
    limitar("codigo-admin:" + huella(token))
    reto = DesafioAdmin.query.filter_by(huella=huella(token)).with_for_update().first()
    usuario = (
        db.session.get(Usuario, reto.usuario_id, with_for_update=True) if reto else None
    )
    if (
        not reto
        or reto.vence <= ahora()
        or not usuario
        or not usuario.activo
        or "admin" not in usuario.roles
    ):
        session.clear()
        return formulario("El código venció. Volvé a ingresar.", 401)
    codigo = request.form.get("code", "")
    if reto.codigo is not None:
        valido = len(codigo) == 6 and hmac.compare_digest(
            reto.codigo, firma(token, codigo)
        )
    else:
        try:
            comprobar_otp(usuario, codigo, 401)
            valido = True
        except HTTPException:
            valido = False
    if not valido:
        return formulario("Código inválido o ya utilizado.", 401)
    db.session.delete(reto)
    session.clear()
    return iniciar(usuario, redirect("/admin/dashboard", code=303))


@admin.route("/login", methods=["GET", "POST"])
def login():
    if g.usuario and "admin" in g.usuario.roles:
        return redirect("/admin/dashboard")
    if request.method == "GET":
        return formulario()
    if not session.get("csrf") or not hmac.compare_digest(
        request.form.get("csrf_token", "").encode(), session.pop("csrf").encode()
    ):
        session.clear()
        return formulario("La página venció. Volvé a ingresar.", 403)
    if request.form.get("cancelar"):
        session.clear()
        return redirect("/admin/login", code=303)
    return segundo_paso() if "paso" in session else primer_paso()


@admin.get("")
@admin.get("/")
def inicio():
    return redirect("/admin/dashboard")


@admin.get("/dashboard")
def dashboard():
    # Nginx entrega el mismo cliente de gestión únicamente después del control en Flask.
    if request.headers.get("X-Visor-Frontend") == "1":
        return "", 200, {"X-Accel-Redirect": "/__panel"}
    return redirect(current_app.config["SITE_URL"] + "/?gestion=1")


@admin.post("/logout")
def logout():
    if not hmac.compare_digest(
        request.headers.get("X-CSRF-Token", "").encode(),
        csrf(request.cookies[COOKIE]).encode(),
    ):
        fail(403, "Sesión inválida.")
    response = salir()
    response.status_code = 303
    response.headers["Location"] = "/admin/login"
    return response
