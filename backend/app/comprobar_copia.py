"""Valida descargas únicamente contra una copia efímera de ensayo."""

import hashlib
import os
import re
import secrets
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import text
from werkzeug.security import generate_password_hash

from app import connection, create_app
from app.db import db
from app.gestion.models import Adjunto, Documento, Expediente, Usuario
from app.pdf import Informe


def check(name, folder):
    if os.environ.get("DEMO") != "1" or not re.fullmatch(
        r"visor_restore_[a-f0-9]{12}", name
    ):
        raise RuntimeError("Solo para simulacros locales")
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|gz") as tar:
        for entry in tar:
            if not (entry.isfile() or entry.isdir()):
                raise RuntimeError("Miembro no admitido")
            tar.extract(entry, folder, filter="data")
    app = create_app(
        {
            "PRIVATE_DIR": folder,
            "SMTP_HOST": "",
            "SQLALCHEMY_DATABASE_URI": connection(database=name),
        }
    )
    with app.app_context():
        if db.session.scalar(text("SELECT current_database()")) != name:
            raise RuntimeError("Base equivocada")
        for a in Adjunto.query:
            if not re.fullmatch("[a-f0-9]{64}", a.clave):
                raise ValueError("Clave inválida")
            if (
                hashlib.sha256(
                    (Path(folder) / "adjuntos" / a.clave).read_bytes()
                ).hexdigest()
                != a.sha256
            ):
                raise RuntimeError("Adjunto distinto")
        for model in (Documento, Informe):
            for doc in model.query:
                if hashlib.sha256(doc.pdf).hexdigest() != doc.sha256:
                    raise RuntimeError("PDF distinto")
        client = app.test_client()
        if client.get("/api/v1/ready").status_code != 200:
            raise RuntimeError("La copia no pasa readiness")
        a = Adjunto.query.first()
        if a:
            u = db.session.get(
                Usuario, db.session.get(Expediente, a.expediente_id).titular_id
            )
            if not u.email.endswith("@ensayo.invalid") or u.roles != ["solicitante"]:
                raise RuntimeError("Se requiere una cuenta sintética solicitante")
            password = secrets.token_urlsafe(32)
            u.activo = True
            u.password_hash = generate_password_hash(password)
            db.session.commit()
            ruta = f"/api/v1/adjuntos/{a.id}"
            if client.get(ruta).status_code != 404:
                raise RuntimeError("Adjunto sin sesión")
            if (
                client.post(
                    "/api/v1/sesion", json={"email": u.email, "password": password}
                ).status_code
                != 200
            ):
                raise RuntimeError("Sesión de prueba fallida")
            data = client.get(ruta)
            if (
                data.status_code != 200
                or hashlib.sha256(data.data).hexdigest() != a.sha256
            ):
                raise RuntimeError("Descarga incorrecta")
            print(
                "Descarga anónima bloqueada, descarga autenticada e integridad verificadas"
            )
        else:
            print("Sin adjuntos para verificar descarga")
        db.session.remove()
        db.engine.dispose()


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        check(sys.argv[1], directory)
