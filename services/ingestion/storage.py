"""SQLite-backed event and outbox store for the ingestion boundary."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
from pathlib import Path
from typing import Any

from shared.schemas import IngestionEvent


TOPICS = {
    "pull_request": "pr.events",
    "build_scenario": "build.events",
    "zeek_connection": "zeek.flows",
    "flow_drift_observation": "wire.drift",
    "security_telemetry": "security.telemetry",
}


class EventConflictError(Exception):
    """An existing event_id was reused with a different event payload."""


class EventStore:
    """Small durable store; SQLite keeps CPU/mock development dependency-light."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(
            self.database_path, timeout=5.0, check_same_thread=False, isolation_level=None
        )
        if self.database_path != ":memory:" and os.name == "posix":
            try:
                os.chmod(self.database_path, 0o600)
            except OSError:
                pass
        self._connection.row_factory = sqlite3.Row
        with self._lock:
            self._connection.execute("PRAGMA foreign_keys=ON")
            self._connection.execute("PRAGMA busy_timeout=5000")
            self._connection.execute("PRAGMA journal_mode=WAL")
            self._connection.execute("PRAGMA synchronous=FULL")
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS outbox (
                    event_id TEXT PRIMARY KEY REFERENCES events(event_id),
                    topic TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT,
                    published_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_outbox_pending
                    ON outbox(published_at, event_id);
                """
            )

    def add_event(self, event: IngestionEvent) -> bool:
        """Persist event and outbox record atomically; return True if duplicate."""
        event_payload = event.model_dump(mode="json")
        payload = json.dumps(
            event_payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        # Server-generated timestamps vary across retries. They remain stored
        # in the first accepted event, but do not change retry identity when
        # the caller did not explicitly provide a timestamp.
        identity_payload = dict(event_payload)
        timestamp_was_supplied = "timestamp" in event.model_fields_set
        if getattr(event, "timestamp_quality", None) == "ingest_time":
            timestamp_was_supplied = False
        if not timestamp_was_supplied:
            identity_payload.pop("timestamp", None)
        identity_json = json.dumps(
            identity_payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        digest = hashlib.sha256(identity_json.encode("utf-8")).hexdigest()
        topic = TOPICS[event.event_type]

        with self._lock:
            cursor = self._connection.cursor()
            cursor.execute("BEGIN IMMEDIATE")
            try:
                existing = cursor.execute(
                    "SELECT payload_json FROM events WHERE event_id=?",
                    (event.event_id,),
                ).fetchone()
                if existing:
                    existing_payload = json.loads(existing["payload_json"])
                    if not timestamp_was_supplied:
                        existing_payload.pop("timestamp", None)
                    existing_identity_json = json.dumps(
                        existing_payload,
                        sort_keys=True,
                        separators=(",", ":"),
                        ensure_ascii=False,
                    )
                    existing_digest = hashlib.sha256(
                        existing_identity_json.encode("utf-8")
                    ).hexdigest()
                    if existing_digest != digest:
                        raise EventConflictError(
                            f"event_id {event.event_id!r} already exists with different content"
                        )
                    cursor.execute("COMMIT")
                    return True

                cursor.execute(
                    """
                    INSERT INTO events
                        (event_id, event_type, scenario_id, payload_json, payload_sha256)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (event.event_id, event.event_type, event.scenario_id, payload, digest),
                )
                cursor.execute(
                    "INSERT INTO outbox (event_id, topic) VALUES (?, ?)",
                    (event.event_id, topic),
                )
                cursor.execute("COMMIT")
                return False
            except Exception:
                cursor.execute("ROLLBACK")
                raise

    def pending_events(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT o.event_id, o.topic, e.payload_json
                FROM outbox AS o
                JOIN events AS e ON e.event_id=o.event_id
                WHERE o.published_at IS NULL
                ORDER BY e.received_at, o.event_id
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def mark_published(self, event_id: str) -> None:
        with self._lock:
            self._connection.execute(
                """
                UPDATE outbox
                SET published_at=CURRENT_TIMESTAMP, last_error=NULL
                WHERE event_id=?
                """,
                (event_id,),
            )

    def record_publish_failure(self, event_id: str, error: str) -> None:
        with self._lock:
            self._connection.execute(
                """
                UPDATE outbox
                SET attempts=attempts+1, last_error=?
                WHERE event_id=?
                """,
                (error[:500], event_id),
            )

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT payload_json FROM events WHERE event_id=?", (event_id,)
            ).fetchone()
            return json.loads(row["payload_json"]) if row else None

    def pending_count(self) -> int:
        with self._lock:
            row = self._connection.execute(
                "SELECT COUNT(*) AS n FROM outbox WHERE published_at IS NULL"
            ).fetchone()
            return int(row["n"])

    def check(self) -> bool:
        with self._lock:
            result = self._connection.execute("SELECT 1").fetchone()
            return result is not None

    def close(self) -> None:
        with self._lock:
            self._connection.close()
