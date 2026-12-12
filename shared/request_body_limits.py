"""Bounded HTTP request-body sizes for SOC and ingestion APIs.

The limiter checks Content-Length before FastAPI parsing and also counts the
actual ASGI body stream, so chunked requests cannot bypass the cap. Route
specific caps preserve the existing larger telemetry and SBOM upload contracts.
"""
from __future__ import annotations

import json
from typing import Mapping

from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send


BODY_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
MAX_CONFIGURED_BODY_BYTES = 256 * 1024 * 1024


def _validate_limit(value: int, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{label} must be an integer number of bytes")
    if value < 1 or value > MAX_CONFIGURED_BODY_BYTES:
        raise ValueError(
            f"{label} must be between 1 and {MAX_CONFIGURED_BODY_BYTES} bytes"
        )
    return value


class RequestBodyLimitMiddleware:
    """Reject oversized request bodies before JSON/XML/YAML parsing or storage."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        max_body_bytes: int = 1024 * 1024,
        path_limits: Mapping[str, int] | None = None,
    ) -> None:
        self.app = app
        self.max_body_bytes = _validate_limit(max_body_bytes, "max_body_bytes")
        configured = dict(path_limits or {})
        for path, value in configured.items():
            if not isinstance(path, str) or not path.startswith("/"):
                raise ValueError("path limit keys must be absolute URL paths")
            _validate_limit(value, f"path_limits[{path!r}]")
        self.path_limits = configured

    @staticmethod
    async def _reject(
        send: Send,
        *,
        status_code: int,
        detail: str,
    ) -> None:
        body = json.dumps({"detail": detail}, separators=(",", ":")).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": status_code,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
            ],
        })
        await send({
            "type": "http.response.body",
            "body": body,
            "more_body": False,
        })

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if (
            scope.get("type") != "http"
            or str(scope.get("method", "")).upper() not in BODY_METHODS
        ):
            await self.app(scope, receive, send)
            return

        path = scope.get("path")
        normalized_path = path.rstrip("/") or "/" if isinstance(path, str) else ""
        limit = self.path_limits.get(normalized_path, self.max_body_bytes)
        content_lengths = [
            value for name, value in scope.get("headers", [])
            if name.lower() == b"content-length"
        ]
        if len(content_lengths) > 1:
            await self._reject(
                send,
                status_code=400,
                detail="multiple Content-Length headers are not accepted",
            )
            return
        if content_lengths:
            raw_length = content_lengths[0]
            if not raw_length or not raw_length.isdigit():
                await self._reject(
                    send,
                    status_code=400,
                    detail="invalid Content-Length header",
                )
                return
            # Avoid converting attacker-controlled, arbitrarily long decimal
            # strings to Python integers. Leading zeros are harmless; excess
            # significant digits are already larger than every configured cap.
            significant_length = raw_length.lstrip(b"0") or b"0"
            if len(significant_length) > len(str(limit)):
                declared_length = limit + 1
            else:
                declared_length = int(significant_length)
            if declared_length > limit:
                await self._reject(
                    send,
                    status_code=413,
                    detail=f"request body exceeds the {limit}-byte limit",
                )
                return

        received_bytes = 0

        async def limited_receive() -> Message:
            nonlocal received_bytes
            message = await receive()
            if message.get("type") == "http.request":
                received_bytes += len(message.get("body", b""))
                if received_bytes > limit:
                    # Raised while FastAPI consumes the ASGI body. Starlette's
                    # inner ExceptionMiddleware turns this into a clean 413.
                    raise HTTPException(
                        status_code=413,
                        detail=f"request body exceeds the {limit}-byte limit",
                    )
            return message

        await self.app(scope, limited_receive, send)
