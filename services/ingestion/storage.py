"""SQLite-backed event and outbox store for the ingestion boundary."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3  # row type annotation; runtime connection may be SQLCipher
import threading
from pathlib import Path
from typing import Any

from shared.schemas import IngestionEvent, SecurityTelemetryEvent, SigmaRuleMatchEvent
from shared.sqlite_security import DatabaseSecurityError, open_database


TOPICS = {
    "pull_request": "pr.events",
    "build_scenario": "build.events",
    "zeek_connection": "zeek.flows",
    "flow_drift_observation": "wire.drift",
    "security_telemetry": "security.telemetry",
    "sigma_rule_match": "security.sigma.matches",
}


class EventConflictError(Exception):
    """An existing event_id was reused with a different event payload."""


class EventStore:
    """Small durable store; SQLite keeps CPU/mock development dependency-light."""

    def __init__(
        self,
        database_path: str | Path,
        *,
        encryption_key: str | None = None,
        require_encryption: bool | None = None,
    ):
        self.database_path = str(database_path)
        if encryption_key is None:
            encryption_key = os.getenv("EVENT_DATABASE_ENCRYPTION_KEY")
        if require_encryption is None:
            require_encryption = os.getenv("EVENT_DATABASE_ENCRYPTION_REQUIRED", "").lower() == "true"
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = open_database(
            self.database_path,
            encryption_key=encryption_key,
            require_encryption=require_encryption,
            timeout=5.0,
            check_same_thread=False,
            isolation_level=None,
        )
        if self.database_path != ":memory:" and os.name == "posix":
            try:
                os.chmod(self.database_path, 0o600)
            except OSError as permission_exc:
                self._connection.close()
                raise DatabaseSecurityError(
                    "could not enforce owner-only permissions on the ingestion SQLite database"
                ) from permission_exc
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
                
                CREATE TABLE IF NOT EXISTS sigma_rules (
                    rule_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    level TEXT NOT NULL,
                    status TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    yaml_text TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    rule_version INTEGER NOT NULL DEFAULT 1,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS sigma_matches (
                    event_id TEXT NOT NULL REFERENCES events(event_id) ON DELETE CASCADE,
                    rule_id TEXT NOT NULL REFERENCES sigma_rules(rule_id) ON DELETE CASCADE,
                    rule_version INTEGER NOT NULL,
                    matched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    match_json TEXT NOT NULL,
                    PRIMARY KEY (event_id, rule_id, rule_version)
                );
                CREATE INDEX IF NOT EXISTS idx_sigma_matches_recent
                    ON sigma_matches(matched_at DESC, rule_id);

                """
            )

    def add_event(self, event: IngestionEvent | SigmaRuleMatchEvent) -> bool:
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



    def save_detection_rule(
        self,
        *,
        rule_id: str,
        title: str,
        level: str,
        status: str,
        tags: list[str],
        yaml_text: str,
        sha256: str,
    ) -> dict[str, Any]:
        """Insert or version a validated rule while preserving explicit disablement."""
        with self._lock:
            cursor = self._connection.cursor()
            cursor.execute("BEGIN IMMEDIATE")
            try:
                existing = cursor.execute(
                    "SELECT sha256, rule_version, enabled FROM sigma_rules WHERE rule_id=?",
                    (rule_id,),
                ).fetchone()
                if existing is None:
                    active = int(cursor.execute(
                        "SELECT COUNT(*) FROM sigma_rules WHERE enabled=1"
                    ).fetchone()[0])
                    if active >= 50:
                        raise ValueError("at most 50 Sigma rules may be enabled at once")
                    cursor.execute(
                        """INSERT INTO sigma_rules
                        (rule_id,title,level,status,tags_json,yaml_text,sha256,rule_version,enabled)
                        VALUES (?,?,?,?,?,?,?,1,1)""",
                        (rule_id, title, level, status, json.dumps(tags), yaml_text, sha256),
                    )
                elif existing["sha256"] != sha256:
                    cursor.execute(
                        """UPDATE sigma_rules SET title=?,level=?,status=?,tags_json=?,
                        yaml_text=?,sha256=?,rule_version=rule_version+1,
                        updated_at=CURRENT_TIMESTAMP WHERE rule_id=?""",
                        (title, level, status, json.dumps(tags), yaml_text, sha256, rule_id),
                    )
                else:
                    cursor.execute(
                        """UPDATE sigma_rules SET title=?,level=?,status=?,tags_json=?,
                        updated_at=CURRENT_TIMESTAMP WHERE rule_id=?""",
                        (title, level, status, json.dumps(tags), rule_id),
                    )
                cursor.execute("COMMIT")
            except Exception:
                cursor.execute("ROLLBACK")
                raise
            row = self._connection.execute(
                """SELECT rule_id,title,level,status,tags_json,sha256,rule_version,
                enabled,created_at,updated_at FROM sigma_rules WHERE rule_id=?""",
                (rule_id,),
            ).fetchone()
            return self._rule_row(row)

    @staticmethod
    def _rule_row(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "rule_id": row["rule_id"],
            "title": row["title"],
            "level": row["level"],
            "status": row["status"],
            "tags": json.loads(row["tags_json"]),
            "sha256": row["sha256"],
            "version": int(row["rule_version"]),
            "enabled": bool(row["enabled"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def list_detection_rules(self, *, enabled_only: bool = False, limit: int = 100) -> list[dict[str, Any]]:
        bounded = max(1, min(int(limit), 100))
        query = (
            "SELECT rule_id,title,level,status,tags_json,sha256,rule_version,enabled,created_at,updated_at "
            "FROM sigma_rules "
        )
        if enabled_only:
            query += "WHERE enabled=1 "
        query += "ORDER BY updated_at DESC, rule_id LIMIT ?"
        with self._lock:
            rows = self._connection.execute(query, (bounded,)).fetchall()
            return [self._rule_row(row) for row in rows]

    def enabled_detection_rules(self, *, limit: int = 50) -> list[dict[str, Any]]:
        bounded = max(1, min(int(limit), 50))
        with self._lock:
            rows = self._connection.execute(
                """SELECT rule_id,title,level,status,tags_json,sha256,rule_version,
                enabled,yaml_text,created_at,updated_at
                FROM sigma_rules WHERE enabled=1
                ORDER BY updated_at DESC, rule_id LIMIT ?""",
                (bounded,),
            ).fetchall()
            result = []
            for row in rows:
                item = self._rule_row(row)
                item["yaml_text"] = row["yaml_text"]
                result.append(item)
            return result

    def set_detection_rule_enabled(self, rule_id: str, enabled: bool) -> dict[str, Any] | None:
        with self._lock:
            cursor = self._connection.cursor()
            cursor.execute("BEGIN IMMEDIATE")
            try:
                row = cursor.execute(
                    "SELECT enabled FROM sigma_rules WHERE rule_id=?",
                    (rule_id,),
                ).fetchone()
                if row is None:
                    cursor.execute("COMMIT")
                    return None
                if enabled and not bool(row["enabled"]):
                    active = int(cursor.execute(
                        "SELECT COUNT(*) FROM sigma_rules WHERE enabled=1"
                    ).fetchone()[0])
                    if active >= 50:
                        raise ValueError("at most 50 Sigma rules may be enabled at once")
                cursor.execute(
                    "UPDATE sigma_rules SET enabled=?,updated_at=CURRENT_TIMESTAMP WHERE rule_id=?",
                    (1 if enabled else 0, rule_id),
                )
                cursor.execute("COMMIT")
            except Exception:
                cursor.execute("ROLLBACK")
                raise
            row = self._connection.execute(
                """SELECT rule_id,title,level,status,tags_json,sha256,rule_version,
                enabled,created_at,updated_at FROM sigma_rules WHERE rule_id=?""",
                (rule_id,),
            ).fetchone()
            return self._rule_row(row)

    def events_by_type(self, event_type: str, *, limit: int = 5000) -> list[dict[str, Any]]:
        bounded = max(1, min(int(limit), 5000))
        with self._lock:
            rows = self._connection.execute(
                """SELECT payload_json FROM events WHERE event_type=?
                ORDER BY received_at DESC,event_id LIMIT ?""",
                (event_type, bounded),
            ).fetchall()
            return [json.loads(row["payload_json"]) for row in rows]

    def record_sigma_match(
        self,
        *,
        event_id: str,
        rule_id: str,
        rule_version: int,
        match: dict[str, Any],
    ) -> bool:
        """Persist a rule match and enqueue its typed SOC evidence event.

        The derived event is created only from a stored, schema-validated source
        telemetry record and a previously compiled rule. It is not accepted by
        the public raw-event ingestion contract.
        """
        rendered = json.dumps(match, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with self._lock:
            existing = self._connection.execute(
                """SELECT match_json FROM sigma_matches
                WHERE event_id=? AND rule_id=? AND rule_version=?""",
                (event_id, rule_id, int(rule_version)),
            ).fetchone()
            if existing is not None:
                if existing["match_json"] != rendered:
                    raise EventConflictError(
                        "the same source event and Sigma rule version produced different match evidence"
                    )
                return False
            source_row = self._connection.execute(
                "SELECT payload_json FROM events WHERE event_id=? AND event_type='security_telemetry'",
                (event_id,),
            ).fetchone()
            rule_row = self._connection.execute(
                "SELECT sha256 FROM sigma_rules WHERE rule_id=? AND rule_version=?",
                (rule_id, int(rule_version)),
            ).fetchone()

        if source_row is None:
            raise ValueError("Sigma match source telemetry event is unavailable")
        if rule_row is None:
            raise ValueError("Sigma match rule version is unavailable")

        source_event = SecurityTelemetryEvent.model_validate(
            json.loads(source_row["payload_json"])
        )
        digest = hashlib.sha256(
            f"{event_id}\\0{rule_id}\\0{int(rule_version)}".encode("utf-8")
        ).hexdigest()
        match_event_id = "sigma-" + digest[:32]
        match_event = SigmaRuleMatchEvent(
            event_id=match_event_id,
            alert_id=match_event_id,
            source_event_id=source_event.event_id,
            scenario_id=source_event.scenario_id,
            pr_id=source_event.pr_id,
            commit_sha=source_event.commit_sha,
            build_id=source_event.build_id,
            container_id=source_event.container_id,
            evidence_refs=sorted(set([
                *source_event.evidence_refs,
                f"event:{source_event.event_id}",
            ])),
            rule_id=rule_id,
            rule_version=int(rule_version),
            rule_title=str(match.get("title") or "Untitled Sigma rule"),
            rule_level=str(match.get("level") or "medium"),
            rule_status=str(match.get("status") or "test"),
            rule_sha256=str(rule_row["sha256"]),
            rule_tags=list(match.get("tags") or []),
            matched_selections=list(match.get("matched_selections") or []),
            attack_tactics=list(match.get("attack_tactics") or []),
            attack_techniques=list(match.get("attack_techniques") or []),
            source_name=source_event.source_name,
            source_format=source_event.source_format,
            source_timestamp=source_event.timestamp,
            source_category=source_event.category,
            source_action=source_event.action,
            source_severity=source_event.severity,
            source_host_name=source_event.host_name,
        )

        # add_event writes the derived event and durable outbox row atomically.
        # The match index is inserted afterwards; a retry is safe because the
        # derived event ID is deterministic and the source/rule/version key is
        # idempotent. A crash between these operations may leave a valid queued
        # SOC evidence event but never drops the durable publication intent.
        self.add_event(match_event)

        with self._lock:
            cursor = self._connection.execute(
                """INSERT OR IGNORE INTO sigma_matches
                (event_id,rule_id,rule_version,match_json) VALUES (?,?,?,?)""",
                (event_id, rule_id, int(rule_version), rendered),
            )
            return cursor.rowcount == 1

    def list_sigma_matches(self, *, limit: int = 100) -> list[dict[str, Any]]:
        bounded = max(1, min(int(limit), 500))
        with self._lock:
            rows = self._connection.execute(
                """SELECT m.event_id,m.rule_id,m.rule_version,m.matched_at,m.match_json
                FROM sigma_matches AS m
                ORDER BY m.matched_at DESC,m.event_id,m.rule_id LIMIT ?""",
                (bounded,),
            ).fetchall()
            return [
                {
                    "event_id": row["event_id"],
                    "rule_id": row["rule_id"],
                    "rule_version": int(row["rule_version"]),
                    "matched_at": row["matched_at"],
                    "match": json.loads(row["match_json"]),
                }
                for row in rows
            ]

    def close(self) -> None:
        with self._lock:
            self._connection.close()
