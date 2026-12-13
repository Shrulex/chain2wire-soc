from pathlib import Path


ROLE_SETUP = Path(__file__).resolve().parents[1] / "scripts" / "create_soc_runtime_role.sh"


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
