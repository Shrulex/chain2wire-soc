import pytest


def test_optional_river_exposes_uppercase_kswin_class():
    river_drift = pytest.importorskip("river.drift")
    assert hasattr(river_drift, "KSWIN")
    detector = river_drift.KSWIN(alpha=0.005, window_size=10, stat_size=5, seed=42)
    detector.update(0.1)
    assert hasattr(detector, "drift_detected")
