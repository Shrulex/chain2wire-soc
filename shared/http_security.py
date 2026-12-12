"""Small, bounded per-process rate limiting for mutating HTTP requests.

The limiter keys only on the direct ASGI peer address. It deliberately does not
trust X-Forwarded-For or other caller-controlled forwarding headers. The state
is process-local; deployments with multiple workers/replicas need an upstream
shared limiter or gateway policy for a global quota.
"""
from __future__ import annotations

import json
import math
import os
import threading
import time
from collections import OrderedDict
from typing import Callable

from starlette.types import ASGIApp, Message, Receive, Scope, Send


MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


class WriteRateLimiter:
    """Thread-safe token bucket with bounded client state and idle eviction."""

    def __init__(
        self,
        *,
        requests_per_minute: int = 120,
        burst: int = 30,
        max_clients: int = 4096,
        idle_ttl_seconds: float = 300.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if requests_per_minute < 1:
            raise ValueError("requests_per_minute must be at least 1")
        if burst < 1:
            raise ValueError("burst must be at least 1")
        if max_clients < 1:
            raise ValueError("max_clients must be at least 1")
        if idle_ttl_seconds <= 0:
            raise ValueError("idle_ttl_seconds must be positive")

        self.requests_per_minute = requests_per_minute
        self.capacity = float(burst)
        self.refill_per_second = requests_per_minute / 60.0
        self.max_clients = max_clients
        self.idle_ttl_seconds = idle_ttl_seconds
        self._clock = clock
        self._buckets: OrderedDict[str, tuple[float, float]] = OrderedDict()
        self._lock = threading.Lock()

    def consume(self, client_key: str) -> tuple[bool, int, int]:
        """Consume one token; return (allowed, retry_after_seconds, remaining)."""
        now = self._clock()
        key = client_key[:256] or "unknown"

        with self._lock:
            tokens, previous = self._buckets.get(key, (self.capacity, now))
            elapsed = max(0.0, now - previous)
            tokens = min(self.capacity, tokens + elapsed * self.refill_per_second)

            if tokens >= 1.0:
                tokens -= 1.0
                allowed = True
                retry_after = 0
            else:
                allowed = False
                retry_after = max(
                    1,
                    math.ceil((1.0 - tokens) / self.refill_per_second),
                )

            self._buckets[key] = (tokens, now)
            self._buckets.move_to_end(key)

            # Least-recently-used order also tracks last access time.
            while self._buckets:
                oldest_key, (_oldest_tokens, oldest_seen) = next(iter(self._buckets.items()))
                if now - oldest_seen <= self.idle_ttl_seconds:
                    break
                self._buckets.popitem(last=False)

            while len(self._buckets) > self.max_clients:
                self._buckets.popitem(last=False)

            return allowed, retry_after, max(0, int(tokens))


def _positive_int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a positive integer") from exc
    if value < 1 or value > 100_000:
        raise ValueError(f"{name} must be between 1 and 100000")
    return value


class WriteRateLimitMiddleware:
    """Apply a bounded token-bucket limit to HTTP mutation methods."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        requests_per_minute: int | None = None,
        burst: int | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.app = app
        rpm = (
            requests_per_minute
            if requests_per_minute is not None
            else _positive_int_env("CHAIN2WIRE_API_WRITE_RPM", 120)
        )
        resolved_burst = (
            burst
            if burst is not None
            else _positive_int_env("CHAIN2WIRE_API_WRITE_BURST", min(rpm, 30))
        )
        self.limiter = WriteRateLimiter(
            requests_per_minute=rpm,
            burst=resolved_burst,
            clock=clock or time.monotonic,
        )
        self.requests_per_minute = rpm

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope.get("type") != "http" or str(scope.get("method", "")).upper() not in MUTATING_METHODS:
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        # Only use the direct socket peer. Never allow spoofed forwarding headers
        # to create fresh buckets and bypass the limiter.
        client_key = str(client[0]) if client and client[0] else "unknown"
        allowed, retry_after, remaining = self.limiter.consume(client_key)
        if allowed:
            await self.app(scope, receive, send)
            return

        payload = json.dumps({
            "detail": "write request rate limit exceeded",
            "retry_after_seconds": retry_after,
        }, separators=(",", ":")).encode("utf-8")
        headers = [
            (b"content-type", b"application/json"),
            (b"cache-control", b"no-store"),
            (b"retry-after", str(retry_after).encode("ascii")),
            (b"x-ratelimit-limit", str(self.requests_per_minute).encode("ascii")),
            (b"x-ratelimit-remaining", str(remaining).encode("ascii")),
        ]
        await send({"type": "http.response.start", "status": 429, "headers": headers})
        await send({"type": "http.response.body", "body": payload})
