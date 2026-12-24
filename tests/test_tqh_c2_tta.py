import pytest

pytest.importorskip("numpy")
pytest.importorskip("pyarrow")
pytest.importorskip("pandas")
pytest.importorskip("sklearn")
pytest.importorskip("river")

import numpy as np
import pandas as pd

from eval.run_tqh_c2_tta import (
    _adversarial_replay_stress, binary_eligible_mask, causal_classifier_alert_delay,
    derive_features, labels_from_frame, metrics, select_threshold, temporal_drift_diagnostic,
)


def test_tqh_feature_engineering_excludes_nonfinite_rows_and_never_uses_identifiers():
    frame = pd.DataFrame({
        "orig_bytes": [100, 20, None],
        "resp_bytes": [50, 30, 2],
        "orig_pkts": [5, 2, 1],
        "resp_pkts": [4, 2, 1],
        "duration": [1.0, 0.5, 0.2],
        "orig_h": ["10.0.0.1"] * 3,
        "resp_h": ["10.0.0.2"] * 3,
    })
    features, valid = derive_features(frame)
    assert valid.tolist() == [True, True, False]
    assert features.shape == (2, 5)
    assert np.isfinite(features).all()


def test_tqh_labels_cross_check_published_binary_column():
    frame = pd.DataFrame({
        "label_raw": ["benign", "benign_external", "malicious_c2"],
        "y": [0, 0, 1],
    })
    assert labels_from_frame(frame).tolist() == [0, 0, 1]
    frame.loc[2, "y"] = 0
    with pytest.raises(ValueError, match="disagrees"):
        labels_from_frame(frame)


def test_threshold_selection_is_validation_fpr_constrained():
    labels = np.array([0, 0, 0, 1, 1, 1])
    probabilities = np.array([0.1, 0.2, 0.3, 0.6, 0.8, 0.9])
    threshold = select_threshold(labels, probabilities, max_fpr=0.0)
    assert threshold > 0.3
    result = metrics(labels, probabilities >= threshold)
    assert result["false_positive_rate"] == 0.0


def test_metrics_reports_confusion_and_rate_denominators():
    result = metrics(np.array([0, 0, 1, 1]), np.array([0, 1, 1, 0]))
    assert (result["tp"], result["fp"], result["fn"], result["tn"]) == (1, 1, 1, 1)
    assert result["false_positive_rate"] == 0.5
    assert result["recall"] == 0.5

def test_tqh_malicious_recon_is_excluded_from_c2_binary_task():
    frame = pd.DataFrame({
        "label_raw": ["benign", "malicious_recon", "malicious_c2"],
        "y": [0, 0, 1],
    })
    assert binary_eligible_mask(frame).tolist() == [True, False, True]



def test_temporal_drift_diagnostic_reports_post_onset_delay_and_pre_onset_signals():
    frame = pd.DataFrame({
        "capture_id": ["attack-a", "attack-a", "attack-a", "attack-a",
                       "attack-b", "attack-b", "benign"],
        "ts": [0.0, 2.0, 4.0, 9.0, 0.0, 3.0, 0.0],
    })
    labels = np.array([0, 0, 1, 1, 0, 1, 0])
    drift = np.array([True, False, False, True, False, False, True])
    result = temporal_drift_diagnostic(frame, labels, drift)

    assert result["attack_captures"] == 2
    assert result["attack_captures_with_post_onset_drift_signal"] == 1
    assert result["attack_captures_without_post_onset_drift_signal"] == 1
    assert result["attack_captures_with_pre_onset_drift_signal"] == 1
    assert result["median_post_onset_signal_delay_seconds"] == 5.0
    assert result["p95_post_onset_signal_delay_seconds"] == 5.0
    assert result["benign_captures"] == 1
    assert result["benign_captures_with_any_drift_signal"] == 1
    assert "not a classifier alert" in result["interpretation"]


def test_temporal_drift_diagnostic_rejects_misaligned_inputs_and_invalid_time():
    frame = pd.DataFrame({"capture_id": ["a"], "ts": [1.0]})
    with pytest.raises(ValueError, match="equal lengths"):
        temporal_drift_diagnostic(frame, np.array([0]), np.array([], dtype=bool))
    frame.loc[0, "ts"] = float("nan")
    with pytest.raises(ValueError, match="timestamps must be finite"):
        temporal_drift_diagnostic(frame, np.array([0]), np.array([False]))



def test_temporal_drift_diagnostic_handles_benign_only_capture_without_inventing_delay():
    frame = pd.DataFrame({
        "capture_id": ["benign-only", "benign-only"],
        "ts": [1.0, 2.0],
    })
    result = temporal_drift_diagnostic(
        frame,
        np.array([0, 0]),
        np.array([False, True]),
    )
    assert result["attack_captures"] == 0
    assert result["attack_captures_with_post_onset_drift_signal"] == 0
    assert result["median_post_onset_signal_delay_seconds"] is None
    assert result["benign_captures"] == 1
    assert result["benign_captures_with_any_drift_signal"] == 1



def test_causal_classifier_alert_delay_uses_first_post_onset_alert_only():
    frame = pd.DataFrame({
        "capture_id": ["attack-a", "attack-a", "attack-a", "attack-a",
                       "attack-b", "attack-b", "benign"],
        "ts": [0.0, 2.0, 4.0, 9.0, 0.0, 3.0, 0.0],
    })
    labels = np.array([0, 0, 1, 1, 0, 1, 0])
    predictions = np.array([True, False, False, True, False, False, True])
    result = causal_classifier_alert_delay(frame, labels, predictions)
    assert result["attack_captures"] == 2
    assert result["captures_with_post_onset_classifier_alert"] == 1
    assert result["captures_without_post_onset_classifier_alert"] == 1
    assert result["captures_with_pre_onset_classifier_alert"] == 1
    assert result["median_post_onset_alert_delay_seconds"] == 5.0


def test_causal_classifier_alert_delay_rejects_misaligned_and_nonfinite_inputs():
    frame = pd.DataFrame({"capture_id": ["a"], "ts": [float("nan")]})
    with pytest.raises(ValueError, match="equal lengths"):
        causal_classifier_alert_delay(frame, np.array([0]), np.array([], dtype=bool))
    with pytest.raises(ValueError, match="timestamps must be finite"):
        causal_classifier_alert_delay(frame, np.array([0]), np.array([False]))


def test_adversarial_replay_stress_distinguishes_confidence_and_trusted_gates():
    features = np.zeros((2, 5), dtype=np.float64)
    probabilities = np.asarray([0.05, 0.10], dtype=np.float64)
    result = _adversarial_replay_stress(features, probabilities, replay_rounds=5)
    assert result["attempted_attack_updates"] == 10
    assert result["confidence_only_gate_accepted_attack_updates"] == 10
    assert result["trusted_feedback_gate_accepted_attack_updates"] == 0
    assert result["confidence_only_final_update_count"] == 10
