#!/bin/bash
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv mig MIGRATION_PASSWORD
\getenv app APP_PASSWORD
CREATE ROLE vu_migracion LOGIN PASSWORD :'mig';
CREATE ROLE vu_app LOGIN PASSWORD :'app';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CREATE, USAGE ON SCHEMA public TO vu_migracion;
GRANT USAGE ON SCHEMA public TO vu_app;
ALTER DEFAULT PRIVILEGES FOR ROLE vu_migracion IN SCHEMA public GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO vu_app;
ALTER DEFAULT PRIVILEGES FOR ROLE vu_migracion IN SCHEMA public GRANT USAGE,SELECT ON SEQUENCES TO vu_app;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
SQL
if [ "$DEMO" = 1 ]; then
  createdb --username "$POSTGRES_USER" -O vu_migracion visor_test
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" -d visor_test -c 'CREATE EXTENSION postgis; CREATE EXTENSION pg_trgm;'
fi
