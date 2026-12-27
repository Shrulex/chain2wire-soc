"""Generate short-lived, per-VU LIVE test JWTs from the ephemeral Compose env."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import jwt

TOKEN_TTL_SECONDS = 900
LOAD_DURATION_SECONDS = 600
TOKEN_SAFETY_MARGIN_SECONDS = 120
TOKEN_COUNT = 300


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value.strip().strip('"').strip("'")
    return values


def build_tokens(env: dict[str, str], now: int | None = None) -> list[str]:
    key_map = json.loads(env["SOC_JWT_SIGNING_KEYS"])
    if len(key_map) != 1:
        raise RuntimeError("load benchmark expects exactly one ephemeral test signing key")
    kid, secret = next(iter(key_map.items()))
    issued_at = int(time.time()) if now is None else int(now)
    tokens = []
    for index in range(1, TOKEN_COUNT + 1):
        claims = {
            "iss": env["SOC_JWT_ISSUER"],
            "aud": env["SOC_JWT_AUDIENCE"],
            "sub": f"k6-load-vu-{index}",
            "tenant_id": "LIVE",
            "role": "Ingestor",
            "jti": f"k6-live-load-{issued_at}-{index}",
            "iat": issued_at,
            "nbf": issued_at - 1,
            "exp": issued_at + TOKEN_TTL_SECONDS,
        }
        tokens.append(jwt.encode(claims, secret, algorithm="HS256", headers={"kid": kid, "typ": "JWT"}))
    return tokens


def main() -> None:
    if TOKEN_TTL_SECONDS < LOAD_DURATION_SECONDS + TOKEN_SAFETY_MARGIN_SECONDS:
        raise RuntimeError("k6 JWT lifetime must cover the full sustained test plus safety margin")
    env = read_env(Path(".env.live"))
    tokens = build_tokens(env)
    github_env = os.getenv("GITHUB_ENV")
    if not github_env:
        raise RuntimeError("GITHUB_ENV is required to export ephemeral k6 tokens")
    with open(github_env, "a", encoding="utf-8") as stream:
        stream.write("K6_INGEST_TOKENS_JSON=" + json.dumps(tokens, separators=(",", ":")) + "\n")
    print(f"Generated {TOKEN_COUNT} per-VU Ingestor tokens with a 15-minute TTL for the 10-minute run plus safety margin; token values were not logged.")


if __name__ == "__main__":
    main()
