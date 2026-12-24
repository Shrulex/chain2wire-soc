import pytest

pytest.importorskip("torch")
pytest.importorskip("torch_geometric")
pytest.importorskip("cesnet_datazoo")
pytest.importorskip("pandas")
pytest.importorskip("numpy")

import numpy as np

from eval.run_cesnet_gnn_benign import AffineScaler, _known_service_classes, _wilson_interval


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
