import pytest

pytest.importorskip("numpy")
pytest.importorskip("pyarrow")
pytest.importorskip("pandas")
pytest.importorskip("sklearn")
pytest.importorskip("river")

import numpy as np
import pandas as pd

from eval.run_tqh_c2_tta import binary_eligible_mask, derive_features, labels_from_frame, metrics, select_threshold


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
    assert labels_from_frame(frame).tolist() == [0, 0, 1, 1]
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
