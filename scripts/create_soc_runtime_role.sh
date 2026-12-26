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

-- Remove broad deletion grants left by earlier role-bootstrap versions.
SELECT format(
  'REVOKE DELETE, TRUNCATE ON ALL TABLES IN SCHEMA %I FROM %I',
  :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'REVOKE DELETE, TRUNCATE ON ALL TABLES IN SCHEMA public FROM %I',
  :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA %I REVOKE DELETE, TRUNCATE ON TABLES FROM %I',
  :'migration_owner', :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA public REVOKE ALL ON TABLES FROM %I',
  :'migration_owner', :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA public REVOKE ALL ON SEQUENCES FROM %I',
  :'migration_owner', :'runtime_user'
) \gexec
SELECT format(
  'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM %I',
  :'runtime_user'
) \gexec
SELECT format(
  'REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM %I',
  :'runtime_user'
) \gexec

-- The shared SOC schema is tenant-scoped and never grants DELETE by default.
SELECT format('GRANT USAGE ON SCHEMA %I TO %I', :'schema_name', :'runtime_user') \gexec
SELECT format(
  'GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA %I TO %I',
  :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA %I TO %I',
  :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA %I GRANT SELECT, INSERT, UPDATE ON TABLES TO %I',
  :'migration_owner', :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA %I GRANT USAGE, SELECT ON SEQUENCES TO %I',
  :'migration_owner', :'schema_name', :'runtime_user'
) \gexec

-- SOC records, audit entries, demo event history and migration metadata are immutable
-- to the runtime role. Reset is handled by the explicit DEMO-only grants below.
SELECT format(
  'REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE %I.soc_schema_migrations FROM %I',
  :'schema_name', :'runtime_user'
) \gexec
SELECT format(
  'REVOKE UPDATE, DELETE, TRUNCATE ON TABLE %I.soc_records, %I.soc_audit_log, %I.soc_demo_run_events FROM %I',
  :'schema_name', :'schema_name', :'schema_name', :'runtime_user'
) \gexec

-- LIVE has no access to DEMO simulator state, runs or reset controls.
SELECT format(
  'REVOKE ALL PRIVILEGES ON TABLE %I.soc_demo_runs, %I.soc_demo_run_events, %I.soc_demo_state FROM %I',
  :'schema_name', :'schema_name', :'schema_name', :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec

-- The interactive DEMO reset may delete only its own record, decision, incident
-- and run rows. Foreign-key cascades remove child evidence/event rows.
SELECT format(
  'GRANT DELETE ON TABLE %I.soc_records, %I.soc_decisions, %I.soc_incidents, %I.soc_demo_runs TO %I',
  :'schema_name', :'schema_name', :'schema_name', :'schema_name', :'runtime_user'
)
WHERE :'schema_name' = 'demo'
\gexec

-- The dedicated LIVE API uses a short allow-list of public-schema tables. DEMO
-- receives schema usage only; it does not inherit the LIVE data-plane grants.
SELECT format('GRANT USAGE ON SCHEMA public TO %I', :'runtime_user') \gexec
SELECT format(
  'GRANT SELECT ON TABLE public.live_schema_migrations TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT SELECT, INSERT ON TABLE public.live_events, public.live_alerts, public.live_incident_evidence, public.live_audit_log TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT SELECT, INSERT, UPDATE ON TABLE public.live_incidents, public.live_worker_heartbeats TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.live_rate_limits TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT SELECT, INSERT, DELETE ON TABLE public.live_soar_rate_limits TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT SELECT, INSERT, DELETE ON TABLE public.live_token_revocations TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT SELECT, INSERT, UPDATE ON TABLE public.live_tta_model_state, public.live_tta_candidates TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT SELECT, INSERT ON TABLE public.live_tta_audit TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SELECT format(
  'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO %I',
  :'runtime_user'
)
WHERE :'schema_name' = 'live'
\gexec
SQL

echo "Runtime role $SOC_DATABASE_RUNTIME_USER is NOBYPASSRLS with append-only evidence/audit and mode-scoped delete permissions for $SOC_DATABASE_SCHEMA."
