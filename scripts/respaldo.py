"""Respaldo en ventana de mantenimiento y simulacro sin sustituir la base activa."""

import argparse
import hashlib
import json
import os
import secrets
import subprocess as sp
from datetime import datetime, timezone
from pathlib import Path

COMPOSE = ["docker", "compose"]
PG = [*COMPOSE, "exec", "-T", "database"]
APP = [*COMPOSE, "exec", "-T", "backend"]
DB = ["psql", "-XqAt", "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d"]
CENSO = """SELECT json_build_object(
    'alembic',(SELECT version_num FROM alembic_version),
    'postgres',version(),'postgis',postgis_lib_version(),
    'capas',(SELECT count(*) FROM geo_version),
    'elementos',(SELECT count(*) FROM geo_elemento),
    'expedientes',(SELECT count(*) FROM g_expediente),
    'eventos',(SELECT count(*) FROM g_evento),
    'adjuntos',(SELECT count(*) FROM g_adjunto),
    'documentos',(SELECT count(*) FROM g_documento),
    'informes',(SELECT count(*) FROM informe),
    'sin_vinculo',(SELECT count(*) FROM g_expediente e LEFT JOIN geo_elemento p
      ON p.version=e.version_padron AND p.identidad=e.padron_id WHERE p.identidad IS NULL))"""
LOCK = r"""BEGIN;
SET lock_timeout = '10s';
SELECT format('LOCK TABLE public.%I IN SHARE MODE', tablename)
FROM pg_tables WHERE schemaname='public' AND (tablename LIKE 'g_%' OR tablename LIKE 'geo_%' OR tablename IN ('informe','alembic_version'))
ORDER BY tablename \gexec
SELECT 'BLOQUEO';
"""


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def census(db):
    return json.loads(sp.check_output([*PG, *DB, db, "-c", CENSO]))


def backup(dest):
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    with sp.Popen(
        [*PG, *DB, "visor"], stdin=sp.PIPE, stdout=sp.PIPE, text=True
    ) as lock:
        try:
            lock.stdin.write(LOCK)
            lock.stdin.flush()
            if lock.stdout.readline().strip() != "BLOQUEO":
                raise RuntimeError("No se pudieron bloquear las escrituras")
            manifest = {
                "utc": datetime.now(timezone.utc).isoformat(),
                "base": census("visor"),
                "sha256": {},
                "imagenes": sp.check_output(
                    [*COMPOSE, "images", "--format", "json"], text=True
                ).strip(),
            }
            for name, command in [
                (
                    "visor.dump",
                    [*PG, "pg_dump", "-U", "postgres", "-Fc", "-d", "visor"],
                ),
                (
                    "privado.tar.gz",
                    [*APP, "tar", "-C", "/var/lib/visor", "-czf", "-", "."],
                ),
            ]:
                with (dest / name).open("xb") as f:
                    sp.run(command, stdout=f, check=True, timeout=1800)
                if lock.poll() is not None:
                    raise RuntimeError("Se perdió la sesión de mantenimiento")
                manifest["sha256"][name] = digest(dest / name)
            lock.stdin.write("ROLLBACK;\nSELECT 'FIN';\n")
            lock.stdin.flush()
            if lock.stdout.readline().strip() != "FIN":
                raise RuntimeError("Bloqueo perdido")
        finally:
            lock.stdin.close()
    (dest / "manifiesto.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print("Copia íntegra", manifest["base"])


def restore(dest):
    # Solo se acepta un respaldo confiable del mismo entorno de ensayo.
    if sp.check_output([*APP, "printenv", "DEMO"]).strip() != b"1":
        raise RuntimeError("Se requiere DEMO=1")
    manifest = json.loads((dest / "manifiesto.json").read_text(encoding="utf-8"))
    for name in ["visor.dump", "privado.tar.gz"]:
        if digest(dest / name) != manifest["sha256"][name]:
            raise RuntimeError("Checksum distinto: " + name)
    name = "visor_restore_" + secrets.token_hex(6)
    print("Simulacro en", name, flush=True)
    sp.run([*PG, "createdb", "-U", "postgres", "-T", "template0", name], check=True)
    try:
        with (dest / "visor.dump").open("rb") as f:
            sp.run(
                [*PG, "pg_restore", "--exit-on-error", "-U", "postgres", "-d", name],
                stdin=f,
                check=True,
            )
        restored = census(name)
        if restored != manifest["base"] or restored["sin_vinculo"]:
            raise RuntimeError("Diferencias de versiones, conteos o vínculos")
        with (dest / "privado.tar.gz").open("rb") as f:
            sp.run(
                [*APP, "python", "-m", "app.comprobar_copia", name], stdin=f, check=True
            )
        print("Reconciliación correcta", restored)
    finally:
        # Solo se descarta la base recién creada por este proceso.
        sp.run([*PG, "dropdb", "-U", "postgres", name], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["crear", "ensayar"])
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    (backup if args.accion == "crear" else restore)(args.destino)
