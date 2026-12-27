from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROLE_SETUP = ROOT / "scripts" / "create_soc_runtime_role.sh"
RLS_MIGRATION = ROOT / "services" / "soc" / "migrations" / "0002_schema_bound_tenant_rls.sql"
LIVE_TTA_MIGRATION = ROOT / "services" / "live" / "migrations" / "0007_live_tta_quarantine.sql"


def test_runtime_role_is_not_granted_schema_wide_delete_or_truncate():
    script = ROLE_SETUP.read_text(encoding="utf-8")

    assert "NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS" in script
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA" not in script
    assert "REVOKE DELETE, TRUNCATE ON ALL TABLES IN SCHEMA %I FROM %I" in script


def test_demo_reset_delete_is_limited_to_the_four_reset_tables():
    script = ROLE_SETUP.read_text(encoding="utf-8")

    assert (
        "GRANT DELETE ON TABLE %I.soc_records, %I.soc_decisions, "
        "%I.soc_incidents, %I.soc_demo_runs TO %I"
    ) in script
    assert "WHERE :'schema_name' = 'demo'" in script
    assert "REVOKE ALL PRIVILEGES ON TABLE %I.soc_demo_runs" in script
    assert "soc_audit_log" in script
    assert "soc_demo_run_events" in script


def test_live_public_delete_is_limited_to_rate_limit_retention():
    script = ROLE_SETUP.read_text(encoding="utf-8")

    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.live_rate_limits TO %I" in script
    assert "GRANT SELECT, INSERT, DELETE ON TABLE public.live_soar_rate_limits TO %I" in script
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public" not in script
    assert "WHERE :'schema_name' = 'live'" in script


def test_live_and_soc_audit_ledgers_are_not_mutable_by_runtime_roles():
    script = ROLE_SETUP.read_text(encoding="utf-8")

    assert "REVOKE UPDATE, DELETE, TRUNCATE ON TABLE %I.soc_records, %I.soc_audit_log, %I.soc_demo_run_events" in script
    assert "public.live_audit_log" in script
    assert "public.live_schema_migrations" in script


def test_runtime_rls_policies_are_not_controlled_by_a_client_mutable_guc():
    migration = RLS_MIGRATION.read_text(encoding="utf-8")

    assert "__SOC_TENANT__" in migration
    assert "__SOC_SCHEMA__" in migration
    assert "schema_value TEXT := '__SOC_SCHEMA__'" in migration
    assert "USING (tenant_id = %L)" in migration
    assert "WITH CHECK (tenant_id = %L)" in migration
    assert "current_setting('app.soc_tenant'" not in migration



def test_runtime_rls_migration_removes_legacy_permissive_policies():
    migration = RLS_MIGRATION.read_text(encoding="utf-8")

    assert "FROM pg_policies" in migration
    assert "DROP POLICY %I ON %I.%I" in migration
    assert "PostgreSQL OR-combines permissive policies" in migration


def test_live_tta_runtime_grants_are_minimal_and_audit_is_append_only():
    script = ROLE_SETUP.read_text(encoding="utf-8")

    assert (
        "GRANT SELECT, INSERT, UPDATE ON TABLE public.live_tta_model_state, "
        "public.live_tta_candidates TO %I"
    ) in script
    assert "GRANT SELECT, INSERT ON TABLE public.live_tta_audit TO %I" in script
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.live_tta_audit" not in script
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.live_tta_candidates" not in script



def test_live_tta_migration_allows_drift_observations_as_non_alert_context():
    migration = LIVE_TTA_MIGRATION.read_text(encoding="utf-8")

    assert "ALTER TABLE live_events" in migration
    assert "'flow_drift_observation'" in migration
    assert "flow_alert" in migration
    assert "CREATE TABLE IF NOT EXISTS live_tta_candidates" in migration
