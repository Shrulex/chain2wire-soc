"""Dependency-free strict HS256 JWT verifier with tenant and SOC role checks.

Signing keys are supplied by a secret manager/environment at runtime as a JSON
mapping of kid -> secret. This module verifies tokens; it does not issue them.
Use an OIDC provider to authenticate users and mint short-lived JWTs.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import urlsplit


ROLE_NAMES = {
    "admin": "Admin",
    "analyst": "Analyst",
    "ingestor": "Ingestor",
    "read-only": "Read-Only",
}
MAX_TOKEN_BYTES = 16 * 1024


class JwtAuthError(ValueError):
    """A JWT is invalid, expired, incorrectly scoped, or insufficiently privileged."""


class JwtAuthorizationError(JwtAuthError):
    """A valid authenticated principal lacks permission for the requested operation."""


@dataclass(frozen=True, slots=True)
class SocPrincipal:
    subject: str
    tenant_id: str
    role: str
    token_id: str
    issuer: str
    audience: str
    expires_at: int

    def allows(self, *roles: str) -> bool:
        allowed = {role.lower() for role in roles}
        return self.role.lower() in allowed or self.role == "Admin"


def _decode_segment(segment: str) -> bytes:
    try:
        if not segment or len(segment) > MAX_TOKEN_BYTES:
            raise ValueError
        return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
    except Exception as exc:
        raise JwtAuthError("malformed JWT base64url segment") from exc


def _json_segment(segment: str, name: str) -> dict[str, Any]:
    try:
        value = json.loads(_decode_segment(segment))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise JwtAuthError(f"malformed JWT {name}") from exc
    if not isinstance(value, dict):
        raise JwtAuthError(f"JWT {name} must be a JSON object")
    return value


def load_jwt_keys(environ: Mapping[str, str] | None = None) -> dict[str, bytes]:
    env = os.environ if environ is None else environ
    raw = env.get("SOC_JWT_SIGNING_KEYS", "").strip()
    if not raw:
        return {}
    try:
        mapping = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise JwtAuthError("SOC_JWT_SIGNING_KEYS must be valid JSON") from exc
    if not isinstance(mapping, dict) or not mapping:
        raise JwtAuthError("SOC_JWT_SIGNING_KEYS must be a non-empty kid-to-secret JSON object")
    keys: dict[str, bytes] = {}
    for kid, secret in mapping.items():
        if (
            not isinstance(kid, str)
            or not kid
            or len(kid) > 64
            or not isinstance(secret, str)
            or len(secret.encode("utf-8")) < 32
        ):
            raise JwtAuthError("JWT key IDs must be short strings and signing secrets at least 32 bytes")
        keys[kid] = secret.encode("utf-8")
    return keys


def verify_soc_jwt(
    token: str,
    *,
    tenant_id: str,
    issuer: str,
    audience: str,
    allowed_roles: tuple[str, ...] | None = None,
    keys: Mapping[str, bytes] | None = None,
    now: float | None = None,
    leeway_seconds: int = 30,
) -> SocPrincipal:
    if not isinstance(token, str) or len(token.encode("utf-8")) > MAX_TOKEN_BYTES:
        raise JwtAuthError("JWT is missing or exceeds the maximum token size")
    parts = token.split(".")
    if len(parts) != 3:
        raise JwtAuthError("JWT must contain three compact segments")
    header = _json_segment(parts[0], "header")
    claims = _json_segment(parts[1], "claims")
    if header.get("alg") != "HS256" or header.get("typ") not in {None, "JWT"}:
        raise JwtAuthError("only HS256 JWTs are accepted")
    kid = header.get("kid")
    if not isinstance(kid, str) or not kid:
        raise JwtAuthError("JWT header must contain a key ID (kid)")
    available = dict(keys) if keys is not None else load_jwt_keys()
    secret = available.get(kid)
    if secret is None or len(secret) < 32:
        raise JwtAuthError("JWT signing key is unknown or not configured")
    signing_input = (parts[0] + "." + parts[1]).encode("ascii", errors="strict")
    expected = hmac.new(secret, signing_input, hashlib.sha256).digest()
    supplied = _decode_segment(parts[2])
    if not hmac.compare_digest(expected, supplied):
        raise JwtAuthError("JWT signature verification failed")

    timestamp = int(time.time() if now is None else now)
    try:
        expires = int(claims["exp"])
        not_before = int(claims.get("nbf", 0))
        issued_at = int(claims.get("iat", not_before))
    except (KeyError, TypeError, ValueError) as exc:
        raise JwtAuthError("JWT must contain numeric exp, nbf and iat claims") from exc
    if expires <= timestamp - leeway_seconds:
        raise JwtAuthError("JWT has expired")
    if not_before > timestamp + leeway_seconds:
        raise JwtAuthError("JWT is not yet valid")
    if issued_at > timestamp + leeway_seconds:
        raise JwtAuthError("JWT was issued in the future")
    if expires - issued_at > 3600:
        raise JwtAuthError("SOC JWT lifetime must not exceed one hour")
    if claims.get("iss") != issuer:
        raise JwtAuthError("JWT issuer mismatch")
    aud = claims.get("aud")
    audience_values = aud if isinstance(aud, list) else [aud]
    if audience not in audience_values:
        raise JwtAuthError("JWT audience mismatch")
    claim_tenant = claims.get("tenant_id") or claims.get("tenant")
    if claim_tenant != tenant_id:
        raise JwtAuthError("JWT tenant mismatch")
    subject = claims.get("sub")
    token_id = claims.get("jti")
    role_raw = claims.get("role")
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 256:
        raise JwtAuthError("JWT subject is invalid")
    if not isinstance(token_id, str) or not token_id.strip() or len(token_id) > 128:
        raise JwtAuthError("JWT jti is required for audit correlation and future revocation integration")
    if not isinstance(role_raw, str) or role_raw.lower() not in ROLE_NAMES:
        raise JwtAuthError("JWT role must be Admin, Analyst, Ingestor or Read-Only")
    role = ROLE_NAMES[role_raw.lower()]
    if allowed_roles:
        allowed = {item.lower() for item in allowed_roles}
        if role.lower() not in allowed and role != "Admin":
            raise JwtAuthorizationError("JWT role is not permitted for this operation")
    return SocPrincipal(
        subject=subject,
        tenant_id=tenant_id,
        role=role,
        token_id=token_id,
        issuer=issuer,
        audience=audience,
        expires_at=expires,
    )


def verify_soc_oidc_jwt(
    token: str,
    *,
    tenant_id: str,
    issuer: str,
    audience: str,
    jwks_url: str,
    allowed_roles: tuple[str, ...] | None = None,
    role_claim: str = "role",
    tenant_claim: str = "tenant_id",
    jwks_client: Any | None = None,
    leeway_seconds: int = 30,
) -> SocPrincipal:
    """Verify an asymmetric OIDC access token against a cached HTTPS JWKS.

    Only RS256, ES256 and EdDSA are accepted. The issuer, audience, expiry,
    issued-at, subject, token ID, tenant and role are all checked. JWKS keys
    are cached for five minutes; the caller never supplies a public key.
    """
    if not isinstance(token, str) or len(token.encode("utf-8")) > MAX_TOKEN_BYTES:
        raise JwtAuthError("OIDC JWT is missing or exceeds the maximum token size")
    parsed = urlsplit(jwks_url)
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    if (
        not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or (parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in local_hosts))
    ):
        raise JwtAuthError("SOC_JWT_JWKS_URL must be an HTTPS URL (HTTP is permitted only on loopback)")
    if not role_claim.strip() or not tenant_claim.strip():
        raise JwtAuthError("OIDC role and tenant claim names must be non-empty")
    if not issuer.strip() or not audience.strip() or not tenant_id.strip():
        raise JwtAuthError("OIDC issuer, audience and tenant must be non-empty")

    try:
        import jwt
        from jwt import PyJWKClient

        header = jwt.get_unverified_header(token)
        algorithm = header.get("alg")
        if algorithm not in {"RS256", "ES256", "EdDSA"}:
            raise JwtAuthError("OIDC JWT uses an unsupported signing algorithm")
        if not isinstance(header.get("kid"), str) or not header["kid"]:
            raise JwtAuthError("OIDC JWT header must contain a key ID (kid)")
        if any(name in header for name in ("jku", "x5u", "crit")):
            raise JwtAuthError("OIDC JWT must not supply remote key URLs or unsupported critical headers")
        client = jwks_client or PyJWKClient(
            jwks_url, cache_jwk_set=True, lifespan=300, timeout=5
        )
        signing_key = client.get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256", "ES256", "EdDSA"],
            audience=audience,
            issuer=issuer,
            leeway=leeway_seconds,
            options={"require": ["exp", "iat", "iss", "aud", "sub", "jti"]},
        )
    except JwtAuthError:
        raise
    except Exception as exc:
        raise JwtAuthError("OIDC JWT signature, JWKS lookup, or claim validation failed") from exc

    try:
        expires = int(claims["exp"])
        issued_at = int(claims["iat"])
    except (KeyError, TypeError, ValueError) as exc:
        raise JwtAuthError("OIDC JWT must contain numeric exp and iat claims") from exc
    if expires <= issued_at or expires - issued_at > 3600:
        raise JwtAuthError("OIDC SOC JWT lifetime must be positive and not exceed one hour")

    claim_tenant = claims.get(tenant_claim)
    if claim_tenant != tenant_id:
        raise JwtAuthError("OIDC JWT tenant mismatch")
    subject = claims.get("sub")
    token_id = claims.get("jti")
    role_raw = claims.get(role_claim)
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 256:
        raise JwtAuthError("OIDC JWT subject is invalid")
    if not isinstance(token_id, str) or not token_id.strip() or len(token_id) > 128:
        raise JwtAuthError("OIDC JWT jti is required for audit correlation and future revocation integration")
    if not isinstance(role_raw, str) or role_raw.lower() not in ROLE_NAMES:
        raise JwtAuthError("OIDC JWT role claim must be Admin, Analyst, Ingestor or Read-Only")
    role = ROLE_NAMES[role_raw.lower()]
    if allowed_roles:
        allowed = {item.lower() for item in allowed_roles}
        if role.lower() not in allowed and role != "Admin":
            raise JwtAuthorizationError("OIDC JWT role is not permitted for this operation")
    return SocPrincipal(
        subject=subject,
        tenant_id=tenant_id,
        role=role,
        token_id=token_id,
        issuer=issuer,
        audience=audience,
        expires_at=expires,
    )


def verify_authorization_header(
    authorization: str | None,
    *,
    tenant_id: str,
    allowed_roles: tuple[str, ...] | None = None,
    environ: Mapping[str, str] | None = None,
) -> SocPrincipal:
    scheme, separator, token = (authorization or "").partition(" ")
    if not separator or scheme.lower() != "bearer" or not token.strip():
        raise JwtAuthError("Bearer JWT credential required")
    env = os.environ if environ is None else environ
    issuer = env.get("SOC_JWT_ISSUER", "").strip()
    audience = env.get("SOC_JWT_AUDIENCE", "").strip()
    if not issuer or not audience:
        raise JwtAuthError("SOC_JWT_ISSUER and SOC_JWT_AUDIENCE must be configured")
    jwks_url = env.get("SOC_JWT_JWKS_URL", "").strip()
    if jwks_url:
        return verify_soc_oidc_jwt(
            token.strip(),
            tenant_id=tenant_id,
            issuer=issuer,
            audience=audience,
            jwks_url=jwks_url,
            allowed_roles=allowed_roles,
            role_claim=env.get("SOC_JWT_ROLE_CLAIM", "role").strip(),
            tenant_claim=env.get("SOC_JWT_TENANT_CLAIM", "tenant_id").strip(),
        )
    return verify_soc_jwt(
        token.strip(),
        tenant_id=tenant_id,
        issuer=issuer,
        audience=audience,
        allowed_roles=allowed_roles,
        keys=load_jwt_keys(env),
    )
