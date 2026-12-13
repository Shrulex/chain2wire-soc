#!/bin/sh
set -eu

validate_identifier() {
  case "$1" in
    ''|[!a-z]*|*[!a-z0-9_]*)
      echo "Invalid PostgreSQL role identifier" >&2
      exit 1
      ;;
  esac
}

: "${DEMO_POSTGRES_RUNTIME_USER:?DEMO_POSTGRES_RUNTIME_USER is required}"
: "${DEMO_POSTGRES_RUNTIME_PASSWORD:?DEMO_POSTGRES_RUNTIME_PASSWORD is required}"
validate_identifier "$DEMO_POSTGRES_RUNTIME_USER"

psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=ON_ERROR_STOP=1 \
  --set=runtime_user="$DEMO_POSTGRES_RUNTIME_USER" \
  --set=runtime_password="$DEMO_POSTGRES_RUNTIME_PASSWORD" <<'SQL'
SELECT format(
  'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
  :'runtime_user', :'runtime_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'runtime_user')
\gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'runtime_user') \gexec
SQL

echo "Created DEMO runtime role with NOBYPASSRLS; schema/table grants are applied after migration."
