from __future__ import annotations

import os

import pytest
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


def test_metrics_endpoint_accepts_owner_only_token_file(tmp_path, monkeypatch):
    token_file = tmp_path / "metrics-token"
    token_file.write_text("file-based-metrics-secret\n", encoding="utf-8")
    if os.name == "posix":
        token_file.chmod(0o600)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(token_file))
    monkeypatch.setenv("METRICS_AUTH_TOKEN", "must-not-be-used")
    app = create_ingestion_app(tmp_path / "file-auth.sqlite3")
    with TestClient(app) as client:
        denied = client.get("/metrics")
        wrong = client.get("/metrics", headers={"Authorization": "Bearer must-not-be-used"})
        allowed = client.get("/metrics", headers={"Authorization": "Bearer file-based-metrics-secret"})
    assert denied.status_code == 401
    assert wrong.status_code == 401
    assert allowed.status_code == 200


@pytest.mark.skipif(os.name != "posix", reason="POSIX file-mode checks are unavailable")
def test_metrics_endpoint_fails_closed_for_group_or_world_readable_token_file(tmp_path, monkeypatch):
    token_file = tmp_path / "unsafe-token"
    token_file.write_text("unsafe-file-secret\n", encoding="utf-8")
    token_file.chmod(0o644)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(token_file))
    monkeypatch.setenv("METRICS_AUTH_TOKEN", "fallback-must-not-be-used")
    app = create_ingestion_app(tmp_path / "unsafe-auth.sqlite3")
    with TestClient(app) as client:
        response = client.get("/metrics", headers={"Authorization": "Bearer unsafe-file-secret"})
    assert response.status_code == 503
    assert "unsafe-file-secret" not in response.text


def test_metrics_endpoint_fails_closed_for_missing_configured_token_file(tmp_path, monkeypatch):
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(tmp_path / "missing-token"))
    monkeypatch.setenv("METRICS_AUTH_TOKEN", "fallback-must-not-be-used")
    app = create_ingestion_app(tmp_path / "missing-auth.sqlite3")
    with TestClient(app) as client:
        response = client.get("/metrics", headers={"Authorization": "Bearer fallback-must-not-be-used"})
    assert response.status_code == 503



@pytest.mark.skipif(os.name != "posix", reason="POSIX group and mode checks are unavailable")
def test_metrics_endpoint_accepts_private_primary_group_token_file(tmp_path, monkeypatch):
    token_file = tmp_path / "group-metrics-token"
    token_file.write_text("private-group-metrics-secret\n", encoding="utf-8")
    token_file.chmod(0o640)
    configured_gid = str(token_file.stat().st_gid)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(token_file))
    monkeypatch.setenv("METRICS_AUTH_TOKEN_GID", configured_gid)
    monkeypatch.setenv("METRICS_AUTH_TOKEN", "environment-fallback-is-not-used")
    app = create_ingestion_app(tmp_path / "group-auth.sqlite3")
    with TestClient(app) as client:
        response = client.get(
            "/metrics",
            headers={"Authorization": "Bearer private-group-metrics-secret"},
        )
    assert response.status_code == 200


@pytest.mark.skipif(os.name != "posix", reason="POSIX group and mode checks are unavailable")
def test_metrics_endpoint_rejects_private_group_file_with_wrong_configured_gid(tmp_path, monkeypatch):
    token_file = tmp_path / "wrong-group-token"
    token_file.write_text("wrong-group-secret\n", encoding="utf-8")
    token_file.chmod(0o640)
    configured_gid = token_file.stat().st_gid + 1
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(token_file))
    monkeypatch.setenv("METRICS_AUTH_TOKEN_GID", str(configured_gid))
    app = create_ingestion_app(tmp_path / "wrong-group-auth.sqlite3")
    with TestClient(app) as client:
        response = client.get(
            "/metrics",
            headers={"Authorization": "Bearer wrong-group-secret"},
        )
    assert response.status_code == 503
    assert "wrong-group-secret" not in response.text



@pytest.mark.skipif(os.name != "posix" or not hasattr(os, "O_NOFOLLOW"), reason="O_NOFOLLOW is unavailable")
def test_metrics_endpoint_rejects_symlinked_credential_file(tmp_path, monkeypatch):
    target = tmp_path / "real-token"
    target.write_text("do-not-follow-symlink\n", encoding="utf-8")
    target.chmod(0o600)
    link = tmp_path / "metrics-token"
    link.symlink_to(target)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(link))
    app = create_ingestion_app(tmp_path / "symlink-auth.sqlite3")
    with TestClient(app) as client:
        response = client.get(
            "/metrics",
            headers={"Authorization": "Bearer do-not-follow-symlink"},
        )
    assert response.status_code == 503
    assert "do-not-follow-symlink" not in response.text


@pytest.mark.skipif(os.name != "posix" or not hasattr(os, "mkfifo"), reason="named pipes are unavailable")
def test_metrics_endpoint_rejects_fifo_without_blocking(tmp_path, monkeypatch):
    fifo = tmp_path / "metrics-token-fifo"
    os.mkfifo(fifo, 0o600)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(fifo))
    app = create_ingestion_app(tmp_path / "fifo-auth.sqlite3")
    with TestClient(app) as client:
        response = client.get("/metrics")
    assert response.status_code == 503


def test_metrics_endpoint_rejects_oversized_credential_file(tmp_path, monkeypatch):
    token_file = tmp_path / "oversized-token"
    token_file.write_bytes(b"a" * 4097)
    token_file.chmod(0o600)
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_AUTH_TOKEN_FILE", str(token_file))
    app = create_ingestion_app(tmp_path / "oversized-auth.sqlite3")
    with TestClient(app) as client:
        response = client.get("/metrics")
    assert response.status_code == 503
