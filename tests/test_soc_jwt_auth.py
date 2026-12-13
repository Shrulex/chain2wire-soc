from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from fastapi.testclient import TestClient

from services.soc.main import create_app
from services.soc.store import SQLiteSocStore


SECRET = "demo-api-jwt-signing-secret-0123456789abcdef"


def _jwt(*, tenant="DEMO", role="Read-Only"):
    header = {"alg": "HS256", "typ": "JWT", "kid": "demo-k1"}
    now = int(time.time())
    claims = {
        "iss": "https://identity.example.test/",
        "aud": "chain2wire-demo",
        "sub": "examiner@example.test",
        "tenant_id": tenant,
        "role": role,
        "jti": f"demo-jwt-{tenant.lower()}-{role.lower()}",
        "iat": now,
        "nbf": now - 1,
        "exp": now + 300,
    }

    def encode(payload):
        return base64.urlsafe_b64encode(
            json.dumps(payload, separators=(",", ":")).encode()
        ).rstrip(b"=").decode()

    signing_input = encode(header) + "." + encode(claims)
    signature = hmac.new(
        SECRET.encode(), signing_input.encode(), hashlib.sha256
    ).digest()
    return signing_input + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode()


def _code_record():
    return {
        "record_type": "code_alert",
        "payload": {
            "event_id": "jwt-demo-code-event",
            "alert_id": "jwt-demo-code-alert",
            "scenario_id": "jwt-demo-scenario",
            "commit_sha": "a" * 40,
            "source": "npm_pkg",
            "repository": "owner/repo",
            "file_path": "index.js",
            "language": "javascript",
            "sink_symbol": "child_process.exec",
            "gnn_score": 0.6,
            "sliced_code": "exec(input)",
            "evidence_refs": ["code://jwt/demo"],
        },
    }


def test_soc_api_jwt_rbac_allows_read_only_and_denies_ingestion(monkeypatch):
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", json.dumps({"demo-k1": SECRET}))
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-demo")
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        readonly = _jwt(role="Read-Only")
        read = client.get(
            "/api/v1/incidents",
            headers={"Authorization": "Bearer " + readonly},
        )
        assert read.status_code == 200
        write = client.post(
            "/api/v1/records",
            json=_code_record(),
            headers={"Authorization": "Bearer " + readonly},
        )
        assert write.status_code == 401


def test_soc_api_jwt_requires_matching_tenant_and_ingestor_role(monkeypatch):
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", json.dumps({"demo-k1": SECRET}))
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-demo")
    app = create_app(store=SQLiteSocStore())
    with TestClient(app) as client:
        foreign_tenant = _jwt(tenant="LIVE", role="Ingestor")
        denied_tenant = client.post(
            "/api/v1/records",
            json=_code_record(),
            headers={"Authorization": "Bearer " + foreign_tenant},
        )
        assert denied_tenant.status_code == 401

        ingestor = _jwt(role="Ingestor")
        accepted = client.post(
            "/api/v1/records",
            json=_code_record(),
            headers={"Authorization": "Bearer " + ingestor},
        )
        assert accepted.status_code == 200
