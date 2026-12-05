"""Chain2Wire-SOC ingestion API (M1).

The API persists versioned events to SQLite first, then drains a transactional
outbox to Redpanda when KAFKA_BOOTSTRAP is configured. CPU/mock mode needs no
broker. Replayed event IDs are idempotent; conflicting replays are rejected.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Response, status

from services.ingestion.publisher import EventPublisher, KafkaJsonPublisher
from services.ingestion.storage import EventConflictError, EventStore
from shared.schemas import IngestionEvent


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
            duplicate = store.add_event(event)
        except EventConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        _dispatch_pending(store, configured_publisher)
        pending = store.pending_count()
        delivery_status = (
            "published" if configured_publisher is not None and pending == 0
            else "pending" if configured_publisher is not None
            else "not_configured"
        )
        if duplicate and delivery_status == "published":
            response.status_code = status.HTTP_200_OK

        return {
            "event_id": event.event_id,
            "event_type": event.event_type,
            "stored": True,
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
