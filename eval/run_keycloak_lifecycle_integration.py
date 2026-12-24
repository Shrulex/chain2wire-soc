"""Real Keycloak OIDC lifecycle, RBAC, tenant and revocation integration test."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from services.live.main import create_app
from services.live.settings import LiveSettings
from shared.jwt_rbac import JwtAuthError, verify_soc_oidc_jwt


BASE = os.getenv("KEYCLOAK_BASE_URL", "http://127.0.0.1:8080").rstrip("/")
REALM = "chain2wire"
CLIENT_ID = "chain2wire-live"
CLIENT_SECRET = "chain2wire-test-client-secret-not-for-production"
TEST_PASSWORD = "test-only-password"


def http_json(url: str, *, method: str = "GET", data: dict[str, Any] | None = None, token: str | None = None):
    body = urlencode(data).encode() if data is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=10) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else {}
    except HTTPError as exc:
        payload = exc.read()
        try:
            parsed = json.loads(payload) if payload else {}
        except json.JSONDecodeError:
            parsed = {"body": payload.decode("utf-8", "replace")[:500]}
        return exc.code, parsed


def wait_for_keycloak(timeout_seconds: int = 180) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            status, _ = http_json(f"{BASE}/realms/master/.well-known/openid-configuration")
            if status == 200:
                return
        except Exception:
            pass
        time.sleep(2)
    raise TimeoutError("Keycloak did not become ready within 180 seconds")


def admin_token() -> str:
    status, result = http_json(
        f"{BASE}/realms/master/protocol/openid-connect/token",
        method="POST",
        data={
            "grant_type": "password", "client_id": "admin-cli",
            "username": os.getenv("KEYCLOAK_ADMIN", "admin"),
            "password": os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin-test-password"),
        },
    )
    if status != 200 or "access_token" not in result:
        raise RuntimeError(f"Keycloak admin authentication failed: HTTP {status}")
    return result["access_token"]


def user_token(username: str) -> str:
    status, result = http_json(
        f"{BASE}/realms/{REALM}/protocol/openid-connect/token",
        method="POST",
        data={
            "grant_type": "password", "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "username": username, "password": TEST_PASSWORD,
        },
    )
    if status != 200 or "access_token" not in result:
        raise RuntimeError(f"Keycloak user token issue failed for {username}: HTTP {status}, response={result}")
    return result["access_token"]


def user_token_fails(username: str) -> bool:
    status, result = http_json(
        f"{BASE}/realms/{REALM}/protocol/openid-connect/token",
        method="POST",
        data={
            "grant_type": "password", "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "username": username, "password": TEST_PASSWORD,
        },
    )
    return status != 200 and not result.get("access_token")


def get_user(admin: str, username: str) -> dict[str, Any]:
    status, users = http_json(
        f"{BASE}/admin/realms/{REALM}/users?username={username}&exact=true&briefRepresentation=false",
        token=admin,
    )
    if status != 200 or not users:
        raise RuntimeError(f"Keycloak user lookup failed for {username}: HTTP {status}")
    user_id = users[0].get("id")
    if not user_id:
        raise RuntimeError(f"Keycloak user lookup returned no ID for {username}")
    detail_status, user = http_json(
        f"{BASE}/admin/realms/{REALM}/users/{user_id}", token=admin
    )
    if detail_status != 200 or not isinstance(user, dict):
        raise RuntimeError(f"Keycloak full user lookup failed for {username}: HTTP {detail_status}")
    return user


def clear_user_cache(admin: str) -> None:
    status, _ = http_json(
        f"{BASE}/admin/realms/{REALM}/clear-user-cache",
        method="POST",
        token=admin,
    )
    if status not in {200, 204}:
        raise RuntimeError(f"Keycloak clear-user-cache failed: HTTP {status}")


def update_user(admin: str, user: dict[str, Any]) -> None:
    # Preserve the complete UserRepresentation; omitting username/email on a
    # PUT can make Keycloak mark the account as not fully configured.
    payload = json.dumps(user).encode()
    request = Request(
        f"{BASE}/admin/realms/{REALM}/users/{user['id']}",
        data=payload,
        headers={"Authorization": f"Bearer {admin}", "Content-Type": "application/json"},
        method="PUT",
    )
    try:
        with urlopen(request, timeout=10) as response:
            if response.status not in {200, 204}:
                raise RuntimeError(f"Keycloak user update failed: HTTP {response.status}")
    except HTTPError as exc:
        raise RuntimeError(f"Keycloak user update failed: HTTP {exc.code}") from exc


class MemoryRepository:
    def __init__(self):
        self.revoked: set[str] = set()

    def check(self):
        return True

    def overview(self):
        return {"mode": "LIVE", "tenant_id": "LIVE", "incidents": 0}

    def is_token_revoked(self, jti: str):
        return jti in self.revoked

    def consume_rate_limit(self, _key: str, *, window_start: int, limit: int):
        return 1

    def revoke_token(self, jti: str, *, actor_id: str, reason: str):
        if not jti or len(jti) > 128:
            raise ValueError("invalid jti")
        self.revoked.add(jti)
        return {
            "revoked": True,
            "jti_sha256": hashlib.sha256(jti.encode()).hexdigest(),
            "actor_id": actor_id,
            "reason": reason,
        }


class MemoryObjectStore:
    def check(self):
        return True


class MemoryPublisher:
    def close(self):
        return None


def _decode_claims(token: str) -> dict[str, Any]:
    return jwt.decode(token, options={"verify_signature": False, "verify_aud": False})


def configure_soc_user_profile(admin: str) -> dict[str, Any]:
    """Register SOC custom attributes through Keycloak's supported User Profile REST API."""
    url = f"{BASE}/admin/realms/{REALM}/users/profile"
    status, profile = http_json(url, token=admin)
    if status != 200 or not isinstance(profile, dict):
        raise RuntimeError(f"Keycloak user-profile read failed: HTTP {status}")
    profile = dict(profile)
    attributes = list(profile.get("attributes") or [])
    by_name = {item.get("name"): item for item in attributes if isinstance(item, dict)}
    for name, display_name in (
        ("tenant_id", "SOC tenant ID"),
        ("soc_role", "SOC role"),
    ):
        attribute = dict(by_name.get(name) or {})
        attribute.update({
            "name": name,
            "displayName": display_name,
            "multivalued": False,
            "permissions": {"view": ["admin"], "edit": ["admin"]},
        })
        if name in by_name:
            attributes = [attribute if item.get("name") == name else item for item in attributes]
        else:
            attributes.append(attribute)
    profile = {
        "attributes": attributes,
        "groups": list(profile.get("groups") or []),
        "unmanagedAttributePolicy": "ADMIN_EDIT",
    }
    payload = json.dumps(profile).encode()
    request = Request(
        url, data=payload,
        headers={"Authorization": f"Bearer {admin}", "Content-Type": "application/json"},
        method="PUT",
    )
    try:
        with urlopen(request, timeout=10) as response:
            update_status = response.status
            response.read()
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Keycloak user-profile update failed: HTTP {exc.code}: {detail[:2000]}"
        ) from exc
    if update_status not in (200, 204):
        raise RuntimeError(f"Keycloak user-profile update returned HTTP {update_status}")
    verify_status, verified = http_json(url, token=admin)
    verified_attributes = {
        item.get("name"): item for item in verified.get("attributes", [])
        if isinstance(item, dict)
    } if isinstance(verified, dict) else {}
    if (
        verify_status != 200
        or verified.get("unmanagedAttributePolicy") != "ADMIN_EDIT"
        or not {"tenant_id", "soc_role"}.issubset(verified_attributes)
    ):
        raise RuntimeError(
            "Keycloak SOC user-profile attributes were not persisted: "
            f"status={verify_status}, policy={verified.get('unmanagedAttributePolicy') if isinstance(verified, dict) else None!r}, "
            f"attribute_names={sorted(verified_attributes)}"
        )
    for name in ("tenant_id", "soc_role"):
        if verified_attributes[name].get("permissions") != {"view": ["admin"], "edit": ["admin"]}:
            raise RuntimeError(f"Keycloak {name} permissions are not admin-only")
    return {
        "unmanaged_attribute_policy": verified["unmanagedAttributePolicy"],
        "managed_attributes": ["tenant_id", "soc_role"],
        "admin_only_view_edit": True,
    }


