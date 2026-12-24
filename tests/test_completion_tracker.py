import re
from pathlib import Path


def test_live_completion_tracker_covers_ordered_priorities_and_evidence():
    root = Path(__file__).resolve().parents[1]
    tracker = root / "TODO.md"
    text = tracker.read_text(encoding="utf-8")

    for section in (
        "## Priority 1 — Integrated validation",
        "## Priority 2 — Central research thesis (R1–R4)",
        "## Priority 3 — Operational readiness",
        "## Priority 4 — Final release and submission",
        "## Evidence ledger",
    ):
        assert section in text

    for task in (
        "R1 — GraphSAGE/provenance generalization",
        "R2 — Deterministic verifier ablation",
        "R3 — ICJ real-data triage",
        "R4 — Causal online TTA/drift",
        "P3.1 — Sustained mixed-workload load/backpressure/recovery",
        "P3.2 — Three-broker HA under sustained traffic",
        "P3.3 — Self-hostable backup/DR scripts, key custody and runbooks",
        "P3.4 — OIDC lifecycle/RBAC integration tests",
        "P3.5 — Self-hosted TLS/deployment configuration",
        "P4.1 — Documentation reconciliation",
        "P4.2 — Dataset manifest structural/source/license/hash/label audit",
        "P4.3 — Architecture/data-flow diagrams",
        "P4.4 — Clean-clone reproducibility baseline",
        "P4.5 — Final-year report, paper and presentation",
        "P4.6 — Final acceptance and release tag",
    ):
        assert task in text

    baseline = re.search(r"\*\*Tracker baseline:\*\* `([0-9a-f]{40})`", text)
    assert baseline, "TODO.md must record an exact 40-character tracker baseline"
    assert "Previous baseline reconciled" in text
    assert "zero-purchase" in text
    assert "synthetic-to-real claims" in text
    admission_gate = root / "docs/research/R2_GROUND_TRUTH_ADMISSION_GATE.md"
    assert "Public dataset screening" in admission_gate.read_text(encoding="utf-8")
    assert "Do not mark project 100% complete" in text
