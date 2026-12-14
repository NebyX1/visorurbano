"""Configuración local, sin credenciales predeterminadas ni sobreescritura."""

import secrets
from pathlib import Path

with Path(".env").open("x", encoding="utf-8") as env:
    for name in (
        "DB_ROOT_PASSWORD",
        "MIGRATION_PASSWORD",
        "DB_PASSWORD",
        "SECRET_KEY",
    ):
        print(name, secrets.token_hex(32), sep="=", file=env)
    print("DEMO=1", file=env)
    print("HTTP_PORT=8189", file=env)
    print("SITE_URL=http://127.0.0.1:${HTTP_PORT:-8189}", file=env)
