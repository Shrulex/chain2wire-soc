"""Privacy-safe request correlation and structured access logging.

Only a generated request ID, HTTP method, route template, response status,
duration and exception class are logged. Raw paths, query parameters, headers,
client addresses and bodies are deliberately excluded.
"""
from __future__ import annotations

import json
import logging
import time
import traceback
import uuid
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send


class SafeRequestLoggingMiddleware:
    """Add an opaque request ID and emit a structured, redacted access record."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        # Render services can have dashboard-level start-command overrides
        # that do not follow render.yaml. Disable Uvicorn's raw request-line
        # logger in-process as well as using --no-access-log in our launch
        # configurations, so raw URLs/query strings never bypass redaction.
        logging.getLogger("uvicorn.access").disabled = True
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
        exception_location: str | None = None
        response_started = False
        response_completed = False
        response_truncated = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code, response_started, response_completed
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                response_started = True
                headers = [
                    (key, value)
                    for key, value in message.get("headers", [])
                    if key.lower() != b"x-request-id"
                ]
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            elif message["type"] == "http.response.body" and not message.get("more_body", False):
                await send(message)
                response_completed = True
                return
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception as exc:
            # Exception messages often include user-controlled input. Never
            # send them to clients or re-raise them into Uvicorn's error logger.
            # Before headers are sent, return a generic 500 with the request ID.
            # For an already-started stream, the status cannot be changed; close
            # the stream cleanly and mark the access record as truncated.
            exception_type = type(exc).__name__
            # Record only the innermost application module and line. Exception
            # messages, stack locals, source snippets, request data and absolute
            # filesystem paths are intentionally excluded from access logs.
            for frame, line_number in traceback.walk_tb(exc.__traceback__):
                module_name = frame.f_globals.get("__name__")
                if isinstance(module_name, str) and module_name.startswith(
                    ("services.", "shared.", "eval.", "tests.")
                ):
                    exception_location = f"{module_name}:{line_number}"
            if not response_started:
                body = b'{"detail":"Internal Server Error"}'
                await send_with_request_id({
                    "type": "http.response.start",
                    "status": 500,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                })
                await send_with_request_id({
                    "type": "http.response.body",
                    "body": body,
                    "more_body": False,
                })
            elif not response_completed:
                response_truncated = True
                await send_with_request_id({
                    "type": "http.response.body",
                    "body": b"",
                    "more_body": False,
                })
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
            if exception_location is not None:
                record["exception_location"] = exception_location
            if response_truncated:
                record["response_truncated"] = True

            self.logger.info(json.dumps(record, sort_keys=True, separators=(",", ":")))
