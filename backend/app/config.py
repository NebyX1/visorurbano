"""Configuración común para Flask, Gunicorn y la CLI."""

import os
import re
from urllib.parse import urlsplit

from flask import abort, request
from sqlalchemy import URL
from sqlalchemy.engine import make_url
from werkzeug.middleware.proxy_fix import ProxyFix


def value(key, default="", alias=None):
    return os.getenv(key) or (os.getenv(alias) if alias else None) or default


def flag(key, default):
    v = value(key, str(default)).strip().lower()
    if v not in {"true", "false", "0", "1"}:
        raise ValueError(f"{key} debe ser true o false")
    return v in {"true", "1"}


def origin(url):
    url = url.strip().rstrip("/")
    parsed = urlsplit(url)
    if not (
        parsed.scheme in {"https", "http"}
        and parsed.hostname
        and re.fullmatch(r"https?://[A-Za-z0-9][A-Za-z0-9.-]*(:[0-9]{1,5})?", url)
        and (parsed.port is None or 0 < parsed.port < 65536)
    ):
        raise ValueError(
            "Se requiere un origen HTTP(S) sin ruta, credenciales ni comodines"
        )
    return url.lower()


def connection(migration=False, database="visor"):
    key = "MIGRATION_DATABASE_URI" if migration else "DATABASE_URI"
    if database == "visor" and (uri := value(key)):
        url = make_url(uri)
        if url.drivername not in {"postgresql", "postgresql+psycopg"}:
            raise ValueError(f"{key} debe usar PostgreSQL con PostGIS")
        return url.set(drivername="postgresql+psycopg")
    return URL.create(
        "postgresql+psycopg",
        username="vu_migracion" if migration else "vu_app",
        password=value("MIGRATION_PASSWORD")
        if migration
        else value("APP_PASSWORD", alias="DB_PASSWORD"),
        host=value("DB_HOST", "database"),
        port=int(value("DB_PORT", "5432")),
        database=database,
        query={"connect_timeout": "3"},
    )


def settings():
    demo = flag("DEMO", False)
    name = value("FLASK_CONFIG", "development" if demo else "production")
    if name not in {"development", "production", "testing"}:
        raise ValueError("FLASK_CONFIG inválido")
    prod = name == "production"
    if prod and demo:
        raise ValueError("DEMO no está permitido en producción")
    secure = flag("FORCE_HTTPS", prod)
    site = origin(
        value("SITE_URL", "" if prod else "http://127.0.0.1:8189", "FRONTEND_URL")
    )
    origins = {site}
    for item in value("CORS_ALLOWED_ORIGINS", alias="CORS_ORIGINS").split(","):
        if item.strip():
            origins.add(origin(item))
    if prod and (not secure or not all(u.startswith("https://") for u in origins)):
        raise ValueError("Producción requiere HTTPS para el sitio y los orígenes")
    hosts = {urlsplit(site).hostname, "127.0.0.1", "localhost"}
    for item in value("ALLOWED_HOSTS").split(","):
        if item.strip():
            hosts.add(urlsplit(origin("https://" + item.strip())).hostname)
    count = int(value("TRUSTED_PROXY_COUNT", "2" if prod else "1"))
    if count < 0:
        raise ValueError("TRUSTED_PROXY_COUNT no puede ser negativo")
    tls, ssl = flag("MAIL_USE_TLS", True), flag("MAIL_USE_SSL", False)
    if tls and ssl:
        raise ValueError("Elegí solo una opción entre MAIL_USE_TLS y MAIL_USE_SSL")
    return dict(
        FLASK_CONFIG=name,
        DEMO=demo,
        SECRET_KEY=value("SECRET_KEY"),
        SITE_URL=site,
        CORS_ALLOWED_ORIGINS=origins,
        TRUSTED_HOSTS=sorted(hosts),
        TRUSTED_PROXY_COUNT=count,
        FORCE_HTTPS=secure,
        SESSION_COOKIE_NAME="vu_acceso",
        SESSION_COOKIE_PATH="/admin",
        SESSION_COOKIE_SECURE=secure,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SMTP_HOST=value("MAIL_SERVER", alias="SMTP_HOST"),
        SMTP_PORT=int(value("MAIL_PORT", "587", "SMTP_PORT")),
        SMTP_USER=value("MAIL_USERNAME", alias="SMTP_USER"),
        SMTP_PASSWORD=value("MAIL_PASSWORD", alias="SMTP_PASSWORD"),
        SMTP_FROM=value("MAIL_DEFAULT_SENDER", alias="SMTP_FROM"),
        MAIL_USE_TLS=tls,
        MAIL_USE_SSL=ssl,
    )


METHODS = {"GET", "HEAD", "POST", "PATCH", "DELETE", "OPTIONS"}
HEADERS = {
    "content-type",
    "x-csrf-token",
    "authorization",
    "x-requested-with",
    "idempotency-key",
}


def configure_http(app):
    count = app.config["TRUSTED_PROXY_COUNT"]
    if count:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=count, x_proto=1)

    @app.before_request
    def check_transport():
        if request.path in {"/healthz", "/api/v1/ready", "/api/v1/live"}:
            return
        if app.config["FORCE_HTTPS"] and not request.is_secure:
            abort(404)
        if not request.path.startswith("/api/"):
            return
        source = request.headers.get("Origin")
        if source is not None and source not in app.config["CORS_ALLOWED_ORIGINS"]:
            abort(403)
        if (
            request.method == "OPTIONS"
            and source
            and request.url_rule is not None
            and "Access-Control-Request-Method" in request.headers
        ):
            requested = {
                h.strip().lower()
                for h in request.headers.get(
                    "Access-Control-Request-Headers", ""
                ).split(",")
                if h.strip()
            }
            if (
                request.headers["Access-Control-Request-Method"] not in METHODS
                or not requested <= HEADERS
            ):
                abort(403)
            return "", 204

    @app.after_request
    def cors(response):
        if request.path.startswith("/api/"):
            response.vary.add("Origin")
            source = request.headers.get("Origin")
            if source in app.config["CORS_ALLOWED_ORIGINS"]:
                response.headers["Access-Control-Allow-Origin"] = source
                response.headers["Access-Control-Allow-Credentials"] = "true"
                if request.method == "OPTIONS" and response.status_code == 204:
                    response.headers["Access-Control-Allow-Methods"] = ", ".join(
                        sorted(METHODS)
                    )
                    response.headers["Access-Control-Allow-Headers"] = ", ".join(
                        sorted(HEADERS)
                    )
                    response.headers["Access-Control-Max-Age"] = "600"
        if request.is_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response
