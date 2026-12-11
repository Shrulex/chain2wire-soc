"""Privacy-safe request correlation and structured access logging.

Only a generated request ID, HTTP method, route template, response status,
duration and exception class are logged. Raw paths, query parameters, headers,
client addresses and bodies are deliberately excluded.
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send


class SafeRequestLoggingMiddleware:
    """Add an opaque request ID and emit a structured, redacted access record."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.logger = logging.getLogger("chain2wire.access")
        self.logger.setLevel(logging.INFO)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid.uuid4().hex
        state: Any = scope.setdefault("state", {})
        if isinstance(state, dict):
            state["request_id"] = request_id

        started = time.perf_counter()
        status_code = 500
        exception_type: str | None = None

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                headers = [
                    (key, value)
                    for key, value in message.get("headers", [])
                    if key.lower() != b"x-request-id"
                ]
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception as exc:
            # Exception messages often include user-controlled input. Log only
            # the class name and re-raise so the framework keeps its normal
            # error handling semantics.
            exception_type = type(exc).__name__
            raise
        finally:
            route = scope.get("route")
            route_template = getattr(route, "path", None)
            if not isinstance(route_template, str) or not route_template.startswith("/"):
                route_template = "unmatched"

            record: dict[str, Any] = {
                "event": "http_request",
                "request_id": request_id,
                "method": str(scope.get("method", "UNKNOWN")).upper(),
                "route": route_template,
                "status": status_code,
                "duration_ms": round(max(0.0, time.perf_counter() - started) * 1000.0, 2),
            }
            if exception_type is not None:
                record["exception_type"] = exception_type

            self.logger.info(json.dumps(record, sort_keys=True, separators=(",", ":")))
