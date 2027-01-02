from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import hashlib
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError

from services.live.main import TtaCandidateInput, TtaReviewInput, TtaTransformInput, create_app
from services.live.settings import LiveSettings


class ApiRepository:
    def __init__(self):
        self.requests = []
        self.overview_calls = 0
        self.worker_last_seen = None
        self.soar_audit = []
        self.soar_limits = []
        self.case_updates = []
        self.revoked_tokens = set()
        self.fail_revocation_check = False
        self.fail_revoke = False
        self.revocation_events = []

    def check(self):
        return True

    def close(self):
        return None

    def is_token_revoked(self, token_id):
        if self.fail_revocation_check:
            raise RuntimeError("revocation database unavailable")
        return token_id in self.revoked_tokens

    def revoke_token(self, token_id, *, actor_id, reason=""):
        if self.fail_revoke:
            raise RuntimeError("revocation persistence unavailable")
        fingerprint = hashlib.sha256(
            ("chain2wire:LIVE:jwt:jti:" + token_id).encode("utf-8")
        ).hexdigest()
        newly_revoked = token_id not in self.revoked_tokens
        self.revoked_tokens.add(token_id)
        self.revocation_events.append({
            "jti_sha256": fingerprint,
            "actor_id": actor_id,
            "reason": reason,
            "newly_revoked": newly_revoked,
        })
        return {
            "revoked": True,
            "newly_revoked": newly_revoked,
            "jti_sha256": fingerprint,
            "expires_at": "2026-12-14T21:00:00+00:00",
        }

    def consume_rate_limit(self, fingerprint, *, window_start, limit):
        self.requests.append((fingerprint, window_start, limit))
        return 1

    def overview(self):
        self.overview_calls += 1
        return {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "telemetry_events": 0,
            "alerts": 0,
            "incidents": 0,
            "needs_human": 0,
            "worker": {
                "last_seen": self.worker_last_seen,
                "processed_count": 0,
                "quarantined_count": 0,
            },
        }

    def list_incidents(self, limit):
        return []

    def get_incident(self, incident_id):
        if incident_id == "live-inc-1":
            return {"incident_id": incident_id, "tenant_id": "LIVE", "status": "NEEDS_HUMAN"}
        return None

    def record_soar_audit(self, plan):
        self.soar_audit.append(plan)

    def update_case(self, incident_id, *, actor_id, actor_role, case_status=None, assigned_to=None):
        if incident_id != "live-inc-1":
            return None
        self.case_updates.append({
            "incident_id": incident_id,
            "actor_id": actor_id,
            "actor_role": actor_role,
            "case_status": case_status or "NEW",
            "assigned_to": assigned_to,
            "status": "NEEDS_HUMAN",
            "severity": "high",
            "sla_due_at": "2026-12-13T12:00:00+00:00",
        })
        return self.case_updates[-1]

    def consume_soar_rate_limit(self, playbook_id, operation, now_epoch, limit):
        self.soar_limits.append((playbook_id, operation, now_epoch, limit))
        return True

    def list_events(self, limit):
        return []


class ApiObjects:
    def check(self):
        return True

    @staticmethod
    def _stored(bucket, body):
        digest = hashlib.sha256(body).hexdigest()
        return SimpleNamespace(
            bucket=bucket,
            key=f"LIVE/evidence/sha256/{digest[:2]}/{digest}",
            sha256=digest,
            size_bytes=len(body),
        )

    def put_raw(self, body, *, content_type="application/octet-stream"):
        return self._stored("chain2wire-live-raw", body)

    def put_evidence(self, body, *, content_type="application/json"):
        return self._stored("chain2wire-live-evidence", body)


class ApiPublisher:
    def __init__(self):
        self.messages = []

    def publish(self, event_id, envelope):
        self.messages.append((event_id, envelope))

    def close(self):
        return None


