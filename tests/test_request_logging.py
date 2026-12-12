import json
import logging

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from shared.request_logging import SafeRequestLoggingMiddleware


def _access_records(caplog):
    return [
        json.loads(entry.getMessage())
        for entry in caplog.records
        if entry.name == "chain2wire.access"
    ]


def test_request_id_and_structured_log_use_route_template_and_omit_sensitive_input(caplog):
    app = FastAPI()
    app.add_middleware(SafeRequestLoggingMiddleware)

    @app.get("/records/{record_id}")
    def get_record(record_id: str, request: Request):
        return {
            "record_id": record_id,
            "request_id": request.state.request_id,
        }

    caplog.set_level(logging.INFO, logger="chain2wire.access")
    with TestClient(app) as client:
        client.cookies.set("session", "cookie-secret-marker")
        response = client.get(
            "/records/private-record-marker?api_key=query-secret-marker",
            headers={
                "authorization": "Bearer header-secret-marker",
                "x-request-id": "caller-controlled-request-id",
                "x-forwarded-for": "192.0.2.99",
            },
        )

    assert response.status_code == 200
    request_id = response.headers["x-request-id"]
    assert len(request_id) == 32
    assert request_id != "caller-controlled-request-id"
    assert response.json()["request_id"] == request_id

    records = _access_records(caplog)
    assert len(records) == 1
    record = records[0]
    assert record == {
        "event": "http_request",
        "request_id": request_id,
        "method": "GET",
        "route": "/records/{record_id}",
        "status": 200,
        "duration_ms": record["duration_ms"],
    }
    assert isinstance(record["duration_ms"], (int, float))
    assert record["duration_ms"] >= 0

    serialized = caplog.text
    for secret in (
        "private-record-marker",
        "query-secret-marker",
        "header-secret-marker",
        "192.0.2.99",
        "cookie-secret-marker",
        "caller-controlled-request-id",
    ):
        assert secret not in serialized


def test_request_log_uses_exception_type_without_exception_message(caplog):
    app = FastAPI()
    app.add_middleware(SafeRequestLoggingMiddleware)

    @app.get("/failure/{item_id}")
    def fail(item_id: str):
        raise RuntimeError("sensitive-exception-message-marker")

    caplog.set_level(logging.INFO, logger="chain2wire.access")
    with TestClient(app) as client:
        response = client.get("/failure/secret-item-marker")

    assert response.status_code == 500
    request_id = response.headers["x-request-id"]
    assert len(request_id) == 32
    assert response.json() == {"detail": "Internal Server Error"}
    records = _access_records(caplog)
    assert len(records) == 1
    assert records[0]["route"] == "/failure/{item_id}"
    assert records[0]["exception_type"] == "RuntimeError"
    assert records[0]["status"] == 500
    assert records[0]["request_id"] == request_id
    assert "sensitive-exception-message-marker" not in caplog.text
    assert "secret-item-marker" not in caplog.text


def test_streaming_exception_closes_body_without_leaking_exception(caplog):
    from starlette.responses import StreamingResponse

    app = FastAPI()
    app.add_middleware(SafeRequestLoggingMiddleware)

    async def stream():
        yield b"partial-safe-response"
        raise RuntimeError("sensitive-stream-error-marker")

    @app.get("/stream/{stream_id}")
    def streaming(stream_id: str):
        return StreamingResponse(stream())

    caplog.set_level(logging.INFO, logger="chain2wire.access")
    with TestClient(app) as client:
        response = client.get("/stream/secret-stream-id")

    assert response.status_code == 200
    request_id = response.headers["x-request-id"]
    assert len(request_id) == 32
    assert response.content == b"partial-safe-response"
    records = _access_records(caplog)
    assert len(records) == 1
    assert records[0]["route"] == "/stream/{stream_id}"
    assert records[0]["exception_type"] == "RuntimeError"
    assert records[0]["status"] == 200
    assert records[0]["request_id"] == request_id
    assert records[0]["response_truncated"] is True
    assert "sensitive-stream-error-marker" not in caplog.text
    assert "secret-stream-id" not in caplog.text


def test_unmatched_route_logs_constant_without_raw_path(caplog):
    app = FastAPI()
    app.add_middleware(SafeRequestLoggingMiddleware)

    caplog.set_level(logging.INFO, logger="chain2wire.access")
    with TestClient(app) as client:
        response = client.get("/missing/secret-path-marker?token=secret-query-marker")

    assert response.status_code == 404
    assert len(response.headers["x-request-id"]) == 32
    records = _access_records(caplog)
    assert len(records) == 1
    assert records[0]["route"] == "unmatched"
    assert records[0]["status"] == 404
    assert "secret-path-marker" not in caplog.text
    assert "secret-query-marker" not in caplog.text


def test_soc_and_ingestion_app_factories_return_request_ids(tmp_path):
    from services.ingestion.main import create_app as create_ingestion_app
    from services.soc.main import create_app as create_soc_app
    from services.soc.store import SQLiteSocStore

    soc_app = create_soc_app(store=SQLiteSocStore())
    ingestion_app = create_ingestion_app(tmp_path / "events.sqlite3")

    with TestClient(soc_app) as soc_client:
        soc_response = soc_client.get("/healthz")
    with TestClient(ingestion_app) as ingestion_client:
        ingestion_response = ingestion_client.get("/healthz")

    for response in (soc_response, ingestion_response):
        assert response.status_code == 200
        assert len(response.headers["x-request-id"]) == 32

def test_documented_and_deployed_uvicorn_launches_disable_raw_access_logging():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    launch_files = (
        "Makefile",
        "README.md",
        "docker-compose.yml",
        "render.yaml",
        "services/ingestion/Dockerfile",
        ".github/workflows/ci.yml",
    )
    for relative in launch_files:
        content = (root / relative).read_text(encoding="utf-8")
        for line in content.splitlines():
            if "uvicorn services.ingestion.main:app" in line or "uvicorn services.soc.main:app" in line:
                assert "--no-access-log" in line, (
                    f"raw Uvicorn access logging enabled in {relative}: {line}"
                )


def test_dashboard_proxies_replace_client_request_id_and_forward_backend_id():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for relative in ("dashboard/lib/proxy.ts", "dashboard/lib/proxy-ingestion.ts"):
        source = (root / relative).read_text(encoding="utf-8")
        assert 'headers.delete("x-request-id")' in source
        assert 'responseHeaders.set("x-request-id", upstreamRequestId)' in source
        assert '/^[0-9a-f]{32}$/i.test(upstreamRequestId)' in source

def test_middleware_disables_uvicorn_raw_access_logger_at_app_construction():
    access_logger = logging.getLogger("uvicorn.access")
    previously_disabled = access_logger.disabled
    try:
        access_logger.disabled = False
        app = FastAPI()
        # Starlette builds middleware lazily when the ASGI stack is created.
        # Instantiate the middleware directly to exercise its constructor.
        SafeRequestLoggingMiddleware(app)
        assert access_logger.disabled is True
    finally:
        access_logger.disabled = previously_disabled
