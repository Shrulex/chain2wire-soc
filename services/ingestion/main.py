"""Chain2Wire-SOC ingestion API (M1).

Events are persisted to SQLite before optional Redpanda publication. The CPU
mock path requires no broker. GitHub PR webhooks are accepted only after
HMAC-SHA256 verification; raw webhook bodies are never stored as instructions.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
from typing import Any, Callable

from fastapi import Body, FastAPI, Header, HTTPException, Request, Response, status

from services.ingestion.publisher import EventPublisher, KafkaJsonPublisher
from shared.http_security import WriteRateLimitMiddleware
from shared.request_body_limits import RequestBodyLimitMiddleware
from shared.request_logging import SafeRequestLoggingMiddleware
from services.observability import install_http_metrics
from services.ingestion.storage import EventConflictError, EventStore
from services.ingestion.sigma import MAX_REPLAY_EVENTS, SigmaRuleValidationError, compile_sigma_rule, evaluate_sigma_rule
from shared.schemas import IngestionEvent, PullRequestEvent, SecurityTelemetryEvent
from services.ingestion.normalization import (
    MAX_BATCH_BYTES, SUPPORTED_FORMATS, ParseError, TelemetryInputError, normalize_batch,
)


SUPPORTED_GITHUB_PR_ACTIONS = {"opened", "synchronize", "reopened", "closed"}
MAX_SIGMA_RULE_BYTES = 16 * 1024
MAX_GITHUB_WEBHOOK_BYTES = 1024 * 1024


def _dispatch_pending(store: EventStore, publisher: EventPublisher | None) -> int:
    if publisher is None:
        return 0

    published = 0
    for item in store.pending_events():
        try:
            publisher.publish(item["topic"], item["event_id"], item["payload_json"])
            store.mark_published(item["event_id"])
            published += 1
        except Exception as exc:  # preserve the durable outbox item for a later retry
            store.record_publish_failure(item["event_id"], type(exc).__name__)
    return published


def _store_and_dispatch(
    event: IngestionEvent,
    store: EventStore,
    publisher: EventPublisher | None,
) -> tuple[bool, str]:
    duplicate = store.add_event(event)
    _dispatch_pending(store, publisher)
    pending = store.pending_count()
    delivery_status = (
        "published" if publisher is not None and pending == 0
        else "pending" if publisher is not None
        else "not_configured"
    )
    return duplicate, delivery_status



def _evaluate_sigma_event(event: IngestionEvent, store: EventStore) -> int:
    if getattr(event, "event_type", None) != "security_telemetry":
        return 0
    created = 0
    for stored_rule in store.enabled_detection_rules(limit=50):
        rule = compile_sigma_rule(stored_rule["yaml_text"])
        match = evaluate_sigma_rule(rule, event)
        if match is not None and store.record_sigma_match(
            event_id=event.event_id, rule_id=stored_rule["rule_id"],
            rule_version=stored_rule["version"], match=match,
        ):
            created += 1
    return created


def _replay_sigma_rule(rule: Any, metadata: dict[str, Any], store: EventStore) -> tuple[int, int]:
    records = store.events_by_type("security_telemetry", limit=MAX_REPLAY_EVENTS)
    matched = 0
    for payload in records:
        event = SecurityTelemetryEvent.model_validate(payload)
        result = evaluate_sigma_rule(rule, event)
        if result is not None and store.record_sigma_match(
            event_id=event.event_id, rule_id=metadata["rule_id"],
            rule_version=metadata["version"], match=result,
        ):
            matched += 1
    return len(records), matched


def _github_signature_is_valid(secret: str, body: bytes, signature: str | None) -> bool:
    if not signature or not signature.startswith("sha256="):
        return False
    supplied = signature.removeprefix("sha256=")
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(supplied, expected)


def create_app(
    database_path: str | Path | None = None,
    publisher: EventPublisher | None = None,
    webhook_secret: str | None = None,
    api_token: str | None = None,
    rate_limit_clock: Callable[[], float] | None = None,
) -> FastAPI:
    db_path = database_path or os.getenv(
        "EVENT_DB_PATH", str(Path("data") / "events.sqlite3")
    )
    configured_publisher = publisher
    if configured_publisher is None and os.getenv("KAFKA_BOOTSTRAP"):
        configured_publisher = KafkaJsonPublisher(os.environ["KAFKA_BOOTSTRAP"])

    app = FastAPI(
        title="Chain2Wire-SOC Ingestion API",
        version="0.1.0",
        description="Versioned PR, build-scenario, and Zeek connection event ingestion.",
    )
    # Route-specific caps preserve the larger telemetry import while bounding
    # every other mutation before parsing; privacy logging stays outermost.
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_bytes=1024 * 1024,
        path_limits={
            "/api/v1/ingest": MAX_BATCH_BYTES,
            "/api/v1/rules/import": MAX_SIGMA_RULE_BYTES,
            "/webhooks/github": MAX_GITHUB_WEBHOOK_BYTES,
        },
    )
    app.add_middleware(WriteRateLimitMiddleware, clock=rate_limit_clock)
    app.add_middleware(SafeRequestLoggingMiddleware)
    store = EventStore(
        db_path,
        encryption_key=os.getenv("EVENT_DATABASE_ENCRYPTION_KEY"),
        require_encryption=os.getenv("EVENT_DATABASE_ENCRYPTION_REQUIRED", "").lower() == "true",
    )
    secret = webhook_secret if webhook_secret is not None else os.getenv(
        "INGEST_WEBHOOK_SECRET"
    )
    app.state.event_store = store
    app.state.publisher = configured_publisher
    app.state.webhook_secret = secret
    ingest_token = api_token if api_token is not None else os.getenv("INGEST_API_TOKEN")
    app.state.ingest_api_token = ingest_token
    metrics = install_http_metrics(
        app,
        service="ingestion",
        default_enabled=True,
    )
    metrics.set_outbox_pending(store.pending_count())

    @app.get("/healthz")
    def health() -> dict[str, Any]:
        metrics.set_outbox_pending(store.pending_count())
        return {
            "status": "ok" if store.check() else "degraded",
            "service": "ingestion-api",
            "schema_version": "0.1.0",
            "publisher_configured": configured_publisher is not None,
            "pending_outbox": store.pending_count(),
        }


    def require_local_or_token(request: Request, authorization: str | None) -> None:
        if ingest_token:
            supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
            if not authorization or not authorization.startswith("Bearer ") or not hmac.compare_digest(supplied, ingest_token):
                raise HTTPException(status_code=401, detail="valid ingestion bearer token required")
            return
        peer = request.client.host if request.client else ""
        if peer not in {"127.0.0.1", "::1", "testclient"}:
            raise HTTPException(
                status_code=503,
                detail="remote ingestion is disabled until INGEST_API_TOKEN is configured",
            )

    @app.get("/api/v1/ingest/formats")
    def ingest_formats() -> dict[str, Any]:
        return {
            "formats": list(SUPPORTED_FORMATS),
            "maximum_batch_bytes": MAX_BATCH_BYTES,
            "maximum_records": 5000,
            "maximum_record_bytes": 262144,
            "privacy": "Raw source lines are not persisted; a SHA-256 digest and redacted bounded metadata are stored.",
        }

    @app.post("/api/v1/ingest")
    async def ingest_telemetry(
        request: Request,
        response: Response,
        x_source_format: str = Header(default="auto"),
        x_source_name: str = Header(default="uploaded-telemetry"),
        x_scenario_id: str | None = Header(default=None),
        x_field_mapping: str | None = Header(default=None),
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_local_or_token(request, authorization)
        if not x_source_name.strip() or len(x_source_name) > 256:
            raise HTTPException(status_code=400, detail="X-Source-Name must contain 1 to 256 characters")
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > MAX_BATCH_BYTES:
                raise HTTPException(status_code=413, detail="upload exceeds the 10 MiB limit")
        try:
            mapping = json.loads(x_field_mapping) if x_field_mapping else {}
            if not isinstance(mapping, dict) or any(
                not isinstance(key, str) or not isinstance(value, str)
                for key, value in mapping.items()
            ):
                raise ValueError("field mapping must be a JSON object of canonical field names to source paths")
            parsed = normalize_batch(
                bytes(body),
                file_format=x_source_format,
                source_name=x_source_name,
                scenario_id=x_scenario_id,
                field_mapping=mapping,
            )
        except (TelemetryInputError, ValueError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        inserted = 0
        duplicates = 0
        conflicts = 0
        rule_matches_created = 0
        record_errors = list(parsed.errors)
        metrics.record_telemetry(parsed.detected_format, "parse_rejected", len(parsed.errors))
        for index, event in enumerate(parsed.events, 1):
            try:
                is_duplicate = store.add_event(event)
                if is_duplicate:
                    duplicates += 1
                else:
                    inserted += 1
                    rule_matches_created += _evaluate_sigma_event(event, store)
            except EventConflictError:
                conflicts += 1
                record_errors.append(ParseError(index, f"event identity conflict for {event.event_id}"))

        published = _dispatch_pending(store, configured_publisher)
        pending = store.pending_count()
        metrics.record_telemetry(parsed.detected_format, "inserted", inserted)
        metrics.record_telemetry(parsed.detected_format, "duplicate", duplicates)
        metrics.record_telemetry(parsed.detected_format, "conflict", conflicts)
        metrics.set_outbox_pending(pending)
        if record_errors and (inserted or duplicates):
            response.status_code = 207
        elif record_errors and not inserted and not duplicates:
            response.status_code = 422
        else:
            response.status_code = 202
        return {
            "source_name": x_source_name,
            "detected_format": parsed.detected_format,
            "records_seen": parsed.records_seen,
            "accepted": inserted + duplicates,
            "inserted": inserted,
            "duplicates": duplicates,
            "conflicts": conflicts,
            "rule_matches_created": rule_matches_created,
            "published_now": published,
            "pending_outbox": pending,
            "record_errors": [
                {"record_number": item.record_number, "message": item.message}
                for item in record_errors[:100]
            ],
            "errors_truncated": len(record_errors) > 100,
            "delivery_status": (
                "published" if configured_publisher is not None and pending == 0
                else "pending" if configured_publisher is not None
                else "not_configured"
            ),
        }


    @app.get("/api/v1/rules")
    def list_sigma_rules(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 100,
    ) -> dict[str, Any]:
        require_local_or_token(request, authorization)
        bounded = max(1, min(limit, 100))
        rules = store.list_detection_rules(limit=bounded)
        return {"rules": rules, "count": len(rules), "limit": bounded}

    @app.get("/api/v1/rules/matches")
    def list_sigma_matches(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 100,
    ) -> dict[str, Any]:
        require_local_or_token(request, authorization)
        bounded = max(1, min(limit, 500))
        matches = store.list_sigma_matches(limit=bounded)
        return {"matches": matches, "count": len(matches), "limit": bounded}

    @app.post("/api/v1/rules/import")
    async def import_sigma_rule(
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_local_or_token(request, authorization)
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > MAX_SIGMA_RULE_BYTES:
                raise HTTPException(status_code=413, detail="Sigma rule exceeds the 16 KiB import limit")
        if not body:
            raise HTTPException(status_code=400, detail="Sigma rule upload is empty")
        try:
            rule_text = bytes(body).decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=422, detail="Sigma rule must be UTF-8 YAML text") from exc
        try:
            compiled = compile_sigma_rule(rule_text)
        except SigmaRuleValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        try:
            metadata = store.save_detection_rule(
                rule_id=compiled.rule_id, title=compiled.title, level=compiled.level,
                status=compiled.status, tags=list(compiled.tags),
                yaml_text=compiled.yaml_text, sha256=compiled.sha256,
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        scanned, matches_created = (0, 0)
        if metadata["enabled"]:
            scanned, matches_created = _replay_sigma_rule(compiled, metadata, store)
        _dispatch_pending(store, configured_publisher)
        return {
            "rule": metadata, "records_scanned": scanned,
            "matches_created": matches_created, "evaluation": "context_only",
            "sigma_match_relay_configured": configured_publisher is not None,
            "outbox_pending": store.pending_count(),
        }

    @app.post("/api/v1/rules/{rule_id}/enabled")
    def set_sigma_rule_enabled(
        rule_id: str,
        request: Request,
        enabled: bool = Body(embed=True),
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_local_or_token(request, authorization)
        try:
            metadata = store.set_detection_rule_enabled(rule_id, enabled)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if metadata is None:
            raise HTTPException(status_code=404, detail="Sigma rule not found")
        scanned, matches_created = (0, 0)
        if metadata["enabled"]:
            stored = next(
                (item for item in store.enabled_detection_rules(limit=50)
                 if item["rule_id"] == rule_id),
                None,
            )
            if stored is not None:
                compiled = compile_sigma_rule(stored["yaml_text"])
                scanned, matches_created = _replay_sigma_rule(compiled, metadata, store)
        _dispatch_pending(store, configured_publisher)
        return {
            "rule": metadata, "records_scanned": scanned,
            "matches_created": matches_created, "evaluation": "context_only",
            "sigma_match_relay_configured": configured_publisher is not None,
            "outbox_pending": store.pending_count(),
        }

    @app.get("/api/v1/outbox/status")
    def outbox_status(
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, int]:
        require_local_or_token(request, authorization)
        pending = store.pending_count()
        metrics.set_outbox_pending(pending)
        return {"pending": pending}

    @app.post("/api/v1/events", response_model=dict, status_code=status.HTTP_202_ACCEPTED)
    def ingest_event(
        event: IngestionEvent,
        request: Request,
        response: Response,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_local_or_token(request, authorization)

        rule_matches_created = 0
        try:
            duplicate, delivery_status = _store_and_dispatch(
                event, store, configured_publisher
            )
            if not duplicate:
                rule_matches_created = _evaluate_sigma_event(event, store)
                if rule_matches_created:
                    _dispatch_pending(store, configured_publisher)
                    pending = store.pending_count()
                    delivery_status = (
                        "published" if configured_publisher is not None and pending == 0
                        else "pending" if configured_publisher is not None
                        else "not_configured"
                    )
        except EventConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        if duplicate and delivery_status == "published":
            response.status_code = status.HTTP_200_OK

        return {
            "event_id": event.event_id,
            "event_type": event.event_type,
            "stored": True,
            "duplicate": duplicate,
            "delivery_status": delivery_status,
            "rule_matches_created": rule_matches_created,
            "sigma_match_relay_configured": configured_publisher is not None,
            "outbox_pending": store.pending_count(),
        }

    @app.post("/webhooks/github", response_model=dict, status_code=status.HTTP_202_ACCEPTED)
    async def github_webhook(
        request: Request,
        response: Response,
        x_github_event: str | None = Header(default=None),
        x_github_delivery: str | None = Header(default=None),
        x_hub_signature_256: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if not secret:
            raise HTTPException(
                status_code=503,
                detail="GitHub webhook integration is disabled until INGEST_WEBHOOK_SECRET is configured",
            )

        body_chunks: list[bytes] = []
        body_size = 0
        async for chunk in request.stream():
            body_size += len(chunk)
            if body_size > MAX_GITHUB_WEBHOOK_BYTES:
                raise HTTPException(
                    status_code=413, detail="GitHub webhook body exceeds 1 MiB"
                )
            body_chunks.append(chunk)
        body = b"".join(body_chunks)
        if not _github_signature_is_valid(secret, body, x_hub_signature_256):
            raise HTTPException(status_code=401, detail="invalid GitHub webhook signature")

        if x_github_event != "pull_request":
            return {"accepted": True, "ignored": True, "reason": "unsupported event type"}

        try:
            payload = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(status_code=400, detail="invalid JSON body") from exc
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="GitHub webhook JSON must be an object")

        action = payload.get("action")
        if not isinstance(action, str) or action not in SUPPORTED_GITHUB_PR_ACTIONS:
            return {
                "accepted": True,
                "ignored": True,
                "reason": "unsupported pull_request action",
            }

        try:
            repository = payload["repository"]["full_name"]
            pull_request = payload["pull_request"]
            pr_number = int(pull_request["number"])
            head_sha = str(pull_request["head"]["sha"])
            base_sha = str(pull_request["base"]["sha"])
            if len(head_sha) < 7 or len(head_sha) > 64 or len(base_sha) < 7 or len(base_sha) > 64:
                raise ValueError("commit SHA length is invalid")
            int(head_sha, 16)
            int(base_sha, 16)
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=400, detail="GitHub pull_request payload is missing valid repository, number, or SHAs"
            ) from exc

        delivery_key = x_github_delivery or hashlib.sha256(body).hexdigest()
        event_id = "gh-" + hashlib.sha256(delivery_key.encode("utf-8")).hexdigest()[:32]
        pr_id = f"{repository}#pr-{pr_number}"
        scenario_id = f"github-pr-{pr_number}-{head_sha[:12]}"
        try:
            event = PullRequestEvent(
                event_id=event_id,
                scenario_id=scenario_id,
                pr_id=pr_id,
                repository=repository,
                pr_number=pr_number,
                action=action,
                head_sha=head_sha,
                base_sha=base_sha,
                evidence_refs=[f"github-delivery:{delivery_key}"],
            )
            duplicate, delivery_status = _store_and_dispatch(
                event, store, configured_publisher
            )
        except EventConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        if duplicate and delivery_status == "published":
            response.status_code = status.HTTP_200_OK

        return {
            "accepted": True,
            "ignored": False,
            "event_id": event.event_id,
            "scenario_id": event.scenario_id,
            "duplicate": duplicate,
            "delivery_status": delivery_status,
        }

    @app.get("/api/v1/events/{event_id}")
    def get_event(
        event_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_local_or_token(request, authorization)
        item = store.get_event(event_id)
        if item is None:
            raise HTTPException(status_code=404, detail="event not found")
        return item

    @app.post("/api/v1/outbox/flush")
    def flush_outbox(
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, int]:
        require_local_or_token(request, authorization)
        published = _dispatch_pending(store, configured_publisher)
        pending = store.pending_count()
        metrics.set_outbox_pending(pending)
        return {"published": published, "pending": pending}

    return app


app = create_app()
