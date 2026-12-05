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
