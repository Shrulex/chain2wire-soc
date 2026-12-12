import json

from eval.run_soc_demo import run_demo


def test_m8_demo_exercises_expected_soc_dispositions_and_sarif(tmp_path):
    report = run_demo(tmp_path)

    assert report["demo_version"] == "m8-soc-orchestrator-v3"
    assert report["not_a_performance_claim"] is True
    assert report["scenario_count"] == 8
    assert report["passed_scenarios"] == 8
    assert report["failed_scenarios"] == 0

    outcomes = {
        item["scenario_id"]: item["actual"]
        for item in report["scenarios"]
    }
    assert outcomes == {
        "m8-benign-no-alert": "NO_ALERT",
        "m8-code-only": "NEEDS_HUMAN",
        "m8-network-only": "NEEDS_HUMAN",
        "m8-linked-positive-verification": "ESCALATE_BLOCK",
        "m8-low-score-linked-no-exploit": "DISMISS_FP",
        "m8-cross-layer-timeout": "NEEDS_HUMAN",
        "m8-orphan-positive-verifier": "NEEDS_HUMAN",
        "m8-contradictory-verdicts": "NEEDS_HUMAN",
    }

    no_alert_case = next(
        item for item in report["scenarios"]
        if item["scenario_id"] == "m8-benign-no-alert"
    )
    assert no_alert_case["records_ingested"] == 1
    assert no_alert_case["incident_id"] is None
    assert no_alert_case["sarif_file"] is None

    summary_path = tmp_path / "summary.json"
    assert summary_path.exists()
    saved = json.loads(summary_path.read_text(encoding="utf-8"))
    assert saved["all_passed"] is True

    sarif_paths = list(tmp_path.glob("*.sarif.json"))
    assert len(sarif_paths) == 7
    for path in sarif_paths:
        sarif = json.loads(path.read_text(encoding="utf-8"))
        assert sarif["version"] == "2.1.0"
        assert sarif["runs"][0]["results"]
