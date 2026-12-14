from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from types import SimpleNamespace

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

import pytest

from shared.jwt_rbac import JwtAuthError, load_jwt_keys, verify_soc_jwt, verify_soc_oidc_jwt


SECRET = b"unit-test-jwt-signing-secret-0123456789abcdef"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _token(*, claims=None, header=None, secret=SECRET):
    payload = {
        "iss": "https://identity.example.test/",
        "aud": "chain2wire-live",
        "sub": "analyst@example.test",
        "tenant_id": "LIVE",
        "role": "Analyst",
        "jti": "jwt-test-id-001",
        "iat": 1_800_000_000,
        "nbf": 1_800_000_000,
        "exp": 1_800_001_800,
    }
    payload.update(claims or {})
    jwt_header = {"alg": "HS256", "typ": "JWT", "kid": "key-1"}
    jwt_header.update(header or {})
    first = _b64(json.dumps(jwt_header, separators=(",", ":")).encode())
    second = _b64(json.dumps(payload, separators=(",", ":")).encode())
    message = f"{first}.{second}".encode("ascii")
    signature = hmac.new(secret, message, hashlib.sha256).digest()
    return f"{first}.{second}.{_b64(signature)}"


def test_hs256_jwt_accepts_tenant_bound_analyst_and_role_gate():
    token = _token()
    principal = verify_soc_jwt(
        token,
        tenant_id="LIVE",
        issuer="https://identity.example.test/",
        audience="chain2wire-live",
        allowed_roles=("Analyst",),
        keys={"key-1": SECRET},
        now=1_800_000_050,
    )
    assert principal.subject == "analyst@example.test"
    assert principal.tenant_id == "LIVE"
    assert principal.role == "Analyst"
    assert principal.token_id == "jwt-test-id-001"
    assert principal.allows("Analyst")
    assert not principal.allows("Ingestor")


def test_admin_is_superuser_role_for_rbac_but_tenant_scoped():
    token = _token(claims={"role": "Admin"})
    principal = verify_soc_jwt(
        token,
        tenant_id="LIVE",
        issuer="https://identity.example.test/",
        audience="chain2wire-live",
        allowed_roles=("Ingestor",),
        keys={"key-1": SECRET},
        now=1_800_000_050,
    )
    assert principal.allows("Read-Only")
    with pytest.raises(JwtAuthError, match="tenant mismatch"):
        verify_soc_jwt(
            token,
            tenant_id="DEMO",
            issuer="https://identity.example.test/",
            audience="chain2wire-live",
            keys={"key-1": SECRET},
            now=1_800_000_050,
        )


@pytest.mark.parametrize(
    "claims,expected,now",
    [
        ({"exp": 1_800_000_000}, "expired", 1_800_000_100),
        ({"nbf": 1_800_000_500}, "not yet valid", 1_800_000_050),
        ({"iss": "https://wrong.example/"}, "issuer mismatch", 1_800_000_050),
        ({"aud": "some-other-service"}, "audience mismatch", 1_800_000_050),
        ({"role": "Root"}, "role must be", 1_800_000_050),
        ({"jti": ""}, "jti is required", 1_800_000_050),
    ],
)
def test_jwt_rejects_expired_wrong_issuer_audience_role_and_missing_jti(claims, expected, now):
    with pytest.raises(JwtAuthError, match=expected):
        verify_soc_jwt(
            _token(claims=claims),
            tenant_id="LIVE",
            issuer="https://identity.example.test/",
            audience="chain2wire-live",
            keys={"key-1": SECRET},
            now=now,
        )


