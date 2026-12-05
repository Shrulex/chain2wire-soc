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
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, Response, status

from services.ingestion.publisher import EventPublisher, KafkaJsonPublisher
from services.ingestion.storage import EventConflictError, EventStore
from shared.schemas import IngestionEvent, PullRequestEvent


SUPPORTED_GITHUB_PR_ACTIONS = {"opened", "synchronize", "reopened", "closed"}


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
    store = EventStore(db_path)
    secret = webhook_secret if webhook_secret is not None else os.getenv(
        "INGEST_WEBHOOK_SECRET"
    )
    app.state.event_store = store
    app.state.publisher = configured_publisher
    app.state.webhook_secret = secret

    @app.get("/healthz")
    def health() -> dict[str, Any]:
        return {
            "status": "ok" if store.check() else "degraded",
            "service": "ingestion-api",
            "schema_version": "0.1.0",
            "publisher_configured": configured_publisher is not None,
            "pending_outbox": store.pending_count(),
        }

    @app.get("/api/v1/outbox/status")
    def outbox_status() -> dict[str, int]:
        return {"pending": store.pending_count()}

    @app.post("/api/v1/events", response_model=dict, status_code=status.HTTP_202_ACCEPTED)
    def ingest_event(
        event: IngestionEvent,
        response: Response,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if secret and authorization != f"Bearer {secret}":
            raise HTTPException(status_code=401, detail="invalid webhook credential")

        try:
            duplicate, delivery_status = _store_and_dispatch(
                event, store, configured_publisher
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
            if body_size > 1_048_576:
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
    def get_event(event_id: str) -> dict[str, Any]:
        item = store.get_event(event_id)
        if item is None:
            raise HTTPException(status_code=404, detail="event not found")
        return item

    @app.post("/api/v1/outbox/flush")
    def flush_outbox() -> dict[str, int]:
        published = _dispatch_pending(store, configured_publisher)
        return {"published": published, "pending": store.pending_count()}

    return app


app = create_app()
