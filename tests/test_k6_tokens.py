import json

import jwt

from eval.create_k6_tokens import (
    LOAD_DURATION_SECONDS,
    TOKEN_SAFETY_MARGIN_SECONDS,
    TOKEN_TTL_SECONDS,
    TOKEN_COUNT,
    build_tokens,
)


def test_k6_tokens_cover_full_load_test_and_stay_within_soc_max_lifetime():
    assert TOKEN_TTL_SECONDS >= LOAD_DURATION_SECONDS + TOKEN_SAFETY_MARGIN_SECONDS
    assert TOKEN_TTL_SECONDS <= 3600


def test_k6_tokens_are_per_vu_and_have_the_declared_ttl():
    env = {
        "SOC_JWT_SIGNING_KEYS": json.dumps({"load-test-key": bytes(range(32)).hex()}),
        "SOC_JWT_ISSUER": "https://issuer.local.test",
        "SOC_JWT_AUDIENCE": "chain2wire-soc",
    }
    tokens = build_tokens(env, now=1_800_000_000)
    assert TOKEN_COUNT == 300
    assert len(tokens) == TOKEN_COUNT
    secret = bytes(range(32)).hex()
    claims = [
        jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            issuer="https://issuer.local.test",
            audience="chain2wire-soc",
            options={"verify_exp": False, "verify_iat": False, "verify_nbf": False},
        )
        for token in tokens
    ]
    assert all(jwt.get_unverified_header(token)["kid"] == "load-test-key" for token in tokens)
    assert len({claim["sub"] for claim in claims}) == TOKEN_COUNT
    assert len({claim["jti"] for claim in claims}) == TOKEN_COUNT
    assert {claim["tenant_id"] for claim in claims} == {"LIVE"}
    assert {claim["role"] for claim in claims} == {"Ingestor"}
    assert all(claim["exp"] - claim["iat"] == TOKEN_TTL_SECONDS for claim in claims)