def api_settings() -> LiveSettings:
    return LiveSettings(
        mode="LIVE",
        database_url="postgresql://live:local-only@localhost:5432/chain2wire",
        migration_database_url="postgresql://live:local-only@localhost:5432/chain2wire",
        kafka_bootstrap_servers="localhost:9092",
        kafka_topic="chain2wire.live.events.v1",
        kafka_dlq_topic="chain2wire.live.quarantine.v1",
        s3_endpoint_url="http://localhost:9000",
        s3_region="us-east-1",
        s3_access_key_id="chain2wire-live",
        s3_secret_access_key="local-only-secret-that-is-long-enough",
        raw_bucket="chain2wire-live-raw",
        evidence_bucket="chain2wire-live-evidence",
        ingest_token="i" * 48,
        alert_token="a" * 48,
        read_token="r" * 48,
        telemetry_rpm=120,
        alert_rpm=60,
        worker_stale_seconds=90,
        max_event_bytes=1024 * 1024,
    )


def test_live_settings_require_verified_tls_for_remote_postgres(monkeypatch):
    import pytest
    monkeypatch.setenv("SOC_AUTH_MODE", "static")
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    insecure = replace(
        api_settings(),
        database_url="postgresql://live:secret@db.example.test:5432/chain2wire",
    )
    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        insecure.validate()
    encrypted_without_identity = replace(
        api_settings(),
        database_url=(
            "postgresql://live:secret@db.example.test:5432/chain2wire"
            "?sslmode=require"
        ),
    )
    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        encrypted_without_identity.validate()
    verified = replace(
        api_settings(),
        database_url=(
            "postgresql://live:secret@db.example.test:5432/chain2wire"
            "?sslmode=verify-full&sslrootcert=%2Fetc%2Fssl%2Fca.pem"
        ),
    )
    verified.validate()


def test_live_migration_settings_require_verified_tls_for_remote_postgres():
    import pytest
    insecure = replace(
        api_settings(),
        migration_database_url="postgresql://owner:secret@db.example.test:5432/chain2wire",
    )
    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        insecure.validate(role="migrate")
    local_compose = replace(
        api_settings(),
        migration_database_url="postgresql://owner:secret@live-postgres:5432/chain2wire",
    )
    local_compose.validate(role="migrate")


def test_live_read_api_requires_separate_read_token_and_never_calls_demo():
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(
        api_settings(),
        repository=repo,
        object_store=objects,
        publisher=publisher,
    )
    with TestClient(app) as client:
        denied = client.get("/v1/overview")
        assert denied.status_code == 401
        wrong_scope = client.get("/v1/overview", headers={"Authorization": "Bearer " + api_settings().ingest_token})
        assert wrong_scope.status_code == 401
        allowed = client.get("/v1/overview", headers={"Authorization": "Bearer " + api_settings().read_token})
        assert allowed.status_code == 200
        assert allowed.json()["tenant_id"] == "LIVE"
        assert allowed.json()["mode"] == "LIVE"
        assert repo.overview_calls == 1
        assert client.get("/healthz").json()["demo_store_connected"] is False


def test_live_worker_readiness_is_exported_without_identifiers(monkeypatch):
    monkeypatch.setenv("METRICS_ENABLED", "true")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(
        api_settings(),
        repository=repo,
        object_store=objects,
        publisher=publisher,
    )
    with TestClient(app) as client:
        missing = client.get("/healthz")
        assert missing.status_code == 200
        assert missing.json()["worker_ready"] is False
        metrics = client.get("/metrics")
        assert metrics.status_code == 200
        assert "chain2wire_live_worker_ready 0.0" in metrics.text
        assert "chain2wire_outbox_pending 0.0" not in metrics.text

        repo.worker_last_seen = (datetime.now(timezone.utc) - timedelta(seconds=120)).isoformat()
        stale = client.get("/healthz")
        assert stale.status_code == 200
        assert stale.json()["worker_ready"] is False
        metrics = client.get("/metrics")
        assert "chain2wire_live_worker_ready 0.0" in metrics.text

        repo.worker_last_seen = datetime.now(timezone.utc).isoformat()
        healthy = client.get("/healthz")
        assert healthy.status_code == 200
        assert healthy.json()["worker_ready"] is True
        metrics = client.get("/metrics")
        assert "chain2wire_live_worker_ready 1.0" in metrics.text
        assert "worker_last_seen" not in metrics.text


def test_live_write_tokens_are_scoped_and_rate_limiter_is_database_backed():
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(
        api_settings(),
        repository=repo,
        object_store=objects,
        publisher=publisher,
    )
    with TestClient(app) as client:
        denied = client.post(
            "/v1/alerts",
            json={"record_type": "code_alert", "payload": {}},
            headers={"Authorization": "Bearer " + api_settings().read_token},
        )
        assert denied.status_code == 401
        assert repo.requests == []
        assert publisher.messages == []


