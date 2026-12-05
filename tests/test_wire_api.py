from copy import deepcopy

from fastapi.testclient import TestClient

from services.wire_ml.main import create_app


def window_payload():
    return {
        "flow_id": "flow-test-001",
        "window_id": "window-test-001",
        "capture_id": "capture-test-001",
        "scenario_id": "scenario-test-001",
        "src_ip": "192.0.2.10",
        "src_port": 53000,
        "dst_ip": "198.51.100.20",
        "dst_port": 443,
        "transport_protocol": "udp",
        "application_protocol": "unknown",
        "feature_version": "0.1.0",
        "window_index": 0,
        "timestamp_start": 1.0,
        "timestamp_end": 1.2,
        "packet_count": 3,
        "packet_size_signed_log": [4.0, -5.0, 4.1, 0.0],
        "inter_arrival_log_ms": [0.0, 2.4, 2.4, 0.0],
        "direction": [1.0, -1.0, 1.0, 0.0],
        "mask": [1.0, 1.0, 1.0, 0.0],
        "summary_features": {
            "packet_count": 3.0,
            "total_bytes": 420.0,
            "source_bytes": 220.0,
            "destination_bytes": 200.0,
            "duration_seconds": 0.2,
            "mean_packet_bytes": 140.0,
            "p95_packet_bytes": 190.0,
            "mean_iat_ms": 66.0,
            "p95_iat_ms": 110.0,
            "iat_coefficient_of_variation": 0.5,
            "direction_changes": 2.0,
            "source_destination_byte_ratio": 1.1,
            "packets_per_second": 15.0,
        },
    }


def session_batch():
    first = window_payload()
    first["group_id"] = "session-group-001"
    second = deepcopy(first)
    second["flow_id"] = "flow-test-002"
    second["window_id"] = "window-test-002"
    second["src_ip"] = "198.51.100.20"
    second["src_port"] = 54000
    second["dst_ip"] = "203.0.113.30"
    second["dst_port"] = 443
    second["transport_protocol"] = "tcp"
    second["application_protocol"] = "https"
    return {"windows": [first, second]}


def test_analyze_window_returns_protocol_and_feature_metadata():
    app = create_app()
    with TestClient(app) as client:
        response = client.post("/analyze/window", json=window_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["transport_protocol"] == "udp"
    assert body["application_protocol"] == "unknown"
    assert body["model_score_available"] is False


def test_score_window_fails_closed_without_trained_checkpoint(monkeypatch):
    monkeypatch.delenv("WIRE_MODEL_CHECKPOINT", raising=False)
    app = create_app()
    with TestClient(app) as client:
        response = client.post("/score/window", json=window_payload())

    assert response.status_code == 503
    assert "No trained TCN+GraphSAGE checkpoint" in response.json()["detail"]


def test_score_session_windows_fails_closed_without_trained_checkpoint(monkeypatch):
    monkeypatch.delenv("WIRE_MODEL_CHECKPOINT", raising=False)
    app = create_app()
    with TestClient(app) as client:
        response = client.post("/score/windows", json=session_batch())

    assert response.status_code == 503
    assert "No trained TCN+GraphSAGE checkpoint" in response.json()["detail"]


def test_score_session_windows_rejects_mixed_group_ids():
    app = create_app()
    payload = session_batch()
    payload["windows"][1]["group_id"] = "different-session"
    with TestClient(app) as client:
        response = client.post("/score/windows", json=payload)

    assert response.status_code == 422
    assert "same non-empty group_id" in response.text


def test_score_session_windows_rejects_different_sequence_lengths():
    app = create_app()
    payload = session_batch()
    payload["windows"][1]["mask"] = [1.0, 1.0]
    payload["windows"][1]["direction"] = [1.0, -1.0]
    payload["windows"][1]["packet_size_signed_log"] = [4.0, -5.0]
    payload["windows"][1]["inter_arrival_log_ms"] = [0.0, 2.4]
    payload["windows"][1]["packet_count"] = 2
    payload["windows"][1]["summary_features"]["packet_count"] = 2.0
    with TestClient(app) as client:
        response = client.post("/score/windows", json=payload)

    assert response.status_code == 422
    assert "equal sequence length" in response.text


def test_api_rejects_bad_sequence_channel_shapes():
    app = create_app()
    payload = window_payload()
    payload["direction"] = [1.0, -1.0]
    with TestClient(app) as client:
        response = client.post("/analyze/window", json=payload)

    assert response.status_code == 422


def test_api_rejects_mask_packet_count_mismatch():
    app = create_app()
    payload = window_payload()
    payload["packet_count"] = 2
    with TestClient(app) as client:
        response = client.post("/analyze/window", json=payload)

    assert response.status_code == 422


def test_api_rejects_packet_size_direction_mismatch():
    app = create_app()
    payload = window_payload()
    payload["packet_size_signed_log"][1] = 5.0
    with TestClient(app) as client:
        response = client.post("/analyze/window", json=payload)

    assert response.status_code == 422
    assert "sign must agree" in response.text


def test_api_rejects_nonzero_padding_and_negative_inter_arrival():
    app = create_app()
    payload = window_payload()
    payload["packet_size_signed_log"][3] = 0.25
    with TestClient(app) as client:
        response = client.post("/analyze/window", json=payload)

    assert response.status_code == 422

    payload = window_payload()
    payload["inter_arrival_log_ms"][1] = -1.0
    with TestClient(app) as client:
        response = client.post("/analyze/window", json=payload)

    assert response.status_code == 422

def test_flow_alert_provenance_envelope_fields_are_preserved():
    from services.wire_ml.main import FlowWindowRequest, _to_alert

    payload = window_payload()
    payload.update({
        "pr_id": "PR-42",
        "commit_sha": "a" * 40,
        "build_id": "build-42",
        "container_id": "container-42",
        "alert_id": "wire-alert-42",
    })
    request = FlowWindowRequest(**payload)
    alert = _to_alert(request.to_domain(), 0.87, "wire-model-test", request)

    assert alert.pr_id == "PR-42"
    assert alert.commit_sha == "a" * 40
    assert alert.build_id == "build-42"
    assert alert.container_id == "container-42"
    assert alert.alert_id == "wire-alert-42"
