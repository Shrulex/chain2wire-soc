"""SQLite-backed CPU/mock SOC record and incident store."""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Iterable

from shared.schemas import DialecticalDecision
from shared.sqlite_security import open_database
from services.soc.policy import (
    TriagePolicySettings,
    default_triage_policy,
)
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
                CREATE TABLE IF NOT EXISTS malicious_package_entries (
                    ecosystem TEXT NOT NULL,
                    normalized_name TEXT NOT NULL,
                    package_name TEXT NOT NULL,
                    all_versions INTEGER NOT NULL CHECK(all_versions IN (0, 1)),
                    versions_json TEXT NOT NULL,
                    PRIMARY KEY(ecosystem, normalized_name)
                );
                CREATE INDEX IF NOT EXISTS idx_malicious_package_name
                    ON malicious_package_entries(ecosystem, normalized_name);
                CREATE TABLE IF NOT EXISTS malicious_package_feed_state (
                    singleton_id INTEGER PRIMARY KEY CHECK(singleton_id = 1),
                    source_repo TEXT NOT NULL,
                    source_commit TEXT NOT NULL,
                    npm_sha256 TEXT NOT NULL,
                    pypi_sha256 TEXT NOT NULL,
                    npm_entry_count INTEGER NOT NULL,
                    pypi_entry_count INTEGER NOT NULL,
                    fetched_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS openssf_malicious_package_versions (
                    report_id TEXT NOT NULL,
                    ecosystem_key TEXT NOT NULL,
                    ecosystem TEXT NOT NULL,
                    package_name TEXT NOT NULL,
                    affected_version TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    details TEXT NOT NULL,
                    references_json TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    source_sha256 TEXT NOT NULL,
                    PRIMARY KEY(report_id, ecosystem_key, package_name, affected_version)
                );
                CREATE INDEX IF NOT EXISTS idx_openssf_package_version
                    ON openssf_malicious_package_versions(ecosystem_key, package_name, affected_version);
                CREATE TABLE IF NOT EXISTS openssf_malicious_package_feed_state (
                    singleton_id INTEGER PRIMARY KEY CHECK(singleton_id = 1),
                    dataset_id TEXT NOT NULL,
                    source_repo TEXT NOT NULL,
                    source_commit TEXT NOT NULL,
                    source_license TEXT NOT NULL,
                    curated_records_sha256 TEXT NOT NULL,
                    source_hash_manifest_sha256 TEXT NOT NULL,
                    report_count INTEGER NOT NULL,
                    package_version_count INTEGER NOT NULL,
                    fetched_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS triage_policy_versions (
                    version INTEGER PRIMARY KEY CHECK(version >= 1),
                    settings_json TEXT NOT NULL,
                    sha256 TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS triage_policy_state (
                    singleton_id INTEGER PRIMARY KEY CHECK(singleton_id = 1),
                    active_version INTEGER NOT NULL,
                    FOREIGN KEY(active_version) REFERENCES triage_policy_versions(version)
                );
                """
            )
            self._ensure_default_triage_policy()

    @staticmethod
    def _canonical_json(value: dict[str, Any]) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    def _ensure_default_triage_policy(self) -> None:
        """Create the initial immutable v1 policy when the database is first opened."""
        default = default_triage_policy()
        settings_json = self._canonical_json(
            default.settings.model_dump(mode="json")
        )
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                state = self._connection.execute(
                    "SELECT active_version FROM triage_policy_state WHERE singleton_id = 1"
                ).fetchone()
                if state is None:
                    self._connection.execute(
                        """
                        INSERT OR IGNORE INTO triage_policy_versions (
                            version, settings_json, sha256, created_at
                        ) VALUES (?, ?, ?, ?)
                        """,
                        (1, settings_json, default.sha256, default.created_at.isoformat()),
                    )
                    self._connection.execute(
                        "INSERT INTO triage_policy_state (singleton_id, active_version) VALUES (1, 1)"
                    )
                self._connection.execute("COMMIT")
            except Exception:
                self._connection.execute("ROLLBACK")
                raise

    def get_active_triage_policy(self) -> dict[str, Any]:
        """Return the immutable active policy snapshot."""
        with self._lock:
            row = self._connection.execute(
                """
                SELECT v.version, v.settings_json, v.sha256, v.created_at
                FROM triage_policy_state AS s
                JOIN triage_policy_versions AS v ON v.version = s.active_version
                WHERE s.singleton_id = 1
                """
            ).fetchone()
        if row is None:
            raise RuntimeError("triage policy state is missing after store initialization")
        settings = TriagePolicySettings.model_validate(json.loads(row["settings_json"]))
        return {
            "version": int(row["version"]),
            "settings": settings.model_dump(mode="json"),
            "sha256": row["sha256"],
            "created_at": row["created_at"],
        }

    def set_active_triage_policy(
        self,
        settings: TriagePolicySettings | dict[str, Any],
    ) -> dict[str, Any]:
        """Create an immutable version and atomically activate it.

        An identical settings digest is idempotent and does not create another
        history entry. Version numbers are monotonically increasing.
        """
        parsed = (
            settings
            if isinstance(settings, TriagePolicySettings)
            else TriagePolicySettings.model_validate(settings)
        )
        settings_json = self._canonical_json(parsed.model_dump(mode="json"))
        digest = hashlib.sha256(settings_json.encode("utf-8")).hexdigest()
        created_at = datetime.now(timezone.utc).isoformat()

        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                active = self._connection.execute(
                    """
                    SELECT v.version, v.sha256
                    FROM triage_policy_state AS s
                    JOIN triage_policy_versions AS v ON v.version = s.active_version
                    WHERE s.singleton_id = 1
                    """
                ).fetchone()
                if active is None:
                    raise RuntimeError("triage policy state is not initialized")
                if active["sha256"] == digest:
                    self._connection.execute("COMMIT")
                    return self.get_active_triage_policy()

                next_version = int(
                    self._connection.execute(
                        "SELECT COALESCE(MAX(version), 0) + 1 FROM triage_policy_versions"
                    ).fetchone()[0]
                )
                self._connection.execute(
                    """
                    INSERT INTO triage_policy_versions (
                        version, settings_json, sha256, created_at
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (next_version, settings_json, digest, created_at),
                )
                self._connection.execute(
                    """
                    UPDATE triage_policy_state
                    SET active_version = ?
                    WHERE singleton_id = 1
                    """,
                    (next_version,),
                )
                self._connection.execute("COMMIT")
            except Exception:
                self._connection.execute("ROLLBACK")
                raise
        return self.get_active_triage_policy()

    def list_triage_policy_versions(self, *, limit: int = 50) -> list[dict[str, Any]]:
        """Return a bounded immutable history, newest version first."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("policy history limit must be between 1 and 100")
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT v.version, v.settings_json, v.sha256, v.created_at,
                       CASE WHEN v.version = s.active_version THEN 1 ELSE 0 END AS active
                FROM triage_policy_versions AS v
                JOIN triage_policy_state AS s ON s.singleton_id = 1
                ORDER BY v.version DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "version": int(row["version"]),
                "settings": TriagePolicySettings.model_validate(
                    json.loads(row["settings_json"])
                ).model_dump(mode="json"),
                "sha256": row["sha256"],
                "created_at": row["created_at"],
                "active": bool(row["active"]),
            }
            for row in rows
        ]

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
            cursor = self._connection.cursor()
            cursor.execute("BEGIN IMMEDIATE")
            try:
                # Acquire the SQLite write reservation before checking the key.
                # Independent API processes can therefore replay the same record
                # without racing between SELECT and INSERT.
                existing = cursor.execute(
                    "SELECT payload_sha256 FROM records WHERE record_id = ?",
                    (record_id,),
                ).fetchone()
                if existing:
                    if existing["payload_sha256"] != digest:
                        raise RecordConflictError(
                            f"record_id {record_id!r} already exists with different content"
                        )
                    cursor.execute("COMMIT")
                    return False
                cursor.execute(
                    """
                    INSERT INTO records (
                        record_id, record_type, scenario_id, payload_json, payload_sha256
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (record_id, record_type, scenario_id, payload_json, digest),
                )
                cursor.execute("COMMIT")
                return True
            except Exception:
                cursor.execute("ROLLBACK")
                raise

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

    def replace_datadog_malicious_package_catalog(
        self,
        manifests: dict[str, dict[str, Any]],
        *,
        source_repo: str,
        source_commit: str,
        fetched_at: str,
    ) -> dict[str, Any]:
        """Atomically replace both validated npm/PyPI metadata snapshots."""
        ecosystems = ("npm", "PyPI")
        values: list[tuple[str, str, str, int, str]] = []
        counts: dict[str, int] = {}
        hashes: dict[str, str] = {}
        for ecosystem in ecosystems:
            manifest = manifests.get(ecosystem)
            entries = manifest.get("entries") if isinstance(manifest, dict) else None
            digest = manifest.get("sha256") if isinstance(manifest, dict) else None
            if not isinstance(entries, list) or not entries:
                raise ValueError(f"refusing to import an empty {ecosystem} manifest")
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"{ecosystem} manifest must include a SHA-256 digest")
            counts[ecosystem] = len(entries)
            hashes[ecosystem] = digest
            seen: set[str] = set()
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError(f"{ecosystem} manifest contains a malformed entry")
                normalized_name = entry.get("normalized_name")
                package_name = entry.get("package_name")
                all_versions = entry.get("all_versions")
                versions = entry.get("versions")
                if (
                    not isinstance(normalized_name, str) or not normalized_name
                    or not isinstance(package_name, str) or not package_name
                    or not isinstance(all_versions, bool)
                    or not isinstance(versions, list)
                    or (all_versions and versions)
                    or (not all_versions and not versions)
                ):
                    raise ValueError(f"{ecosystem} manifest contains an invalid package identity")
                if normalized_name in seen:
                    raise ValueError(f"{ecosystem} manifest contains duplicate normalized package names")
                seen.add(normalized_name)
                if any(not isinstance(version, str) or not version for version in versions):
                    raise ValueError(f"{ecosystem} manifest contains an invalid version")
                values.append((
                    ecosystem,
                    normalized_name,
                    package_name,
                    int(all_versions),
                    json.dumps(sorted(versions), separators=(",", ":")),
                ))

        if not isinstance(source_repo, str) or not source_repo or not isinstance(source_commit, str) or not source_commit:
            raise ValueError("malicious-package source repository and commit are required")
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                self._connection.execute("DELETE FROM malicious_package_entries")
                self._connection.executemany(
                    """
                    INSERT INTO malicious_package_entries (
                        ecosystem, normalized_name, package_name, all_versions, versions_json
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    values,
                )
                self._connection.execute(
                    """
                    INSERT INTO malicious_package_feed_state (
                        singleton_id, source_repo, source_commit, npm_sha256,
                        pypi_sha256, npm_entry_count, pypi_entry_count, fetched_at
                    ) VALUES (1, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(singleton_id) DO UPDATE SET
                        source_repo=excluded.source_repo,
                        source_commit=excluded.source_commit,
                        npm_sha256=excluded.npm_sha256,
                        pypi_sha256=excluded.pypi_sha256,
                        npm_entry_count=excluded.npm_entry_count,
                        pypi_entry_count=excluded.pypi_entry_count,
                        fetched_at=excluded.fetched_at
                    """,
                    (
                        source_repo, source_commit, hashes["npm"], hashes["PyPI"],
                        counts["npm"], counts["PyPI"], fetched_at,
                    ),
                )
                self._connection.commit()
            except Exception:
                self._connection.rollback()
                raise
        return self.malicious_package_feed_status()

    def malicious_package_feed_status(self) -> dict[str, Any]:
        """Return the immutable source revision and per-manifest integrity metadata."""
        with self._lock:
            row = self._connection.execute(
                """
                SELECT source_repo, source_commit, npm_sha256, pypi_sha256,
                       npm_entry_count, pypi_entry_count, fetched_at
                FROM malicious_package_feed_state WHERE singleton_id = 1
                """
            ).fetchone()
        if row is None:
            return {
                "imported": False,
                "source_repo": None,
                "source_commit": None,
                "npm_sha256": None,
                "pypi_sha256": None,
                "npm_entry_count": 0,
                "pypi_entry_count": 0,
                "fetched_at": None,
            }
        return {
            "imported": True,
            "source_repo": row["source_repo"],
            "source_commit": row["source_commit"],
            "npm_sha256": row["npm_sha256"],
            "pypi_sha256": row["pypi_sha256"],
            "npm_entry_count": row["npm_entry_count"],
            "pypi_entry_count": row["pypi_entry_count"],
            "fetched_at": row["fetched_at"],
        }

    def lookup_malicious_package(
        self,
        *,
        ecosystem: str,
        name: str,
        version: str,
    ) -> dict[str, Any]:
        """Look up one exact npm/PyPI package identity; absence is never a benign verdict."""
        status = self.malicious_package_feed_status()
        if not status["imported"]:
            return {
                "available": False,
                "matched": False,
                "status": "not_imported",
                "note": "No local malicious-package manifest snapshot has been imported.",
                "source_repo": None,
                "source_commit": None,
            }

        if ecosystem == "npm":
            source_ecosystem = "npm"
            normalized_name = name.casefold()
        elif ecosystem.casefold() in {"pypi", "python"}:
            source_ecosystem = "PyPI"
            normalized_name = re.sub(r"[-_.]+", "-", name).casefold()
        else:
            return {
                "available": True,
                "matched": False,
                "status": "unsupported_ecosystem",
                "note": "The imported malicious-package source covers npm and PyPI only.",
                "source_repo": status["source_repo"],
                "source_commit": status["source_commit"],
            }

        if not isinstance(version, str) or not version:
            return {
                "available": True,
                "matched": False,
                "status": "version_required",
                "note": "An exact package version is required for source matching.",
                "source_repo": status["source_repo"],
                "source_commit": status["source_commit"],
            }
        with self._lock:
            row = self._connection.execute(
                """
                SELECT package_name, all_versions, versions_json
                FROM malicious_package_entries
                WHERE ecosystem = ? AND normalized_name = ?
                """,
                (source_ecosystem, normalized_name),
            ).fetchone()

        base = {
            "available": True,
            "source_repo": status["source_repo"],
            "source_commit": status["source_commit"],
        }
        if row is None:
            return {
                **base,
                "matched": False,
                "status": "not_listed_in_source",
                "note": "No package entry was found; absence from this source is inconclusive, not proof of benignness.",
            }

        if bool(row["all_versions"]):
            return {
                **base,
                "matched": True,
                "status": "malicious_intent_all_versions",
                "package_name": row["package_name"],
                "note": "The source marks this package as published with malicious intent across versions.",
            }

        affected_versions = json.loads(row["versions_json"])
        if version in affected_versions:
            return {
                **base,
                "matched": True,
                "status": "compromised_version",
                "package_name": row["package_name"],
                "note": "The exact installed version is listed among the source's affected versions.",
            }
        return {
            **base,
            "matched": False,
            "status": "version_not_listed",
            "package_name": row["package_name"],
            "note": "The package is listed as compromised only for specified versions; this exact version is not listed. This is not a clean bill of health.",
        }

    def replace_openssf_malicious_package_catalog(
        self,
        records: list[dict[str, Any]],
        *,
        dataset_id: str,
        source_repo: str,
        source_commit: str,
        source_license: str,
        curated_records_sha256: str,
        source_hash_manifest_sha256: str,
        report_count: int,
        package_version_count: int,
        fetched_at: str,
    ) -> dict[str, Any]:
        """Atomically replace the verified positive-only OpenSSF package-version snapshot."""
        if not isinstance(records, list) or not records:
            raise ValueError("refusing to import an empty OpenSSF package report set")
        if len(records) > 100_000:
            raise ValueError("OpenSSF package report count exceeds 100000")
        for name, value in (
            ("dataset ID", dataset_id),
            ("source repository", source_repo),
            ("source commit", source_commit),
            ("source license", source_license),
            ("fetched_at", fetched_at),
        ):
            if not isinstance(value, str) or not value or len(value) > 256:
                raise ValueError(f"OpenSSF {name} is required")
        for name, digest in (
            ("curated JSONL", curated_records_sha256),
            ("source hash manifest", source_hash_manifest_sha256),
        ):
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"OpenSSF {name} SHA-256 is invalid")
        if not isinstance(report_count, int) or report_count != len(records):
            raise ValueError("OpenSSF report count does not match the imported records")
        if not isinstance(package_version_count, int) or not 0 < package_version_count <= 300_000:
            raise ValueError("OpenSSF package-version count is outside the supported limit")

        values: list[tuple[str, str, str, str, str, str, str, str, str, str]] = []
        seen_report_ids: set[str] = set()
        seen_version_rows: set[tuple[str, str, str, str]] = set()
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("OpenSSF package corpus contains a malformed record")
            report_id = record.get("report_id")
            ecosystem = record.get("ecosystem")
            package_name = record.get("package_name")
            versions = record.get("affected_versions")
            source_path = record.get("source_path")
            source_sha256 = record.get("source_sha256")
            summary = record.get("summary", "")
            details = record.get("details", "")
            references = record.get("references", [])
            if (
                not isinstance(report_id, str) or not re.fullmatch(r"MAL-[A-Za-z0-9.-]{1,64}", report_id)
                or not isinstance(ecosystem, str) or not ecosystem or len(ecosystem) > 64
                or not isinstance(package_name, str) or not package_name or len(package_name) > 512
                or not isinstance(versions, list) or not versions or len(versions) > 10000
                or not isinstance(source_path, str) or not source_path or len(source_path) > 1024
                or not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256)
                or not isinstance(summary, str) or len(summary) > 512
                or not isinstance(details, str) or len(details) > 4000
                or not isinstance(references, list) or len(references) > 50
            ):
                raise ValueError(f"OpenSSF report {report_id!r} has invalid fields")
            if report_id in seen_report_ids:
                raise ValueError(f"duplicate OpenSSF report ID: {report_id}")
            seen_report_ids.add(report_id)
            for reference in references:
                if not isinstance(reference, str) or len(reference) > 1024 or not reference.startswith("https://"):
                    raise ValueError(f"OpenSSF report {report_id} contains an invalid reference")
            for version in versions:
                if not isinstance(version, str) or not version or len(version) > 256:
                    raise ValueError(f"OpenSSF report {report_id} contains an invalid affected version")
                identity = (report_id, ecosystem.casefold(), package_name, version)
                if identity in seen_version_rows:
                    raise ValueError(f"duplicate OpenSSF package-version row: {report_id}")
                seen_version_rows.add(identity)
                values.append((
                    report_id,
                    ecosystem.casefold(),
                    ecosystem,
                    package_name,
                    version,
                    summary,
                    details,
                    json.dumps(references, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
                    source_path,
                    source_sha256,
                ))
                if len(values) > 300_000:
                    raise ValueError("OpenSSF package-version rows exceed 300000")
        if len(values) != package_version_count:
            raise ValueError("OpenSSF package-version count does not match expanded rows")

        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                self._connection.execute("DELETE FROM openssf_malicious_package_versions")
                self._connection.executemany(
                    """
                    INSERT INTO openssf_malicious_package_versions (
                        report_id, ecosystem_key, ecosystem, package_name, affected_version,
                        summary, details, references_json, source_path, source_sha256
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
                self._connection.execute(
                    """
                    INSERT INTO openssf_malicious_package_feed_state (
                        singleton_id, dataset_id, source_repo, source_commit, source_license,
                        curated_records_sha256, source_hash_manifest_sha256, report_count,
                        package_version_count, fetched_at
                    ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(singleton_id) DO UPDATE SET
                        dataset_id=excluded.dataset_id,
                        source_repo=excluded.source_repo,
                        source_commit=excluded.source_commit,
                        source_license=excluded.source_license,
                        curated_records_sha256=excluded.curated_records_sha256,
                        source_hash_manifest_sha256=excluded.source_hash_manifest_sha256,
                        report_count=excluded.report_count,
                        package_version_count=excluded.package_version_count,
                        fetched_at=excluded.fetched_at
                    """,
                    (
                        dataset_id, source_repo, source_commit, source_license,
                        curated_records_sha256, source_hash_manifest_sha256, report_count,
                        package_version_count, fetched_at,
                    ),
                )
                self._connection.commit()
            except Exception:
                self._connection.rollback()
                raise
        return self.openssf_malicious_package_feed_status()

    def openssf_malicious_package_feed_status(self) -> dict[str, Any]:
        """Return the pinned corpus identity and integrity metadata."""
        with self._lock:
            row = self._connection.execute(
                """
                SELECT dataset_id, source_repo, source_commit, source_license,
                       curated_records_sha256, source_hash_manifest_sha256,
                       report_count, package_version_count, fetched_at
                FROM openssf_malicious_package_feed_state WHERE singleton_id = 1
                """
            ).fetchone()
        if row is None:
            return {
                "imported": False,
                "dataset_id": None,
                "source_repo": None,
                "source_commit": None,
                "source_license": None,
                "curated_records_sha256": None,
                "source_hash_manifest_sha256": None,
                "report_count": 0,
                "package_version_count": 0,
                "fetched_at": None,
            }
        return {
            "imported": True,
            "dataset_id": row["dataset_id"],
            "source_repo": row["source_repo"],
            "source_commit": row["source_commit"],
            "source_license": row["source_license"],
            "curated_records_sha256": row["curated_records_sha256"],
            "source_hash_manifest_sha256": row["source_hash_manifest_sha256"],
            "report_count": row["report_count"],
            "package_version_count": row["package_version_count"],
            "fetched_at": row["fetched_at"],
        }

    def lookup_openssf_malicious_package(
        self,
        *,
        ecosystem: str,
        name: str,
        version: str,
    ) -> dict[str, Any]:
        """Exact ecosystem/name/version lookup; source absence is never benign."""
        status = self.openssf_malicious_package_feed_status()
        if not status["imported"]:
            return {
                "available": False,
                "matched": False,
                "status": "not_imported",
                "note": "No local OpenSSF malicious-package corpus has been imported.",
                "source_repo": None,
                "source_commit": None,
            }
        if (
            not isinstance(ecosystem, str) or not ecosystem
            or not isinstance(name, str) or not name
            or not isinstance(version, str) or not version
        ):
            return {
                "available": True,
                "matched": False,
                "status": "exact_identity_required",
                "note": "An exact package ecosystem, name and pinned version are required.",
                "source_repo": status["source_repo"],
                "source_commit": status["source_commit"],
            }

        ecosystem_key = ecosystem.casefold()
        with self._lock:
            exact_rows = self._connection.execute(
                """
                SELECT report_id, ecosystem, package_name, affected_version,
                       summary, details, references_json, source_path, source_sha256
                FROM openssf_malicious_package_versions
                WHERE ecosystem_key = ? AND package_name = ? AND affected_version = ?
                ORDER BY report_id LIMIT 20
                """,
                (ecosystem_key, name, version),
            ).fetchall()
            package_row = self._connection.execute(
                """
                SELECT COUNT(DISTINCT affected_version) AS version_count
                FROM openssf_malicious_package_versions
                WHERE ecosystem_key = ? AND package_name = ?
                """,
                (ecosystem_key, name),
            ).fetchone()

        base = {
            "available": True,
            "source_repo": status["source_repo"],
            "source_commit": status["source_commit"],
            "dataset_id": status["dataset_id"],
            "label": "reported_malicious_by_openssf",
            "label_semantics": "upstream report; analyst interpretation required",
            "registry_provenance": "unknown_not_proven_by_sbom",
            "analyst_review_required": True,
        }
        if exact_rows:
            reports = [
                {
                    "report_id": row["report_id"],
                    "ecosystem": row["ecosystem"],
                    "package_name": row["package_name"],
                    "affected_version": row["affected_version"],
                    "summary": row["summary"],
                    "details": row["details"][:1200],
                    "references": json.loads(row["references_json"]),
                    "source_path": row["source_path"],
                    "source_sha256": row["source_sha256"],
                }
                for row in exact_rows
            ]
            return {
                **base,
                "matched": True,
                "status": "source_listed_exact_version",
                "reports": reports,
                "reports_truncated": len(exact_rows) == 20,
                "note": (
                    "The exact package version appears in an active OpenSSF malicious-package report. "
                    "This is an upstream report label, not independently re-adjudicated ground truth. "
                    "Verify resolved registry, lockfile integrity and build provenance before disposition."
                ),
            }
        if package_row and int(package_row["version_count"]) > 0:
            return {
                **base,
                "matched": False,
                "status": "package_listed_other_versions",
                "note": (
                    "This package appears in the source, but the exact supplied version is not among "
                    "its explicit affected-version observations. This is not a clean bill of health."
                ),
            }
        return {
            **base,
            "matched": False,
            "status": "not_listed_in_source",
            "note": (
                "No exact package identity was found in this positive-only source. "
                "Absence is inconclusive and is not a benign label."
            ),
        }

    def close(self) -> None:
        with self._lock:
            self._connection.close()
