"""Tenant-scoped PostgreSQL store for the shared Chain2Wire SOC engine.

DEMO and LIVE use the same repository contract and table layout, but connect to
separate database URLs and tenant-scoped roles. PostgreSQL RLS is also enabled
in the migration and the session tenant is set for every transaction.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Iterable

from services.soc.models import (
    CorrelatedIncident,
    SocRecord,
    get_record_id,
    get_record_type,
    get_scenario_id,
    parse_soc_record,
)
from shared.schemas import DialecticalDecision


class SocRecordConflictError(ValueError):
    """The same tenant-scoped record identifier was submitted with new content."""


def _canonical(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
        default=str,
    )


class PostgresSocStore:
    """Shared SOC store with mandatory tenant pinning and transaction-scoped RLS."""

    def __init__(
        self,
        database_url: str,
        *,
        tenant: str,
        schema: str | None = None,
        pool: Any | None = None,
    ) -> None:
        normalized = tenant.strip().lower()
        if normalized not in {"demo", "live"}:
            raise ValueError("SOC tenant must be exactly 'demo' or 'live'")
        self.tenant = normalized.upper()
        self.schema = (schema or normalized).strip().lower()
        if not self.schema.isidentifier():
            raise ValueError("SOC PostgreSQL schema must be a safe SQL identifier")
        if pool is None:
            try:
                from psycopg_pool import ConnectionPool
                from psycopg.rows import dict_row
            except ImportError as exc:
                raise RuntimeError("install the live extra (psycopg[pool]) for PostgreSQL SOC storage") from exc
            pool = ConnectionPool(
                conninfo=database_url,
                min_size=1,
                max_size=12,
                timeout=10,
                kwargs={"autocommit": False, "row_factory": dict_row},
                open=True,
            )
        self.pool = pool

    def close(self) -> None:
        self.pool.close()

    def _set_tenant(self, conn: Any) -> None:
        # Search path and session context are transaction scoped. The
        # checksum-pinned schema migration independently hard-binds RLS to
        # this schema's DEMO/LIVE tenant; this GUC is not the security authority.
        conn.execute(f"SET LOCAL search_path TO {self.schema}, public")
        conn.execute(
            "SELECT set_config('app.soc_tenant', %s, true)",
            (self.tenant,),
        )

    @staticmethod
    def _record_payload(record: SocRecord) -> dict[str, Any]:
        return record.model_dump(mode="json")

    def check(self) -> bool:
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            conn.execute("SELECT 1").fetchone()
            conn.execute("SELECT count(*) FROM soc_records WHERE tenant_id=%s", (self.tenant,)).fetchone()
        return True

    def _audit(
        self,
        conn: Any,
        *,
        action: str,
        actor: str,
        record_id: str | None,
        payload_sha256: str | None,
        details: dict[str, Any],
    ) -> None:
        conn.execute("SELECT pg_advisory_xact_lock(731924620)")
        previous = conn.execute(
            "SELECT entry_hash FROM soc_audit_log WHERE tenant_id=%s ORDER BY audit_id DESC LIMIT 1",
            (self.tenant,),
        ).fetchone()
        previous_hash = str(previous["entry_hash"]) if previous else None
        created_at = datetime.now(timezone.utc)
        body = {
            "tenant_id": self.tenant,
            "action": action,
            "actor": actor,
            "record_id": record_id,
            "payload_sha256": payload_sha256,
            "details": details,
            "previous_hash": previous_hash,
            "created_at": created_at.isoformat(),
        }
        entry_hash = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
        conn.execute(
            """
            INSERT INTO soc_audit_log(
                tenant_id, action, actor, record_id, payload_sha256,
                details, previous_hash, entry_hash, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s)
            """,
            (
                self.tenant, action, actor, record_id, payload_sha256,
                _canonical(details), previous_hash, entry_hash, created_at,
            ),
        )

    def audit(self, action: str, details: dict[str, Any], *, actor: str = "system") -> None:
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                self._audit(
                    conn, action=action, actor=actor, record_id=None,
                    payload_sha256=hashlib.sha256(_canonical(details).encode()).hexdigest(),
                    details=details,
                )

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
        payload = self._record_payload(record)
        digest_source = idempotency_payload if idempotency_payload is not None else payload
        digest = hashlib.sha256(
            _canonical({"record_type": record_type, "payload": digest_source}).encode("utf-8")
        ).hexdigest()
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                inserted = conn.execute(
                    """
                    INSERT INTO soc_records(
                        tenant_id, record_id, record_type, scenario_id,
                        payload, payload_sha256
                    ) VALUES (%s, %s, %s, %s, %s::jsonb, %s)
                    ON CONFLICT (tenant_id, record_id) DO NOTHING
                    RETURNING record_id
                    """,
                    (self.tenant, record_id, record_type, scenario_id, _canonical(payload), digest),
                ).fetchone()
                if inserted:
                    self._audit(
                        conn, action="record.ingested", actor="ingestor",
                        record_id=record_id, payload_sha256=digest,
                        details={"record_type": record_type, "scenario_id": scenario_id},
                    )
                    return True
                existing = conn.execute(
                    """
                    SELECT record_type, payload_sha256 FROM soc_records
                    WHERE tenant_id=%s AND record_id=%s
                    """,
                    (self.tenant, record_id),
                ).fetchone()
                if not existing or existing["record_type"] != record_type or str(existing["payload_sha256"]).strip() != digest:
                    raise SocRecordConflictError(
                        f"record_id {record_id!r} already exists in {self.tenant} with different content"
                    )
                self._audit(
                    conn, action="record.duplicate", actor="ingestor",
                    record_id=record_id, payload_sha256=digest,
                    details={"record_type": record_type},
                )
                return False

    def add_records_atomic(
        self,
        records: list[tuple[str, SocRecord, dict[str, Any]]],
    ) -> tuple[int, int]:
        if not records:
            raise ValueError("records batch must not be empty")
        if len(records) > 100:
            raise ValueError("records batch exceeds 100 items")
        prepared = []
        for record_type, record, request_payload in records:
            if record_type != get_record_type(record):
                raise ValueError("record_type does not match validated SOC record")
            record_id = get_record_id(record)
            scenario_id = get_scenario_id(record)
            payload = self._record_payload(record)
            digest = hashlib.sha256(
                _canonical({"record_type": record_type, "payload": request_payload}).encode("utf-8")
            ).hexdigest()
            prepared.append((record_id, record_type, scenario_id, payload, digest))
        inserted_count = 0
        duplicate_count = 0
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                for record_id, record_type, scenario_id, payload, digest in prepared:
                    inserted = conn.execute(
                        """
                        INSERT INTO soc_records(
                            tenant_id, record_id, record_type, scenario_id,
                            payload, payload_sha256
                        ) VALUES (%s, %s, %s, %s, %s::jsonb, %s)
                        ON CONFLICT (tenant_id, record_id) DO NOTHING
                        RETURNING record_id
                        """,
                        (self.tenant, record_id, record_type, scenario_id, _canonical(payload), digest),
                    ).fetchone()
                    if inserted:
                        inserted_count += 1
                        self._audit(
                            conn, action="record.ingested", actor="ingestor",
                            record_id=record_id, payload_sha256=digest,
                            details={"record_type": record_type, "scenario_id": scenario_id},
                        )
                    else:
                        existing = conn.execute(
                            """
                            SELECT record_type, payload_sha256 FROM soc_records
                            WHERE tenant_id=%s AND record_id=%s
                            """,
                            (self.tenant, record_id),
                        ).fetchone()
                        if (
                            not existing
                            or existing["record_type"] != record_type
                            or str(existing["payload_sha256"]).strip() != digest
                        ):
                            raise SocRecordConflictError(
                                f"record_id {record_id!r} already exists in {self.tenant} with different content"
                            )
                        duplicate_count += 1
                        self._audit(
                            conn, action="record.duplicate", actor="ingestor",
                            record_id=record_id, payload_sha256=digest,
                            details={"record_type": record_type},
                        )
        return inserted_count, duplicate_count

    @staticmethod
    def _decode_rows(rows: list[dict[str, Any]]) -> list[SocRecord]:
        return [
            parse_soc_record(row["record_type"], row["payload"])
            for row in rows
        ]

    def records_for_scenario(self, scenario_id: str) -> list[SocRecord]:
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            rows = conn.execute(
                """
                SELECT record_type, payload FROM soc_records
                WHERE tenant_id=%s AND scenario_id=%s
                ORDER BY record_id
                """,
                (self.tenant, scenario_id),
            ).fetchall()
        return self._decode_rows(rows)

    def records_by_type(self, record_type: str, limit: int = 100) -> list[SocRecord]:
        if not record_type.strip() or not 1 <= limit <= 500:
            raise ValueError("record_type must be non-empty and limit between 1 and 500")
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            rows = conn.execute(
                """
                SELECT record_type, payload FROM soc_records
                WHERE tenant_id=%s AND record_type=%s
                ORDER BY created_at DESC LIMIT %s
                """,
                (self.tenant, record_type, limit),
            ).fetchall()
        return self._decode_rows(rows)

    def records_by_ids(self, record_ids: Iterable[str]) -> list[SocRecord]:
        ids = sorted(set(record_ids))
        if not ids:
            return []
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            rows = conn.execute(
                """
                SELECT record_type, payload FROM soc_records
                WHERE tenant_id=%s AND record_id = ANY(%s)
                ORDER BY record_id
                """,
                (self.tenant, ids),
            ).fetchall()
        return self._decode_rows(rows)

    def records_for_graph(
        self,
        limit: int = 1000,
        *,
        scenario_id: str | None = None,
        record_type: str | None = None,
    ) -> tuple[list[SocRecord], bool]:
        if not 1 <= limit <= 2000:
            raise ValueError("graph record limit must be between 1 and 2000")
        if record_type is not None and record_type not in {
            "pull_request", "build_scenario", "zeek_connection", "code_alert",
            "flow_alert", "code_static_candidate", "flow_drift_observation",
            "security_telemetry", "sigma_rule_match", "sandbox_verdict",
        }:
            raise ValueError("unsupported record_type filter")
        clauses = ["tenant_id=%s"]
        params: list[Any] = [self.tenant]
        if scenario_id is not None:
            clauses.append("scenario_id=%s")
            params.append(scenario_id)
        if record_type is not None:
            clauses.append("record_type=%s")
            params.append(record_type)
        params.append(limit + 1)
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            rows = conn.execute(
                """
                SELECT record_type, payload FROM soc_records
                WHERE """ + " AND ".join(clauses) + """
                ORDER BY created_at DESC LIMIT %s
                """,
                tuple(params),
            ).fetchall()
        truncated = len(rows) > limit
        return self._decode_rows(rows[:limit]), truncated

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
        if not 1 <= limit <= 500 or offset < 0:
            raise ValueError("limit must be 1-500 and offset non-negative")
        clauses = ["tenant_id=%s", "record_type='security_telemetry'"]
        params: list[Any] = [self.tenant]
        for key, value in (
            ("category", category), ("outcome", outcome),
        ):
            if value:
                clauses.append(f"payload->>'{key}'=%s")
                params.append(value)
        if severity_min is not None:
            clauses.append("(payload->>'severity')::int >= %s")
            params.append(severity_min)
        if severity_max is not None:
            clauses.append("(payload->>'severity')::int <= %s")
            params.append(severity_max)
        if start_time:
            clauses.append("payload->>'timestamp' >= %s")
            params.append(start_time)
        if end_time:
            clauses.append("payload->>'timestamp' <= %s")
            params.append(end_time)
        if query:
            clauses.append(
                """(payload->>'source_name' ILIKE %s OR payload->>'host_name' ILIKE %s
                   OR payload->>'user_name' ILIKE %s OR payload->>'process_name' ILIKE %s
                   OR payload->>'message' ILIKE %s OR payload->>'commit_sha' ILIKE %s
                   OR payload->>'build_id' ILIKE %s)"""
            )
            params.extend([f"%{query}%"] * 7)
        where = " AND ".join(clauses)
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            count_row = conn.execute(
                "SELECT count(*) AS total FROM soc_records WHERE " + where,
                tuple(params),
            ).fetchone()
            rows = conn.execute(
                """
                SELECT record_type, payload FROM soc_records WHERE """ + where + """
                ORDER BY created_at DESC LIMIT %s OFFSET %s
                """,
                (*params, limit, offset),
            ).fetchall()
        return self._decode_rows(rows), int(count_row["total"])

    def save_incident(self, incident: CorrelatedIncident) -> None:
        payload = _canonical(incident.model_dump(mode="json"))
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                conn.execute(
                    """
                    INSERT INTO soc_incidents(tenant_id, incident_id, scenario_id, payload)
                    VALUES (%s, %s, %s, %s::jsonb)
                    ON CONFLICT (tenant_id, incident_id)
                    DO UPDATE SET payload=EXCLUDED.payload, updated_at=now()
                    """,
                    (self.tenant, incident.incident_id, incident.scenario_id, payload),
                )
                self._audit(
                    conn, action="incident.correlated", actor="engine",
                    record_id=incident.incident_id,
                    payload_sha256=hashlib.sha256(payload.encode()).hexdigest(),
                    details={"scenario_id": incident.scenario_id, "record_count": len(incident.record_ids)},
                )

    def get_incident_by_scenario(self, scenario_id: str) -> CorrelatedIncident | None:
        """Return the latest tenant-scoped incident for one investigation scope."""
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            row = conn.execute(
                """
                SELECT payload FROM soc_incidents
                WHERE tenant_id=%s AND scenario_id=%s
                ORDER BY updated_at DESC, created_at DESC
                LIMIT 1
                """,
                (self.tenant, scenario_id),
            ).fetchone()
        return CorrelatedIncident.model_validate(row["payload"]) if row else None

    def get_incident(self, incident_id: str) -> CorrelatedIncident | None:
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            row = conn.execute(
                "SELECT payload FROM soc_incidents WHERE tenant_id=%s AND incident_id=%s",
                (self.tenant, incident_id),
            ).fetchone()
        return CorrelatedIncident.model_validate(row["payload"]) if row else None

    def save_decision(self, decision: DialecticalDecision) -> None:
        payload = _canonical(decision.model_dump(mode="json"))
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                conn.execute(
                    """
                    INSERT INTO soc_decisions(tenant_id, incident_id, payload)
                    VALUES (%s, %s, %s::jsonb)
                    ON CONFLICT (tenant_id, incident_id)
                    DO UPDATE SET payload=EXCLUDED.payload, updated_at=now()
                    """,
                    (self.tenant, decision.incident_id, payload),
                )
                self._audit(
                    conn, action="incident.triaged", actor="engine",
                    record_id=decision.incident_id,
                    payload_sha256=hashlib.sha256(payload.encode()).hexdigest(),
                    details={"final_verdict": decision.final_verdict},
                )

    def get_decision(self, incident_id: str) -> DialecticalDecision | None:
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            row = conn.execute(
                "SELECT payload FROM soc_decisions WHERE tenant_id=%s AND incident_id=%s",
                (self.tenant, incident_id),
            ).fetchone()
        return DialecticalDecision.model_validate(row["payload"]) if row else None

    def list_incidents(self, limit: int = 100) -> list[CorrelatedIncident]:
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            rows = conn.execute(
                """
                SELECT payload FROM soc_incidents WHERE tenant_id=%s
                ORDER BY created_at DESC LIMIT %s
                """,
                (self.tenant, limit),
            ).fetchall()
        return [CorrelatedIncident.model_validate(row["payload"]) for row in rows]

    def search_kev(self, **_kwargs: Any) -> tuple[list[dict[str, Any]], int]:
        return [], 0

    def kev_feed_status(self) -> dict[str, Any]:
        return {"imported": False, "entry_count": 0, "source": "not configured for this tenant store"}

    def malicious_package_feed_status(self) -> dict[str, Any]:
        return {"imported": False, "entry_count": 0, "source": "not configured for this tenant store"}

    def openssf_malicious_package_feed_status(self) -> dict[str, Any]:
        return {"imported": False, "entry_count": 0, "source": "not configured for this tenant store"}

    def lookup_malicious_package(self, **_kwargs: Any) -> dict[str, Any]:
        return {"matched": False, "source": None}

    def lookup_openssf_malicious_package(self, **_kwargs: Any) -> dict[str, Any]:
        return {"matched": False, "source": None}

    def get_demo_epoch(self) -> int:
        if self.tenant != "DEMO":
            raise PermissionError("demo state is not available in LIVE")
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            row = conn.execute(
                "SELECT epoch FROM soc_demo_state WHERE tenant_id='DEMO'"
            ).fetchone()
        return int(row["epoch"]) if row else 1

    def reset_demo_state(self) -> dict[str, int]:
        if self.tenant != "DEMO":
            raise PermissionError("reset is only permitted for the DEMO tenant")
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                records = conn.execute("DELETE FROM soc_records WHERE tenant_id='DEMO'").rowcount
                decisions = conn.execute("DELETE FROM soc_decisions WHERE tenant_id='DEMO'").rowcount
                incidents = conn.execute("DELETE FROM soc_incidents WHERE tenant_id='DEMO'").rowcount
                runs = conn.execute("DELETE FROM soc_demo_runs WHERE tenant_id='DEMO'").rowcount
                epoch = conn.execute(
                    """
                    UPDATE soc_demo_state SET epoch=epoch+1, updated_at=now()
                    WHERE tenant_id='DEMO' RETURNING epoch
                    """
                ).fetchone()["epoch"]
                summary = {
                    "records_deleted": records,
                    "decisions_deleted": decisions,
                    "incidents_deleted": incidents,
                    "runs_deleted": runs,
                    "new_epoch": int(epoch),
                }
                self._audit(
                    conn, action="demo.reset", actor="demo_operator",
                    record_id=None, payload_sha256=None, details=summary,
                )
        return summary

    def create_demo_run(
        self, run_id: str, scenario_id: str, scenario: str, *, epoch: int
    ) -> None:
        if self.tenant != "DEMO":
            raise PermissionError("demo scenarios are disabled outside DEMO")
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                conn.execute(
                    """
                    INSERT INTO soc_demo_runs(tenant_id, run_id, scenario_id, scenario, status, result)
                    VALUES ('DEMO', %s, %s, %s, 'QUEUED', %s::jsonb)
                    """,
                    (run_id, scenario_id, scenario, _canonical({"epoch": epoch})),
                )
                self._audit(
                    conn, action="demo.scenario.queued", actor="demo_simulator",
                    record_id=run_id, payload_sha256=None,
                    details={"scenario": scenario, "scenario_id": scenario_id, "epoch": epoch},
                )

    def record_demo_event(
        self, run_id: str, *, stage: str, status: str, payload: dict[str, Any] | None = None
    ) -> None:
        if self.tenant != "DEMO":
            raise PermissionError("demo events are disabled outside DEMO")
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                conn.execute(
                    """
                    INSERT INTO soc_demo_run_events(tenant_id, run_id, stage, status, payload)
                    VALUES ('DEMO', %s, %s, %s, %s::jsonb)
                    """,
                    (run_id, stage[:64], status[:32], _canonical(payload or {})),
                )
                conn.execute(
                    """
                    UPDATE soc_demo_runs SET status='RUNNING', updated_at=now()
                    WHERE tenant_id='DEMO' AND run_id=%s AND status='QUEUED'
                    """,
                    (run_id,),
                )

    def update_demo_run(self, run_id: str, *, status: str, result: dict[str, Any] | None = None) -> None:
        if self.tenant != "DEMO":
            raise PermissionError("demo scenarios are disabled outside DEMO")
        if status not in {"QUEUED", "RUNNING", "COMPLETED", "FAILED", "RESET"}:
            raise ValueError("invalid demo run state")
        payload = _canonical(result or {})
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                updated = conn.execute(
                    """
                    UPDATE soc_demo_runs SET status=%s, result=%s::jsonb, updated_at=now()
                    WHERE tenant_id='DEMO' AND run_id=%s
                      AND status IN ('QUEUED', 'RUNNING')
                    RETURNING run_id
                    """,
                    (status, payload, run_id),
                ).fetchone()
                if updated:
                    self._audit(
                        conn, action="demo.scenario." + status.lower(), actor="demo_worker",
                        record_id=run_id,
                        payload_sha256=hashlib.sha256(payload.encode()).hexdigest(),
                        details={"status": status},
                    )

    def complete_demo_run_if_ready(
        self,
        run_id: str,
        *,
        expected_records: int,
        result: dict[str, Any] | None = None,
    ) -> bool:
        """Mark a DEMO run complete only after every distinct event is durably ingested."""
        if self.tenant != "DEMO":
            raise PermissionError("demo run completion is disabled outside DEMO")
        if not 1 <= int(expected_records) <= 100:
            raise ValueError("expected_records must be between 1 and 100")
        with self.pool.connection() as conn:
            with conn.transaction():
                self._set_tenant(conn)
                run = conn.execute(
                    """
                    SELECT status, result->>'epoch' AS run_epoch
                    FROM soc_demo_runs
                    WHERE tenant_id='DEMO' AND run_id=%s
                    FOR UPDATE
                    """,
                    (run_id,),
                ).fetchone()
                if not run or run["status"] not in {"QUEUED", "RUNNING"}:
                    return False
                state = conn.execute(
                    "SELECT epoch FROM soc_demo_state WHERE tenant_id='DEMO'"
                ).fetchone()
                if not state or str(run["run_epoch"]) != str(state["epoch"]):
                    return False
                count = conn.execute(
                    """
                    SELECT COUNT(DISTINCT payload->>'record_id') AS persisted_count
                    FROM soc_demo_run_events
                    WHERE tenant_id='DEMO' AND run_id=%s
                      AND stage='ingestion' AND status='COMPLETED'
                    """,
                    (run_id,),
                ).fetchone()
                if int(count["persisted_count"]) < expected_records:
                    return False
                payload = _canonical(result or {})
                updated = conn.execute(
                    """
                    UPDATE soc_demo_runs
                    SET status='COMPLETED', result=%s::jsonb, updated_at=now()
                    WHERE tenant_id='DEMO' AND run_id=%s
                      AND status IN ('QUEUED', 'RUNNING')
                    RETURNING run_id
                    """,
                    (payload, run_id),
                ).fetchone()
                if updated:
                    self._audit(
                        conn,
                        action="demo.scenario.completed",
                        actor="demo_worker",
                        record_id=run_id,
                        payload_sha256=hashlib.sha256(payload.encode("utf-8")).hexdigest(),
                        details={"persisted_records": int(count["persisted_count"]), "expected_records": expected_records},
                    )
                    return True
                return False

    def get_demo_run(self, run_id: str) -> dict[str, Any] | None:
        if self.tenant != "DEMO":
            raise PermissionError("demo run state is not available in LIVE")
        with self.pool.connection() as conn:
            self._set_tenant(conn)
            row = conn.execute(
                """
                SELECT run_id, scenario_id, scenario, status, result, created_at, updated_at
                FROM soc_demo_runs WHERE tenant_id='DEMO' AND run_id=%s
                """,
                (run_id,),
            ).fetchone()
            if not row:
                return None
            events = conn.execute(
                """
                SELECT sequence, stage, status, payload, created_at
                FROM soc_demo_run_events WHERE tenant_id='DEMO' AND run_id=%s
                ORDER BY sequence
                """,
                (run_id,),
            ).fetchall()
        return {**row, "result": row["result"] or {}, "events": events}
