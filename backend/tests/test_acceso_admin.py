"""Política de ingreso, privilegios y orígenes sobre la base aislada visor_test."""

import re
import secrets
from unittest.mock import patch

import pytest
from test_gestion import formulario_admin
from werkzeug.security import check_password_hash

from app.config import settings
from app.gestion.models import DesafioAdmin, Usuario


def test_solo_login_publico(client):
    for ruta in (
        "/",
        "/admin",
        "/admin/",
        "/admin/2fa",
        "/admin/dashboard",
        "/admin/login/",
        "/admin/logs",
        "/admin/logout",
        "/inexistente",
        "/api/v1/admin/capas",
        "/api/v1/expedientes",
        "/api/v1/roles",
        "/api/v1/usuarios",
        "/api/v1/auditoria",
    ):
        for metodo in ("GET", "POST", "HEAD"):
            r = client.open(ruta, method=metodo)
            assert r.status_code == 404 and "Location" not in r.headers, (ruta, metodo)
    r = client.get("/admin/login")
    assert r.status_code == 200 and "no-store" in r.headers["Cache-Control"]
    assert client.post("/admin/login", data={}).status_code == 403
    assert (
        client.post(
            "/admin/login", data={**formulario_admin(client), "captcha": "0"}
        ).status_code
        == 400
    )


@pytest.mark.parametrize("superuser", [False, True])
def test_create_admin_y_doble_factor(app, client, superuser):
    app.config.update(SMTP_HOST="correo.invalid", SMTP_FROM="admin@correo.invalid")
    correo = "prueba@ensayo.invalid"
    clave = secrets.token_urlsafe(24)
    cli = app.test_cli_runner()
    args = ["create-admin", "Persona", correo, clave]
    r = cli.invoke(args=args + (["true"] if superuser else []))
    assert r.exit_code == 0 and clave not in r.output
    u = Usuario.query.one()
    assert u.is_superuser is superuser and u.username == "persona"
    assert (
        u.activo
        and u.roles == ["admin"]
        and check_password_hash(u.password_hash, clave)
    )
    for nombre, email in [("otra", correo.upper()), ("persona", "otra@ensayo.invalid")]:
        assert cli.invoke(args=["create-admin", nombre, email, clave]).exit_code != 0
    assert (
        cli.invoke(
            args=["create-admin", "otro", "otro@ensayo.invalid", clave, "si"]
        ).exit_code
        != 0
    )
    assert Usuario.query.count() == 1

    credenciales = {"email": correo, "password": clave}
    assert client.post("/api/v1/sesion", json=credenciales).status_code == 401
    with patch("app.gestion.admin.enviar_correo") as salida:
        r = client.post(
            "/admin/login", data={**formulario_admin(client), **credenciales}
        )
        assert r.status_code == 303 and r.location == "/admin/login"
        mensaje = salida.call_args.args[0]
        assert mensaje["To"] == correo
        codigo = re.search(r"\b[0-9]{6}\b", mensaje.get_content())[0]
        assert (
            codigo not in r.get_data(as_text=True)
            and DesafioAdmin.query.one().codigo != codigo
        )
    assert client.get("/admin/dashboard").status_code == 404
    assert (
        client.post(
            "/admin/login", data={**formulario_admin(client), "code": "incorrecto"}
        ).status_code
        == 401
    )
    entrada = {**formulario_admin(client), "code": codigo}
    cookie = client.get_cookie("vu_acceso", path="/admin")
    r = client.post("/admin/login", data=entrada)
    assert r.status_code == 303 and r.location == "/admin/dashboard"
    assert DesafioAdmin.query.count() == 0
    assert (
        client.get("/admin/dashboard", headers={"X-Visor-Frontend": "1"}).headers[
            "X-Accel-Redirect"
        ]
        == "/__panel"
    )
    assert client.get("/api/v1/auditoria").status_code == (200 if superuser else 403)
    sesion = client.get("/api/v1/sesion").json
    assert sesion["usuario"]["is_superuser"] is superuser
    headers = {"X-CSRF-Token": sesion["csrf"]}
    registro = (
        app.test_client()
        .post(
            "/api/v1/registro",
            json={
                "email": "otro@ensayo.invalid",
                "nombre": "Otro",
                "password": clave,
                "is_superuser": True,
                "roles": ["admin"],
            },
        )
        .json["usuario"]
    )
    assert registro["roles"] == ["solicitante"] and not registro["is_superuser"]
    ruta = "/api/v1/usuarios/" + str(registro["id"])
    for atributos in [
        {"roles": ["admin"]},
        {"roles": ["solicitante"], "is_superuser": True},
    ]:
        assert (
            client.patch(
                ruta, json={**atributos, "activo": True}, headers=headers
            ).status_code
            == 403
        )
    assert client.post("/admin/logout").status_code == 403
    assert client.post("/admin/logout", headers=headers).status_code == 303
    assert client.get("/admin/dashboard").status_code == 404
    client.set_cookie("vu_acceso", cookie.value, path="/admin")
    assert client.post("/admin/login", data=entrada).status_code == 401


