"""Tareas internas ejecutadas por la misma aplicación, sin colas externas."""

import os
import re
import secrets
import smtplib
import ssl
import time
from datetime import timedelta
from email.message import EmailMessage

import click
import pyotp
from flask import current_app
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash

from app.db import db

from .catalog import seed
from .files import raiz, sha
from .models import (
    Adjunto,
    Aviso,
    DesafioAdmin,
    Expediente,
    Intentos,
    Sesion,
    Usuario,
    ahora,
)
from .security import audit, correo, huella, otp_cipher, password_valida
from .workflow import visibles


def usuario_por_correo(email):
    try:
        email = correo(email.strip())
    except HTTPException as exc:
        raise click.ClickException("Correo inválido.") from exc
    return Usuario.query.filter_by(email=email).first()


def mostrar_otp(u, semilla):
    click.echo(
        f"{u.email}: {pyotp.TOTP(semilla).provisioning_uri(name=u.email, issuer_name='Visor Urbano')}"
    )


def crear_usuario(
    nombre,
    email,
    password,
    roles,
    area="",
    otp=None,
    *,
    username=None,
    is_superuser=False,
):
    if not password_valida(password):
        raise click.ClickException(
            "Ingresá una contraseña de entre 12 y 256 caracteres."
        )
    u = Usuario(
        nombre=nombre,
        username=username,
        is_superuser=is_superuser,
        email=email.lower(),
        roles=roles,
        area=area,
        password_hash=generate_password_hash(password),
        secreto_otp=otp_cipher().encrypt(otp.encode()) if otp else None,
    )
    db.session.add(u)
    db.session.flush()
    audit(
        "alta_cli",
        f"usuario:{u.id}",
        cambios={"roles": roles, "is_superuser": is_superuser},
    )
    return u


def enviar_correo(mensaje):
    cfg = current_app.config
    if not cfg["SMTP_HOST"] or not cfg["SMTP_FROM"]:
        raise OSError("Correo sin configurar")
    transporte = smtplib.SMTP_SSL if cfg["MAIL_USE_SSL"] else smtplib.SMTP
    opciones = {"context": ssl.create_default_context()} if cfg["MAIL_USE_SSL"] else {}
    with transporte(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=10, **opciones) as smtp:
        if cfg["MAIL_USE_TLS"]:
            smtp.starttls(context=ssl.create_default_context())
        if cfg["SMTP_USER"]:
            smtp.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
        smtp.send_message(mensaje)


def envio(avisos=50):
    cfg = current_app.config
    if not cfg.get("SMTP_HOST") or not cfg.get("SMTP_FROM"):
        return 0, 0
    enviados = errores = 0
    for _ in range(avisos):
        aviso = (
            Aviso.query.filter(Aviso.enviado.is_(None), Aviso.proximo <= ahora())
            .order_by(Aviso.id)
            .with_for_update(skip_locked=True)
            .first()
        )
        if not aviso:
            break
        u = db.session.get(Usuario, aviso.usuario_id)
        if (
            not u.activo
            or not visibles(u).filter(Expediente.id == aviso.expediente_id).first()
        ):
            aviso.proximo = ahora() + timedelta(days=1)
            db.session.commit()
            continue
        aviso.intentos += 1
        mensaje = EmailMessage()
        mensaje["From"] = cfg["SMTP_FROM"]
        mensaje["To"] = u.email
        mensaje["Subject"] = "Visor Urbano · Actividad en tu cuenta"
        mensaje["Message-ID"] = f"<visor-{aviso.id}@{cfg['SMTP_FROM'].split('@')[-1]}>"
        mensaje.set_content(
            "Tenés una novedad en Visor Urbano. Ingresá al portal para consultarla."
        )
        try:
            enviar_correo(mensaje)
        except (OSError, smtplib.SMTPException):
            aviso.proximo = ahora() + timedelta(minutes=2 ** min(aviso.intentos, 10))
            errores += 1
        else:
            aviso.enviado = ahora()
            enviados += 1
        db.session.commit()
    return enviados, errores