def test_live_incident_read_is_scoped_to_live_tenant():
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(
        api_settings(),
        repository=repo,
        object_store=objects,
        publisher=publisher,
    )
    with TestClient(app) as client:
        response = client.get(
            "/v1/incidents",
            headers={"Authorization": "Bearer " + api_settings().read_token},
        )
        assert response.status_code == 200
        assert response.json() == {"mode": "LIVE", "tenant_id": "LIVE", "items": []}
        missing = client.get(
            "/v1/incidents/not-found",
            headers={"Authorization": "Bearer " + api_settings().read_token},
        )
        assert missing.status_code == 404



def _jwt_for_test(*, tenant="LIVE", role="Read-Only"):
    import base64
    import hashlib
    import hmac
    import json
    import time

    secret = "ci-live-test-jwt-secret-0123456789abcdef"
    header = {"alg": "HS256", "typ": "JWT", "kid": "test-live"}
    now = int(time.time())
    claims = {
        "iss": "https://identity.example.test/",
        "aud": "chain2wire-live",
        "sub": "test-operator",
        "tenant_id": tenant,
        "role": role,
        "jti": "test-jti-" + tenant.lower() + "-" + role.lower(),
        "iat": now,
        "nbf": now - 1,
        "exp": now + 300,
    }
    encode = lambda value: base64.urlsafe_b64encode(
        json.dumps(value, separators=(",", ":")).encode()
    ).rstrip(b"=").decode()
    signing_input = encode(header) + "." + encode(claims)
    signature = hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return signing_input + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode()


def test_live_jwt_rbac_enforces_role_and_tenant(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv(
        "SOC_JWT_SIGNING_KEYS",
        json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}),
    )
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)

    with TestClient(app) as client:
        readonly = _jwt_for_test(role="Read-Only")
        allowed = client.get(
            "/v1/overview",
            headers={"Authorization": "Bearer " + readonly},
        )
        assert allowed.status_code == 200
        assert allowed.json()["tenant_id"] == "LIVE"

        denied_write = client.post(
            "/v1/alerts",
            json={"record_type": "code_alert", "payload": {}},
            headers={"Authorization": "Bearer " + readonly},
        )
        assert denied_write.status_code == 403

        demo_token = _jwt_for_test(tenant="DEMO", role="Read-Only")
        denied_cross_tenant = client.get(
            "/v1/overview",
            headers={"Authorization": "Bearer " + demo_token},
        )
        assert denied_cross_tenant.status_code == 401
        assert "tenant mismatch" in denied_cross_tenant.json()["detail"]



def test_live_soar_endpoint_returns_only_audited_dry_run_plan(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv(
        "SOC_JWT_SIGNING_KEYS",
        json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}),
    )
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)

    with TestClient(app) as client:
        response = client.post(
            "/v1/soar/plans",
            json={
                "playbook_id": "evidence-enrichment",
                "incident_id": "live-inc-1",
                "targets": ["asset:host-1"],
            },
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Analyst")},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["mode"] == "LIVE"
        assert body["tenant_id"] == "LIVE"
        assert body["execution_performed"] is False
        assert body["plan"]["mode"] == "DRY_RUN"
        assert body["plan"]["execution_occurred"] is False
        assert all(item["execution"] == "NOT_EXECUTED" for item in body["plan"]["actions"])
        assert repo.soar_audit == [body["plan"]]
        assert repo.soar_limits[0][0:2] == ("evidence-enrichment", "plan")
        assert client.post(
            "/v1/soar/execute",
            json={"plan_id": body["plan"]["plan_id"]},
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Admin")},
        ).status_code == 404


def test_live_soar_endpoint_rejects_read_only_and_missing_incident(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv(
        "SOC_JWT_SIGNING_KEYS",
        json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}),
    )
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)

    with TestClient(app) as client:
        denied = client.post(
            "/v1/soar/plans",
            json={
                "playbook_id": "evidence-enrichment",
                "incident_id": "live-inc-1",
                "targets": ["asset:host-1"],
            },
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Read-Only")},
        )
        assert denied.status_code == 403

        missing = client.post(
            "/v1/soar/plans",
            json={
                "playbook_id": "evidence-enrichment",
                "incident_id": "missing",
                "targets": ["asset:host-1"],
            },
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Analyst")},
        )
        assert missing.status_code == 404