def run_keycloak_lifecycle() -> dict[str, Any]:
    wait_for_keycloak()
    admin = admin_token()
    user_profile = configure_soc_user_profile(admin)
    analyst = get_user(admin, "soc-analyst")
    admin_user = get_user(admin, "soc-admin")
    foreign = get_user(admin, "soc-foreign-tenant")

    os.environ["SOC_MODE"] = "LIVE"
    os.environ["SOC_AUTH_MODE"] = "jwt"
    os.environ["SOC_JWT_ISSUER"] = f"{BASE}/realms/{REALM}"
    os.environ["SOC_JWT_AUDIENCE"] = CLIENT_ID
    os.environ["SOC_JWT_JWKS_URL"] = f"{BASE}/realms/{REALM}/protocol/openid-connect/certs"
    os.environ["SOC_JWT_ROLE_CLAIM"] = "role"
    os.environ["SOC_JWT_TENANT_CLAIM"] = "tenant_id"

    repository = MemoryRepository()
    app = create_app(
        settings=LiveSettings.from_env(),
        repository=repository,
        object_store=MemoryObjectStore(),
        publisher=MemoryPublisher(),
    )
    report: dict[str, Any] = {
        "provider": "Keycloak 26.3.3",
        "issuer": os.environ["SOC_JWT_ISSUER"],
        "client_id": CLIENT_ID,
        "user_profile": user_profile,
        "tests": {},
        "limitations": [
            "JWT role changes apply to newly issued tokens; old access tokens remain valid until expiry or explicit jti revocation.",
            "The integration uses an in-memory repository for revocation behavior; the existing PostgreSQL migration and repository are covered by separate database integration tests.",
            "The realm and credentials are ephemeral CI fixtures and must never be copied into a deployment.",
        ],
    }
    with TestClient(app) as client:
        analyst_token = user_token("soc-analyst")
        claims = _decode_claims(analyst_token)
        audience_claim = claims["aud"]
        audience_values = audience_claim if isinstance(audience_claim, list) else [audience_claim]
        assert claims["role"] == "Analyst" and claims["tenant_id"] == "LIVE" and CLIENT_ID in audience_values
        assert client.get("/v1/overview", headers={"Authorization": f"Bearer {analyst_token}"}).status_code == 200
        # Analyst is allowed to write alerts; invalid payload reaches schema validation.
        assert client.post("/v1/alerts", headers={"Authorization": f"Bearer {analyst_token}"}).status_code == 422
        report["tests"]["oidc_issuance_signature_issuer_audience_and_analyst_rbac"] = "passed"

        foreign_token = user_token("soc-foreign-tenant")
        assert client.get("/v1/overview", headers={"Authorization": f"Bearer {foreign_token}"}).status_code == 401
        report["tests"]["tenant_isolation"] = "passed"

        analyst.setdefault("attributes", {})["soc_role"] = ["Read-Only"]
        update_user(admin, analyst)
        clear_user_cache(admin)
        readonly_token = ""
        updated_role_claim: Any = None
        role_deadline = time.monotonic() + 20
        while time.monotonic() < role_deadline:
            clear_user_cache(admin)
            readonly_token = user_token("soc-analyst")
            updated_role_claim = _decode_claims(readonly_token).get("role")
            if updated_role_claim == "Read-Only":
                break
            time.sleep(1)
        if updated_role_claim != "Read-Only":
            observed_user = get_user(admin, "soc-analyst")
            observed_attributes = observed_user.get("attributes")
            raise AssertionError(
                "Keycloak did not issue the updated role claim after user update; "
                f"observed token role={updated_role_claim!r}, "
                f"stored user attributes={observed_attributes!r}"
            )
        assert client.get("/v1/overview", headers={"Authorization": f"Bearer {readonly_token}"}).status_code == 200
        assert client.post("/v1/alerts", json={"record_type": "code_alert", "payload": {}}, headers={"Authorization": f"Bearer {readonly_token}"}).status_code == 403
        # The previous Analyst token is still valid until expiry/revocation.
        assert client.post("/v1/alerts", headers={"Authorization": f"Bearer {analyst_token}"}).status_code == 422
        report["tests"]["role_change_new_token_and_old_token_semantics"] = "passed"

        analyst["enabled"] = False
        update_user(admin, analyst)
        clear_user_cache(admin)
        remaining_status = 0
        remaining_user: dict[str, Any] = {}
        for _ in range(10):
            remaining_status, remaining_user = http_json(
                f"{BASE}/admin/realms/{REALM}/users/{analyst['id']}",
                token=admin,
            )
            if remaining_status == 200 and remaining_user.get("enabled") is False:
                break
            time.sleep(1)
        # Disabling does not delete a Keycloak user. Assert the actual disabled
        # state, then verify token issuance is denied; deletion is tested below.
        assert remaining_status == 200 and remaining_user.get("enabled") is False
        assert user_token_fails("soc-analyst")
        # Explicit revocation is the immediate deprovisioning mechanism.
        admin_token_value = user_token("soc-admin")
        admin_claims = _decode_claims(admin_token_value)
        assert admin_claims["role"] == "Admin"
        jti = claims["jti"]
        revoked = client.post(
            "/v1/auth/revocations",
            json={"jti": jti, "reason": "identity-user-disabled"},
            headers={"Authorization": f"Bearer {admin_token_value}"},
        )
        assert revoked.status_code == 201 and revoked.json()["revoked"] is True
        assert client.get("/v1/overview", headers={"Authorization": f"Bearer {analyst_token}"}).status_code == 401
        report["tests"]["disabled_user_and_immediate_jti_revocation"] = "passed"

        # Delete the deprovisioned identity and verify that no new token is issued.
        delete_request = Request(
            f"{BASE}/admin/realms/{REALM}/users/{analyst['id']}",
            headers={"Authorization": f"Bearer {admin}", "Content-Type": "application/json"},
            method="DELETE",
        )
        try:
            with urlopen(delete_request, timeout=10) as response:
                assert response.status in {200, 204}
        except HTTPError as exc:
            raise RuntimeError(f"Keycloak user deletion failed: HTTP {exc.code}") from exc
        clear_user_cache(admin)
        assert user_token_fails("soc-analyst")
        report["tests"]["deleted_user_cannot_reauthenticate"] = "passed"

        # A non-admin cannot revoke another token.
        readonly_revocation = client.post(
            "/v1/auth/revocations",
            json={"jti": _decode_claims(readonly_token)["jti"], "reason": "must-deny"},
            headers={"Authorization": f"Bearer {readonly_token}"},
        )
        assert readonly_revocation.status_code in {401, 403}, (
            "non-admin revocation must fail closed; "
            f"HTTP {readonly_revocation.status_code}: {readonly_revocation.text}"
        )
        report["tests"]["revocation_admin_only"] = {
            "status": "passed",
            "http_status": readonly_revocation.status_code,
        }

    return report


