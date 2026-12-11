"""SQLite-backed CPU/mock SOC record and incident store."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from threading import RLock
from typing import Any, Iterable

from shared.schemas import DialecticalDecision
from shared.sqlite_security import open_database
from services.soc.models import (
    CorrelatedIncident,
    SocRecord,
    StoredRecord,
    get_record_id,
    get_record_type,
    get_scenario_id,
    parse_soc_record,
)


class RecordConflictError(ValueError):
    """The same record ID was submitted with different content."""


class SQLiteSocStore:
    """Idempotent typed record store suitable for CPU/mock execution."""

    def __init__(
        self,
        database_path: str | Path = ":memory:",
        *,
        encryption_key: str | None = None,
        require_encryption: bool | None = None,
    ) -> None:
        self.database_path = str(database_path)
        if encryption_key is None:
            encryption_key = os.getenv("SOC_DATABASE_ENCRYPTION_KEY")
        if require_encryption is None:
            require_encryption = os.getenv("SOC_DATABASE_ENCRYPTION_REQUIRED", "").lower() == "true"
        if self.database_path != ":memory:":
            Path(self.database_path).expanduser().resolve().parent.mkdir(
                parents=True, exist_ok=True
            )
        self._lock = RLock()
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
            except OSError:
                pass
        with self._lock:
            self._connection.execute("PRAGMA busy_timeout=5000")
            self._connection.execute("PRAGMA journal_mode=WAL")
            self._connection.execute("PRAGMA synchronous=FULL")
            self._connection.executescript(
                """
                PRAGMA foreign_keys = ON;
                CREATE TABLE IF NOT EXISTS records (
                    record_id TEXT PRIMARY KEY,
                    record_type TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_records_scenario
                    ON records(scenario_id, record_type);
                CREATE INDEX IF NOT EXISTS idx_records_type_id
                    ON records(record_type, record_id);
                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id TEXT PRIMARY KEY,
                    scenario_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_incidents_scenario
                    ON incidents(scenario_id);
                CREATE TABLE IF NOT EXISTS decisions (
                    incident_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(incident_id) REFERENCES incidents(incident_id)
                        ON DELETE CASCADE
                );
                """
            )

    @staticmethod
    def _canonical_json(value: dict[str, Any]) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    def add_record(
        self,
        record_type: str,
        record: SocRecord,
        *,
        idempotency_payload: dict[str, Any] | None = None,
    ) -> bool:
        actual_type = get_record_type(record)
        if record_type != actual_type:
            raise ValueError(
                f"record_type {record_type!r} does not match payload type {actual_type!r}"
            )
        record_id = get_record_id(record)
        scenario_id = get_scenario_id(record)
        payload_json = self._canonical_json(record.model_dump(mode="json"))
        # Hash the original validated request payload when available. This avoids
        # changing the idempotency key when Pydantic supplies a fresh default
        # timestamp for an otherwise identical replay.
        digest_payload = (
            idempotency_payload
            if idempotency_payload is not None
            else record.model_dump(mode="json")
        )
        digest_json = self._canonical_json({
            "record_type": record_type,
            "payload": digest_payload,
        })
        digest = hashlib.sha256(digest_json.encode("utf-8")).hexdigest()

        with self._lock:
            existing = self._connection.execute(
                "SELECT payload_sha256 FROM records WHERE record_id = ?",
                (record_id,),
            ).fetchone()
            if existing:
                if existing["payload_sha256"] != digest:
                    raise RecordConflictError(
                        f"record_id {record_id!r} already exists with different content"
                    )
                return False
            self._connection.execute(
                """
                INSERT INTO records (
                    record_id, record_type, scenario_id, payload_json, payload_sha256
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (record_id, record_type, scenario_id, payload_json, digest),
            )
        return True

    def records_for_scenario(self, scenario_id: str) -> list[SocRecord]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT record_type, payload_json FROM records
                WHERE scenario_id = ?
                ORDER BY record_id
                """,
                (scenario_id,),
            ).fetchall()
        return [
            parse_soc_record(row["record_type"], json.loads(row["payload_json"]))
            for row in rows
        ]

    def records_by_type(
        self, record_type: str, limit: int = 100
    ) -> list[SocRecord]:
        """Return a bounded, newest-first view of one validated record type."""
        if not record_type.strip():
            raise ValueError("record_type must not be empty")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT record_type, payload_json FROM records
                WHERE record_type = ?
                ORDER BY rowid DESC LIMIT ?
                """,
                (record_type, limit),
            ).fetchall()
        return [
            parse_soc_record(row["record_type"], json.loads(row["payload_json"]))
            for row in rows
        ]

    def records_by_ids(self, record_ids: Iterable[str]) -> list[SocRecord]:
        ids = sorted(set(record_ids))
        if not ids:
            return []
        placeholders = ",".join("?" for _ in ids)
        with self._lock:
            rows = self._connection.execute(
                f"""
                SELECT record_type, payload_json FROM records
                WHERE record_id IN ({placeholders})
                ORDER BY record_id
                """,
                ids,
            ).fetchall()
        return [
            parse_soc_record(row["record_type"], json.loads(row["payload_json"]))
            for row in rows
        ]

    def save_incident(self, incident: CorrelatedIncident) -> None:
        payload = self._canonical_json(incident.model_dump(mode="json"))
        with self._lock:
            self._connection.execute(
                """
                INSERT INTO incidents(incident_id, scenario_id, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(incident_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (incident.incident_id, incident.scenario_id, payload),
            )

    def get_incident(self, incident_id: str) -> CorrelatedIncident | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT payload_json FROM incidents WHERE incident_id = ?",
                (incident_id,),
            ).fetchone()
        if row is None:
            return None
        return CorrelatedIncident.model_validate(json.loads(row["payload_json"]))

    def save_decision(self, decision: DialecticalDecision) -> None:
        payload = self._canonical_json(decision.model_dump(mode="json"))
        with self._lock:
            self._connection.execute(
                """
                INSERT INTO decisions(incident_id, payload_json)
                VALUES (?, ?)
                ON CONFLICT(incident_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (decision.incident_id, payload),
            )

    def get_decision(self, incident_id: str) -> DialecticalDecision | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT payload_json FROM decisions WHERE incident_id = ?",
                (incident_id,),
            ).fetchone()
        if row is None:
            return None
        return DialecticalDecision.model_validate(json.loads(row["payload_json"]))

    def list_incidents(self, limit: int = 100) -> list[CorrelatedIncident]:
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT payload_json FROM incidents
                ORDER BY rowid DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            CorrelatedIncident.model_validate(json.loads(row["payload_json"]))
            for row in rows
        ]

    def close(self) -> None:
        with self._lock:
            self._connection.close()