def test_live_case_update_preserves_machine_verdict_and_audits_analyst_action(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv(
        "SOC_JWT_SIGNING_KEYS",
        json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}),
    )
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)

    with TestClient(app) as client:
        response = client.patch(
            "/v1/incidents/live-inc-1/case",
            json={"case_status": "ACKNOWLEDGED", "assigned_to": "analyst@example.test"},
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Analyst")},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["mode"] == "LIVE"
        assert body["tenant_id"] == "LIVE"
        assert body["machine_verdict"] == "NEEDS_HUMAN"
        assert body["case"]["status"] == "NEEDS_HUMAN"
        assert body["case"]["case_status"] == "ACKNOWLEDGED"
        assert body["case"]["assigned_to"] == "analyst@example.test"
        assert repo.case_updates[0]["actor_role"] == "Analyst"


def test_live_case_update_denies_read_only_and_invalid_empty_changes(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv(
        "SOC_JWT_SIGNING_KEYS",
        json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}),
    )
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)

    with TestClient(app) as client:
        denied = client.patch(
            "/v1/incidents/live-inc-1/case",
            json={"case_status": "RESOLVED"},
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Read-Only")},
        )
        assert denied.status_code == 403
        invalid = client.patch(
            "/v1/incidents/live-inc-1/case",
            json={},
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Analyst")},
        )
        assert invalid.status_code == 422

def test_live_admin_has_documented_read_and_case_management_permissions(monkeypatch):
    import json

    secret = "ci-live-test-jwt-secret-0123456789abcdef"
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", json.dumps({"test-live": secret}))
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")

    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(
        api_settings(),
        repository=repo,
        object_store=objects,
        publisher=publisher,
    )
    admin = _jwt_for_test(role="Admin")
    with TestClient(app) as client:
        overview = client.get(
            "/v1/overview",
            headers={"Authorization": "Bearer " + admin},
        )
        assert overview.status_code == 200
        assert overview.json()["tenant_id"] == "LIVE"

        case = client.patch(
            "/v1/incidents/live-inc-1/case",
            json={"case_status": "ACKNOWLEDGED"},
            headers={"Authorization": "Bearer " + admin},
        )
        assert case.status_code == 200
        assert case.json()["mode"] == "LIVE"
        assert case.json()["case"]["actor_role"] == "Admin"
        assert repo.case_updates[0]["actor_id"] == "test-operator"


def test_live_admin_revokes_a_token_and_duplicate_revocation_is_safe(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}))
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    admin = {"Authorization": "Bearer " + _jwt_for_test(role="Admin")}
    target = {"Authorization": "Bearer " + _jwt_for_test(role="Read-Only")}
    target_jti = "test-jti-live-read-only"

    with TestClient(app) as client:
        response = client.post("/v1/auth/revocations", json={"jti": target_jti, "reason": "test"}, headers=admin)
        assert response.status_code == 201
        assert response.json()["newly_revoked"] is True
        assert target_jti not in response.text

        denied = client.get("/v1/overview", headers=target)
        assert denied.status_code == 401
        assert denied.json()["detail"] == "JWT has been revoked"
        assert repo.overview_calls == 0

        repeated = client.post("/v1/auth/revocations", json={"jti": target_jti}, headers=admin)
        assert repeated.status_code == 201
        assert repeated.json()["newly_revoked"] is False



def test_only_admin_can_revoke_live_tokens(monkeypatch):
    import json
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}))
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    with TestClient(app) as client:
        response = client.post(
            "/v1/auth/revocations",
            json={"jti": "target-jti"},
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Analyst")},
        )
        assert response.status_code == 403
        assert repo.revocation_events == []


def test_live_api_denies_access_when_revocation_store_is_unavailable(monkeypatch):
    import json
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}))
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    repo.fail_revocation_check = True
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    with TestClient(app) as client:
        response = client.get(
            "/v1/overview",
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Read-Only")},
        )
        assert response.status_code == 503
        assert repo.overview_calls == 0


