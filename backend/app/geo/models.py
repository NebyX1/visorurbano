"""Las ediciones se publican cambiando una referencia, sin pisar filas previas."""

from datetime import UTC, datetime

from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import JSONB, insert

from app.db import db


def utcnow():
    return datetime.now(UTC)


class Capa(db.Model):
    __tablename__ = "geo_capa"
    id = db.Column(db.String(48), primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    color = db.Column(db.String(7), nullable=False)
    orden = db.Column(db.Integer, nullable=False)
    opacidad = db.Column(db.Float, nullable=False)
    zoom_min = db.Column(db.Integer, nullable=False)
    visible = db.Column(db.Boolean, nullable=False)
    habilitada = db.Column(db.Boolean, nullable=False, default=True)
    revision = db.Column(db.Integer, nullable=False, default=1)
    raster = db.Column(db.Boolean, nullable=False, default=False)


class Version(db.Model):
    __tablename__ = "geo_version"
    id = db.Column(db.Integer, primary_key=True)
    capa = db.Column(db.ForeignKey("geo_capa.id"), nullable=False)
    fuente = db.Column(db.String(240), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    hasta = db.Column(db.Date)
    srid = db.Column(db.Integer, nullable=False)
    checksum = db.Column(db.String(64), nullable=False)
    informe = db.Column(JSONB, nullable=False)
    ensayo = db.Column(db.Boolean, nullable=False)
    activa = db.Column(db.Boolean, nullable=False, default=False)
    creada = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    publicada = db.Column(db.DateTime(timezone=True))
    __table_args__ = (
        db.UniqueConstraint("capa", "checksum", name="uq_geo_contenido"),
        db.Index("uq_geo_activa", "capa", unique=True, postgresql_where=activa),
    )


class Publicacion(db.Model):
    __tablename__ = "geo_publicacion"
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.ForeignKey("geo_version.id"), nullable=False)
    fecha = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    actor = db.Column(db.String(80), nullable=False)
    motivo = db.Column(db.String(500), nullable=False)


class Identidad(db.Model):
    """Equivalencia entre clave institucional estable y entidad interna."""

    __tablename__ = "geo_identidad"
    id = db.Column(db.Integer, primary_key=True)
    capa = db.Column(db.ForeignKey("geo_capa.id"), nullable=False)
    referencia = db.Column(db.String(120), nullable=False)
    __table_args__ = (db.UniqueConstraint("capa", "referencia", name="uq_geo_ref"),)


class Elemento(db.Model):
    __tablename__ = "geo_elemento"
    version = db.Column(db.ForeignKey("geo_version.id"), primary_key=True)
    identidad = db.Column(db.ForeignKey("geo_identidad.id"), primary_key=True)
    geom = db.Column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False), nullable=False
    )
    nombre = db.Column(db.String(140), nullable=False)
    localidad = db.Column(db.String(100), nullable=False)
    busqueda = db.Column(db.Text, nullable=False)
    datos = db.Column(JSONB, nullable=False)
    firma = db.Column(db.String(64), nullable=False)
    __table_args__ = (
        db.CheckConstraint(
            "ST_IsValid(geom) AND NOT ST_IsEmpty(geom)", name="ck_geo_valida"
        ),
        db.Index("ix_geo_gist", "geom", postgresql_using="gist"),
        db.Index("ix_geo_listado", "version", "localidad", "nombre", "identidad"),
        db.Index(
            "ix_geo_busqueda",
            "busqueda",
            postgresql_using="gin",
            postgresql_ops={"busqueda": "gin_trgm_ops"},
        ),
    )


MUESTRA = ("ide-minas", "ide-suelo")

CATALOGO = [
    ("limites", "Límites departamentales", "#59697C", 1, 0.25, 6, True),
    ("localidades", "Localidades", "#276191", 2, 0.40, 7, True),
    ("zonas", "Zonificación", "#B4632B", 3, 0.42, 12, False),
    ("manzanas", "Manzanas", "#548882", 4, 0.52, 13, True),
    ("padrones", "Padrones", "#146863", 5, 0.64, 15, True),
]


def catalogo():
    filas = [
        {
            "id": k,
            "nombre": n,
            "color": c,
            "orden": o,
            "opacidad": a,
            "zoom_min": z,
            "visible": v,
        }
        for k, n, c, o, a, z, v in CATALOGO
    ]
    db.session.execute(insert(Capa).values(filas).on_conflict_do_nothing())
