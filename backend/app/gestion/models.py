"""Entidades persistentes de gestión. Horas UTC y versiones inmutables de requisitos."""

from datetime import datetime, timezone

from app.db import db


def ahora():
    return datetime.now(timezone.utc)


def fecha():
    return db.Column(db.DateTime(timezone=True), nullable=False, default=ahora)


def clave(destino, requerido=True):
    return db.Column(
        db.Integer, db.ForeignKey(f"g_{destino}.id"), nullable=not requerido, index=True
    )


class Usuario(db.Model):
    __tablename__ = "g_usuario"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(64), unique=True)
    is_superuser = db.Column(
        db.Boolean, nullable=False, default=False, server_default=db.false()
    )
    email = db.Column(db.String(254), unique=True, nullable=False)
    password_hash = db.Column(db.Text, nullable=False)
    roles = db.Column(db.JSON, nullable=False)
    area = db.Column(db.String(100), nullable=False, default="")
    localidad = db.Column(db.String(120), nullable=False, default="")
    activo = db.Column(db.Boolean, nullable=False, default=True)
    secreto_otp = db.Column(db.LargeBinary)
    ultimo_otp = db.Column(db.BigInteger)

    def publico(self):
        return dict(
            id=self.id,
            nombre=self.nombre,
            username=self.username,
            is_superuser=self.is_superuser,
            email=self.email,
            roles=self.roles,
            area=self.area,
            localidad=self.localidad,
            activo=self.activo,
        )


class Sesion(db.Model):
    __tablename__ = "g_sesion"
    huella = db.Column(db.String(64), primary_key=True)
    usuario_id = clave("usuario")
    vence = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    recuperar = db.Column(db.Boolean, nullable=False, default=False)


class DesafioAdmin(db.Model):
    __tablename__ = "g_desafio_admin"
    huella = db.Column(db.String(64), primary_key=True)
    usuario_id = clave("usuario")
    vence = db.Column(db.DateTime(timezone=True), nullable=False)
    codigo = db.Column(db.String(64))


class Intentos(db.Model):
    __tablename__ = "g_intentos"
    clave = db.Column(db.String(64), primary_key=True)
    ventana = db.Column(db.BigInteger, nullable=False, index=True)
    cantidad = db.Column(db.Integer, nullable=False)


class Auditoria(db.Model):
    __tablename__ = "g_auditoria"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = clave("usuario", False)
    roles = db.Column(db.JSON, nullable=False)
    area = db.Column(db.String(100), nullable=False)
    fecha = fecha()
    accion = db.Column(db.String(100), nullable=False)
    objeto = db.Column(db.String(300), nullable=False)
    motivo = db.Column(db.Text, nullable=False)
    solicitud = db.Column(db.String(80), nullable=False)
    cambios = db.Column(db.JSON, nullable=False)


class Area(db.Model):
    __tablename__ = "g_area"
    nombre = db.Column(db.String(100), primary_key=True)
    activa = db.Column(db.Boolean, nullable=False, default=True)


class Tramite(db.Model):
    __tablename__ = "g_tramite"
    id = db.Column(db.Integer, primary_key=True)
    serie = db.Column(db.String(36), nullable=False)
    version = db.Column(db.Integer, nullable=False)
    origen = db.Column(db.String(150), nullable=False)
    nombre = db.Column(db.String(150), nullable=False)
    area = db.Column(db.String(100), db.ForeignKey("g_area.nombre"), nullable=False)
    requisitos = db.Column(db.JSON, nullable=False)
    campos = db.Column(db.JSON, nullable=False, default=list, server_default="[]")
    pasos = db.Column(db.JSON, nullable=False)
    desde = db.Column(db.Date)
    hasta = db.Column(db.Date)
    plazo_dias = db.Column(db.Integer)
    costo_uyu = db.Column(db.Numeric(12, 2))
    activo = db.Column(db.Boolean, nullable=False)
    actual = db.Column(db.Boolean, nullable=False, default=True)
    __table_args__ = (db.UniqueConstraint("serie", "version"),)

    def publico(self):
        return dict(
            id=self.id,
            nombre=self.nombre,
            origen=self.origen,
            area=self.area,
            version=self.version,
            requisitos=self.requisitos,
            campos=self.campos,
            pasos=self.pasos,
            desde=self.desde.isoformat() if self.desde else None,
            hasta=self.hasta.isoformat() if self.hasta else None,
            plazo_dias=self.plazo_dias,
            costo_uyu=float(self.costo_uyu) if self.costo_uyu is not None else None,
            activo=self.activo,
        )


