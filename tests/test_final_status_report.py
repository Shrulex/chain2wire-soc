import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs" / "FINAL_PROJECT_STATUS_AND_VERDICT.md"
LEDGER = ROOT / "docs" / "AUTONOMOUS_STATE_LEDGER.json"


def test_final_status_matches_machine_readable_audit_ledger():
    report = REPORT.read_text(encoding="utf-8")
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    sha = ledger["last_audited_sha"]
    assert re.fullmatch(r"[0-9a-f]{40}", sha)
    assert f"Audited main HEAD:** `{sha}`" in report
    assert ledger["latest_release_tag"] in report
    assert ledger["repo_visibility"] in report
    assert ledger["active_prs"] == []
    assert "**Open pull requests:** 0 at audit." in report
    assert len(ledger["last_ci_matrix"]) == 15
    assert all(item["head_sha"] == sha and item["conclusion"] == "success" for item in ledger["last_ci_matrix"])


def test_final_status_preserves_research_and_production_boundaries():
    text = REPORT.read_text(encoding="utf-8")
    for required in (
        "R1 — NOT ADMITTED / incomplete",
        "R2 — BLOCKED_EXTERNAL",
        "R3 — NEGATIVE_RESULT_VERIFIED",
        "R4 — NEGATIVE_RESULT_VERIFIED",
        "Production LIVE remains **NO-GO**",
        "tta_adapted=false",
        "685 non-literal references, 78 Parquet offsets and 4 blank lines remain",
    ):
        assert required in text
