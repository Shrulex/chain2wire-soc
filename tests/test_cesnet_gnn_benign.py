import pytest

pytest.importorskip("torch")
pytest.importorskip("torch_geometric")
pytest.importorskip("cesnet_datazoo")
pytest.importorskip("pandas")
pytest.importorskip("numpy")

import numpy as np

from eval.run_cesnet_gnn_benign import (
    AffineScaler, _benign_validation_threshold, _feature_shift_summary,
    _known_service_classes, _wilson_interval,
)


class _Dataset:
    available_classes = [
        "google", "youtube", "facebook", "default-background",
        "google-background", "facebook-background", "unknown",
    ]


def test_cesnet_known_service_cohort_excludes_background_and_unknown():
    assert _known_service_classes(_Dataset()) == ["facebook", "google", "youtube"]


def test_checkpoint_affine_scaler_matches_standard_z_score():
    scaler = AffineScaler([2.0, 4.0], [2.0, 4.0])
    result = scaler.transform(np.array([[4.0, 8.0], [0.0, 0.0]]))
    assert result.tolist() == [[1.0, 1.0], [-1.0, -1.0]]


def test_wilson_interval_is_bounded_and_non_degenerate():
    low, high = _wilson_interval(5, 100)
    assert 0.0 <= low < 0.05 < high <= 1.0



def test_independent_benign_tta_is_prediction_before_update_and_records_limits():
    pytest.importorskip("river")
    from types import SimpleNamespace
    from eval.run_cesnet_gnn_benign import _logistic_tta_benign_evaluation

    record = SimpleNamespace(
        capture_id="W-2022-44:2022-10-31",
        edge_features=np.asarray([
            [0.0, 0.0, 0.0, 0.0, 0.0],
            [1.0, 1.0, 1.0, 1.0, 1.0],
            [2.0, 2.0, 2.0, 2.0, 2.0],
        ], dtype=np.float64),
    )
    baseline = {
        "coefficients": [[0.1, 0.1, 0.1, 0.1, 0.1]],
        "intercept": [-1.0],
    }
    result = _logistic_tta_benign_evaluation(
        [record], AffineScaler([0.0] * 5, [1.0] * 5),
        baseline, 0.5, seed=42,
    )
    assert result["target_benign_flows"] == 3
    assert result["max_updates_per_day"] == 100
    assert result["attack_recall_and_poisoning_rate"].startswith("not estimable")
    assert result["feedback_source"].startswith("model probability")
    assert 0.0 <= result["frozen_false_positive_rate"] <= 1.0
    assert 0.0 <= result["adapted_false_positive_rate"] <= 1.0



def test_benign_threshold_respects_empirical_fpr_budget_with_ties():
    scores = np.asarray([0.1] * 90 + [0.8] * 10, dtype=np.float64)
    threshold = _benign_validation_threshold(scores, max_fpr=0.05)
    assert np.mean(scores >= threshold) <= 0.05
    assert threshold > 0.8


def test_benign_threshold_rejects_invalid_scores_and_budget():
    with pytest.raises(ValueError):
        _benign_validation_threshold(np.asarray([0.1, np.nan]))
    with pytest.raises(ValueError):
        _benign_validation_threshold(np.asarray([0.1, 0.2]), max_fpr=1.0)


def test_feature_shift_summary_reports_standardized_domain_shift():
    values = np.asarray([[0.0, 2.0], [4.0, 6.0]], dtype=np.float64)
    report = _feature_shift_summary(values, [0.0, 0.0], [1.0, 2.0], ["a", "b"])
    assert report["a"]["mean_z"] == 2.0
    assert report["b"]["mean_z"] == 2.0
    assert report["a"]["fraction_absolute_z_over_3"] == 0.5
