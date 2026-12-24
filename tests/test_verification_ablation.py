from eval.run_deterministic_verification_ablation import evaluate_scenarios


def _rows():
    return [
        {
            "scenario_id": "attack-correlated", "ground_truth_attack": True,
            "code_score": 0.85, "flow_score": 0.82,
            "explicit_cross_layer_edge": True,
            "forge_verdict": "PASS_EXPLOIT", "strace_verdict": "PASS_EXPLOIT",
        },
        {
            "scenario_id": "attack-provenance-mismatch", "ground_truth_attack": True,
            "code_score": 0.80, "flow_score": 0.80,
            "explicit_cross_layer_edge": False,
            "forge_verdict": "PASS_EXPLOIT", "strace_verdict": "PASS_EXPLOIT",
        },
        {
            "scenario_id": "benign-correlated", "ground_truth_attack": False,
            "code_score": 0.12, "flow_score": 0.18,
            "explicit_cross_layer_edge": True,
            "forge_verdict": "NO_EXPLOIT", "strace_verdict": "NO_EXPLOIT",
        },
        {
            "scenario_id": "benign-flow-noise", "ground_truth_attack": False,
            "code_score": 0.10, "flow_score": 0.90,
            "explicit_cross_layer_edge": False,
            "forge_verdict": "NO_EXPLOIT", "strace_verdict": "NO_EXPLOIT",
        },
    ]


def test_verification_ablation_compares_all_four_conditions_on_same_cases():
    result = evaluate_scenarios(_rows())

    assert result["score_only"] == {
        "samples": 4, "tp": 2, "fp": 1, "fn": 0, "tn": 1,
        "precision": 2 / 3, "recall": 1.0, "f1": 0.8,
        "false_positive_rate": 0.5, "accuracy": 0.75,
    }
    assert result["provenance_only_plus_score"]["tp"] == 1
    assert result["provenance_only_plus_score"]["fn"] == 1
    assert result["deterministic_verification_only"]["tp"] == 2
    assert result["deterministic_verification_only"]["fp"] == 0
    assert result["provenance_plus_deterministic_verification"]["fn"] == 1
    assert [row["scenario_id"] for row in result["prediction_rows"]] == [
        "attack-correlated", "attack-provenance-mismatch",
        "benign-correlated", "benign-flow-noise",
    ]


def test_verification_ablation_rejects_empty_or_misaligned_inputs():
    import pytest

    with pytest.raises(ValueError, match="non-empty"):
        evaluate_scenarios([])