def test_live_api_does_not_claim_revocation_success_when_persistence_fails(monkeypatch):
    import json
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}))
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    repo.fail_revoke = True
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    with TestClient(app) as client:
        response = client.post(
            "/v1/auth/revocations",
            json={"jti": "target-jti"},
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Admin")},
        )
        assert response.status_code == 503
        assert repo.revocation_events == []


def test_live_settings_accept_external_oidc_jwks_without_shared_hmac_keys(monkeypatch):
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    monkeypatch.setenv("SOC_JWT_JWKS_URL", "https://identity.example.test/.well-known/jwks.json")
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", "")
    api_settings().validate()


def test_live_settings_reject_external_http_jwks_endpoint(monkeypatch):
    import pytest
    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    monkeypatch.setenv("SOC_JWT_JWKS_URL", "http://identity.example.test/jwks.json")
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    monkeypatch.setenv("SOC_JWT_SIGNING_KEYS", "")
    with pytest.raises(RuntimeError, match="absolute HTTPS URL"):
        api_settings().validate()


def test_live_zeek_conn_log_upload_publishes_typed_context_event(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "static")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    raw = (json.dumps({
        "ts": 1797760800.0,
        "uid": "C-LIVE-417",
        "id.orig_h": "192.0.2.10",
        "id.orig_p": 53000,
        "id.resp_h": "198.51.100.20",
        "id.resp_p": 443,
        "proto": "tcp",
        "service": "ssl",
    }) + "\n").encode()

    with TestClient(app) as client:
        response = client.post(
            "/v1/telemetry",
            content=raw,
            headers={
                "Authorization": "Bearer " + api_settings().ingest_token,
                "X-Source-Format": "auto",
                "X-Source-Name": "zeek-conn.jsonl",
                "X-Scenario-ID": "live-investigation-417",
            },
        )

    assert response.status_code == 202, response.json().get("record_errors")
    body = response.json()
    assert body["record_type"] == "zeek_connection"
    assert body["accepted"] == 1
    assert body["rejected"] == 0
    assert len(publisher.messages) == 1
    event_id, envelope = publisher.messages[0]
    assert envelope["record_type"] == "zeek_connection"
    assert envelope["event_id"] == event_id
    assert envelope["payload"]["scenario_id"] == "live-investigation-417"
    assert envelope["payload"]["zeek_uid"] == "C-LIVE-417"
    assert envelope["raw_object"]["bucket"] == "chain2wire-live-raw"


