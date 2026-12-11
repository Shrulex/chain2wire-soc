"""SQLite-backed CPU/mock SOC record and incident store."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone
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

    def search_security_telemetry(
        self,
        *,
        query: str | None = None,
        category: str | None = None,
        outcome: str | None = None,
        severity_min: int | None = None,
        severity_max: int | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[SocRecord], int]:
        """Search normalized telemetry in SQLite with bounded filters and paging."""
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        if not 0 <= offset <= 100_000:
            raise ValueError("offset must be between 0 and 100000")
        if query is not None and len(query) > 128:
            raise ValueError("query must be no more than 128 characters")
        if category is not None and (not category.strip() or len(category) > 64):
            raise ValueError("category must contain 1–64 characters")
        if outcome is not None and outcome not in {"success", "failure", "unknown"}:
            raise ValueError("outcome must be success, failure or unknown")
        for name, value in (("severity_min", severity_min), ("severity_max", severity_max)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 10):
                raise ValueError(f"{name} must be an integer between 0 and 10")
        if severity_min is not None and severity_max is not None and severity_min > severity_max:
            raise ValueError("severity_min must not exceed severity_max")

        def normalized_time(value: str | None, field: str) -> str | None:
            if value is None or not value.strip():
                return None
            try:
                parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(f"{field} must be an ISO 8601 timestamp") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError(f"{field} must include a timezone offset")
            return parsed.astimezone(timezone.utc).isoformat()

        start = normalized_time(start_time, "start_time")
        end = normalized_time(end_time, "end_time")
        if start and end and datetime.fromisoformat(start) > datetime.fromisoformat(end):
            raise ValueError("start_time must not be later than end_time")

        clauses = ["record_type = 'security_telemetry'"]
        parameters: list[Any] = []
        if query and query.strip():
            needle = "%" + query.strip().casefold() + "%"
            fields = (
                "record_id",
                "scenario_id",
                "source_name",
                "source_format",
                "category",
                "action",
                "host_name",
                "user_name",
                "process_name",
                "executable",
                "command_line",
                "src_ip",
                "dst_ip",
                "message",
                "canonical_record_sha256",
                "pr_id",
                "commit_sha",
                "build_id",
                "container_id",
            )
            matches = ["lower(record_id) LIKE ?", "lower(scenario_id) LIKE ?"]
            parameters.extend([needle, needle])
            for field in fields[2:]:
                matches.append(f"lower(coalesce(json_extract(payload_json, '$.{field}'), '')) LIKE ?")
                parameters.append(needle)
            clauses.append("(" + " OR ".join(matches) + ")")
        if category is not None:
            clauses.append("lower(json_extract(payload_json, '$.category')) = lower(?)")
            parameters.append(category.strip())
        if outcome is not None:
            clauses.append("json_extract(payload_json, '$.outcome') = ?")
            parameters.append(outcome)
        if severity_min is not None:
            clauses.append("CAST(json_extract(payload_json, '$.severity') AS INTEGER) >= ?")
            parameters.append(severity_min)
        if severity_max is not None:
            clauses.append("CAST(json_extract(payload_json, '$.severity') AS INTEGER) <= ?")
            parameters.append(severity_max)
        if start is not None:
            clauses.append("julianday(json_extract(payload_json, '$.timestamp')) >= julianday(?)")
            parameters.append(start)
        if end is not None:
            clauses.append("julianday(json_extract(payload_json, '$.timestamp')) <= julianday(?)")
            parameters.append(end)
        where = " AND ".join(clauses)

        with self._lock:
            total_row = self._connection.execute(
                "SELECT COUNT(*) AS total FROM records WHERE " + where,
                parameters,
            ).fetchone()
            rows = self._connection.execute(
                """
                SELECT record_type, payload_json FROM records
                WHERE """ + where + """
                ORDER BY julianday(json_extract(payload_json, '$.timestamp')) DESC, rowid DESC
                LIMIT ? OFFSET ?
                """,
                (*parameters, limit, offset),
            ).fetchall()
        records = [
            parse_soc_record(row["record_type"], json.loads(row["payload_json"]))
            for row in rows
        ]
        return records, int(total_row["total"])

    def records_for_graph(
        self,
        limit: int = 1000,
        *,
        scenario_id: str | None = None,
        record_type: str | None = None,
    ) -> tuple[list[SocRecord], bool]:
        """Return a bounded newest-first evidence snapshot for graph inspection."""
        if not 1 <= limit <= 2000:
            raise ValueError("graph record limit must be between 1 and 2000")
        if scenario_id is not None and (
            not scenario_id.strip() or len(scenario_id) > 128
            or any(ord(character) < 32 or ord(character) == 127 for character in scenario_id)
        ):
            raise ValueError("scenario_id must be 1–128 printable characters")
        supported_types = {
            "pull_request", "build_scenario", "zeek_connection", "code_alert",
            "flow_alert", "flow_drift_observation", "security_telemetry", "sandbox_verdict",
        }
        if record_type is not None and record_type not in supported_types:
            raise ValueError("unsupported record_type filter")
        clauses: list[str] = []
        parameters: list[Any] = []
        if scenario_id is not None:
            clauses.append("scenario_id = ?")
            parameters.append(scenario_id.strip())
        if record_type is not None:
            clauses.append("record_type = ?")
            parameters.append(record_type)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT record_type, payload_json FROM records
                """ + where + """
                ORDER BY rowid DESC LIMIT ?
                """,
                (*parameters, limit + 1),
            ).fetchall()
        truncated = len(rows) > limit
        records = [
            parse_soc_record(row["record_type"], json.loads(row["payload_json"]))
            for row in rows[:limit]
        ]
        return records, truncated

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
