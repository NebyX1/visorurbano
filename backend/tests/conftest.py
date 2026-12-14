import os
import secrets

import pytest
from sqlalchemy import text

from app import connection, create_app
from app.db import db


@pytest.fixture
def app(tmp_path):
    if os.getenv("DEMO") != "1":
        pytest.fail("Se requiere instalación de ensayo")
    instance = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": secrets.token_hex(32),
            "SQLALCHEMY_DATABASE_URI": connection(True, "visor_test"),
            "PRIVATE_DIR": str(tmp_path),
            "SMTP_HOST": None,
        }
    )
    with instance.app_context():
        assert db.session.scalar(text("select current_database()")) == "visor_test"
        db.session.rollback()
        lock = db.engine.connect()
        lock.execute(text("SELECT pg_advisory_lock(8001)"))
        db.drop_all()
        db.create_all()
        yield instance
        db.session.remove()
        lock.execute(text("SELECT pg_advisory_unlock(8001)"))
        lock.close()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()
