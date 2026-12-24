"""Generate short-lived, per-VU LIVE test JWTs from the ephemeral Compose env."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import jwt


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value.strip().strip('"').strip("'")
    return values


def main() -> None:
    env = read_env(Path(".env.live"))
    key_map = json.loads(env["SOC_JWT_SIGNING_KEYS"])
    if len(key_map) != 1:
        raise RuntimeError("load benchmark expects exactly one ephemeral test signing key")
    kid, secret = next(iter(key_map.items()))
    now = int(time.time())
    tokens = []
    for index in range(1, 41):
        claims = {
            "iss": env["SOC_JWT_ISSUER"],
            "aud": env["SOC_JWT_AUDIENCE"],
            "sub": f"k6-load-vu-{index}",
            "tenant_id": "LIVE",
            "role": "Ingestor",
            "jti": f"k6-live-load-{now}-{index}",
            "iat": now,
            "nbf": now - 1,
            "exp": now + 300,
        }
        tokens.append(jwt.encode(claims, secret, algorithm="HS256", headers={"kid": kid, "typ": "JWT"}))
    github_env = os.getenv("GITHUB_ENV")
    if not github_env:
        raise RuntimeError("GITHUB_ENV is required to export ephemeral k6 tokens")
    with open(github_env, "a", encoding="utf-8") as stream:
        stream.write("K6_INGEST_TOKENS_JSON=" + json.dumps(tokens, separators=(",", ":")) + "\n")
    print("Generated 40 short-lived per-VU Ingestor tokens; token values were not logged.")


if __name__ == "__main__":
    main()
