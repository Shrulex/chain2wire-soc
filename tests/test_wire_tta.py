import pytest

from services.wire_ml.drift import KSWINMonitor
from services.wire_ml.tta import GatedFeatureAdapter


class FakeKSWIN:
    def __init__(self):
        self.p_value = 1.0
        self.drift_detected = False
        self.values = []

    def update(self, value):
        self.values.append(value)
        self.p_value = 0.001 if value > 10 else 0.5
        self.drift_detected = value > 10


def test_kswin_monitor_uses_uppercase_class_adapter_and_warmup_gate():
    detector = FakeKSWIN()
    monitor = KSWINMonitor(
        alpha=0.005, window_size=3, stat_size=2, detector=detector
    )
    first = monitor.update(1.0)
    second = monitor.update(11.0)
    third = monitor.update(12.0)

    assert first.warmed_up is False
    assert first.drift_detected is False
    assert second.drift_detected is False
    assert third.warmed_up is True
    assert third.drift_detected is True
    assert third.p_value == 0.001


def test_kswin_monitor_rejects_invalid_values_and_parameters():
    monitor = KSWINMonitor(
        alpha=0.005, window_size=4, stat_size=2, detector=FakeKSWIN()
    )
    with pytest.raises(ValueError, match="finite"):
        monitor.update(float("nan"))
    with pytest.raises(ValueError, match="alpha"):
        KSWINMonitor(alpha=0.05, detector=FakeKSWIN())


def test_adaptation_requires_drift_trust_and_low_anomaly_score():
    adapter = GatedFeatureAdapter(feature_count=2, max_updates=1)
    adapter.initialize([1.0, 2.0])

    no_drift = adapter.observe(
        [2.0, 3.0], drift_detected=False,
        anomaly_score=0.0, analyst_confirmed_benign=True,
    )
    no_trust = adapter.observe(
        [2.0, 3.0], drift_detected=True,
        anomaly_score=0.0, analyst_confirmed_benign=False,
    )
    suspicious = adapter.observe(
        [2.0, 3.0], drift_detected=True,
        anomaly_score=0.9, analyst_confirmed_benign=True,
    )
    accepted = adapter.observe(
        [2.0, 3.0], drift_detected=True,
        anomaly_score=0.05, analyst_confirmed_benign=True,
    )
    exhausted = adapter.observe(
        [2.1, 3.1], drift_detected=True,
        anomaly_score=0.05, analyst_confirmed_benign=True,
    )

    assert no_drift.reason == "no_drift"
    assert no_trust.reason == "missing_trusted_benign_feedback"
    assert suspicious.reason == "anomaly_score_above_threshold"
    assert accepted.accepted is True
    assert exhausted.reason == "adaptation_budget_exhausted"
    assert adapter.adaptation_count == 1


def test_adaptation_does_not_learn_from_untrusted_stream():
    adapter = GatedFeatureAdapter(feature_count=1)
    adapter.initialize([0.0])
    before = adapter.state["mean"][:]
    adapter.observe(
        [100.0], drift_detected=True,
        anomaly_score=0.99, analyst_confirmed_benign=False,
    )
    assert adapter.state["mean"] == before