def test_live_context_endpoint_accepts_build_context_but_not_detector_alerts(monkeypatch):
    monkeypatch.setenv("SOC_AUTH_MODE", "static")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    payload = {
        "event_id": "build-live-417",
        "scenario_id": "live-investigation-417",
        "repository": "owner/repo",
        "commit_sha": "a" * 40,
        "build_id": "build-417",
        "container_id": "container-417",
        "package_manager": "npm",
        "scenario_kind": "benign",
    }

    with TestClient(app) as client:
        accepted = client.post(
            "/v1/context",
            json={"record_type": "build_scenario", "payload": payload},
            headers={"Authorization": "Bearer " + api_settings().alert_token},
        )
        zeek_context = client.post(
            "/v1/context",
            json={
                "record_type": "zeek_connection",
                "payload": {
                    "event_id": "zeek-context-417",
                    "scenario_id": "live-investigation-417",
                    "timestamp": "2026-12-20T10:00:00Z",
                    "evidence_refs": ["zeek:conn:C417"],
                    "zeek_uid": "C417",
                    "src_ip": "192.0.2.10",
                    "src_port": 53000,
                    "dst_ip": "198.51.100.20",
                    "dst_port": 443,
                    "transport_protocol": "tcp",
                    "application_protocol": "unknown",
                },
            },
            headers={"Authorization": "Bearer " + api_settings().alert_token},
        )
        drift_context = client.post(
            "/v1/context",
            json={
                "record_type": "flow_drift_observation",
                "payload": {
                    "event_id": "drift-context-417",
                    "scenario_id": "live-investigation-417",
                    "timestamp": "2026-12-20T10:00:00Z",
                    "window_id": "window-417",
                    "sample_count": 120,
                    "feature_names": ["mean_packet_bytes", "p95_iat_ms"],
                    "drift_features": ["mean_packet_bytes"],
                    "feature_p_values": {"mean_packet_bytes": 0.001, "p95_iat_ms": 0.5},
                    "family_alpha": 0.01,
                    "per_feature_alpha": 0.005,
                    "payload_bytes_used": False,
                    "attack_labels_present": False,
                    "online_model_adaptation": False,
                },
            },
            headers={"Authorization": "Bearer " + api_settings().alert_token},
        )
        rejected = client.post(
            "/v1/context",
            json={"record_type": "code_alert", "payload": {}},
            headers={"Authorization": "Bearer " + api_settings().alert_token},
        )
        missing_id = client.post(
            "/v1/context",
            json={
                "record_type": "build_scenario",
                "payload": {key: value for key, value in payload.items() if key != "event_id"},
            },
            headers={"Authorization": "Bearer " + api_settings().alert_token},
        )
        control_event_id = client.post(
            "/v1/context",
            json={
                "record_type": "build_scenario",
                "payload": {**payload, "event_id": "bad\nevent"},
            },
            headers={"Authorization": "Bearer " + api_settings().alert_token},
        )
        control_scenario_id = client.post(
            "/v1/context",
            json={
                "record_type": "build_scenario",
                "payload": {**payload, "scenario_id": "bad\nscenario"},
            },
            headers={"Authorization": "Bearer " + api_settings().alert_token},
        )

    assert accepted.status_code == 200
    assert accepted.json()["record_type"] == "build_scenario"
    assert accepted.json()["scenario_id"] == "live-investigation-417"
    assert publisher.messages[0][1]["raw_object"]["bucket"] == "chain2wire-live-evidence"
    assert zeek_context.status_code == 200
    assert publisher.messages[1][1]["record_type"] == "zeek_connection"
    assert publisher.messages[1][1]["raw_object"]["bucket"] == "chain2wire-live-raw"
    assert drift_context.status_code == 200
    assert publisher.messages[2][1]["record_type"] == "flow_drift_observation"
    assert publisher.messages[2][1]["raw_object"]["bucket"] == "chain2wire-live-evidence"
    assert rejected.status_code == 422
    assert missing_id.status_code == 422
    assert "event_id is required" in missing_id.json()["detail"]
    assert control_event_id.status_code == 422
    assert "event_id exceeds safe identifier bounds" in control_event_id.json()["detail"]
    assert control_scenario_id.status_code == 422
    assert "scenario_id exceeds safe identifier bounds" in control_scenario_id.json()["detail"]
    assert len(publisher.messages) == 3


