from pathlib import Path

import pytest

from services.soc.migrate import render_migration


MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "services"
    / "soc"
    / "migrations"
    / "0002_schema_bound_tenant_rls.sql"
)


@pytest.mark.parametrize(
    ("mode", "tenant"),
    [("demo", "DEMO"), ("live", "LIVE")],
)
def test_rls_migration_is_bound_to_the_selected_runtime_tenant(mode, tenant):
    source = MIGRATION.read_text(encoding="utf-8")
    rendered = render_migration(source, mode=mode)

    schema = mode.lower()
    assert f"tenant_value TEXT := '{tenant}'" in rendered
    assert f"schema_value TEXT := '{schema}'" in rendered
    assert "__SOC_TENANT__" not in rendered
    assert "__SOC_SCHEMA__" not in rendered
    assert "current_setting('app.soc_tenant'" not in rendered
    assert "WITH CHECK (tenant_id = " in rendered
    assert "FORCE ROW LEVEL SECURITY" in rendered


@pytest.mark.parametrize("mode", ["", "production", "test", "live-demo"])
def test_rls_migration_rejects_unrecognised_runtime_mode(mode):
    with pytest.raises(RuntimeError, match="SOC_MODE must be demo or live"):
        render_migration(MIGRATION.read_text(encoding="utf-8"), mode=mode)


def test_rls_migration_rejects_schema_that_does_not_match_runtime_mode():
    source = MIGRATION.read_text(encoding="utf-8")
    with pytest.raises(RuntimeError, match="SOC_DATABASE_SCHEMA must match SOC_MODE"):
        render_migration(source, mode="live", schema="demo")