class MutableJwksHandler(BaseHTTPRequestHandler):
    keys: list[dict[str, Any]] = []

    def do_GET(self):
        body = json.dumps({"keys": self.keys}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format, *_args):
        return


def _jwk(public_key, kid: str) -> dict[str, Any]:
    value = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(public_key))
    value.update({"kid": kid, "use": "sig", "alg": "RS256"})
    return value


def _rotating_token(private_key, kid: str) -> str:
    now = int(time.time())
    return jwt.encode(
        {
            "iss": "https://rotation.example.test/",
            "aud": "chain2wire-live",
            "sub": "rotation-user",
            "jti": f"rotation-{kid}",
            "iat": now,
            "exp": now + 300,
            "tenant_id": "LIVE",
            "role": "Analyst",
        },
        private_key,
        algorithm="RS256",
        headers={"kid": kid},
    )


def run_jwks_rotation() -> dict[str, str]:
    old_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    new_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    MutableJwksHandler.keys = [_jwk(old_key.public_key(), "old-key")]
    server = HTTPServer(("127.0.0.1", 0), MutableJwksHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/jwks"
    try:
        old_token = _rotating_token(old_key, "old-key")
        verify_soc_oidc_jwt(
            old_token, tenant_id="LIVE", issuer="https://rotation.example.test/",
            audience="chain2wire-live", jwks_url=url,
        )
        MutableJwksHandler.keys = [_jwk(new_key.public_key(), "new-key")]
        new_token = _rotating_token(new_key, "new-key")
        verify_soc_oidc_jwt(
            new_token, tenant_id="LIVE", issuer="https://rotation.example.test/",
            audience="chain2wire-live", jwks_url=url,
        )
        try:
            verify_soc_oidc_jwt(
                old_token, tenant_id="LIVE", issuer="https://rotation.example.test/",
                audience="chain2wire-live", jwks_url=url,
            )
        except JwtAuthError:
            old_key_rejected_after_rotation = True
        else:
            old_key_rejected_after_rotation = False
        assert old_key_rejected_after_rotation
        return {
            "old_key_token": "accepted_before_rotation",
            "new_key_token": "accepted_after_rotation",
            "old_key_token_after_removal": "rejected",
        }
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def main() -> None:
    report = {
        "experiment_id": "keycloak-oidc-lifecycle-rbac-v1",
        "keycloak": run_keycloak_lifecycle(),
        "jwks_rotation": run_jwks_rotation(),
        "claim_boundary": "External identity integration tests, not a third-party identity-provider certification.",
    }
    output = os.getenv("KEYCLOAK_LIFECYCLE_OUTPUT", "artifacts/keycloak-lifecycle/report.json")
    path = __import__("pathlib").Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