def test_jwt_rejects_unsupported_algorithm_bad_signature_and_unknown_key_id():
    with pytest.raises(JwtAuthError, match="only HS256"):
        verify_soc_jwt(
            _token(header={"alg": "none"}),
            tenant_id="LIVE", issuer="https://identity.example.test/",
            audience="chain2wire-live", keys={"key-1": SECRET}, now=1_800_000_050,
        )
    token = _token()
    parts = token.split(".")
    tampered = parts[0] + "." + parts[1] + "." + _b64(b"wrong signature")
    with pytest.raises(JwtAuthError, match="signature verification"):
        verify_soc_jwt(
            tampered,
            tenant_id="LIVE", issuer="https://identity.example.test/",
            audience="chain2wire-live", keys={"key-1": SECRET}, now=1_800_000_050,
        )
    with pytest.raises(JwtAuthError, match="unknown"):
        verify_soc_jwt(
            token,
            tenant_id="LIVE", issuer="https://identity.example.test/",
            audience="chain2wire-live", keys={"rotated-key": SECRET}, now=1_800_000_050,
        )


def test_jwt_requires_a_short_lifetime_and_explicit_claims():
    token = _token(claims={"exp": 1_800_010_000})
    with pytest.raises(JwtAuthError, match="must not exceed one hour"):
        verify_soc_jwt(
            token,
            tenant_id="LIVE", issuer="https://identity.example.test/",
            audience="chain2wire-live", keys={"key-1": SECRET}, now=1_800_000_050,
        )
    token = _token(claims={"sub": ""})
    with pytest.raises(JwtAuthError, match="subject"):
        verify_soc_jwt(
            token,
            tenant_id="LIVE", issuer="https://identity.example.test/",
            audience="chain2wire-live", keys={"key-1": SECRET}, now=1_800_000_050,
        )


def test_jwt_key_loader_requires_json_kid_map_and_strong_secrets():
    env = {"SOC_JWT_SIGNING_KEYS": json.dumps({"key-1": SECRET.decode()})}
    assert load_jwt_keys(env) == {"key-1": SECRET}
    with pytest.raises(JwtAuthError, match="at least 32 bytes"):
        load_jwt_keys({"SOC_JWT_SIGNING_KEYS": '{"key-1":"weak"}'})
    with pytest.raises(JwtAuthError, match="valid JSON"):
        load_jwt_keys({"SOC_JWT_SIGNING_KEYS": "not-json"})

