from __future__ import annotations

from pathlib import Path

from eval.verify_demo_postgres_runtime import EXPECTED_TABLE_PRIVILEGES, RLS_TABLES


def test_demo_rls_schema_covers_all_seven_soc_tables():
    assert set(RLS_TABLES) == {
        "soc_records",
        "soc_incidents",
        "soc_decisions",
        "soc_audit_log",
        "soc_demo_runs",
        "soc_demo_run_events",
        "soc_demo_state",
    }


def test_demo_runtime_delete_grants_are_limited_to_reset_tables():
    delete_tables = {
        table for table, grants in EXPECTED_TABLE_PRIVILEGES.items()
        if grants["DELETE"]
    }
    assert delete_tables == {
        "demo.soc_records",
        "demo.soc_incidents",
        "demo.soc_decisions",
        "demo.soc_demo_runs",
    }
    assert all(not grants["TRUNCATE"] for grants in EXPECTED_TABLE_PRIVILEGES.values())
    assert not EXPECTED_TABLE_PRIVILEGES["demo.soc_records"]["UPDATE"]
    assert not EXPECTED_TABLE_PRIVILEGES["demo.soc_audit_log"]["UPDATE"]
    assert not EXPECTED_TABLE_PRIVILEGES["demo.soc_audit_log"]["DELETE"]
    assert not EXPECTED_TABLE_PRIVILEGES["demo.soc_demo_run_events"]["DELETE"]


def test_demo_reset_acceptance_requires_separate_reset_token_and_removes_old_run():
    source = (Path(__file__).resolve().parents[1] / "eval/verify_demo_postgres_runtime.py").read_text(encoding="utf-8")
    assert 'settings["DEMO_RESET_TOKEN"]' in source
    assert "token=reset_token" in source
    assert "wrong_token_status != 401" in source
    assert "operator_status != 401" in source
    assert "after_status != 404" in source
    assert "objects_deleted" in source
    assert "new_epoch" in source
