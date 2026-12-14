from .admin import geo
from .consulta import bp, ficha, ficha_tramite, geometria, parcelario_publico
from .demo import seed
from .legado import legado, reconciliar
from .ortofotos import ortofoto

geo.add_command(ortofoto)
geo.add_command(legado)
geo.add_command(reconciliar)

__all__ = [
    "ficha",
    "ficha_tramite",
    "geometria",
    "init_app",
    "parcelario_publico",
    "seed",
]


def init_app(app):
    app.register_blueprint(bp, url_prefix="/api/v1")
    app.cli.add_command(geo)
