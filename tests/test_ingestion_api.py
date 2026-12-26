from __future__ import annotations

from fastapi.testclient import TestClient

from services.ingestion.main import create_app


class RecordingPublisher:
    def __init__(self):
        self.messages = []

    def publish(self, topic: str, event_id: str, payload_json: str) -> None:
        self.messages.append((topic, event_id, payload_json))


def pr_event(event_id: str = "evt-api-001") -> dict:
    return {
        "event_type": "pull_request",
        "event_id": event_id,
        "scenario_id": "api-scenario-001",
        "pr_id": "pr-api-1",
        "repository": "owner/repo",
        "pr_number": 1,
        "action": "opened",
        "head_sha": "a" * 40,
        "base_sha": "b" * 40,
    }


def test_ingestion_persists_and_publishes_to_pr_topic(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "events.sqlite3", publisher=publisher)

    with TestClient(app) as client:
        response = client.post("/api/v1/events", json=pr_event())

    assert response.status_code == 202
    assert response.json()["stored"] is True
    assert response.json()["delivery_status"] == "published"
    assert len(publisher.messages) == 1
    assert publisher.messages[0][0] == "pr.events"
    assert publisher.messages[0][1] == "evt-api-001"


def test_replayed_event_id_is_idempotent(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "events.sqlite3", publisher=publisher)

    with TestClient(app) as client:
        first = client.post("/api/v1/events", json=pr_event())
        second = client.post("/api/v1/events", json=pr_event())

    assert first.status_code == 202
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert len(publisher.messages) == 1


def test_event_id_reuse_with_different_payload_returns_conflict(tmp_path):
    app = create_app(tmp_path / "events.sqlite3", publisher=RecordingPublisher())

    with TestClient(app) as client:
        first = client.post("/api/v1/events", json=pr_event())
        altered = pr_event()
        altered["action"] = "closed"
        second = client.post("/api/v1/events", json=altered)

    assert first.status_code == 202
    assert second.status_code == 409


def test_cpu_mock_mode_keeps_event_in_durable_outbox(tmp_path):
    app = create_app(tmp_path / "events.sqlite3", publisher=None)

    with TestClient(app) as client:
        response = client.post("/api/v1/events", json=pr_event())
        outbox = client.get("/api/v1/outbox/status")

    assert response.status_code == 202
    assert response.json()["delivery_status"] == "not_configured"
    assert outbox.status_code == 200
    assert outbox.json()["pending"] == 1


def test_api_token_is_separate_from_github_webhook_hmac_secret(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        publisher=RecordingPublisher(),
        webhook_secret="github-hmac-secret",
        api_token="separate-ingest-token",
    )

    with TestClient(app) as client:
        denied = client.post("/api/v1/events", json=pr_event())
        wrong = client.post(
            "/api/v1/events",
            json=pr_event("evt-wrong-token"),
            headers={"Authorization": "Bearer github-hmac-secret"},
        )
        allowed = client.post(
            "/api/v1/events",
            json=pr_event("evt-api-secret"),
            headers={"Authorization": "Bearer separate-ingest-token"},
        )

    assert denied.status_code == 401
    assert wrong.status_code == 401
    assert allowed.status_code == 202


def test_remote_ingestion_is_disabled_without_api_token(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        publisher=RecordingPublisher(),
    )
    client = TestClient(app, client=("198.51.100.20", 12345))
    response = client.post("/api/v1/events", json=pr_event())
    assert response.status_code == 503


def test_explicit_timestamp_is_part_of_event_identity(tmp_path):
    app = create_app(tmp_path / "events.sqlite3", publisher=RecordingPublisher())
    first_event = pr_event("evt-explicit-ts")
    first_event["timestamp"] = "2026-12-05T00:00:00Z"
    changed_event = pr_event("evt-explicit-ts")
    changed_event["timestamp"] = "2026-12-05T00:00:01Z"

    with TestClient(app) as client:
        first = client.post("/api/v1/events", json=first_event)
        changed = client.post("/api/v1/events", json=changed_event)

    assert first.status_code == 202
    assert changed.status_code == 409


