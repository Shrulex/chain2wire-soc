from __future__ import annotations

from fastapi.testclient import TestClient

from services.ingestion.main import create_app as create_ingestion_app
from services.soc.main import create_app as create_soc_app
from services.soc.store import SQLiteSocStore


def test_ingestion_metrics_expose_http_and_outbox_without_dynamic_ids(tmp_path, monkeypatch):
    monkeypatch.delenv("METRICS_AUTH_TOKEN", raising=False)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    app = create_ingestion_app(tmp_path / "events.sqlite3")
    with TestClient(app) as client:
        client.get("/healthz")
        client.get("/api/v1/events/this-id-must-not-be-a-label")
        response = client.get("/metrics")

    assert response.status_code == 200
    body = response.text
    assert "chain2wire_http_requests_total" in body
    assert 'route="/healthz"' in body
    assert 'route="/api/v1/events/{event_id}"' in body
    assert "this-id-must-not-be-a-label" not in body
    assert "chain2wire_outbox_pending" in body


def test_soc_metrics_track_typed_records_without_payload_content(monkeypatch):
    monkeypatch.delenv("METRICS_AUTH_TOKEN", raising=False)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    app = create_soc_app(
        store=SQLiteSocStore(),
        read_only=False,
        seed_demo=False,
    )
    record = {
        "record_type": "code_alert",
        "payload": {
            "event_id": "metrics-event-1",
            "alert_id": "metrics-alert-1",
            "scenario_id": "metrics-scenario",
            "commit_sha": "a" * 40,
            "source": "npm_pkg",
            "repository": "owner/repo",
            "file_path": "src/worker.js",
            "language": "javascript",
            "sink_symbol": "child_process.exec",
            "gnn_score": 0.9,
            "sliced_code": "secret-code-must-not-be-a-metric",
            "evidence_refs": ["code://metrics/1"],
        },
    }
    with TestClient(app) as client:
        accepted = client.post("/api/v1/records", json=record)
        duplicate = client.post("/api/v1/records", json=record)
        response = client.get("/metrics")

    assert accepted.status_code == 200
    assert duplicate.status_code == 200
    body = response.text
    assert 'outcome="inserted",record_type="code_alert"' in body
    assert 'outcome="duplicate",record_type="code_alert"' in body
    assert "secret-code-must-not-be-a-metric" not in body


def test_metrics_endpoint_requires_bearer_token_when_configured(monkeypatch):
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN", "metrics-secret")
    app = create_ingestion_app()
    with TestClient(app) as client:
        denied = client.get("/metrics")
        wrong = client.get("/metrics", headers={"Authorization": "Bearer wrong"})
        allowed = client.get("/metrics", headers={"Authorization": "Bearer metrics-secret"})
    assert denied.status_code == 401
    assert wrong.status_code == 401
    assert allowed.status_code == 200


def test_metrics_can_be_disabled_without_mounting_public_endpoint(monkeypatch):
    monkeypatch.setenv("METRICS_ENABLED", "false")
    monkeypatch.delenv("METRICS_AUTH_TOKEN", raising=False)
    app = create_soc_app(store=SQLiteSocStore(), read_only=False, seed_demo=False)
    with TestClient(app) as client:
        response = client.get("/metrics")
    assert response.status_code == 404
