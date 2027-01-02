"""Dedicated LIVE telemetry and alert ingestion API.

This app is never used for DEMO data. It requires independent scoped bearer
credentials, durable PostgreSQL, S3-compatible object storage and Kafka.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from contextlib import asynccontextmanager
from typing import Any, Callable, Literal

from fastapi import FastAPI, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictBool, ValidationError, field_validator
from starlette.concurrency import run_in_threadpool

from services.ingestion.normalization import ParseError, TelemetryInputError, normalize_batch
from services.ingestion.zeek_adapter import parse_zeek_conn_batch
from services.live.kafka_io import LiveKafkaPublisher
from services.live.object_store import S3ObjectStore
from services.live.postgres import PostgresLiveRepository
from services.live.settings import LiveSettings
from services.live.tta_quarantine import PostgresTtaQuarantine, TtaAuthorizationError, TtaCandidateConflict, TtaStaleModelVersion
from shared.jwt_rbac import JwtAuthError, JwtAuthorizationError, verify_authorization_header
from services.observability import install_http_metrics
from shared.request_body_limits import RequestBodyLimitMiddleware
from shared.request_logging import SafeRequestLoggingMiddleware
from services.soc.models import RecordInput, parse_soc_record


class LiveRateLimitExceeded(Exception):
    """A LIVE API request exceeded its configured rate limit."""


class SoarPlanInput(BaseModel):
    playbook_id: str = Field(min_length=3, max_length=64)
    incident_id: str = Field(min_length=1, max_length=128)
    targets: list[str] = Field(min_length=1, max_length=10)


class CaseUpdateInput(BaseModel):
    case_status: Literal[
        "ACKNOWLEDGED", "INVESTIGATING", "ESCALATED", "RESOLVED", "CLOSED"
    ] | None = None
    assigned_to: str | None = Field(default=None, min_length=1, max_length=256)


class TokenRevocationInput(BaseModel):
    jti: str = Field(min_length=1, max_length=128)
    reason: str = Field(default="", max_length=256)


class TtaCandidateInput(BaseModel):
    source_event_id: str = Field(min_length=1, max_length=512)
    drift_event_id: str = Field(min_length=1, max_length=512)
    feature_names: list[str] = Field(min_length=1, max_length=512)
    features: list[float] = Field(min_length=1, max_length=512)
    anomaly_score: float = Field(ge=0.0, le=1.0)

    @field_validator("features", mode="before")
    @classmethod
    def candidate_features_reject_booleans(cls, value: Any) -> Any:
        if isinstance(value, list) and any(isinstance(item, bool) for item in value):
            raise ValueError("feature values must be numeric, not boolean")
        return value

    @field_validator("anomaly_score", mode="before")
    @classmethod
    def anomaly_score_reject_boolean(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("anomaly_score must be numeric, not boolean")
        return value


class TtaReviewInput(BaseModel):
    benign_confirmed: StrictBool
    review_reason: str = Field(min_length=10, max_length=1000)
    expected_model_version: int = Field(ge=0)


class TtaRollbackInput(BaseModel):
    expected_model_version: int = Field(ge=0)


class TtaTransformInput(BaseModel):
    feature_names: list[str] = Field(min_length=1, max_length=512)
    features: list[float] = Field(min_length=1, max_length=512)

    @field_validator("features", mode="before")
    @classmethod
    def transform_features_reject_booleans(cls, value: Any) -> Any:
        if isinstance(value, list) and any(isinstance(item, bool) for item in value):
            raise ValueError("feature values must be numeric, not boolean")
        return value


def _token_fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_app(
    settings: LiveSettings | None = None,
    *,
    repository: Any | None = None,
    object_store: Any | None = None,
    publisher: Any | None = None,
    rate_clock: Callable[[], float] = time.time,
) -> FastAPI:
    config = settings or LiveSettings.from_env()
    injected = repository is not None and object_store is not None and publisher is not None

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        if not injected:
            config.validate()
        app_repository = repository or PostgresLiveRepository(config.database_url)
        app_objects = object_store or S3ObjectStore(config)
        app_publisher = publisher or LiveKafkaPublisher(config)
        app_repository.check()
        app_objects.check()
        application.state.live_repository = app_repository
        initial_mean_raw = os.getenv("LIVE_TTA_INITIAL_MEAN", "").strip()
        if initial_mean_raw:
            if auth_mode != "jwt":
                raise RuntimeError("LIVE TTA requires SOC_AUTH_MODE=jwt")
            if not hasattr(app_repository, "pool"):
                raise RuntimeError("LIVE TTA requires the PostgreSQL repository connection pool")
            try:
                initial_mean = json.loads(initial_mean_raw)
            except json.JSONDecodeError as exc:
                raise RuntimeError("LIVE_TTA_INITIAL_MEAN must be a JSON numeric array") from exc
            if not isinstance(initial_mean, list) or not initial_mean:
                raise RuntimeError("LIVE_TTA_INITIAL_MEAN must be a non-empty JSON numeric array")
            feature_names_raw = os.getenv("LIVE_TTA_FEATURE_NAMES", "").strip()
            if not feature_names_raw:
                raise RuntimeError("LIVE_TTA_FEATURE_NAMES is required whenever LIVE_TTA_INITIAL_MEAN is set")
            try:
                feature_names = json.loads(feature_names_raw)
            except json.JSONDecodeError as exc:
                raise RuntimeError("LIVE_TTA_FEATURE_NAMES must be a JSON string array") from exc
            if not isinstance(feature_names, list) or not feature_names or any(not isinstance(name, str) or not name.strip() for name in feature_names):
                raise RuntimeError("LIVE_TTA_FEATURE_NAMES must be a non-empty JSON string array")
            tta = PostgresTtaQuarantine(
                app_repository.pool,
                model_id=os.getenv("LIVE_TTA_MODEL_ID", "wire-live-v1").strip(),
                initial_mean=initial_mean,
                feature_names=feature_names,
                learning_rate=float(os.getenv("LIVE_TTA_LEARNING_RATE", "0.02")),
                anomaly_score_threshold=float(os.getenv("LIVE_TTA_ANOMALY_THRESHOLD", "0.15")),
                max_pending=int(os.getenv("LIVE_TTA_MAX_PENDING", "256")),
                max_updates=int(os.getenv("LIVE_TTA_MAX_UPDATES", "100")),
            )
            tta.initialize()
            application.state.live_tta_quarantine = tta
        application.state.live_object_store = app_objects
        application.state.live_publisher = app_publisher
        try:
            yield
        finally:
            if hasattr(app_repository, "close"):
                app_repository.close()
            if hasattr(app_publisher, "close"):
                app_publisher.close()

    app = FastAPI(
        title="Chain2Wire LIVE Ingestion API",
        version="1.0.0",
        description=(
            "Isolated LIVE-only telemetry and alert ingestion. This API never reads "
            "or writes the synthetic DEMO store."
        ),
        lifespan=lifespan,
    )
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_bytes=config.max_event_bytes,
        path_limits={"/v1/telemetry": config.max_event_bytes, "/v1/alerts": 1024 * 1024},
    )
    app.add_middleware(SafeRequestLoggingMiddleware)
    metrics = install_http_metrics(app, service="live-ingestion", default_enabled=True)

    def state(request: Request) -> tuple[Any, Any, Any]:
        try:
            return (
                request.app.state.live_repository,
                request.app.state.live_object_store,
                request.app.state.live_publisher,
            )
        except AttributeError as exc:
            raise HTTPException(status_code=503, detail="LIVE dependencies are not ready") from exc

    auth_mode = os.getenv("SOC_AUTH_MODE", "static").strip().lower()
    if auth_mode not in {"static", "jwt"}:
        raise RuntimeError("SOC_AUTH_MODE must be static or jwt")
    if not injected and config.mode == "LIVE" and os.getenv("SOC_AUTH_MODE", "").strip().lower() != "jwt":
        raise RuntimeError("production LIVE API requires SOC_AUTH_MODE=jwt; static shared bearer tokens are local-lab compatibility only")

    def ensure_not_revoked(repo: Any, principal: Any) -> None:
        """Fail closed if persistent LIVE revocation state cannot be checked."""
        try:
            revoked = repo.is_token_revoked(principal.token_id)
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="LIVE token revocation state is unavailable; request denied",
            ) from exc
        if revoked:
            raise HTTPException(status_code=401, detail="JWT has been revoked")

    def authenticate(authorization: str | None, scope: str, request: Request) -> str:
        if auth_mode == "jwt":
            # Admin is explicitly additive across LIVE API scopes.
            allowed_roles = {
                "telemetry:write": ("Admin", "Ingestor"),
                "alert:write": ("Admin", "Ingestor", "Analyst"),
                "context:write": ("Admin", "Ingestor", "Analyst"),
                "drift:write": ("Admin", "Ingestor"),
                "live:read": ("Admin", "Read-Only", "Ingestor", "Analyst"),
            }[scope]
            try:
                principal = verify_authorization_header(
                    authorization,
                    tenant_id="LIVE",
                    allowed_roles=allowed_roles,
                )
            except JwtAuthorizationError as exc:
                raise HTTPException(status_code=403, detail=str(exc)) from exc
            except JwtAuthError as exc:
                raise HTTPException(status_code=401, detail=str(exc)) from exc
            repo, _objects, _publisher = state(request)
            ensure_not_revoked(repo, principal)
            return hashlib.sha256(principal.token_id.encode("utf-8")).hexdigest()

        tokens = {
            "telemetry:write": config.ingest_token,
            "alert:write": config.alert_token,
            "context:write": config.alert_token,
            "drift:write": config.alert_token,
            "live:read": config.read_token,
        }
        expected = tokens[scope]
        if not expected:
            raise HTTPException(status_code=503, detail=f"{scope} is not configured")
        supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
        if not authorization or not authorization.startswith("Bearer ") or not hmac.compare_digest(supplied, expected):
            raise HTTPException(status_code=401, detail=f"valid {scope} credential required")
        return _token_fingerprint(expected)

    def rate_limit(repo: Any, scope: str, fingerprint: str, requests_per_minute: int) -> None:
        window = int(rate_clock() // 60)
        count = repo.consume_rate_limit(
            hashlib.sha256(f"{scope}:{fingerprint}".encode("utf-8")).hexdigest(),
            window_start=window,
            limit=requests_per_minute,
        )
        if count > requests_per_minute:
            raise LiveRateLimitExceeded()

    @app.exception_handler(LiveRateLimitExceeded)
    async def rate_limit_handler(_request: Request, _exc: LiveRateLimitExceeded) -> Response:
        return Response(
            content=json.dumps({"detail": "LIVE scoped write quota exceeded"}),
            status_code=429,
            media_type="application/json",
            headers={"Retry-After": "60"},
        )

    @app.get("/healthz")
    def health(request: Request) -> dict[str, Any]:
        repo, objects, _publisher = state(request)
        ready = bool(repo.check() and objects.check())
        summary = repo.overview()
        worker = summary["worker"]
        last_seen = worker["last_seen"]
        worker_ready = False
        if last_seen:
            from datetime import datetime, timezone
            worker_ready = (datetime.now(timezone.utc) - datetime.fromisoformat(last_seen)).total_seconds() <= config.worker_stale_seconds
        metrics.set_live_worker_ready(worker_ready)
        metrics.set_outbox_pending(0)
        return {
            "status": "ok" if ready and worker_ready else "degraded",
            "service": "chain2wire-live-api",
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "database_ready": ready,
            "worker_ready": worker_ready,
            "demo_store_connected": False,
        }

    @app.get("/v1/overview")
    def overview(request: Request, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        authenticate(authorization, "live:read", request)
        repo, _objects, _publisher = state(request)
        return repo.overview()

    def _process_telemetry_upload(
        request: Request,
        body: bytes,
        x_source_format: str,
        x_source_name: str,
        x_scenario_id: str | None,
        authorization: str | None,
    ) -> tuple[int, dict[str, Any]]:
        """Run blocking LIVE dependencies outside the ASGI event loop."""
        fingerprint = authenticate(authorization, "telemetry:write", request)
        repo, objects, bus = state(request)
        rate_limit(repo, "telemetry:write", fingerprint, config.telemetry_rpm)

        record_type = "security_telemetry"
        try:
            parsed_zeek = parse_zeek_conn_batch(
                body,
                file_format=x_source_format,
                source_name=x_source_name,
                scenario_id=x_scenario_id,
            )
        except TelemetryInputError as zeek_error:
            if x_source_format.strip().lower() in {"zeek-jsonl", "zeek-tsv"}:
                raise HTTPException(status_code=422, detail=str(zeek_error)) from zeek_error
            try:
                parsed = normalize_batch(
                    body,
                    file_format=x_source_format,
                    source_name=x_source_name,
                    scenario_id=x_scenario_id,
                )
            except TelemetryInputError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
            if parsed.detected_format in {"zeek-jsonl", "zeek-tsv"}:
                raise HTTPException(
                    status_code=422,
                    detail="Zeek input was detected but failed typed connection-event parsing",
                ) from zeek_error
            events = parsed.events
            errors = parsed.errors
            detected_format = parsed.detected_format
            records_seen = parsed.records_seen
        else:
            events = parsed_zeek.events
            errors = parsed_zeek.errors
            detected_format = parsed_zeek.detected_format
            records_seen = parsed_zeek.records_seen
            record_type = "zeek_connection"

        raw = objects.put_raw(
            body,
            content_type=request.headers.get("content-type", "application/octet-stream"),
        )
        accepted: list[str] = []
        publish_errors: list[str] = []
        for index, event in enumerate(events):
            # File hash + row ordinal makes retries stable across API restarts.
            stable_id = f"live:{raw.sha256}:{index:05d}"
            event = event.model_copy(update={
                "event_id": stable_id,
                "evidence_refs": sorted(set(event.evidence_refs + [f"sha256:{raw.sha256}"])),
            })
            payload = event.model_dump(mode="json")
            envelope = {
                "mode": "LIVE",
                "tenant_id": "LIVE",
                "schema_version": event.schema_version,
                "record_type": record_type,
                "event_id": stable_id,
                "payload": payload,
                "raw_object": {
                    "bucket": raw.bucket,
                    "key": raw.key,
                    "sha256": raw.sha256,
                    "size_bytes": raw.size_bytes,
                },
            }
            try:
                bus.publish(stable_id, envelope)
                accepted.append(stable_id)
            except Exception as exc:
                publish_errors.append(type(exc).__name__)
                break
        metrics.record_telemetry(detected_format, "accepted", len(accepted))
        metrics.record_telemetry(detected_format, "rejected", len(errors) + len(publish_errors))
        if publish_errors:
            raise HTTPException(
                status_code=503,
                detail={
                    "message": "LIVE broker delivery was not confirmed; retry the same file for idempotent replay",
                    "accepted_event_ids": accepted,
                    "error_class": publish_errors[0],
                    "raw_sha256": raw.sha256,
                },
            )
        result = {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "raw_object": {"bucket": raw.bucket, "key": raw.key, "sha256": raw.sha256, "size_bytes": raw.size_bytes},
            "accepted": len(accepted),
            "rejected": len(errors),
            "records_seen": records_seen,
            "event_ids": accepted,
            "record_errors": [
                {"record_number": item.record_number, "reason": item.message}
                for item in errors[:100]
            ],
            "detected_format": detected_format,
            "record_type": record_type,
            "note": "LIVE records are queued for continuous worker processing; incidents are created only from explicit correlated code/flow alerts.",
        }
        return (202 if not errors else 207), result

    @app.post("/v1/telemetry")
    async def ingest_telemetry(
        request: Request,
        response: Response,
        x_source_format: str = Header(default="auto"),
        x_source_name: str = Header(default="uploaded-live-telemetry"),
        x_scenario_id: str | None = Header(default=None),
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        body = await request.body()
        if not body:
            raise HTTPException(status_code=422, detail="telemetry upload must not be empty")
        status_code, result = await run_in_threadpool(
            _process_telemetry_upload,
            request,
            body,
            x_source_format,
            x_source_name,
            x_scenario_id,
            authorization,
        )
        response.status_code = status_code
        return result

    @app.post("/v1/context")
    def ingest_context(
        record_request: RecordInput,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        """Accept strict PR/build/Zeek/drift context; drift remains non-alert evidence."""
        if record_request.record_type not in {"pull_request", "build_scenario", "zeek_connection", "flow_drift_observation"}:
            raise HTTPException(
                status_code=422,
                detail="LIVE context endpoint accepts only pull_request, build_scenario, zeek_connection or flow_drift_observation records",
            )
        scope = "drift:write" if record_request.record_type == "flow_drift_observation" else "context:write"
        fingerprint = authenticate(authorization, scope, request)
        repo, objects, bus = state(request)
        rate_limit(repo, scope, fingerprint, config.alert_rpm)
        if not isinstance(record_request.payload.get("event_id"), str) or not record_request.payload["event_id"].strip():
            raise HTTPException(
                status_code=422,
                detail="context event_id is required for idempotent LIVE retries",
            )
        try:
            record = parse_soc_record(record_request.record_type, record_request.payload)
        except (ValidationError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="context payload failed strict schema validation") from exc
        for field_name, value, maximum in (
            ("event_id", record.event_id, 512),
            ("scenario_id", record.scenario_id, 128),
        ):
            if (
                len(value) > maximum
                or any(ord(character) < 32 or ord(character) == 127 for character in value)
            ):
                raise HTTPException(
                    status_code=422,
                    detail=f"context {field_name} exceeds safe identifier bounds",
                )
        body = json.dumps(
            record.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        raw = (
            objects.put_raw(body, content_type="application/json")
            if record_request.record_type == "zeek_connection"
            else objects.put_evidence(body, content_type="application/json")
        )
        event_id = str(record.event_id)
        envelope = {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "schema_version": record.schema_version,
            "record_type": record_request.record_type,
            "event_id": event_id,
            "payload": record.model_dump(mode="json"),
            "raw_object": {
                "bucket": raw.bucket,
                "key": raw.key,
                "sha256": raw.sha256,
                "size_bytes": raw.size_bytes,
            },
        }
        try:
            bus.publish(event_id, envelope)
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail={
                    "message": "LIVE context was stored as evidence but broker delivery was not confirmed; retry the same event_id",
                    "error_class": type(exc).__name__,
                },
            ) from exc
        return {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "accepted": True,
            "record_type": record_request.record_type,
            "event_id": event_id,
            "scenario_id": record.scenario_id,
            "evidence_sha256": raw.sha256,
            "queued": True,
            "note": "Context is not a detector verdict; provenance edges require explicit shared identifiers or evidence references.",
        }

    @app.post("/v1/alerts")
    def ingest_alert(
        record_request: RecordInput,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        fingerprint = authenticate(authorization, "alert:write", request)
        repo, objects, bus = state(request)
        rate_limit(repo, "alert:write", fingerprint, config.alert_rpm)
        if record_request.record_type not in {"code_alert", "flow_alert"}:
            raise HTTPException(status_code=422, detail="LIVE alert endpoint accepts only typed code_alert or flow_alert records")
        try:
            record = parse_soc_record(record_request.record_type, record_request.payload)
        except (ValidationError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="alert payload failed strict schema validation") from exc
        body = json.dumps(record.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        raw = objects.put_evidence(body, content_type="application/json")
        envelope = {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "schema_version": record.schema_version,
            "record_type": record_request.record_type,
            "event_id": record.event_id,
            "payload": record.model_dump(mode="json"),
            "raw_object": {
                "bucket": raw.bucket,
                "key": raw.key,
                "sha256": raw.sha256,
                "size_bytes": raw.size_bytes,
            },
        }
        try:
            bus.publish(record.event_id, envelope)
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail={"message": "LIVE alert was stored as forensic evidence but broker delivery was not confirmed; retry the same event_id", "error_class": type(exc).__name__},
            ) from exc
        return {"mode": "LIVE", "tenant_id": "LIVE", "accepted": True, "event_id": record.event_id, "evidence_sha256": raw.sha256, "queued": True}

    @app.get("/v1/incidents")
    def incidents(
        request: Request,
        limit: int = 100,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        authenticate(authorization, "live:read", request)
        repo, _objects, _bus = state(request)
        return {"mode": "LIVE", "tenant_id": "LIVE", "items": repo.list_incidents(limit)}

    @app.get("/v1/incidents/{incident_id}")
    def incident_detail(
        incident_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        authenticate(authorization, "live:read", request)
        repo, _objects, _bus = state(request)
        found = repo.get_incident(incident_id)
        if not found:
            raise HTTPException(status_code=404, detail="LIVE incident not found")
        return {"mode": "LIVE", "tenant_id": "LIVE", "incident": found}

    @app.get("/v1/events")
    def events(
        request: Request,
        limit: int = 100,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        authenticate(authorization, "live:read", request)
        repo, _objects, _bus = state(request)
        return {"mode": "LIVE", "tenant_id": "LIVE", "items": repo.list_events(limit)}



    def tta_dependencies(request: Request) -> tuple[Any, PostgresTtaQuarantine]:
        repo, _objects, _publisher = state(request)
        tta = getattr(request.app.state, "live_tta_quarantine", None)
        if tta is None:
            raise HTTPException(status_code=503, detail="LIVE TTA is not configured")
        return repo, tta

    def tta_authenticate(authorization: str | None, request: Request,
                         roles: tuple[str, ...]) -> Any:
        if auth_mode != "jwt":
            raise HTTPException(status_code=503, detail="LIVE TTA requires JWT RBAC")
        try:
            principal = verify_authorization_header(
                authorization, tenant_id="LIVE", allowed_roles=roles,
            )
        except JwtAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except JwtAuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        repo, _objects, _publisher = state(request)
        ensure_not_revoked(repo, principal)
        return principal

    @app.post("/v1/tta/candidates", status_code=201)
    def stage_tta_candidate(candidate: TtaCandidateInput, request: Request,
                            authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _repo, tta = tta_dependencies(request)
        principal = tta_authenticate(authorization, request, ("Admin", "Analyst"))
        try:
            result = tta.stage(candidate.features, feature_names=candidate.feature_names,
                drift_event_id=candidate.drift_event_id, anomaly_score=candidate.anomaly_score,
                source_event_id=candidate.source_event_id, principal=principal)
        except TtaAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except TtaCandidateConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"mode": "LIVE", "tenant_id": "LIVE", **result}

    @app.get("/v1/tta/candidates")
    def list_tta_candidates(request: Request, status: str = "pending", limit: int = 100,
                            authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _repo, tta = tta_dependencies(request)
        tta_authenticate(authorization, request, ("Admin", "Analyst"))
        try:
            items = tta.list_candidates(status=status, limit=limit)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"mode": "LIVE", "tenant_id": "LIVE", "status": status, "items": items}

    @app.post("/v1/tta/candidates/{candidate_id}/review")
    def review_tta_candidate(candidate_id: str, review: TtaReviewInput, request: Request,
                             authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _repo, tta = tta_dependencies(request)
        principal = tta_authenticate(authorization, request, ("Admin", "Analyst"))
        try:
            result = tta.review(candidate_id, principal=principal,
                benign_confirmed=review.benign_confirmed,
                review_reason=review.review_reason,
                expected_model_version=review.expected_model_version)
        except TtaAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (TtaStaleModelVersion, TtaCandidateConflict) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"mode": "LIVE", "tenant_id": "LIVE", **result}

    @app.post("/v1/tta/transform")
    def transform_tta_features(payload: TtaTransformInput, request: Request,
                               authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _repo, tta = tta_dependencies(request)
        tta_authenticate(authorization, request, ("Admin", "Analyst", "Ingestor", "Read-Only"))
        try:
            state = tta.state()
            if payload.feature_names != state["feature_names"]:
                raise ValueError("transform feature names/order do not match the persisted model contract")
            transformed = tta.transform(payload.features)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "mode": "LIVE", "tenant_id": "LIVE",
            "model_id": state["model_id"], "model_version": state["model_version"],
            "feature_names": state["feature_names"],
            "features": transformed,
        }

    @app.get("/v1/tta/audit")
    def get_tta_audit(request: Request,
                      authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _repo, tta = tta_dependencies(request)
        tta_authenticate(authorization, request, ("Admin", "Analyst"))
        return {"mode": "LIVE", "tenant_id": "LIVE", **tta.verify_audit_chain(),
                "entries": tta.audit_entries()}

    @app.post("/v1/tta/rollback")
    def rollback_tta(rollback: TtaRollbackInput, request: Request,
                     authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _repo, tta = tta_dependencies(request)
        principal = tta_authenticate(authorization, request, ("Admin",))
        try:
            result = tta.rollback(principal=principal,
                expected_model_version=rollback.expected_model_version)
        except TtaAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except TtaStaleModelVersion as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"mode": "LIVE", "tenant_id": "LIVE", **result}

    @app.get("/v1/tta/state")
    def get_tta_state(request: Request,
                      authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _repo, tta = tta_dependencies(request)
        tta_authenticate(authorization, request, ("Admin", "Analyst", "Read-Only"))
        return {"mode": "LIVE", "tenant_id": "LIVE", **tta.state()}

    @app.post("/v1/auth/revocations", status_code=201)
    def revoke_live_token(
        revocation: TokenRevocationInput,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        """Revoke a LIVE JWT by jti. Only an active Admin token may do this."""
        if auth_mode != "jwt":
            raise HTTPException(status_code=503, detail="LIVE token revocation requires JWT RBAC")
        try:
            principal = verify_authorization_header(
                authorization,
                tenant_id="LIVE",
                allowed_roles=("Admin",),
            )
        except JwtAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except JwtAuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

        repo, _objects, _bus = state(request)
        ensure_not_revoked(repo, principal)
        admin_fingerprint = hashlib.sha256(
            ("chain2wire:LIVE:revocation-admin:" + principal.subject).encode("utf-8")
        ).hexdigest()
        rate_limit(repo, "auth:revoke", admin_fingerprint, 30)
        try:
            result = repo.revoke_token(
                revocation.jti,
                actor_id=principal.subject,
                reason=revocation.reason,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="LIVE token revocation could not be persisted; no success was recorded",
            ) from exc
        return {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            **result,
        }



    @app.post("/v1/soar/plans", status_code=201)
    def create_soar_plan(
        plan_request: SoarPlanInput,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if auth_mode != "jwt":
            raise HTTPException(status_code=503, detail="LIVE SOAR planning requires JWT RBAC")
        try:
            principal = verify_authorization_header(
                authorization,
                tenant_id="LIVE",
                allowed_roles=("Admin", "Analyst"),
            )
        except JwtAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except JwtAuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

        repo, _objects, _bus = state(request)
        ensure_not_revoked(repo, principal)
        if not repo.get_incident(plan_request.incident_id):
            raise HTTPException(status_code=404, detail="LIVE incident not found")

        from services.live.soar import SoarPolicyError, build_live_soar_engine
        actor_role = "security_admin" if principal.role == "Admin" else "analyst"
        try:
            engine = build_live_soar_engine(repo)
            plan = engine.plan(
                playbook_id=plan_request.playbook_id,
                incident_id=plan_request.incident_id,
                tenant_id="LIVE",
                actor_id=principal.subject,
                actor_role=actor_role,
                targets=plan_request.targets,
            )
        except SoarPolicyError as exc:
            status = 429 if "rate limit" in str(exc).lower() else 403
            raise HTTPException(status_code=status, detail=str(exc)) from exc
        return {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "execution_performed": False,
            "plan": plan,
        }



    @app.patch("/v1/incidents/{incident_id}/case")
    def update_incident_case(
        incident_id: str,
        update: CaseUpdateInput,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if auth_mode != "jwt":
            raise HTTPException(status_code=503, detail="LIVE case management requires JWT RBAC")
        if update.case_status is None and update.assigned_to is None:
            raise HTTPException(status_code=422, detail="at least one case field must be updated")
        try:
            principal = verify_authorization_header(
                authorization,
                tenant_id="LIVE",
                allowed_roles=("Admin", "Analyst"),
            )
        except JwtAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except JwtAuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        repo, _objects, _bus = state(request)
        ensure_not_revoked(repo, principal)
        try:
            changed = repo.update_case(
                incident_id,
                actor_id=principal.subject,
                actor_role=principal.role,
                case_status=update.case_status,
                assigned_to=update.assigned_to,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if changed is None:
            raise HTTPException(status_code=404, detail="LIVE incident not found")
        return {
            "mode": "LIVE",
            "tenant_id": "LIVE",
            "machine_verdict": changed["status"],
            "case": changed,
        }

    return app


app = create_app()