class Expediente(db.Model):
    __tablename__ = "g_expediente"
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(40), unique=True)
    tramite_id = clave("tramite")
    tramite = db.relationship(Tramite)
    titular_id = clave("usuario")
    funcionario_id = clave("usuario", False)
    asignado_id = clave("usuario", False)
    area = db.Column(
        db.String(100), db.ForeignKey("g_area.nombre"), nullable=False, index=True
    )
    estado = db.Column(db.String(40), nullable=False, index=True, default="borrador")
    canal = db.Column(db.String(40), nullable=False)
    padron_id = db.Column(
        db.Integer, db.ForeignKey("geo_identidad.id"), nullable=False, index=True
    )
    version_padron = db.Column(
        db.Integer, db.ForeignKey("geo_version.id"), nullable=False
    )
    padron = db.Column(db.String(100), nullable=False, index=True)
    localidad = db.Column(db.String(120), nullable=False, index=True)
    ficha = db.Column(db.JSON, nullable=False)
    fecha = fecha()
    vence = db.Column(db.DateTime(timezone=True), index=True)
    detalle = db.Column(db.Text, nullable=False)
    respuestas = db.Column(db.JSON, nullable=False, default=dict, server_default="{}")
    representado = db.Column(db.String(200), nullable=False, default="")
    observado = db.Column(db.String(150))
    corregido = db.Column(db.Boolean, nullable=False, default=False)


class Evento(db.Model):
    __tablename__ = "g_evento"
    id = db.Column(db.Integer, primary_key=True)
    expediente_id = clave("expediente")
    usuario_id = clave("usuario")
    fecha = fecha()
    accion = db.Column(db.String(50), nullable=False)
    estado = db.Column(db.String(40), nullable=False)
    motivo = db.Column(db.Text, nullable=False)
    interno = db.Column(db.Boolean, nullable=False)
    cambios = db.Column(db.JSON, nullable=False)


class Adjunto(db.Model):
    __tablename__ = "g_adjunto"
    id = db.Column(db.Integer, primary_key=True)
    expediente_id = clave("expediente")
    usuario_id = clave("usuario")
    nombre = db.Column(db.String(180), nullable=False)
    requisito = db.Column(db.String(150), nullable=False)
    version = db.Column(db.Integer, nullable=False)
    fecha = fecha()
    clave = db.Column(db.String(64), nullable=False, unique=True)
    sha256 = db.Column(db.String(64), nullable=False)
    tamano = db.Column(db.Integer, nullable=False)
    mime = db.Column(db.String(50), nullable=False)
    __table_args__ = (db.UniqueConstraint("expediente_id", "requisito", "version"),)


class Documento(db.Model):
    __tablename__ = "g_documento"
    id = db.Column(db.Integer, primary_key=True)
    expediente_id = clave("expediente")
    usuario_id = clave("usuario")
    codigo = db.Column(db.String(48), nullable=False, unique=True)
    tipo = db.Column(db.String(60), nullable=False)
    fecha = fecha()
    sha256 = db.Column(db.String(64), nullable=False)
    pdf = db.deferred(db.Column(db.LargeBinary, nullable=False))
    __table_args__ = (db.UniqueConstraint("expediente_id", "tipo"),)

    def verificar(self):
        return dict(
            codigo=self.codigo,
            tipo=self.tipo,
            fecha=self.fecha.isoformat(),
            sha256=self.sha256,
        )


class Aviso(db.Model):
    __tablename__ = "g_aviso"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = clave("usuario")
    expediente_id = clave("expediente")
    evento_id = clave("evento")
    fecha = fecha()
    mensaje = db.Column(db.Text, nullable=False)
    intentos = db.Column(db.Integer, nullable=False, default=0)
    proximo = db.Column(db.DateTime(timezone=True), nullable=False, default=ahora)
    enviado = db.Column(db.DateTime(timezone=True))
    __table_args__ = (db.UniqueConstraint("usuario_id", "evento_id"),)
