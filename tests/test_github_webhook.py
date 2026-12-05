from __future__ import annotations

import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from services.ingestion.main import create_app


def github_pr_payload(action: str = "opened") -> dict:
    return {
        "action": action,
        "repository": {"full_name": "fixture-owner/fixture-repo"},
        "pull_request": {
            "number": 42,
            "head": {"sha": "a" * 40},
            "base": {"sha": "b" * 40},
        },
    }


def signed_headers(body: bytes, delivery: str = "delivery-42") -> dict[str, str]:
    secret = "test-webhook-secret"
    signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return {
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": delivery,
        "X-Hub-Signature-256": f"sha256={signature}",
    }


def test_github_webhook_validates_signature_and_ingests_pr(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        webhook_secret="test-webhook-secret",
    )
    body = json.dumps(github_pr_payload()).encode("utf-8")

    with TestClient(app) as client:
        response = client.post(
            "/webhooks/github",
            content=body,
            headers=signed_headers(body),
        )

    assert response.status_code == 202
    result = response.json()
    assert result["accepted"] is True
    assert result["ignored"] is False
    stored = app.state.event_store.get_event(result["event_id"])
    assert stored["repository"] == "fixture-owner/fixture-repo"
    assert stored["pr_number"] == 42
    assert stored["scenario_id"] == "github-pr-42-aaaaaaaaaaaa"


def test_github_webhook_rejects_invalid_signature(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        webhook_secret="test-webhook-secret",
    )
    body = json.dumps(github_pr_payload()).encode("utf-8")
    headers = signed_headers(body)
    headers["X-Hub-Signature-256"] = "sha256=" + "0" * 64

    with TestClient(app) as client:
        response = client.post("/webhooks/github", content=body, headers=headers)

    assert response.status_code == 401
    assert app.state.event_store.pending_count() == 0


def test_github_webhook_is_disabled_without_a_secret(tmp_path):
    app = create_app(tmp_path / "events.sqlite3", webhook_secret="")
    body = json.dumps(github_pr_payload()).encode("utf-8")

    with TestClient(app) as client:
        response = client.post(
            "/webhooks/github",
            content=body,
            headers={"X-GitHub-Event": "pull_request"},
        )

    assert response.status_code == 503


def test_github_webhook_delivery_retry_is_idempotent(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        webhook_secret="test-webhook-secret",
    )
    body = json.dumps(github_pr_payload()).encode("utf-8")
    headers = signed_headers(body, "stable-delivery-id")

    with TestClient(app) as client:
        first = client.post("/webhooks/github", content=body, headers=headers)
        second = client.post("/webhooks/github", content=body, headers=headers)

    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["duplicate"] is True
    assert app.state.event_store.pending_count() == 1


def test_github_webhook_ignores_unsupported_pull_request_action(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        webhook_secret="test-webhook-secret",
    )
    body = json.dumps(github_pr_payload("edited")).encode("utf-8")

    with TestClient(app) as client:
        response = client.post(
            "/webhooks/github",
            content=body,
            headers=signed_headers(body),
        )

    assert response.status_code == 202
    assert response.json()["ignored"] is True
    assert app.state.event_store.pending_count() == 0


def test_github_webhook_rejects_oversized_body_before_parsing(tmp_path):
    app = create_app(
        tmp_path / "events.sqlite3",
        webhook_secret="test-webhook-secret",
    )
    body = b"x" * (1_048_576 + 1)

    with TestClient(app) as client:
        response = client.post(
            "/webhooks/github",
            content=body,
            headers={"X-GitHub-Event": "pull_request"},
        )

    assert response.status_code == 413
    assert app.state.event_store.pending_count() == 0
