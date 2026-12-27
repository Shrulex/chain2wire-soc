from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from shared.schemas import (
    ApplicationProtocol,
    CodeSliceAlert,
    EncryptedFlowAlert,
    FlowDriftObservation,
    LayerSource,
    SandboxVerdict,
    TransportProtocol,
    VerificationVerdict,
)


def test_code_alert_has_shared_envelope_and_score_bounds():
    alert = CodeSliceAlert(
        scenario_id="scenario-001",
        pr_id="pr-42",
        commit_sha="a" * 40,
        source=LayerSource.NPM_PKG,
        repository="owner/repo",
        file_path="package/index.js",
        language="javascript",
        sink_symbol="child_process.exec",
        gnn_score=0.82,
        sliced_code="exec(command)",
    )
    assert alert.event_id
    assert alert.schema_version == "0.1.0"
    assert alert.timestamp.tzinfo is not None
    assert alert.gnn_score == 0.82


def test_code_alert_rejects_out_of_range_score():
    with pytest.raises(ValidationError):
        CodeSliceAlert(
            scenario_id="s1", source="npm_pkg", repository="a/b",
            file_path="x.js", language="javascript", sink_symbol="exec",
            gnn_score=1.2, sliced_code="x",
        )


def test_flow_separates_transport_from_application_protocol():
    alert = EncryptedFlowAlert(
        scenario_id="s1",
        transport_protocol=TransportProtocol.QUIC,
        application_protocol=ApplicationProtocol.DOH,
        anomaly_score=0.91,
        model_version="mock-0.1",
        flow_feature_ref="artifact://flow-001",
    )
    assert alert.transport_protocol == "quic"
    assert alert.application_protocol == "doh"


@pytest.mark.parametrize(
    "verdict",
    [
        VerificationVerdict.PASS_EXPLOIT,
        VerificationVerdict.NO_EXPLOIT,
        VerificationVerdict.HARNESS_ERROR,
        VerificationVerdict.TIMEOUT,
        VerificationVerdict.INCONCLUSIVE,
    ],
)
def test_all_verification_outcomes_are_preserved(verdict):
    result = SandboxVerdict(
        event_id="event-1",
        scenario_id="s1",
        alert_id="alert-1",
        sandbox_type="package_trace",
        verdict=verdict,
        harness_version="worker-0.1",
        execution_ms=25,
    )
    assert result.verdict == verdict.value


def test_naive_timestamp_is_rejected():
    with pytest.raises(ValidationError):
        CodeSliceAlert(
            event_id="event-1",
            scenario_id="s1",
            timestamp=datetime(2026, 12, 4),
            source="npm_pkg",
            repository="a/b",
            file_path="x.js",
            language="javascript",
            sink_symbol="exec",
            gnn_score=0.5,
            sliced_code="x",
        )

def _flow_drift_observation(**overrides):
    values = {
        "event_id": "drift-event-001",
        "scenario_id": "scenario-001",
        "window_id": "window-0001",
        "detector": "river_kswin",
        "sample_count": 150,
        "feature_names": [
            "mean_packet_bytes",
            "p95_iat_ms",
            "packets_per_second",
            "source_destination_byte_ratio",
        ],
        "drift_features": ["mean_packet_bytes", "p95_iat_ms"],
        "feature_values": {
            "mean_packet_bytes": 128.0,
            "p95_iat_ms": 14.5,
            "packets_per_second": 8.0,
            "source_destination_byte_ratio": 1.2,
        },
        "feature_p_values": {
            "mean_packet_bytes": 0.001,
            "p95_iat_ms": 0.002,
            "packets_per_second": 0.42,
            "source_destination_byte_ratio": None,
        },
        "family_alpha": 0.01,
        "per_feature_alpha": 0.0025,
        "dataset_id": "synthetic-flow-v1",
        "payload_bytes_used": False,
        "attack_labels_present": False,
        "online_model_adaptation": False,
    }
    values.update(overrides)
    return FlowDriftObservation(**values)


def test_flow_drift_observation_is_context_not_an_alert():
    observation = _flow_drift_observation()
    assert observation.event_type == "flow_drift_observation"
    assert observation.source == "wire_flow"
    assert observation.drift_features == ["mean_packet_bytes", "p95_iat_ms"]
    assert observation.payload_bytes_used is False
    assert observation.attack_labels_present is False
    assert observation.online_model_adaptation is False


@pytest.mark.parametrize(
    "overrides",
    [
        {"payload_bytes_used": True},
        {"attack_labels_present": True},
        {"online_model_adaptation": True},
        {"drift_features": ["unobserved_feature"]},
        {"feature_values": {"mean_packet_bytes": 128.0}},
        {"feature_values": {
            "mean_packet_bytes": 128.0,
            "p95_iat_ms": True,
            "packets_per_second": 8.0,
            "source_destination_byte_ratio": 1.2,
        }},
        {"per_feature_alpha": 0.005},
        {"feature_p_values": {"mean_packet_bytes": 0.1}},
        {"feature_p_values": {
            "mean_packet_bytes": 1.5,
            "p95_iat_ms": 0.1,
            "packets_per_second": 0.1,
            "source_destination_byte_ratio": 0.1,
        }},
        {"feature_p_values": {
            "mean_packet_bytes": True,
            "p95_iat_ms": 0.1,
            "packets_per_second": 0.1,
            "source_destination_byte_ratio": 0.1,
        }},
    ],
)
def test_flow_drift_observation_rejects_invalid_or_unsafe_metadata(overrides):
    with pytest.raises(ValidationError):
        _flow_drift_observation(**overrides)



def test_flow_drift_observation_retains_payload_minimized_numeric_feature_snapshot():
    observation = _flow_drift_observation()
    assert observation.feature_values["mean_packet_bytes"] == 128.0
    assert set(observation.feature_values) == set(observation.feature_names)
