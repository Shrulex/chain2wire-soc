from __future__ import annotations

from pathlib import Path


def test_dual_runtime_workflow_runs_demo_postgres_rls_and_reset_verifier():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/dual-runtime-compose-integration.yml"
    ).read_text(encoding="utf-8")
    assert "eval/verify_demo_postgres_runtime.py" in workflow
    assert "tests/test_demo_postgres_runtime.py" in workflow
    assert "python -m eval.verify_demo_postgres_runtime" in workflow
    assert workflow.index("python -m eval.verify_data_plane_isolation demo") < workflow.index(
        "python -m eval.verify_demo_postgres_runtime"
    )
