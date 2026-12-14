#!/bin/sh
set -eu
if [ "${AUTO_MIGRATE:-true}" = true ]; then
    flask db upgrade
    flask geo inicializar
fi
unset MIGRATION_PASSWORD MIGRATION_DATABASE_URI
exec gunicorn --no-control-socket --bind=0.0.0.0:8000 --workers=2 --threads=4 --timeout=100 'app:create_app()'
