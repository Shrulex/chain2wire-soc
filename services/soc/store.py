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
                CREATE TABLE IF NOT EXISTS kev_entries (
                    cve_id TEXT PRIMARY KEY,
                    vendor_project TEXT NOT NULL,
                    product TEXT NOT NULL,
                    vulnerability_name TEXT NOT NULL,
                    date_added TEXT NOT NULL,
                    short_description TEXT NOT NULL,
                    required_action TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    ransomware_campaign TEXT NOT NULL,
                    forensic_triage TEXT,
                    notes TEXT NOT NULL,
                    cwes_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_kev_vendor_product
                    ON kev_entries(vendor_project, product);
                CREATE INDEX IF NOT EXISTS idx_kev_due_date
                    ON kev_entries(due_date);
                CREATE TABLE IF NOT EXISTS kev_feed_state (
                    singleton_id INTEGER PRIMARY KEY CHECK(singleton_id = 1),
                    catalog_version TEXT NOT NULL,
                    date_released TEXT NOT NULL,
                    entry_count INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    catalog_url TEXT NOT NULL,
                    fetched_at TEXT NOT NULL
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

    def replace_kev_catalog(
        self,
        entries: list[dict[str, Any]],
        *,
        catalog_version: str,
        date_released: str,
        sha256: str,
        source_url: str,
        catalog_url: str,
        fetched_at: str,
    ) -> dict[str, Any]:
        """Atomically replace the full CISA KEV snapshot after upstream validation."""
        if not entries:
            raise ValueError("refusing to replace KEV catalog with an empty snapshot")
        if len({item["cve_id"] for item in entries}) != len(entries):
            raise ValueError("KEV snapshot contains duplicate CVE IDs")
        values = [
            (
                item["cve_id"], item["vendor_project"], item["product"],
                item["vulnerability_name"], item["date_added"],
                item["short_description"], item["required_action"],
                item["due_date"], item["ransomware_campaign"],
                item["forensic_triage"], item["notes"],
                json.dumps(item["cwes"], separators=(",", ":")),
            )
            for item in entries
        ]
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                self._connection.execute("DELETE FROM kev_entries")
                self._connection.executemany(
                    """
                    INSERT INTO kev_entries (
                        cve_id, vendor_project, product, vulnerability_name,
                        date_added, short_description, required_action, due_date,
                        ransomware_campaign, forensic_triage, notes, cwes_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
                self._connection.execute(
                    """
                    INSERT INTO kev_feed_state (
                        singleton_id, catalog_version, date_released, entry_count,
                        sha256, source_url, catalog_url, fetched_at
                    ) VALUES (1, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(singleton_id) DO UPDATE SET
                        catalog_version=excluded.catalog_version,
                        date_released=excluded.date_released,
                        entry_count=excluded.entry_count,
                        sha256=excluded.sha256,
                        source_url=excluded.source_url,
                        catalog_url=excluded.catalog_url,
                        fetched_at=excluded.fetched_at
                    """,
                    (
                        catalog_version, date_released, len(entries), sha256,
                        source_url, catalog_url, fetched_at,
                    ),
                )
                self._connection.commit()
            except Exception:
                self._connection.rollback()
                raise
        return self.kev_feed_status()

    def kev_feed_status(self) -> dict[str, Any]:
        with self._lock:
            row = self._connection.execute(
                """
                SELECT catalog_version, date_released, entry_count, sha256,
                       source_url, catalog_url, fetched_at
                FROM kev_feed_state WHERE singleton_id = 1
                """
            ).fetchone()
        if row is None:
            return {
                "imported": False,
                "catalog_version": None,
                "date_released": None,
                "entry_count": 0,
                "sha256": None,
                "source_url": None,
                "catalog_url": None,
                "fetched_at": None,
            }
        return {
            "imported": True,
            "catalog_version": row["catalog_version"],
            "date_released": row["date_released"],
            "entry_count": row["entry_count"],
            "sha256": row["sha256"],
            "source_url": row["source_url"],
            "catalog_url": row["catalog_url"],
            "fetched_at": row["fetched_at"],
        }

    def search_kev(
        self,
        *,
        query: str | None = None,
        cve_id: str | None = None,
        ransomware_campaign: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Search a bounded local CISA snapshot. This lookup never creates alerts."""
        if not 1 <= limit <= 100:
            raise ValueError("KEV search limit must be between 1 and 100")
        if query is not None and len(query) > 128:
            raise ValueError("KEV query must be no more than 128 characters")
        if cve_id is not None and len(cve_id) > 32:
            raise ValueError("CVE identifier must be no more than 32 characters")
        if ransomware_campaign not in {None, "Known", "Unknown"}:
            raise ValueError("ransomware_campaign must be Known or Unknown")
        clauses: list[str] = []
        parameters: list[Any] = []
        if cve_id:
            clauses.append("cve_id = ?")
            parameters.append(cve_id.upper())
        elif query:
            clauses.append(
                "(cve_id LIKE ? OR vendor_project LIKE ? OR product LIKE ? "
                "OR vulnerability_name LIKE ? OR short_description LIKE ?)"
            )
            pattern = "%" + query.strip() + "%"
            parameters.extend([pattern] * 5)
        if ransomware_campaign:
            clauses.append("ransomware_campaign = ?")
            parameters.append(ransomware_campaign)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT cve_id, vendor_project, product, vulnerability_name,
                       date_added, short_description, required_action, due_date,
                       ransomware_campaign, forensic_triage, notes, cwes_json
                FROM kev_entries
                """ + where + " ORDER BY date_added DESC, cve_id LIMIT ?",
                (*parameters, limit),
            ).fetchall()
        return [
            {
                "cve_id": row["cve_id"],
                "vendor_project": row["vendor_project"],
                "product": row["product"],
                "vulnerability_name": row["vulnerability_name"],
                "date_added": row["date_added"],
                "short_description": row["short_description"],
                "required_action": row["required_action"],
                "due_date": row["due_date"],
                "ransomware_campaign": row["ransomware_campaign"],
                "forensic_triage": row["forensic_triage"],
                "notes": row["notes"],
                "cwes": json.loads(row["cwes_json"]),
            }
            for row in rows
        ]

    def close(self) -> None:
        with self._lock:
            self._connection.close()
