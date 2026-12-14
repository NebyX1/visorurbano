import sys
from pathlib import Path
from uuid import uuid4

import click
from flask import Flask, g, request
from flask_migrate import Migrate
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from .config import configure_http, connection, settings
from .db import db
from .errors import fail


def create_app(config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        **settings(),
        SQLALCHEMY_DATABASE_URI=connection("db" in sys.argv),
        SQLALCHEMY_ENGINE_OPTIONS={
            "pool_size": 5,
            "max_overflow": 2,
            "pool_pre_ping": True,
            "hide_parameters": True,
        },
        PRIVATE_DIR="/var/lib/visor",
        MAX_CONTENT_LENGTH=40 * 1024**2,
        MAX_FORM_PARTS=30,
    )
    app.config.update(config or {})
    if len(app.config.get("SECRET_KEY") or "") < 32:
        raise RuntimeError("Defina SECRET_KEY de al menos 32 caracteres")
    db.init_app(app)
    Migrate(
        app,
        db,
        render_as_batch=False,
        include_object=lambda obj, name, *_: (
            name not in {"layer", "topology", "spatial_ref_sys"}
        ),
    )

    @app.before_request
    def request_context():
        g.request_id = uuid4().hex

    configure_http(app)

    @app.before_request
    def check_database():
        if request.routing_exception and request.path.startswith(("/admin", "/api/")):
            fail(404, "Recurso no encontrado")
        if app.testing or request.path == "/api/v1/live" or not request.endpoint:
            return
        try:
            if not db.session.execute(
                text(
                    "SELECT PostGIS_Version(),version_num FROM alembic_version WHERE version_num='0003'"
                )
            ).first():
                fail(503, "Esquema en actualización")
        except SQLAlchemyError:
            db.session.rollback()
            fail(503, "Base de datos en preparación")

    @app.after_request
    def headers(response):
        response.headers.setdefault("Cache-Control", "no-store")
        response.headers["X-Request-Id"] = g.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(HTTPException)
    def error(exc):
        db.session.rollback()
        msg = {
            404: "Recurso no encontrado",
            405: "Método no permitido",
            413: "Archivo demasiado grande",
        }.get(exc.code, exc.description)
        if exc.description != type(exc).description:
            msg = exc.description
        if exc.code == 404 and (
            request.path == "/admin" or request.path.startswith("/admin/")
        ):
            from flask import render_template

            return render_template("admin/404.html"), 404
        return {"error": msg, "solicitud": g.request_id}, exc.code

    @app.errorhandler(Exception)
    def server_error(exc):
        db.session.rollback()
        if app.testing:
            raise exc
        app.logger.error("Incidencia %s (%s)", g.request_id, type(exc).__name__)
        return {
            "error": "No se pudo completar la operación",
            "solicitud": g.request_id,
        }, 500

    @app.get("/api/v1/live")
    def live():
        return {"estado": "activo"}

    @app.get("/healthz")
    @app.get("/api/v1/ready")
    def ready():
        return {"estado": "disponible", "ensayo": app.config["DEMO"]}

    from . import geo, gestion, pdf

    gestion.init_app(app)
    geo.init_app(app)
    app.register_blueprint(pdf.bp, url_prefix="/api/v1")

    @app.cli.command("ensayo")
    def seed():
        from .geo.minas import cargar_minas

        if not app.config["DEMO"]:
            raise click.ClickException("Solo disponible en modo ensayo")
        Path(app.config["PRIVATE_DIR"]).mkdir(exist_ok=True, parents=True)
        geo.seed()
        cargar_minas()
        gestion.seed()
        db.session.commit()
        click.echo("Datos de ensayo preparados")

    return app
