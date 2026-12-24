from pathlib import Path


def test_remaining_completion_tracker_covers_requested_workstreams():
    tracker = Path(__file__).resolve().parents[1] / "TODO.md"
    text = tracker.read_text(encoding="utf-8")

    for section in (
        "## Research evaluations",
        "## Production LIVE readiness",
        "## Closure and release gates",
        "## Evidence ledger",
    ):
        assert section in text

    for task in (
        "R1 — Trained graph/GNN effectiveness evaluation",
        "R2 — Deterministic verification ablation",
        "R3 — Real-data Investigate–Challenge–Judge comparison",
        "R4 — Independent benign benchmark and TTA evaluation",
        "P1 — Off-host disaster recovery",
        "P2 — Multi-broker HA",
        "P3 — External identity lifecycle/RBAC",
        "P4 — Automated security audit and load benchmarks",
        "C1 — End-to-end regression",
        "C2 — Documentation and artifact ledger",
        "C3 — Final review",
    ):
        assert task in text

    assert "zero-purchase" in text
    assert "no synthetic-to-real claims" in text
    assert "Do not mark any remaining row complete" in text or (
        "does not mark any remaining row complete" in text
    )
