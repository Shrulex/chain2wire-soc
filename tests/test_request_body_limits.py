import asyncio
import re

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from shared.request_body_limits import RequestBodyLimitMiddleware
from shared.request_logging import SafeRequestLoggingMiddleware


def _build_app():
    app = FastAPI()
    received_bodies: list[bytes] = []
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_bytes=8,
        path_limits={"/upload": 12},
    )
    # Keep the request logger outside the limit middleware so early 413/400
    # responses still carry an opaque server-generated request ID.
    app.add_middleware(SafeRequestLoggingMiddleware)

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    @app.post("/{path:path}")
    async def echo(path: str, request: Request):
        body = await request.body()
        received_bodies.append(body)
        return {"path": path, "bytes": len(body)}

    return app, received_bodies


def test_declared_content_length_is_rejected_before_endpoint_body_parse():
    app, received = _build_app()
    with TestClient(app) as client:
        response = client.post("/echo", content=b"123456789")

    assert response.status_code == 413
    assert response.json()["detail"] == "request body exceeds the 8-byte limit"
    assert received == []
    assert re.fullmatch(r"[0-9a-f]{32}", response.headers["x-request-id"])


def test_exact_default_limit_is_accepted_and_get_is_unaffected():
    app, received = _build_app()
    with TestClient(app) as client:
        health = client.get("/healthz")
        response = client.post("/echo", content=b"12345678")

    assert health.status_code == 200
    assert response.status_code == 200
    assert response.json()["bytes"] == 8
    assert received == [b"12345678"]


def test_route_specific_upload_limit_preserves_larger_input_contract():
    app, received = _build_app()
    with TestClient(app) as client:
        accepted = client.post("/upload", content=b"123456789012")
        rejected = client.post("/upload", content=b"1234567890123")

    assert accepted.status_code == 200
    assert accepted.json()["bytes"] == 12
    assert rejected.status_code == 413
    assert received == [b"123456789012"]


def test_chunked_body_is_counted_even_without_content_length():
    app, received = _build_app()
    chunks = iter((b"12345", b"67890"))
    with TestClient(app) as client:
        response = client.post("/echo", content=chunks)

    assert response.status_code == 413
    assert response.json()["detail"] == "request body exceeds the 8-byte limit"
    assert received == []
    assert re.fullmatch(r"[0-9a-f]{32}", response.headers["x-request-id"])


def test_invalid_limits_are_rejected_at_startup():
    app = FastAPI()
    try:
        app.add_middleware(RequestBodyLimitMiddleware, max_body_bytes=0)
        with TestClient(app) as client:
            client.get("/healthz")
    except ValueError as exc:
        assert "max_body_bytes" in str(exc)
    else:
        raise AssertionError("invalid zero-byte limit should fail closed")


def test_duplicate_content_length_headers_are_rejected_without_dispatch():
    app_called = False
    sent = []

    async def downstream(scope, receive, send):
        nonlocal app_called
        app_called = True

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    middleware = RequestBodyLimitMiddleware(downstream, max_body_bytes=8)
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/echo",
        "headers": [
            (b"content-length", b"1"),
            (b"content-length", b"1"),
        ],
    }
    asyncio.run(middleware(scope, receive, send))

    assert app_called is False
    assert sent[0]["status"] == 400
    assert b"multiple Content-Length" in sent[1]["body"]


def test_malformed_content_length_is_rejected_without_dispatch():
    app_called = False
    sent = []

    async def downstream(scope, receive, send):
        nonlocal app_called
        app_called = True

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    middleware = RequestBodyLimitMiddleware(downstream, max_body_bytes=8)
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/echo",
        "headers": [(b"content-length", b"not-a-number")],
    }
    asyncio.run(middleware(scope, receive, send))

    assert app_called is False
    assert sent[0]["status"] == 400
    assert b"invalid Content-Length" in sent[1]["body"]



def test_path_limit_also_applies_to_trailing_slash_variant():
    app, received = _build_app()
    with TestClient(app) as client:
        response = client.post("/upload/", content=b"123456789012")

    assert response.status_code == 200
    assert response.json()["bytes"] == 12
    assert received == [b"123456789012"]


def test_extremely_long_content_length_is_rejected_without_integer_overflow():
    app_called = False
    sent = []

    async def downstream(scope, receive, send):
        nonlocal app_called
        app_called = True

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    middleware = RequestBodyLimitMiddleware(downstream, max_body_bytes=8)
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/echo",
        "headers": [(b"content-length", b"9" * 5000)],
    }
    asyncio.run(middleware(scope, receive, send))

    assert app_called is False
    assert sent[0]["status"] == 413