def registrar_comandos(app):
    @app.cli.command("create-admin")
    @click.argument("username")
    @click.argument("email")
    @click.argument("password", required=False)
    @click.argument(
        "is_superuser",
        type=click.Choice(["true", "false"], case_sensitive=False),
        default="false",
    )
    @click.option(
        "--superuser", is_flag=True, help="Usar con la contraseña interactiva."
    )
    def create_admin(username, email, password, is_superuser, superuser):
        """Crea un administrador. El último argumento true crea un superadministrador."""
        nombre = username.strip()
        if not re.fullmatch(r"[\w.-]{1,64}", nombre):
            raise click.ClickException("Nombre de usuario inválido.")
        if (
            usuario_por_correo(email)
            or Usuario.query.filter_by(username=nombre.lower()).first()
        ):
            raise click.ClickException("El usuario o correo ya existe.")
        if password is None:
            password = click.prompt(
                "Contraseña", hide_input=True, confirmation_prompt=True
            )
        es_super = superuser or is_superuser.lower() == "true"
        try:
            crear_usuario(
                nombre,
                email.strip(),
                password,
                ["admin"],
                username=nombre.lower(),
                is_superuser=es_super,
            )
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise click.ClickException("El usuario o correo ya existe.") from exc
        rol = "Superadministrador" if es_super else "Administrador"
        click.echo(f"{rol} {nombre} creado. Ingreso por /admin/login.")
        if not current_app.config["SMTP_HOST"] or not current_app.config["SMTP_FROM"]:
            click.echo(
                "Sin correo configurado. Para usar una aplicación TOTP ejecutá flask configurar-otp CORREO."
            )

    @app.cli.command("configurar-otp")
    @click.argument("email")
    def configurar_otp(email):
        u = usuario_por_correo(email)
        if not u:
            raise click.ClickException("Cuenta desconocida.")
        semilla = pyotp.random_base32()
        u.secreto_otp = otp_cipher().encrypt(semilla.encode())
        u.ultimo_otp = None
        DesafioAdmin.query.filter_by(usuario_id=u.id).delete()
        Sesion.query.filter_by(usuario_id=u.id).delete()
        audit("rotar_otp", f"usuario:{u.id}")
        db.session.commit()
        mostrar_otp(u, semilla)

    @app.cli.command("recuperar-cuenta")
    @click.argument("email")
    def recuperar_cuenta(email):
        u = usuario_por_correo(email)
        if not u or not u.activo:
            raise click.ClickException("Cuenta no disponible.")
        token = secrets.token_urlsafe(32)
        Sesion.query.filter_by(usuario_id=u.id, recuperar=True).delete()
        db.session.add(
            Sesion(
                usuario_id=u.id,
                huella=huella(token),
                vence=ahora() + timedelta(minutes=15),
                recuperar=True,
            )
        )
        audit("token_recuperacion", f"usuario:{u.id}")
        db.session.commit()
        click.echo(token)

    @app.cli.command("usuarios-demo")
    @click.option(
        "--grupo", default="", help="Identificador hexadecimal de una corrida E2E."
    )
    def usuarios_demo(grupo):
        if not current_app.config["DEMO"]:
            raise click.ClickException("Solo disponible en modo de ensayo.")
        if grupo and not re.fullmatch("[a-f0-9]{12}", grupo):
            raise click.ClickException("El grupo requiere 12 caracteres hexadecimales.")
        password = os.environ.get("VU_DEMO_PASSWORD", "")
        shared = os.environ.get("VU_DEMO_OTP")
        if shared and (
            len(shared) < 32 or set(shared) - set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")
        ):
            raise click.ClickException(
                "VU_DEMO_OTP requiere una semilla TOTP base32 de 32 caracteres o más."
            )
        seed()
        creados = []
        perfiles = (
            "solicitante",
            "ventanilla",
            "revisor",
            "director",
            "admin",
            "revisor-obras",
            "director-obras",
        )
        for perfil in perfiles:
            rol = perfil.split("-")[0]
            email = perfil + ("+" + grupo if grupo else "") + "@ensayo.invalid"
            if usuario_por_correo(email):
                continue
            semilla = (
                (shared or pyotp.random_base32()) if rol != "solicitante" else None
            )
            u = crear_usuario(
                rol.capitalize() + " de ensayo",
                email,
                password,
                [rol],
                is_superuser=rol == "admin",
                area="Obras"
                if perfil.endswith("-obras")
                else "Urbanismo"
                if rol not in ("solicitante", "admin")
                else "",
                otp=semilla,
            )
            if semilla and not shared:
                creados.append((u, semilla))
        db.session.commit()
        for u, semilla in creados:
            mostrar_otp(u, semilla)
        click.echo(
            "Cuentas de ensayo preparadas. Las existentes conservaron su configuración."
        )

    @app.cli.command("cerrar-grupo-demo")
    @click.argument("grupo")
    def cerrar_grupo(grupo):
        if not current_app.config["DEMO"] or not re.fullmatch("[a-f0-9]{12}", grupo):
            raise click.ClickException("Se requiere un grupo de ensayo válido.")
        for u in Usuario.query.filter(
            Usuario.email.endswith("+" + grupo + "@ensayo.invalid")
        ):
            u.activo = False
            Sesion.query.filter_by(usuario_id=u.id).delete()
            audit("fin_ensayo", f"usuario:{u.id}")
        db.session.commit()

    @app.cli.command("enviar-avisos")
    @click.option("--limite", type=click.IntRange(1, 500), default=50)
    def enviar_avisos(limite):
        if not current_app.config.get("SMTP_HOST") or not current_app.config.get(
            "SMTP_FROM"
        ):
            click.echo(
                "SMTP no configurado. Los avisos siguen disponibles en la bandeja."
            )
            return
        enviados, errores = envio(limite)
        click.echo(f"Enviados {enviados}. Pendientes por error {errores}.")

    @app.cli.command("purgar-sesiones")
    def purgar():
        Intentos.query.filter(Intentos.ventana < int(time.time()) // 600 - 2).delete()
        Sesion.query.filter(Sesion.vence <= ahora()).delete()
        DesafioAdmin.query.filter(DesafioAdmin.vence <= ahora()).delete()
        db.session.commit()
        click.echo("Sesiones y contadores vencidos eliminados.")

    @app.cli.command("verificar-adjuntos")
    def verificar_adjuntos():
        claves = set()
        errores = 0
        for adjunto in Adjunto.query.yield_per(100):
            claves.add(adjunto.clave)
            ruta = raiz() / adjunto.clave
            if not ruta.is_file() or sha(ruta.read_bytes()) != adjunto.sha256:
                click.echo(f"Faltante o distinto: adjunto {adjunto.id}")
                errores += 1
        if raiz().exists():
            for ruta in raiz().iterdir():
                if ruta.name not in claves:
                    click.echo(f"Sin referencia: {ruta.name}")
                    errores += 1
        click.echo(f"Registros {len(claves)}, incidencias {errores}.")
        if errores:
            raise click.ClickException("Revisá el volumen y el respaldo.")