def test_live_tta_api_uses_verified_jwt_identity_and_enforces_reviewer_roles(monkeypatch):
    from shared.jwt_rbac import SocPrincipal
    import services.live.main as live_main

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)

    class TtaStub:
        def __init__(self):
            self.staged = None
            self.reviewed = None

        def stage(self, features, *, feature_names, drift_event_id, anomaly_score, source_event_id, principal):
            self.staged = (features, feature_names, drift_event_id, anomaly_score, source_event_id, principal.subject)
            return {"candidate_id": "a" * 64, "status": "quarantined"}

        def list_candidates(self, *, status="pending", limit=100):
            return [{"candidate_id": "a" * 64, "status": status}]

        def review(self, candidate_id, *, principal, benign_confirmed, review_reason, expected_model_version):
            self.reviewed = (candidate_id, principal.subject, principal.role, benign_confirmed, review_reason, expected_model_version)
            return {"candidate_id": candidate_id, "status": "approved", "model_version": 1}

        def state(self):
            return {"tenant_id": "LIVE", "model_id": "wire-test-v1", "model_version": 1, "feature_names": ["mean_packet_bytes", "p95_iat_ms"]}

        def transform(self, features):
            return [float(value) * 2 for value in features]

        def verify_audit_chain(self):
            return {"valid": True, "entries": 0, "head_hash": None}

        def audit_entries(self):
            return []

        def rollback(self, *, principal, expected_model_version):
            return {"status": "rolled_back", "model_version": expected_model_version + 1}

    tta = TtaStub()
    principal = SocPrincipal("analyst-1", "LIVE", "Analyst", "jti-analyst", "issuer", "audience", 2_000_000_000)
    calls = []

    def verify(_authorization, *, tenant_id, allowed_roles):
        calls.append((tenant_id, allowed_roles))
        if tenant_id != "LIVE":
            raise AssertionError("tenant must be pinned to LIVE")
        if principal.role not in allowed_roles and principal.role != "Admin":
            from shared.jwt_rbac import JwtAuthorizationError
            raise JwtAuthorizationError("JWT role is not permitted for this operation")
        return principal

    monkeypatch.setattr(live_main, "verify_authorization_header", verify)
    with TestClient(app) as client:
        client.app.state.live_tta_quarantine = tta
        staged = client.post("/v1/tta/candidates", json={
            "source_event_id": "event-1", "drift_event_id": "drift-1", "feature_names": ["mean_packet_bytes", "p95_iat_ms"], "features": [0.1, 0.2], "anomaly_score": 0.01,
        }, headers={"Authorization": "Bearer verified-token"})
        queue = client.get("/v1/tta/candidates", headers={"Authorization": "Bearer verified-token"})
        reviewed = client.post("/v1/tta/candidates/" + "a" * 64 + "/review", json={
            "benign_confirmed": True, "review_reason": "checked persisted evidence and supporting context", "expected_model_version": 0,
        }, headers={"Authorization": "Bearer verified-token"})
        state = client.get("/v1/tta/state", headers={"Authorization": "Bearer verified-token"})
        audit = client.get("/v1/tta/audit", headers={"Authorization": "Bearer verified-token"})
        transformed = client.post("/v1/tta/transform", json={"feature_names": ["mean_packet_bytes", "p95_iat_ms"], "features": [0.1, 0.2]}, headers={"Authorization": "Bearer verified-token"})
        rollback_denied = client.post("/v1/tta/rollback", json={
            "expected_model_version": 1,
        }, headers={"Authorization": "Bearer verified-token"})
        # LIVE TTA endpoints must consult the same persistent JWT revocation
        # store as the rest of the LIVE API, not merely validate signature/role.
        repo.revoked_tokens.add(principal.token_id)
        revoked_state = client.get(
            "/v1/tta/state", headers={"Authorization": "Bearer verified-token"}
        )

    assert staged.status_code == 201
    assert queue.status_code == 200
    assert queue.json()["items"][0]["candidate_id"] == "a" * 64
    assert reviewed.status_code == 200
    assert state.status_code == 200
    assert audit.status_code == 200
    assert audit.json()["valid"] is True
    assert transformed.status_code == 200
    assert transformed.json()["features"] == [0.2, 0.4]
    assert rollback_denied.status_code == 403
    assert revoked_state.status_code == 401
    assert tta.staged == ([0.1, 0.2], ["mean_packet_bytes", "p95_iat_ms"], "drift-1", 0.01, "event-1", "analyst-1")
    assert tta.reviewed == ("a" * 64, "analyst-1", "Analyst", True, "checked persisted evidence and supporting context", 0)
    assert all(tenant == "LIVE" for tenant, _roles in calls)



def test_live_telemetry_rejects_truncated_json_without_publishing_or_storing(monkeypatch):
    monkeypatch.setenv("SOC_AUTH_MODE", "static")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)

    with TestClient(app) as client:
        response = client.post(
            "/v1/telemetry",
            content=b'{"ts": 1797760800.0, "uid": "truncated"',
            headers={
                "Authorization": "Bearer " + api_settings().ingest_token,
                "X-Source-Format": "json",
            },
        )

    assert response.status_code == 422
    assert publisher.messages == []


def test_live_telemetry_rejects_oversized_body_before_publish(monkeypatch):
    monkeypatch.setenv("SOC_AUTH_MODE", "static")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    oversized = b"x" * (api_settings().max_event_bytes + 1)

    with TestClient(app) as client:
        response = client.post(
            "/v1/telemetry",
            content=oversized,
            headers={
                "Authorization": "Bearer " + api_settings().ingest_token,
                "Content-Type": "application/octet-stream",
            },
        )

    assert response.status_code == 413
    assert publisher.messages == []