@pytest.mark.parametrize("superuser", [False, True])
def test_create_admin_interactivo(app, superuser):
    clave = secrets.token_urlsafe(24)
    argumentos = ["create-admin", "Privado", "terminal@ensayo.invalid"]
    if superuser:
        argumentos.append("--superuser")
    resultado = app.test_cli_runner().invoke(
        args=argumentos, input=f"{clave}\n{clave}\n"
    )
    assert resultado.exit_code == 0 and clave not in resultado.output
    cuenta = Usuario.query.one()
    assert cuenta.username == "privado" and cuenta.roles == ["admin"]
    assert cuenta.is_superuser is superuser
    assert check_password_hash(cuenta.password_hash, clave)


def test_cors_exacto_y_con_credenciales(app, client):
    origen = "https://visor.example.org"
    app.config["CORS_ALLOWED_ORIGINS"] = {origen}
    cab = {
        "Origin": origen,
        "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "content-type, X-CSRF-Token",
    }
    ruta = "/api/v1/usuarios/1"
    resp = client.options(ruta, headers=cab)
    assert resp.status_code == 204
    assert resp.headers["Access-Control-Allow-Origin"] == origen
    assert resp.headers["Access-Control-Allow-Credentials"] == "true"
    assert "Origin" in resp.headers["Vary"]
    assert (
        client.options(
            ruta, headers={**cab, "Access-Control-Request-Headers": "x-no-permitida"}
        ).status_code
        == 403
    )
    for host in (
        "null",
        "https://visor.example.org.falso.invalid",
        "http://visor.example.org",
    ):
        r = client.post("/api/v1/registro", headers={"Origin": host}, json={})
        assert r.status_code == 403 and "Access-Control-Allow-Origin" not in r.headers
    assert client.get("/api/v1/padrones", headers={"Origin": origen}).status_code == 200
    assert (
        "Access-Control-Allow-Origin"
        not in client.get("/admin/login", headers={"Origin": origen}).headers
    )


def test_configuracion_produccion(monkeypatch):
    for key, valor in dict(
        FLASK_CONFIG="production",
        DEMO="0",
        SITE_URL="https://visor.example.org",
        FORCE_HTTPS="true",
        CORS_ALLOWED_ORIGINS="https://portal.example.org",
        TRUSTED_PROXY_COUNT="2",
        MAIL_USE_TLS="true",
        MAIL_USE_SSL="false",
    ).items():
        monkeypatch.setenv(key, valor)
    cfg = settings()
    assert cfg["SESSION_COOKIE_SECURE"] and cfg["TRUSTED_PROXY_COUNT"] == 2
    assert cfg["CORS_ALLOWED_ORIGINS"] == {
        "https://visor.example.org",
        "https://portal.example.org",
    }
    for key, valor in (
        ("DEMO", "1"),
        ("CORS_ALLOWED_ORIGINS", "*"),
        ("CORS_ALLOWED_ORIGINS", "https://test.invalid/path"),
        ("SITE_URL", "http://example.org"),
        ("MAIL_USE_SSL", "true"),
        ("TRUSTED_PROXY_COUNT", "-1"),
    ):
        with monkeypatch.context() as m:
            m.setenv(key, valor)
            with pytest.raises(ValueError):
                settings()
