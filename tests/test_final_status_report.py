from pathlib import Path


REPORT = Path(__file__).resolve().parents[1] / "docs" / "FINAL_PROJECT_STATUS_AND_VERDICT.md"


def test_final_status_report_has_current_exact_main_release_baseline():
    text = REPORT.read_text(encoding="utf-8")
    assert "## Current exact-main baseline" in text
    assert "v1.0.0-rc.4" in text
    assert "15/15 required push workflows" in text
    assert "## Historical project-status snapshot" in text


def test_final_status_report_preserves_research_and_production_boundaries():
    text = REPORT.read_text(encoding="utf-8")
    for required in (
        "R1 — NOT ADMITTED / not proven",
        "R2 — OPEN",
        "R3 — NEGATIVE RESULT",
        "R4 — SAFETY CONTROLS, NO DETECTION LIFT",
        "Production LIVE:** NO-GO",
        "not production capacity",
        "does not prove independently administered",
    ):
        assert required in text