def test_live_drift_context_write_is_restricted_to_ingestor_or_admin(monkeypatch):
    import json

    monkeypatch.setenv("SOC_AUTH_MODE", "jwt")
    monkeypatch.setenv(
        "SOC_JWT_SIGNING_KEYS",
        json.dumps({"test-live": "ci-live-test-jwt-secret-0123456789abcdef"}),
    )
    monkeypatch.setenv("SOC_JWT_ISSUER", "https://identity.example.test/")
    monkeypatch.setenv("SOC_JWT_AUDIENCE", "chain2wire-live")
    repo, objects, publisher = ApiRepository(), ApiObjects(), ApiPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    payload = {
        "record_type": "flow_drift_observation",
        "payload": {
            "event_id": "drift-role-check-1",
            "scenario_id": "role-check-scenario",
            "timestamp": "2026-12-20T10:00:00Z",
            "window_id": "role-check-window",
            "sample_count": 120,
            "feature_names": ["mean_packet_bytes", "p95_iat_ms"],
            "drift_features": ["mean_packet_bytes"],
            "feature_p_values": {"mean_packet_bytes": 0.001, "p95_iat_ms": 0.5},
            "family_alpha": 0.01,
            "per_feature_alpha": 0.005,
            "payload_bytes_used": False,
            "attack_labels_present": False,
            "online_model_adaptation": False,
        },
    }

    with TestClient(app) as client:
        analyst = client.post(
            "/v1/context", json=payload,
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Analyst")},
        )
        ingestor = client.post(
            "/v1/context", json=payload,
            headers={"Authorization": "Bearer " + _jwt_for_test(role="Ingestor")},
        )

    assert analyst.status_code == 403
    assert ingestor.status_code == 200
    assert len(publisher.messages) == 1
    assert publisher.messages[0][1]["record_type"] == "flow_drift_observation"


def test_tta_http_models_reject_boolean_coercion():
    names = ["mean_packet_bytes", "p95_iat_ms"]
    with pytest.raises(ValidationError):
        TtaCandidateInput(
            source_event_id="event-1",
            drift_event_id="drift-1",
            feature_names=names,
            features=[True, 0.2],
            anomaly_score=0.01,
        )
    with pytest.raises(ValidationError):
        TtaCandidateInput(
            source_event_id="event-1",
            drift_event_id="drift-1",
            feature_names=names,
            features=[0.1, 0.2],
            anomaly_score=True,
        )
    with pytest.raises(ValidationError):
        TtaReviewInput(
            benign_confirmed="true",
            review_reason="independent reviewer checked persisted evidence",
            expected_model_version=0,
        )
    with pytest.raises(ValidationError):
        TtaTransformInput(feature_names=names, features=[False, 0.2])


def test_live_telemetry_blocking_dependencies_do_not_block_asgi_health(monkeypatch):
    import json
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor

    monkeypatch.setenv("SOC_AUTH_MODE", "static")

    class BlockingPublisher(ApiPublisher):
        def __init__(self):
            super().__init__()
            self.entered = threading.Event()
            self.release = threading.Event()

        def publish(self, event_id, envelope):
            self.entered.set()
            if not self.release.wait(timeout=3):
                raise TimeoutError("test publisher release timed out")
            super().publish(event_id, envelope)

    repo, objects, publisher = ApiRepository(), ApiObjects(), BlockingPublisher()
    app = create_app(api_settings(), repository=repo, object_store=objects, publisher=publisher)
    raw = (json.dumps({
        "ts": 1797760800.0,
        "uid": "C-LIVE-BLOCKING-1",
        "id.orig_h": "192.0.2.10",
        "id.orig_p": 53000,
        "id.resp_h": "198.51.100.20",
        "id.resp_p": 443,
        "proto": "tcp",
        "service": "ssl",
    }) + "\n").encode()
    headers = {
        "Authorization": "Bearer " + api_settings().ingest_token,
        "X-Source-Format": "auto",
        "X-Source-Name": "blocking-live-conn.jsonl",
        "X-Scenario-ID": "live-blocking-dependency-test",
    }

    with TestClient(app) as client, ThreadPoolExecutor(max_workers=1) as executor:
        upload = executor.submit(
            client.post,
            "/v1/telemetry",
            content=raw,
            headers=headers,
        )
        assert publisher.entered.wait(timeout=1), "telemetry publisher was not reached"
        started = time.monotonic()
        try:
            health = client.get("/healthz")
            elapsed = time.monotonic() - started
        finally:
            publisher.release.set()
        response = upload.result(timeout=4)

    assert health.status_code == 200
    assert elapsed < 1.0, "blocking LIVE dependencies stalled unrelated ASGI requests"
    assert response.status_code == 202
    assert response.json()["accepted"] == 1
