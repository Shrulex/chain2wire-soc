from fastapi import FastAPI
from fastapi.testclient import TestClient

from shared.http_security import WriteRateLimiter, WriteRateLimitMiddleware


def test_token_bucket_refills_and_reports_retry_after():
    current = [0.0]
    limiter = WriteRateLimiter(
        requests_per_minute=60,
        burst=2,
        clock=lambda: current[0],
    )

    assert limiter.consume("10.0.0.1") == (True, 0, 1)
    assert limiter.consume("10.0.0.1") == (True, 0, 0)
    assert limiter.consume("10.0.0.1") == (False, 1, 0)

    current[0] = 1.0
    assert limiter.consume("10.0.0.1") == (True, 0, 0)


def test_client_bucket_state_is_bounded():
    limiter = WriteRateLimiter(
        requests_per_minute=60,
        burst=1,
        max_clients=2,
    )
    limiter.consume("10.0.0.1")
    limiter.consume("10.0.0.2")
    limiter.consume("10.0.0.3")
    assert len(limiter._buckets) == 2


def test_middleware_limits_mutations_but_not_reads():
    app = FastAPI()
    app.add_middleware(
        WriteRateLimitMiddleware,
        requests_per_minute=60,
        burst=1,
    )

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    @app.post("/mutate")
    def mutate():
        return {"stored": True}

    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.post("/mutate").status_code == 200
        limited = client.post("/mutate")

    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "1"
    assert limited.headers["x-ratelimit-limit"] == "60"
    assert limited.json()["detail"] == "write request rate limit exceeded"


def test_forwarded_for_header_cannot_create_a_new_rate_limit_bucket():
    app = FastAPI()
    app.add_middleware(
        WriteRateLimitMiddleware,
        requests_per_minute=60,
        burst=1,
    )

    @app.post("/mutate")
    def mutate():
        return {"stored": True}

    with TestClient(app) as client:
        first = client.post("/mutate", headers={"x-forwarded-for": "198.51.100.10"})
        second = client.post("/mutate", headers={"x-forwarded-for": "203.0.113.22"})

    assert first.status_code == 200
    assert second.status_code == 429
