"""Bounded-cardinality Prometheus metrics for Chain2Wire services."""
from __future__ import annotations

import hmac
import os
import stat
import time
from pathlib import Path
from typing import Any, Callable

from fastapi import FastAPI, Header, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Gauge, Histogram, generate_latest


class ServiceMetrics:
    """Per-app registry: no global collectors and no unbounded event identifiers."""

    def __init__(self, service: str, *, include_outbox: bool = True) -> None:
        self.registry = CollectorRegistry(auto_describe=True)
        self.service = service
        self.http_requests = Counter(
            "chain2wire_http_requests_total",
            "HTTP requests served by the API.",
            ("service", "method", "route", "status"),
            registry=self.registry,
        )
        self.http_duration = Histogram(
            "chain2wire_http_request_duration_seconds",
            "HTTP request duration in seconds.",
            ("service", "method", "route"),
            buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
            registry=self.registry,
        )
        self.telemetry_events = Counter(
            "chain2wire_telemetry_events_total",
            "Normalized telemetry rows accepted or rejected by the ingestion service.",
            ("source_format", "outcome"),
            registry=self.registry,
        )
        self.soc_records = Counter(
            "chain2wire_soc_records_total",
            "Typed SOC records inserted, duplicated, or rejected by the SOC API.",
            ("record_type", "outcome"),
            registry=self.registry,
        )
        self.outbox_pending = (
            Gauge(
                "chain2wire_outbox_pending",
                "Current number of unpublished ingestion outbox rows.",
                registry=self.registry,
            )
            if include_outbox
            else None
        )
        self.live_worker_ready = Gauge(
            "chain2wire_live_worker_ready",
            "Whether the LIVE worker heartbeat is within its configured stale threshold (1 ready, 0 not ready).",
            registry=self.registry,
        )

    def record_telemetry(self, source_format: str, outcome: str, count: int = 1) -> None:
        if count > 0:
            self.telemetry_events.labels(source_format, outcome).inc(count)

    def record_soc_record(self, record_type: str, outcome: str) -> None:
        self.soc_records.labels(record_type, outcome).inc()

    def set_outbox_pending(self, count: int) -> None:
        if self.outbox_pending is not None:
            self.outbox_pending.set(max(0, count))

    def set_live_worker_ready(self, ready: bool) -> None:
        self.live_worker_ready.set(1 if ready else 0)


def _enabled(default: bool) -> bool:
    value = os.getenv("METRICS_ENABLED")
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _metrics_token() -> str:
    """Read a bounded metrics credential through one verified file descriptor.

    A configured file is authoritative. The descriptor is opened without
    following symlinks where supported, checked with fstat, and then read from
    that same inode to avoid pathname replacement between validation and use.
    """
    configured_file = os.getenv("METRICS_AUTH_TOKEN_FILE", "").strip()
    if configured_file:
        descriptor: int | None = None
        try:
            flags = os.O_RDONLY
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            elif Path(configured_file).is_symlink():
                raise PermissionError("metrics credential must not be a symbolic link")
            if hasattr(os, "O_NONBLOCK"):
                flags |= os.O_NONBLOCK
            descriptor = os.open(configured_file, flags)
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                raise PermissionError("metrics credential must be a regular file")
            if metadata.st_size < 1 or metadata.st_size > 4096:
                raise ValueError("metrics credential file size is invalid")
            if os.name == "posix":
                permissions = stat.S_IMODE(metadata.st_mode)
                owner_only = permissions == 0o600
                group_read_only = permissions == 0o640
                if group_read_only:
                    configured_gid = os.getenv("METRICS_AUTH_TOKEN_GID", "").strip()
                    if not configured_gid.isdecimal() or metadata.st_gid != int(configured_gid):
                        raise PermissionError(
                            "metrics credential group does not match METRICS_AUTH_TOKEN_GID"
                        )
                if not (owner_only or group_read_only):
                    raise PermissionError(
                        "metrics credential must be 0600 or 0640 with the configured private group"
                    )
            with os.fdopen(descriptor, "rb") as handle:
                descriptor = None
                contents = handle.read(4097)
            if len(contents) > 4096:
                raise ValueError("metrics credential file exceeds 4096 bytes")
            token = contents.decode("utf-8").strip()
        except (OSError, UnicodeError, ValueError) as exc:
            raise RuntimeError("metrics credential file is unavailable or insecure") from exc
        finally:
            if descriptor is not None:
                os.close(descriptor)
        if not token:
            raise RuntimeError("metrics credential file is empty")
        return token
    return os.getenv("METRICS_AUTH_TOKEN", "").strip()


def install_http_metrics(
    app: FastAPI,
    *,
    service: str,
    default_enabled: bool = True,
    include_outbox: bool = True,
) -> ServiceMetrics:
    """Install an opt-in /metrics route and safe HTTP instrumentation.

    The endpoint requires METRICS_AUTH_TOKEN for remote access. Without a
    token it is limited to loopback and in-process test clients. Only route
    templates, methods and status codes become labels; URL paths, IDs, IPs,
    query strings and payloads are never recorded.
    """
    metrics = ServiceMetrics(service, include_outbox=include_outbox)
    app.state.metrics = metrics
    if not _enabled(default_enabled):
        return metrics

    @app.middleware("http")
    async def observe_http(request: Request, call_next: Callable[..., Any]) -> Response:
        if request.url.path == "/metrics":
            return await call_next(request)
        started = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = int(response.status_code)
            return response
        finally:
            route = request.scope.get("route")
            route_template = getattr(route, "path", "unmatched")
            method = request.method if request.method in {
                "GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"
            } else "OTHER"
            elapsed = max(0.0, time.perf_counter() - started)
            metrics.http_requests.labels(
                service, method, route_template, str(status)
            ).inc()
            metrics.http_duration.labels(service, method, route_template).observe(elapsed)

    @app.get("/metrics", include_in_schema=False)
    def scrape_metrics(
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> Response:
        try:
            token = _metrics_token()
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail="metrics authentication is unavailable") from exc
        if token:
            supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
            if (
                not authorization
                or not authorization.startswith("Bearer ")
                or not hmac.compare_digest(supplied, token)
            ):
                raise HTTPException(status_code=401, detail="valid metrics bearer token required")
        else:
            peer = request.client.host if request.client else ""
            if peer not in {"127.0.0.1", "::1", "testclient"}:
                raise HTTPException(
                    status_code=503,
                    detail="remote metrics scraping is disabled until METRICS_AUTH_TOKEN is configured",
                )
        return Response(
            content=generate_latest(metrics.registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )

    return metrics
