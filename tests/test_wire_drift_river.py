import pytest

from eval.run_traffic_drift_experiment import (
    generate_synthetic_flow_stream,
    run_synthetic_experiment,
)
from services.wire_ml.drift import EncryptedFlowDriftMonitor


class _PredicateDetector:
    def __init__(self, predicate):
        self.predicate = predicate
        self.drift_detected = False
        self.p_value = None

    def update(self, value):
        self.drift_detected = bool(self.predicate(value))
        self.p_value = 0.0001 if self.drift_detected else 0.5


def _synthetic_detector_factory(feature_name, alpha, window_size, stat_size, seed):
    predicates = {
        "mean_packet_bytes": lambda value: value > 900.0,
        "p95_iat_ms": lambda value: value < 25.0,
        "source_destination_byte_ratio": lambda value: value > 1.5,
        "packets_per_second": lambda value: value > 15.0,
    }
    return _PredicateDetector(predicates[feature_name])


def test_optional_river_exposes_uppercase_kswin_class():
    river_drift = pytest.importorskip("river.drift")
    assert hasattr(river_drift, "KSWIN")
    detector = river_drift.KSWIN(alpha=0.005, window_size=10, stat_size=5, seed=42)
    detector.update(0.1)
    assert hasattr(detector, "drift_detected")


def test_synthetic_flow_stream_is_reproducible_and_has_no_attack_labels():
    first = generate_synthetic_flow_stream(
        baseline_windows=24, shifted_windows=16, seed=77
    )
    second = generate_synthetic_flow_stream(
        baseline_windows=24, shifted_windows=16, seed=77
    )
    assert first == second
    assert len(first) == 40
    assert sum(row["phase"] == "baseline" for row in first) == 24
    assert sum(row["phase"] == "shifted_distribution" for row in first) == 16
    assert all("target_label" not in row and "attack_label" not in row for row in first)
    assert set(first[0]["features"]) == {
        "mean_packet_bytes",
        "p95_iat_ms",
        "source_destination_byte_ratio",
        "packets_per_second",
    }


def test_synthetic_drift_evaluator_reports_shift_not_malicious_activity():
    result = run_synthetic_experiment(
        baseline_windows=50,
        shifted_windows=30,
        family_alpha=0.01,
        window_size=10,
        stat_size=4,
        seed=42,
        detector_factory=_synthetic_detector_factory,
    )
    assert result["task"] == "distribution_shift_detection_only"
    assert result["dataset"]["attack_labels_present"] is False
    assert result["dataset"]["payload_bytes_used"] is False
    assert result["detector"]["per_feature_alpha_bonferroni"] == pytest.approx(0.0025)
    assert result["results"]["first_any_detection_index"] == 50
    assert result["results"]["first_any_detection_delay_windows"] == 0
    assert result["results"]["any_false_alarm_before_change"] is False
    for feature in result["results"]["per_feature"].values():
        assert feature["false_alarm_before_change"] is False
        assert feature["detected_after_change"] is True
        assert feature["detection_delay_windows"] == 0


def test_flow_drift_monitor_applies_warmup_and_familywise_alpha():
    class AlwaysDrift:
        drift_detected = True
        p_value = 0.001

        def update(self, value):
            return None

    monitor = EncryptedFlowDriftMonitor(
        feature_names=("one_feature",),
        family_alpha=0.005,
        window_size=3,
        stat_size=1,
        detector_factory=lambda *args: AlwaysDrift(),
    )
    first = monitor.update({"one_feature": 1.0}, window_id="w1", timestamp=1.0)
    second = monitor.update({"one_feature": 1.0}, window_id="w2", timestamp=2.0)
    third = monitor.update({"one_feature": 1.0}, window_id="w3", timestamp=3.0)
    assert first.drift_features == ()
    assert second.drift_features == ()
    assert third.drift_features == ("one_feature",)
    assert third.observations["one_feature"].p_value == pytest.approx(0.001)
    assert third.observations["one_feature"].value == pytest.approx(1.0)
    assert third.family_alpha == pytest.approx(0.005)
    assert third.per_feature_alpha == pytest.approx(0.005)


def test_flow_drift_monitor_rejects_missing_or_non_finite_features():
    monitor = EncryptedFlowDriftMonitor(
        feature_names=("mean_packet_bytes",),
        family_alpha=0.005,
        window_size=10,
        stat_size=3,
        detector_factory=lambda *args: _PredicateDetector(lambda value: False),
    )
    with pytest.raises(ValueError, match="missing"):
        monitor.update({}, window_id="w1", timestamp=1.0)
    with pytest.raises(ValueError, match="must be finite"):
        monitor.update(
            {"mean_packet_bytes": float("nan")},
            window_id="w1",
            timestamp=1.0,
        )
    with pytest.raises(ValueError, match="timestamp"):
        monitor.update(
            {"mean_packet_bytes": 1.0},
            window_id="w1",
            timestamp=float("inf"),
        )