def test_oidc_rs256_jwks_verification_checks_identity_tenant_and_role(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    now = int(time.time())
    claims = {
        "iss": "https://issuer.example.test/",
        "aud": ["chain2wire-live", "other-api"],
        "sub": "analyst-42",
        "jti": "oidc-token-42",
        "iat": now,
        "nbf": now - 1,
        "exp": now + 600,
        "tenant_id": "LIVE",
        "role": "Analyst",
    }
    token = jwt.encode(
        claims, private_key, algorithm="RS256",
        headers={"kid": "rsa-key-1", "typ": "JWT"},
    )

    class FakeJwksClient:
        def __init__(self, uri, *, cache_jwk_set, lifespan, timeout):
            assert uri == "https://issuer.example.test/.well-known/jwks.json"
            assert cache_jwk_set is True
            assert lifespan == 300
            assert timeout == 5

        def get_signing_key_from_jwt(self, supplied):
            assert supplied == token
            return SimpleNamespace(key=public_key)

    principal = verify_soc_oidc_jwt(
        token,
        tenant_id="LIVE",
        issuer="https://issuer.example.test/",
        audience="chain2wire-live",
        jwks_url="https://issuer.example.test/.well-known/jwks.json",
        allowed_roles=("Analyst",),
        jwks_client=FakeJwksClient(
            "https://issuer.example.test/.well-known/jwks.json",
            cache_jwk_set=True, lifespan=300, timeout=5,
        ),
    )
    assert principal.subject == "analyst-42"
    assert principal.token_id == "oidc-token-42"
    assert principal.role == "Analyst"
    assert principal.tenant_id == "LIVE"



def test_oidc_nbf_is_optional_but_enforced_when_present():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    now = int(time.time())
    base_claims = {
        "iss": "https://issuer.example.test/",
        "aud": "chain2wire-live",
        "sub": "analyst-42",
        "jti": "oidc-nbf-test",
        "iat": now,
        "exp": now + 600,
        "tenant_id": "LIVE",
        "role": "Analyst",
    }

    class FakeJwksClient:
        def get_signing_key_from_jwt(self, supplied):
            return SimpleNamespace(key=public_key)

    client = FakeJwksClient()
    token_without_nbf = jwt.encode(
        base_claims, private_key, algorithm="RS256",
        headers={"kid": "rsa-key-1"},
    )
    principal = verify_soc_oidc_jwt(
        token_without_nbf, tenant_id="LIVE",
        issuer="https://issuer.example.test/", audience="chain2wire-live",
        jwks_url="https://issuer.example.test/jwks.json", jwks_client=client,
    )
    assert principal.token_id == "oidc-nbf-test"

    token_with_future_nbf = jwt.encode(
        {**base_claims, "nbf": now + 300}, private_key, algorithm="RS256",
        headers={"kid": "rsa-key-1"},
    )
    with pytest.raises(JwtAuthError, match="claim validation failed"):
        verify_soc_oidc_jwt(
            token_with_future_nbf, tenant_id="LIVE",
            issuer="https://issuer.example.test/", audience="chain2wire-live",
            jwks_url="https://issuer.example.test/jwks.json", jwks_client=client,
        )

def test_oidc_jwks_rejects_tenant_role_algorithm_and_non_https_url():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    now = int(time.time())
    claims = {
        "iss": "https://issuer.example.test/",
        "aud": "chain2wire-live",
        "sub": "analyst-42",
        "jti": "oidc-token-43",
        "iat": now,
        "exp": now + 600,
        "tenant_id": "DEMO",
        "role": "Guest",
    }
    token = jwt.encode(
        claims, private_key, algorithm="RS256",
        headers={"kid": "rsa-key-1"},
    )
    client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _: SimpleNamespace(key=public_key)
    )
    with pytest.raises(JwtAuthError, match="tenant mismatch"):
        verify_soc_oidc_jwt(
            token, tenant_id="LIVE", issuer="https://issuer.example.test/",
            audience="chain2wire-live",
            jwks_url="https://issuer.example.test/jwks.json", jwks_client=client,
        )
    with pytest.raises(JwtAuthError, match="HTTPS URL"):
        verify_soc_oidc_jwt(
            token, tenant_id="LIVE", issuer="https://issuer.example.test/",
            audience="chain2wire-live",
            jwks_url="http://identity.example.test/jwks.json", jwks_client=client,
        )

    unsupported = jwt.encode(
        claims, SECRET, algorithm="HS256", headers={"kid": "key-1"}
    )
    with pytest.raises(JwtAuthError, match="unsupported signing algorithm"):
        verify_soc_oidc_jwt(
            unsupported, tenant_id="LIVE", issuer="https://issuer.example.test/",
            audience="chain2wire-live",
            jwks_url="https://issuer.example.test/jwks.json", jwks_client=client,
        )

def test_oidc_jwks_rejects_token_supplied_remote_key_url():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    claims = {
        "iss": "https://issuer.example.test/",
        "aud": "chain2wire-live",
        "sub": "analyst-42",
        "jti": "oidc-token-44",
        "iat": now,
        "exp": now + 600,
        "tenant_id": "LIVE",
        "role": "Analyst",
    }
    token = jwt.encode(
        claims, private_key, algorithm="RS256",
        headers={"kid": "rsa-key-1", "jku": "https://attacker.example/jwks.json"},
    )
    with pytest.raises(JwtAuthError, match="must not supply remote key URLs"):
        verify_soc_oidc_jwt(
            token, tenant_id="LIVE", issuer="https://issuer.example.test/",
            audience="chain2wire-live",
            jwks_url="https://issuer.example.test/jwks.json",
            jwks_client=SimpleNamespace(),
        )