def test_build_events_publish_to_build_topic(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "events.sqlite3", publisher=publisher)
    event = {
        "event_type": "build_scenario",
        "scenario_id": "build-route-1",
        "repository": "owner/repo",
        "commit_sha": "c" * 40,
        "build_id": "build-route-1",
        "container_id": "container-route-1",
        "package_manager": "npm",
        "scenario_kind": "benign",
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/events", json=event)

    assert response.status_code == 202
    assert publisher.messages[0][0] == "build.events"


def test_zeek_events_publish_to_zeek_topic(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "events.sqlite3", publisher=publisher)
    event = {
        "event_type": "zeek_connection",
        "scenario_id": "flow-route-1",
        "zeek_uid": "C2WROUTE1",
        "src_ip": "192.0.2.10",
        "src_port": 52000,
        "dst_ip": "198.51.100.10",
        "dst_port": 443,
        "transport_protocol": "tcp",
        "application_protocol": "unknown",
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/events", json=event)

    assert response.status_code == 202
    assert publisher.messages[0][0] == "zeek.flows"


class FailingPublisher:
    def publish(self, topic: str, event_id: str, payload_json: str) -> None:
        raise RuntimeError("simulated broker outage")


def test_publisher_failure_keeps_event_pending_for_retry(tmp_path):
    app = create_app(tmp_path / "events.sqlite3", publisher=FailingPublisher())

    with TestClient(app) as client:
        response = client.post("/api/v1/events", json=pr_event())
        outbox = client.get("/api/v1/outbox/status")

    assert response.status_code == 202
    assert response.json()["delivery_status"] == "pending"
    assert outbox.json()["pending"] == 1

def test_flow_drift_context_is_published_to_non_alert_wire_topic(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "events.sqlite3", publisher=publisher)
    event = {
        "event_type": "flow_drift_observation",
        "event_id": "evt-drift-context-001",
        "scenario_id": "quic-observation-001",
        "window_id": "quic-week-44-window-001",
        "sample_count": 150,
        "feature_names": ["mean_packet_bytes", "p95_iat_ms"],
        "drift_features": ["mean_packet_bytes"],
        "feature_p_values": {
            "mean_packet_bytes": 0.001,
            "p95_iat_ms": 0.5,
        },
        "family_alpha": 0.01,
        "per_feature_alpha": 0.005,
        "dataset_id": "CESNET-QUIC22",
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/events", json=event)

    assert response.status_code == 202
    assert response.json()["event_type"] == "flow_drift_observation"
    assert len(publisher.messages) == 1
    assert publisher.messages[0][0] == "wire.drift"
    assert publisher.messages[0][1] == "evt-drift-context-001"



def test_event_detail_and_outbox_status_require_ingestion_token(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        publisher=RecordingPublisher(),
        api_token="ingestion-read-write-secret",
    )
    headers = {"Authorization": "Bearer ingestion-read-write-secret"}
    with TestClient(app) as client:
        created = client.post("/api/v1/events", json=pr_event(), headers=headers)
        event_id = created.json()["event_id"]

        denied_event = client.get(f"/api/v1/events/{event_id}")
        allowed_event = client.get(f"/api/v1/events/{event_id}", headers=headers)
        denied_outbox = client.get("/api/v1/outbox/status")
        allowed_outbox = client.get("/api/v1/outbox/status", headers=headers)

    assert created.status_code == 202
    assert denied_event.status_code == 401
    assert allowed_event.status_code == 200
    assert denied_outbox.status_code == 401
    assert allowed_outbox.status_code == 200


def test_ingestion_app_factory_enforces_default_write_burst(tmp_path, monkeypatch):
    # This test verifies the 30-request default burst, not time-based refill.
    # Clear runner overrides and freeze the monotonic clock so SQLite/CI speed
    # cannot replenish a token between the first and thirty-first request.
    monkeypatch.delenv("CHAIN2WIRE_API_WRITE_RPM", raising=False)
    monkeypatch.delenv("CHAIN2WIRE_API_WRITE_BURST", raising=False)
    app = create_app(
        tmp_path / "rate-limited.sqlite3",
        publisher=RecordingPublisher(),
        rate_limit_clock=lambda: 100.0,
    )
    statuses = []
    with TestClient(app) as client:
        for index in range(31):
            response = client.post(
                "/api/v1/events",
                json=pr_event(f"rate-limited-event-{index}"),
            )
            statuses.append(response.status_code)

    assert statuses[:30] == [202] * 30
    assert statuses[30] == 429




def test_truncated_event_json_is_rejected_without_persistence_or_publish(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "truncated.sqlite3", publisher=publisher)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/events",
            content=b'{"event_type":"pull_request","event_id":"truncated"',
            headers={"Content-Type": "application/json"},
        )
        outbox = client.get("/api/v1/outbox/status")

    assert response.status_code == 422
    assert publisher.messages == []
    assert outbox.status_code == 200
    assert outbox.json()["pending"] == 0


def test_oversized_event_request_is_rejected_before_persistence_or_publish(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "oversized.sqlite3", publisher=publisher)
    oversized = b" " * (1024 * 1024 + 1)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/events",
            content=oversized,
            headers={"Content-Type": "application/json"},
        )
        outbox = client.get("/api/v1/outbox/status")

    assert response.status_code == 413
    assert publisher.messages == []
    assert outbox.status_code == 200
    assert outbox.json()["pending"] == 0