def test_optional_river_flow_monitor_uses_bonferroni_adjusted_alpha():
    pytest.importorskip("river.drift")
    monitor = EncryptedFlowDriftMonitor(
        feature_names=("mean_packet_bytes", "p95_iat_ms"),
        family_alpha=0.008,
        window_size=20,
        stat_size=5,
        seed=42,
    )
    signal = None
    for index in range(25):
        signal = monitor.update(
            {
                "mean_packet_bytes": 650.0 if index < 10 else 1100.0,
                "p95_iat_ms": 40.0 if index < 10 else 12.0,
            },
            window_id=f"river-{index}",
            timestamp=float(index),
        )
    assert signal is not None
    assert signal.sample_count == 25
    assert signal.family_alpha == pytest.approx(0.008)
    assert signal.per_feature_alpha == pytest.approx(0.004)
    assert set(signal.observations) == {"mean_packet_bytes", "p95_iat_ms"}

def test_synthetic_drift_evaluator_rejects_attack_labels_and_non_chronological_time():
    from eval.run_traffic_drift_experiment import evaluate_synthetic_drift_stream

    records = generate_synthetic_flow_stream(
        baseline_windows=12, shifted_windows=8, seed=9
    )
    records[3]["timestamp_seconds"] = -1.0
    with pytest.raises(ValueError, match="chronological"):
        evaluate_synthetic_drift_stream(
            records,
            change_point_index=12,
            window_size=5,
            stat_size=2,
            detector_factory=_synthetic_detector_factory,
        )

    records = generate_synthetic_flow_stream(
        baseline_windows=12, shifted_windows=8, seed=9
    )
    records[4]["attack_label"] = 0
    with pytest.raises(ValueError, match="must not contain attack"):
        evaluate_synthetic_drift_stream(
            records,
            change_point_index=12,
            window_size=5,
            stat_size=2,
            detector_factory=_synthetic_detector_factory,
        )

def test_drift_signal_converts_to_typed_non_alert_soc_context():
    from services.wire_ml.soc_adapter import to_soc_drift_observation

    class AlwaysDrift:
        drift_detected = True
        p_value = 0.001

        def update(self, value):
            return None

    monitor = EncryptedFlowDriftMonitor(
        feature_names=("mean_packet_bytes", "p95_iat_ms"),
        family_alpha=0.008,
        window_size=2,
        stat_size=1,
        detector_factory=lambda *args: AlwaysDrift(),
    )
    monitor.update(
        {"mean_packet_bytes": 600.0, "p95_iat_ms": 40.0},
        window_id="quic-window-001",
        timestamp=1_700_000_000.0,
    )
    signal = monitor.update(
        {"mean_packet_bytes": 1000.0, "p95_iat_ms": 10.0},
        window_id="quic-window-001",
        timestamp=1_700_000_001.0,
    )

    record = to_soc_drift_observation(
        signal,
        scenario_id="scenario-001",
        dataset_id="synthetic-flow-v1",
        evidence_refs=["artifact://drift/window-001"],
    )

    assert record.event_type == "flow_drift_observation"
    assert record.window_id == "quic-window-001"
    assert record.sample_count == 2
    assert record.drift_features == ["mean_packet_bytes", "p95_iat_ms"]
    assert record.feature_p_values == {
        "mean_packet_bytes": 0.001,
        "p95_iat_ms": 0.001,
    }
    assert record.feature_values == {"mean_packet_bytes": 1000.0, "p95_iat_ms": 10.0}
    assert record.timestamp.isoformat() == "2023-11-14T22:13:21+00:00"
    assert record.commit_sha is None
    assert record.payload_bytes_used is False
    assert record.attack_labels_present is False
    assert record.online_model_adaptation is False


def test_soc_drift_adapter_accepts_only_explicit_provenance_fields():
    from services.wire_ml.soc_adapter import to_soc_drift_observation

    monitor = EncryptedFlowDriftMonitor(
        feature_names=("mean_packet_bytes",),
        family_alpha=0.005,
        window_size=2,
        stat_size=1,
        detector_factory=lambda *args: _PredicateDetector(lambda value: False),
    )
    signal = monitor.update(
        {"mean_packet_bytes": 1.0},
        window_id="window-1",
        timestamp=100.0,
    )
    record = to_soc_drift_observation(
        signal,
        scenario_id="scenario-001",
        commit_sha="a" * 40,
    )
    assert record.commit_sha == "a" * 40
    assert record.pr_id is None
    assert record.build_id is None
    assert record.container_id is None

