"""Archivos privados con clave opaca y comprobación de integridad en cada descarga."""

import hashlib
import io
import os
import secrets
from pathlib import Path

from flask import current_app, request, send_file
from PIL import Image
from pypdf import PdfReader
from werkzeug.utils import secure_filename

from app.db import db
from app.errors import fail

from .catalog import URUGUAY
from .models import Adjunto, Documento, ahora
from .security import audit, bp, entero, require, texto
from .workflow import buscar, detalle, editable, registrar_evento

MAX_BYTES = 8 * 1024**2


def raiz():
    return Path(current_app.config["PRIVATE_DIR"]) / "adjuntos"


def sha(contenido):
    return hashlib.sha256(contenido).hexdigest()


def validar(contenido):
    if len(contenido) > MAX_BYTES:
        fail(413, "El archivo supera los 8 MiB.")
    if contenido.startswith(b"%PDF-"):
        try:
            doc = PdfReader(io.BytesIO(contenido), strict=True)
            valido = not doc.is_encrypted and 1 <= len(doc.pages) <= 200
            # Rechazar recursos activos habituales. Nunca se entrega el PDF en línea.
            raiz_pdf = doc.root_object
            valido = valido and not any(
                k in raiz_pdf for k in ("/OpenAction", "/AA", "/Names", "/AcroForm")
            )
        except Exception:
            valido = False
        if valido:
            return "application/pdf", ".pdf"
    else:
        try:
            with Image.open(io.BytesIO(contenido), formats=["PNG", "JPEG"]) as im:
                if im.width * im.height <= 24_000_000:
                    tipo = im.format
                    im.verify()
                    with Image.open(
                        io.BytesIO(contenido), formats=[tipo]
                    ) as comprobacion:
                        comprobacion.load()
                    return (
                        ("image/png", ".png")
                        if tipo == "PNG"
                        else ("image/jpeg", ".jpg")
                    )
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            pass
    fail(400, "Adjuntá un PDF válido sin formularios, PNG o JPEG de hasta 8 MiB.")


def emitir_documento(e, u, tipo, lineas):
    from app.pdf import emitir

    codigo = "T-" + secrets.token_urlsafe(18)
    momento = ahora()
    texto_pdf = [
        "ENSAYO · SIN VALIDEZ OFICIAL"
        if current_app.config["DEMO"]
        else "Constancia informativa sin firma electrónica",
        f"Expediente {e.numero} · {e.tramite.nombre} (v{e.tramite.version})",
        f"Padrón {e.padron} · {e.localidad} · Versión {e.version_padron}",
        f"Área: {e.area} · Fecha: {momento.astimezone(URUGUAY):%d/%m/%Y %H:%M} (UY)",
        *lineas,
    ]
    pdf = emitir(tipo, texto_pdf, codigo)
    db.session.add(
        Documento(
            usuario_id=u.id,
            expediente_id=e.id,
            codigo=codigo,
            tipo=tipo,
            pdf=pdf,
            sha256=sha(pdf),
            fecha=momento,
        )
    )


@bp.post("/expedientes/<int:eid>/adjuntos")
def adjuntar(eid):
    u = require()
    archivo = request.files.get("archivo")
    if not archivo:
        fail(400, "Seleccioná un archivo.")
    requisito = texto(request.form, "requisito", 150, False) or "Anexo"
    contenido = archivo.stream.read(MAX_BYTES + 1)
    e = buscar(u, eid, True)
    if not editable(u, e):
        fail(403, "No se pueden cargar archivos en este estado.")
    if requisito not in [*e.tramite.requisitos, "Anexo"]:
        fail(400, "El requisito no pertenece al trámite.")
    mime, extension = validar(contenido)
    nombre = (Path(secure_filename(archivo.filename)).stem or "archivo")[
        :170
    ] + extension
    anterior = (
        Adjunto.query.filter_by(expediente_id=e.id, requisito=requisito)
        .order_by(Adjunto.version.desc())
        .first()
    )
    digest = sha(contenido)
    if anterior and anterior.sha256 == digest:
        return detalle(u, e)
    a = Adjunto(
        usuario_id=u.id,
        expediente_id=e.id,
        nombre=nombre,
        requisito=requisito,
        version=anterior.version + 1 if anterior else 1,
        clave=secrets.token_hex(32),
        sha256=digest,
        tamano=len(contenido),
        mime=mime,
    )
    if e.estado == "observado" and (not e.observado or e.observado == requisito):
        e.corregido = True
    db.session.add(a)
    db.session.flush()
    registrar_evento(
        u,
        e,
        "adjuntar",
        f"{requisito} · versión {a.version}",
        cambios={"adjunto": a.id},
    )
    raiz().mkdir(mode=0o700, parents=True, exist_ok=True)
    # El archivo queda sincronizado antes del commit. Una caída solo deja un huérfano.
    ruta = raiz() / a.clave
    with os.fdopen(
        os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
    ) as archivo_privado:
        archivo_privado.write(contenido)
        archivo_privado.flush()
        os.fsync(archivo_privado.fileno())
    db.session.commit()
    return detalle(u, e), 201


def descargar(contenido, nombre, mime, digest):
    if sha(contenido) != digest:
        fail(503, "No se pudo comprobar la integridad del documento.")
    db.session.commit()
    respuesta = send_file(
        io.BytesIO(contenido), mimetype=mime, as_attachment=True, download_name=nombre
    )
    respuesta.headers["Cache-Control"] = "private, no-store"
    respuesta.headers["Content-Security-Policy"] = "sandbox; default-src 'none'"
    return respuesta


@bp.get("/adjuntos/<int:aid>")
def descargar_adjunto(aid):
    u = require()
    a = db.session.get(Adjunto, entero(aid))
    if not a:
        fail(404, "Expediente no disponible.")
    buscar(u, a.expediente_id)
    audit("descargar_adjunto", f"adjunto:{aid}")
    try:
        contenido = (raiz() / a.clave).read_bytes()
    except OSError:
        fail(503, "Adjunto temporalmente no disponible.")
    return descargar(contenido, a.nombre, a.mime, a.sha256)


@bp.get("/documentos/<int:did>")
def descargar_documento(did):
    u = require()
    d = db.session.get(Documento, entero(did))
    if not d:
        fail(404, "Expediente no disponible.")
    buscar(u, d.expediente_id)
    audit("descargar_documento", f"documento:{did}")
    return descargar(d.pdf, f"{d.codigo}.pdf", "application/pdf", d.sha256)


@bp.get("/verificar/<codigo>")
def verificar(codigo):
    if len(codigo) > 48:
        fail(404, "Código inválido.")
    d = Documento.query.filter_by(codigo=codigo).first()
    if d is None:
        fail(404, "Código inválido.")
    return d.verificar()
