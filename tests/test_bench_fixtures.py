from lab.chain2wire_bench.validate import load_and_validate


def test_benchmark_scenarios_are_valid_and_complete():
    document = load_and_validate()
    scenarios = {item["scenario_id"]: item for item in document["scenarios"]}

    assert len(scenarios) == 6
    assert scenarios["bench-benign-001"]["expected_layer"] == "benign"
    assert scenarios["bench-code-only-002"]["expected_layer"] == "code_only"
    assert scenarios["bench-network-only-003"]["expected_layer"] == "network_only"
    assert scenarios["bench-cross-layer-004"]["expected_layer"] == "cross_layer"
    assert scenarios["bench-harness-error-005"]["expected_m4_verdict"] == "HARNESS_ERROR"
    assert scenarios["bench-timeout-006"]["expected_m4_verdict"] == "TIMEOUT"


def test_benchmark_fixture_notice_disclaims_execution():
    document = load_and_validate()
    assert "do not execute package hooks" in document["notice"]
