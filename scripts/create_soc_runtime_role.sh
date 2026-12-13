#!/bin/sh
set -eu

: "${SOC_DATABASE_ADMIN_URL:?SOC_DATABASE_ADMIN_URL is required}"
: "${SOC_DATABASE_RUNTIME_USER:?SOC_DATABASE_RUNTIME_USER is required}"
: "${SOC_DATABASE_RUNTIME_PASSWORD:?SOC_DATABASE_RUNTIME_PASSWORD is required}"
: "${SOC_DATABASE_SCHEMA:?SOC_DATABASE_SCHEMA is required}"
: "${SOC_DATABASE_MIGRATION_OWNER:?SOC_DATABASE_MIGRATION_OWNER is required}"

validate_identifier() {
  value="$1"
  case "$value" in
    ''|[!a-z]*|*[!a-z0-9_]*)
      echo "Unsafe PostgreSQL identifier: $value" >&2
      exit 1
      ;;
  esac
}
validate_identifier "$SOC_DATABASE_RUNTIME_USER"
validate_identifier "$SOC_DATABASE_SCHEMA"
validate_identifier "$SOC_DATABASE_MIGRATION_OWNER"

psql "$SOC_DATABASE_ADMIN_URL" --set=ON_ERROR_STOP=1 \
  --set=runtime_user="$SOC_DATABASE_RUNTIME_USER" \
  --set=runtime_password="$SOC_DATABASE_RUNTIME_PASSWORD" \
  --set=schema_name="$SOC_DATABASE_SCHEMA" \
  --set=migration_owner="$SOC_DATABASE_MIGRATION_OWNER" <<'SQL'
SELECT format(
  'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
  :'runtime_user', :'runtime_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'runtime_user')
\gexec
SELECT format(
  'ALTER ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
  :'runtime_user', :'runtime_password'
) \gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'runtime_user') \gexec
SELECT format('GRANT USAGE ON SCHEMA %I TO %I', :'schema_name', :'runtime_user') \gexec
SELECT format(
  'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA %I TO %I',
  :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA %I TO %I',
  :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA %I GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO %I',
  :'migration_owner', :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA %I GRANT USAGE, SELECT ON SEQUENCES TO %I',
  :'migration_owner', :'schema_name', :'runtime_user'
) \gexec
SELECT format('GRANT USAGE ON SCHEMA public TO %I', :'runtime_user') \gexec
SELECT format(
  'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO %I',
  :'runtime_user'
) \gexec
SELECT format(
  'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO %I',
  :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO %I',
  :'migration_owner', :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO %I',
  :'migration_owner', :'runtime_user'
) \gexec
SQL

echo "Runtime role $SOC_DATABASE_RUNTIME_USER is NOBYPASSRLS with schema-scoped grants on $SOC_DATABASE_SCHEMA."
