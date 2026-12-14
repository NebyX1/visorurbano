"""Módulo de gestión; la sesión también protege la administración geográfica."""

from . import files, reports
from .admin import admin
from .catalog import seed
from .commands import registrar_comandos
from .security import audit, bp, proteger, require

__all__ = ["audit", "require", "seed", "init_app", "files", "reports"]


def init_app(app):
    app.before_request(proteger)
    app.register_blueprint(admin, url_prefix="/admin")
    app.register_blueprint(bp, url_prefix="/api/v1")
    registrar_comandos(app)
