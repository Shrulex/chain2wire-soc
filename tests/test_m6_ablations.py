from eval.run_ablations import run_all


def test_provenance_matching_outperforms_scenario_only_grouping_on_fixture():
    result = run_all(seed=42)
    experiment = result["experiments"]["M6-E1-provenance"]

    explicit = experiment["explicit_identifier_matching"]
    scenario_only = experiment["scenario_only_grouping_baseline"]

    assert explicit["precision"] == 1.0
    assert explicit["recall"] == 1.0
    assert explicit["false_positive"] == 0
    assert scenario_only["false_positive"] > explicit["false_positive"]


def test_full_dialectical_triage_matches_synthetic_disposition_oracle():
    result = run_all(seed=42)
    experiment = result["experiments"]["M6-E2-dialectical-triage"]

    full = experiment["full_investigator_challenger_judge"]
    score_only = experiment["score_threshold_baseline"]
    correlation_only = experiment["cross_layer_without_verification_baseline"]

    assert full["accuracy"] == 1.0
    assert full["false_escalations"] == 0
    assert full["false_dismissals"] == 0
    assert full["accuracy"] > score_only["accuracy"]
    assert full["accuracy"] > correlation_only["accuracy"]


def test_gated_tta_reduces_synthetic_benign_fps_without_hiding_attack_bursts():
    result = run_all(seed=42)
    experiment = result["experiments"]["M6-E3-gated-tta"]

    frozen = experiment["frozen_model"]
    adapted = experiment["gated_feature_tta"]

    assert adapted["benign_false_positive_rate"] < frozen["benign_false_positive_rate"]
    assert adapted["attack_recall"] >= frozen["attack_recall"]
    assert adapted["accepted_trusted_benign_updates"] == 40
    assert adapted["rejected_untrusted_attack_updates"] == 10


def test_m6_results_are_reproducible_for_a_fixed_seed():
    first = run_all(seed=123)
    second = run_all(seed=123)

    assert first == second
    assert len(first["fixture_sha256"]) == 64


def test_current_fixture_is_v2_and_all_oracle_rows_are_accounted_for():
    result = run_all(seed=42)
    assert result["fixture_version"] == "m6-soc-synthetic-v2"
    assert result["scenario_count"] == 16

    triage = result["experiments"]["M6-E2-dialectical-triage"]
    full = triage["full_investigator_challenger_judge"]
    matrix = full["confusion_matrix"]
    assert sum(sum(row.values()) for row in matrix.values()) == 16
    assert len(triage["per_scenario"]) == 16
    assert set(triage["per_scenario"][0]) == {
        "scenario_id", "ground_truth_disposition", "m5_disposition",
        "explicit_code_flow_edge", "ground_truth_cross_layer_link",
        "linked_alert_ids", "verifier_count",
    }


def test_m6_v2_tta_gate_records_all_updates_and_rejects_untrusted_attacks():
    result = run_all(seed=42)
    tta = result["experiments"]["M6-E3-gated-tta"]["gated_feature_tta"]
    assert tta["accepted_trusted_benign_updates"] == 40
    assert tta["rejected_untrusted_attack_updates"] == 10
    assert tta["adaptation_count"] == 40
    assert len(tta["final_mean"]) == 2
    assert len(tta["final_variance"]) == 2
