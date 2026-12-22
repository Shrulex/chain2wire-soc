"""PostgreSQL repository for the isolated LIVE pipeline.

All SQL is tenant-pinned to LIVE. The existing DEMO SQLite store is never
opened by this package.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from services.soc.models import parse_soc_record, get_record_id, get_record_type
from services.soc.engine import SharedSocEngine
from services.soc.postgres_store import PostgresSocStore
from shared.schemas import SecurityTelemetryEvent


class LiveRecordConflict(RuntimeError):
    """An idempotency key was reused for different source content."""


class LiveDatabaseError(RuntimeError):
    """A transient database/storage failure; the Kafka offset must not advance."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _alert_provenance(payload: dict[str, Any]) -> tuple[dict[str, str], set[str]]:
    keys: dict[str, str] = {}
    for name in ("pr_id", "commit_sha", "build_id", "container_id"):
        value = payload.get(name)
        if isinstance(value, str) and value.strip():
            keys[name] = value.strip()
    refs = {
        item for item in payload.get("evidence_refs", [])
        if isinstance(item, str) and item.strip()
    }
    return keys, refs


def _explicit_shared_keys(left: dict[str, Any], right: dict[str, Any]) -> list[str]:
    left_fields, left_refs = _alert_provenance(left)
    right_fields, right_refs = _alert_provenance(right)
    matched = sorted(
        name for name in left_fields.keys() & right_fields.keys()
        if left_fields[name] == right_fields[name]
    )
    if left_refs & right_refs:
        matched.append("evidence_refs")
    return matched


class PostgresLiveRepository:
    def __init__(self, database_url: str, *, pool: Any | None = None) -> None:
        if pool is None:
            try:
                from psycopg_pool import ConnectionPool
                from psycopg.rows import dict_row
            except ImportError as exc:
                raise RuntimeError("install the live extra (psycopg[pool]) for PostgreSQL support") from exc
            pool = ConnectionPool(
                conninfo=database_url,
                min_size=1,
                max_size=12,
                timeout=10,
                kwargs={"autocommit": False, "row_factory": dict_row},
                open=True,
            )
        self.pool = pool
        # The same typed record/correlation/graph/I-C-J engine used by DEMO is
        # active for LIVE; it writes to the dedicated live PostgreSQL schema.
        self.soc_store = PostgresSocStore(
            database_url,
            tenant="LIVE",
            schema="live",
            pool=self.pool,
        )
        self.soc_engine = SharedSocEngine(self.soc_store)

    def close(self) -> None:
        self.pool.close()

    def check(self) -> bool:
        with self.pool.connection() as conn:
            conn.execute("SELECT 1").fetchone()
            conn.execute(
                "SELECT version FROM live_schema_migrations "
                "WHERE version = '0001_live_durable_ingestion'"
            ).fetchone()
            revocation_migration = conn.execute(
                "SELECT version FROM live_schema_migrations "
                "WHERE version = '0004_live_token_revocations'"
            ).fetchone()
            if revocation_migration is None:
                raise RuntimeError("LIVE JWT revocation migration 0004 is required before API startup")
            context_migration = conn.execute(
                "SELECT version FROM live_schema_migrations "
                "WHERE version = '0005_live_context_event_types'"
            ).fetchone()
            if context_migration is None:
                raise RuntimeError("LIVE typed-context migration 0005 is required before API startup")
            association_migration = conn.execute(
                "SELECT version FROM live_schema_migrations "
                "WHERE version = '0006_live_contextual_associations'"
            ).fetchone()
            if association_migration is None:
                raise RuntimeError("LIVE contextual-associations migration 0006 is required before API startup")
        self.soc_store.check()
        return True

    def consume_rate_limit(self, scope_fingerprint: str, *, window_start: int, limit: int) -> int:
        with self.pool.connection() as conn:
            conn.execute("DELETE FROM live_rate_limits WHERE window_start < %s", (window_start - 5,))
            row = conn.execute(
                """
                INSERT INTO live_rate_limits(scope_fingerprint, window_start, request_count)
                VALUES (%s, %s, 1)
                ON CONFLICT (scope_fingerprint, window_start)
                DO UPDATE SET request_count = live_rate_limits.request_count + 1,
                              updated_at = now()
                RETURNING request_count
                """,
                (scope_fingerprint, window_start),
            ).fetchone()
            return int(row["request_count"])


    @staticmethod
    def _jti_fingerprint(token_id: str) -> str:
        if not isinstance(token_id, str) or not token_id.strip() or len(token_id) > 128:
            raise ValueError("JWT token ID must be a non-empty string of at most 128 characters")
        material = "chain2wire:LIVE:jwt:jti:" + token_id
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def is_token_revoked(self, token_id: str) -> bool:
        """Return whether a LIVE JWT jti is currently revoked.

        The database is authoritative. Callers must fail closed if this lookup
        cannot complete; there is deliberately no in-memory fail-open cache.
        """
        fingerprint = self._jti_fingerprint(token_id)
        with self.pool.connection() as conn:
            row = conn.execute(
                """
                SELECT 1
                FROM live_token_revocations
                WHERE tenant_id = 'LIVE'
                  AND jti_sha256 = %s
                  AND expires_at > now()
                LIMIT 1
                """,
                (fingerprint,),
            ).fetchone()
        return row is not None

    def revoke_token(self, token_id: str, *, actor_id: str, reason: str = "") -> dict[str, Any]:
        """Persist an idempotent LIVE JWT revocation and append an audit entry.

        JWT lifetimes are capped at one hour and verifier clock-skew leeway is
        30 seconds; retain revocations for 61 minutes after the operation.
        The raw jti is never persisted or included in audit.
        """
        fingerprint = self._jti_fingerprint(token_id)
        if not isinstance(actor_id, str) or not actor_id.strip() or len(actor_id) > 256:
            raise ValueError("revocation actor identity is invalid")
        if not isinstance(reason, str) or len(reason) > 256:
            raise ValueError("revocation reason must be at most 256 characters")
        actor_fingerprint = hashlib.sha256(
            ("chain2wire:LIVE:actor:" + actor_id).encode("utf-8")
        ).hexdigest()
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=61)
        with self.pool.connection() as conn:
            with conn.transaction():
                # Bound table growth without deleting any currently valid
                # revocation records. A newly seen jti can be revoked again.
                conn.execute(
                    "DELETE FROM live_token_revocations WHERE expires_at <= now()"
                )
                inserted = conn.execute(
                    """
                    INSERT INTO live_token_revocations(
                        tenant_id, jti_sha256, revoked_by_sha256, reason,
                        revoked_at, expires_at
                    ) VALUES ('LIVE', %s, %s, %s, %s, %s)
                    ON CONFLICT (tenant_id, jti_sha256) DO NOTHING
                    RETURNING jti_sha256, expires_at
                    """,
                    (fingerprint, actor_fingerprint, reason.strip(), now, expires_at),
                ).fetchone()
                newly_revoked = inserted is not None
                if newly_revoked:
                    effective_expiry = inserted["expires_at"]
                else:
                    existing = conn.execute(
                        """
                        SELECT expires_at
                        FROM live_token_revocations
                        WHERE tenant_id = 'LIVE'
                          AND jti_sha256 = %s
                          AND expires_at > now()
                        """,
                        (fingerprint,),
                    ).fetchone()
                    if existing is None:
                        raise RuntimeError("LIVE token revocation disappeared after idempotent insert conflict")
                    effective_expiry = existing["expires_at"]
                expiry_text = (
                    effective_expiry.isoformat()
                    if hasattr(effective_expiry, "isoformat")
                    else str(effective_expiry)
                )
                self._append_audit(
                    conn,
                    action="auth.token.revoked" if newly_revoked else "auth.token.revoke_noop",
                    actor_scope="Admin",
                    actor_fingerprint=actor_fingerprint,
                    event_id=None,
                    payload_sha256=fingerprint,
                    details={
                        "jti_sha256": fingerprint,
                        "outcome": "revoked" if newly_revoked else "already_revoked",
                        "reason": reason.strip(),
                        "expires_at": expiry_text,
                    },
                )
        return {
            "revoked": True,
            "newly_revoked": newly_revoked,
            "jti_sha256": fingerprint,
            "expires_at": expiry_text,
        }

    def _append_audit(
        self,
        conn: Any,
        *,
        action: str,
        actor_scope: str,
        actor_fingerprint: str | None,
        event_id: str | None,
        payload_sha256: str | None,
        details: dict[str, Any],
    ) -> None:
        # One serialised chain head per database. The transaction lock prevents
        # two concurrent workers from forking the tamper-evident hash chain.
        conn.execute("SELECT pg_advisory_xact_lock(731924610)")
        previous = conn.execute(
            "SELECT entry_hash FROM live_audit_log ORDER BY audit_id DESC LIMIT 1"
        ).fetchone()
        previous_hash = str(previous["entry_hash"]) if previous else None
        created_at = datetime.now(timezone.utc)
        body = {
            "tenant_id": "LIVE",
            "action": action,
            "actor_scope": actor_scope,
            "actor_fingerprint": actor_fingerprint,
            "event_id": event_id,
            "payload_sha256": payload_sha256,
            "details": details,
            "previous_hash": previous_hash,
            "created_at": created_at.isoformat(),
        }
        entry_hash = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
        conn.execute(
            """
            INSERT INTO live_audit_log(
                tenant_id, action, actor_scope, actor_fingerprint, event_id,
                payload_sha256, details, previous_hash, entry_hash, created_at
            ) VALUES ('LIVE', %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s)
            """,
            (
                action, actor_scope, actor_fingerprint, event_id, payload_sha256,
                _canonical(details), previous_hash, entry_hash, created_at,
            ),
        )

    def _insert_event(
        self,
        conn: Any,
        *,
        record_type: str,
        payload: dict[str, Any],
        raw_bucket: str,
        raw_object_key: str,
        raw_sha256: str,
        raw_size_bytes: int,
    ) -> tuple[bool, str]:
        event_id = str(payload["event_id"])
        scenario_id = str(payload["scenario_id"])
        occurred_at = payload.get("timestamp") or datetime.now(timezone.utc).isoformat()
        inserted = conn.execute(
            """
            INSERT INTO live_events(
                tenant_id, event_id, event_type, scenario_id, occurred_at,
                payload, raw_bucket, raw_object_key, raw_sha256, raw_size_bytes
            ) VALUES ('LIVE', %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s)
            ON CONFLICT (tenant_id, event_id) DO NOTHING
            RETURNING event_id
            """,
            (
                event_id, record_type, scenario_id, occurred_at, _canonical(payload),
                raw_bucket, raw_object_key, raw_sha256, raw_size_bytes,
            ),
        ).fetchone()
        if inserted:
            return True, event_id

        existing = conn.execute(
            "SELECT event_type, raw_sha256 FROM live_events WHERE tenant_id='LIVE' AND event_id=%s",
            (event_id,),
        ).fetchone()
        if not existing or str(existing["event_type"]) != record_type or str(existing["raw_sha256"]).strip() != raw_sha256:
            raise LiveRecordConflict("LIVE event_id already exists with different content")
        return False, event_id

    def persist_message(self, envelope: dict[str, Any]) -> dict[str, Any]:
        record_type = str(envelope["record_type"])
        payload = envelope["payload"]
        raw = envelope["raw_object"]
        record = (
            SecurityTelemetryEvent.model_validate(payload)
            if record_type == "security_telemetry"
            else parse_soc_record(record_type, payload)
        )
        canonical_payload = record.model_dump(mode="json")
        event_id = str(canonical_payload.get("event_id") or get_record_id(record))
        inserted = False
        actor_scope = (
            "alert:write" if record_type in {"code_alert", "flow_alert"}
            else "context:write" if record_type in {"pull_request", "build_scenario", "zeek_connection"}
            else "telemetry:write"
        )

        with self.pool.connection() as conn:
            with conn.transaction():
                inserted, event_id = self._insert_event(
                    conn,
                    record_type=record_type,
                    payload=canonical_payload,
                    raw_bucket=str(raw["bucket"]),
                    raw_object_key=str(raw["key"]),
                    raw_sha256=str(raw["sha256"]),
                    raw_size_bytes=int(raw["size_bytes"]),
                )
                if not inserted:
                    self._append_audit(
                        conn,
                        action="event.duplicate",
                        actor_scope="worker",
                        actor_fingerprint=None,
                        event_id=event_id,
                        payload_sha256=str(raw["sha256"]),
                        details={"record_type": record_type},
                    )
                else:
                    if record_type in {"code_alert", "flow_alert"}:
                        alert_id = str(getattr(record, "alert_id", None) or event_id)
                        dedup_payload = {
                            key: value
                            for key, value in canonical_payload.items()
                            if key not in {"event_id", "alert_id", "timestamp", "created_at", "updated_at"}
                        }
                        dedup_key = hashlib.sha256(
                            _canonical({"alert_type": record_type, "payload": dedup_payload}).encode("utf-8")
                        ).hexdigest()
                        duplicate_alert = conn.execute(
                            """
                            SELECT alert_id FROM live_alerts
                            WHERE tenant_id='LIVE' AND dedup_key=%s
                            """,
                            (dedup_key,),
                        ).fetchone()
                        if duplicate_alert:
                            self._append_audit(
                                conn,
                                action="alert.deduplicated",
                                actor_scope="worker",
                                actor_fingerprint=None,
                                event_id=event_id,
                                payload_sha256=str(raw["sha256"]),
                                details={
                                    "alert_id": str(duplicate_alert["alert_id"]),
                                    "dedup_key": dedup_key,
                                    "alert_type": record_type,
                                },
                            )
                        else:
                            conn.execute(
                                """
                                INSERT INTO live_alerts(
                                    tenant_id, alert_id, event_id, alert_type, scenario_id,
                                    payload, raw_bucket, raw_object_key, raw_sha256, dedup_key
                                ) VALUES ('LIVE', %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s)
                                ON CONFLICT (tenant_id, dedup_key) WHERE dedup_key IS NOT NULL DO NOTHING
                                """,
                                (
                                    alert_id, event_id, record_type, record.scenario_id,
                                    _canonical(canonical_payload), raw["bucket"], raw["key"],
                                    raw["sha256"], dedup_key,
                                ),
                            )
                    elif record_type == "security_telemetry":
                        self._attach_telemetry_context(conn, canonical_payload, event_id)

                    self._append_audit(
                        conn,
                        action="event.processed",
                        actor_scope="worker",
                        actor_fingerprint=None,
                        event_id=event_id,
                        payload_sha256=str(raw["sha256"]),
                        details={
                            "record_type": record_type,
                            "scenario_id": canonical_payload["scenario_id"],
                            "shared_engine": True,
                        },
                    )

        # Deliberately run after the durable LIVE event transaction. If the
        # shared engine fails, the worker does not commit the Kafka offset; on
        # replay this idempotent call is attempted again even for an existing
        # live_events row.
        shared_result = self.soc_engine.ingest(record_type, canonical_payload)
        shared_incident = shared_result.get("incident")
        shared_decision = shared_result.get("decision")
        if shared_incident and shared_decision:
            self._persist_shared_incident(shared_incident, shared_decision)
        return {
            "duplicate": not inserted,
            "event_id": event_id,
            "incidents_created": [shared_incident["incident_id"]] if shared_incident else [],
            "shared_engine": {
                "incident_id": shared_incident["incident_id"] if shared_incident else None,
                "final_verdict": shared_decision["final_verdict"] if shared_decision else None,
                "graph_edges": len((shared_incident or {}).get("edges", [])),
            },
        }

    def _persist_shared_incident(
        self,
        incident: dict[str, Any],
        decision: dict[str, Any],
    ) -> None:
        incident_id = str(incident["incident_id"])
        scenario_id = str(incident["scenario_id"])
        matched_keys = sorted({
            key
            for edge in incident.get("edges", [])
            for key in edge.get("matched_keys", [])
        })
        rationale = (
            str(decision.get("investigator_hypothesis", ""))
            + "\\nChallenge: "
            + str(decision.get("challenger_rebuttal", ""))
        )[:4000]
        confidence = float(decision.get("confidence", 0.5))
        status = str(decision.get("final_verdict", "NEEDS_HUMAN"))
        if status not in {"NEEDS_HUMAN", "ESCALATE_BLOCK", "DISMISS_FP"}:
            status = "NEEDS_HUMAN"

        records = self.soc_store.records_by_ids(incident.get("record_ids", []))
        severity_rank = {
            "informational": 1, "low": 2, "medium": 5, "high": 8, "critical": 10,
        }
        strongest_score = 0.5
        for record in records:
            raw_severity = getattr(record, "severity", None)
            if isinstance(raw_severity, bool):
                continue
            if isinstance(raw_severity, (int, float)):
                strongest_score = max(strongest_score, min(1.0, max(0.0, float(raw_severity) / 10.0)))
            elif isinstance(raw_severity, str):
                strongest_score = max(
                    strongest_score,
                    severity_rank.get(raw_severity.strip().lower(), 0) / 10.0,
                )
        severity = (
            "critical" if strongest_score >= 0.95 else
            "high" if strongest_score >= 0.75 else
            "medium" if strongest_score >= 0.4 else
            "low"
        )
        sla_minutes = {"critical": 15, "high": 60, "medium": 480, "low": 1440}[severity]
        sla_due_at = datetime.now(timezone.utc) + timedelta(minutes=sla_minutes)
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute(
                    """
                    INSERT INTO live_incidents(
                        tenant_id, incident_id, scenario_id, status, title,
                        rationale, confidence, matched_keys, severity,
                        severity_score, case_status, sla_due_at, contextual_associations, updated_at
                    ) VALUES (
                        'LIVE', %s, %s, %s,
                        'Shared provenance and dialectical SOC analysis',
                        %s, %s, %s::jsonb, %s, %s, 'NEW', %s, %s::jsonb, now()
                    )
                    ON CONFLICT (tenant_id, incident_id) DO UPDATE SET
                        status=EXCLUDED.status,
                        rationale=EXCLUDED.rationale,
                        confidence=EXCLUDED.confidence,
                        matched_keys=EXCLUDED.matched_keys,
                        severity=EXCLUDED.severity,
                        severity_score=GREATEST(live_incidents.severity_score, EXCLUDED.severity_score),
                        sla_due_at=LEAST(COALESCE(live_incidents.sla_due_at, EXCLUDED.sla_due_at), EXCLUDED.sla_due_at),
                        contextual_associations=EXCLUDED.contextual_associations,
                        updated_at=now()
                    """,
                    (
                        incident_id, scenario_id, status, rationale,
                        confidence, _canonical(matched_keys), severity,
                        strongest_score, sla_due_at,
                        _canonical(incident.get("contextual_associations", [])),
                    ),
                )
                for record in records:
                    record_type = get_record_type(record)
                    role = (
                        "code_alert" if record_type == "code_alert"
                        else "flow_alert" if record_type == "flow_alert"
                        else "telemetry_context"
                    )
                    record_id = get_record_id(record)
                    conn.execute(
                        """
                        INSERT INTO live_incident_evidence(
                            tenant_id, incident_id, event_id, evidence_role, matched_keys
                        ) VALUES ('LIVE', %s, %s, %s, %s::jsonb)
                        ON CONFLICT (tenant_id, incident_id, event_id) DO NOTHING
                        """,
                        (incident_id, record_id, role, _canonical(matched_keys)),
                    )

    def _correlate_alert(
        self, conn: Any, record_type: str, payload: dict[str, Any], event_id: str
    ) -> list[str]:
        opposite = "flow_alert" if record_type == "code_alert" else "code_alert"
        candidates = conn.execute(
            """
            SELECT alert_id, event_id, payload
            FROM live_alerts
            WHERE tenant_id='LIVE' AND scenario_id=%s AND alert_type=%s
            ORDER BY created_at DESC
            LIMIT 500
            """,
            (payload["scenario_id"], opposite),
        ).fetchall()
        created: list[str] = []
        for candidate in candidates:
            other_payload = candidate["payload"]
            matched = _explicit_shared_keys(payload, other_payload)
            if not matched:
                continue
            other_event_id = str(candidate["event_id"])
            pair = sorted([event_id, other_event_id])
            incident_id = "live-" + hashlib.sha256(
                (pair[0] + "|" + pair[1] + "|" + "|".join(matched)).encode("utf-8")
            ).hexdigest()[:32]
            code_id = event_id if record_type == "code_alert" else other_event_id
            flow_id = event_id if record_type == "flow_alert" else other_event_id
            conn.execute(
                """
                INSERT INTO live_incidents(
                    tenant_id, incident_id, scenario_id, status, title, rationale, matched_keys
                ) VALUES (
                    'LIVE', %s, %s, 'NEEDS_HUMAN',
                    'Cross-layer code/flow evidence requires investigation',
                    'Exact provenance or evidence references connect one code alert and one flow alert. No verifier verdict is implied.',
                    %s::jsonb
                )
                ON CONFLICT (tenant_id, incident_id) DO NOTHING
                """,
                (incident_id, payload["scenario_id"], _canonical(matched)),
            )
            conn.execute(
                """
                INSERT INTO live_incident_evidence(tenant_id, incident_id, event_id, evidence_role, matched_keys)
                VALUES
                    ('LIVE', %s, %s, 'code_alert', %s::jsonb),
                    ('LIVE', %s, %s, 'flow_alert', %s::jsonb)
                ON CONFLICT (tenant_id, incident_id, event_id) DO NOTHING
                """,
                (incident_id, code_id, _canonical(matched), incident_id, flow_id, _canonical(matched)),
            )
            created.append(incident_id)
        return sorted(set(created))

    def _attach_telemetry_context(
        self, conn: Any, payload: dict[str, Any], event_id: str
    ) -> list[str]:
        rows = conn.execute(
            """
            SELECT i.incident_id, a.payload
            FROM live_incidents i
            JOIN live_incident_evidence ie
              ON ie.tenant_id=i.tenant_id AND ie.incident_id=i.incident_id
            JOIN live_alerts a
              ON a.tenant_id=ie.tenant_id AND a.event_id=ie.event_id
            WHERE i.tenant_id='LIVE' AND i.scenario_id=%s
            ORDER BY i.created_at DESC
            LIMIT 1000
            """,
            (payload["scenario_id"],),
        ).fetchall()
        linked: list[str] = []
        for row in rows:
            matched = _explicit_shared_keys(payload, row["payload"])
            if not matched:
                continue
            conn.execute(
                """
                INSERT INTO live_incident_evidence(tenant_id, incident_id, event_id, evidence_role, matched_keys)
                VALUES ('LIVE', %s, %s, 'telemetry_context', %s::jsonb)
                ON CONFLICT (tenant_id, incident_id, event_id) DO NOTHING
                """,
                (row["incident_id"], event_id, _canonical(matched)),
            )
            linked.append(str(row["incident_id"]))
        return sorted(set(linked))

    def quarantine(self, metadata: dict[str, Any], *, reason_code: str) -> None:
        safe_details = {
            key: metadata.get(key)
            for key in (
                "source_topic", "source_partition", "source_offset", "event_id",
                "record_type", "payload_sha256", "payload_bytes",
            )
        }
        safe_details["reason_code"] = reason_code[:80]
        with self.pool.connection() as conn:
            with conn.transaction():
                self._append_audit(
                    conn,
                    action="message.quarantined",
                    actor_scope="worker",
                    actor_fingerprint=None,
                    event_id=str(metadata.get("event_id")) if metadata.get("event_id") else None,
                    payload_sha256=str(metadata.get("payload_sha256")) if metadata.get("payload_sha256") else None,
                    details=safe_details,
                )
                conn.execute(
                    """
                    INSERT INTO live_worker_heartbeats(worker_id, quarantined_count)
                    VALUES ('live-consumer', 1)
                    ON CONFLICT (worker_id) DO UPDATE
                    SET last_seen=now(), quarantined_count=live_worker_heartbeats.quarantined_count+1
                    """
                )

    def heartbeat(self, *, processed: bool = False, event_id: str | None = None, error_class: str | None = None) -> None:
        with self.pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO live_worker_heartbeats(worker_id, processed_count, last_event_id, last_error_class)
                VALUES ('live-consumer', %s, %s, %s)
                ON CONFLICT (worker_id) DO UPDATE
                SET last_seen=now(),
                    processed_count=live_worker_heartbeats.processed_count + EXCLUDED.processed_count,
                    last_event_id=COALESCE(EXCLUDED.last_event_id, live_worker_heartbeats.last_event_id),
                    last_error_class=EXCLUDED.last_error_class
                """,
                (1 if processed else 0, event_id, error_class),
            )

    def overview(self) -> dict[str, Any]:
        with self.pool.connection() as conn:
            counts = conn.execute(
                """
                SELECT
                  (SELECT count(*) FROM live_events WHERE tenant_id='LIVE') AS telemetry_events,
                  (SELECT count(*) FROM live_alerts WHERE tenant_id='LIVE') AS alerts,
                  (SELECT count(*) FROM live_incidents WHERE tenant_id='LIVE') AS incidents,
                  (SELECT count(*) FROM live_incidents WHERE tenant_id='LIVE' AND status='NEEDS_HUMAN') AS needs_human
                """
            ).fetchone()
            heartbeat = conn.execute(
                "SELECT last_seen, processed_count, quarantined_count FROM live_worker_heartbeats WHERE worker_id='live-consumer'"
            ).fetchone()
            return {
                "mode": "LIVE",
                "tenant_id": "LIVE",
                "telemetry_events": int(counts["telemetry_events"]),
                "alerts": int(counts["alerts"]),
                "incidents": int(counts["incidents"]),
                "needs_human": int(counts["needs_human"]),
                "worker": {
                    "last_seen": heartbeat["last_seen"].isoformat() if heartbeat else None,
                    "processed_count": int(heartbeat["processed_count"]) if heartbeat else 0,
                    "quarantined_count": int(heartbeat["quarantined_count"]) if heartbeat else 0,
                },
            }

    def list_incidents(self, limit: int = 100) -> list[dict[str, Any]]:
        bounded = max(1, min(int(limit), 500))
        with self.pool.connection() as conn:
            rows = conn.execute(
                """
                SELECT incident_id, scenario_id, status, title, rationale, confidence,
                       matched_keys, contextual_associations, severity, severity_score, case_status, assigned_to,
                       assigned_by, sla_due_at, acknowledged_at, resolved_at,
                       last_operator_update_at, created_at, updated_at
                FROM live_incidents
                WHERE tenant_id='LIVE'
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (bounded,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_incident(self, incident_id: str) -> dict[str, Any] | None:
        with self.pool.connection() as conn:
            incident = conn.execute(
                """
                SELECT incident_id, scenario_id, status, title, rationale, confidence,
                       matched_keys, contextual_associations, severity, severity_score, case_status, assigned_to,
                       assigned_by, sla_due_at, acknowledged_at, resolved_at,
                       last_operator_update_at, created_at, updated_at
                FROM live_incidents
                WHERE tenant_id='LIVE' AND incident_id=%s
                """,
                (incident_id,),
            ).fetchone()
            if not incident:
                return None
            evidence = conn.execute(
                """
                SELECT ie.event_id, ie.evidence_role, ie.matched_keys, e.event_type,
                       e.occurred_at, e.raw_bucket, e.raw_object_key, e.raw_sha256
                FROM live_incident_evidence ie
                JOIN live_events e ON e.tenant_id=ie.tenant_id AND e.event_id=ie.event_id
                WHERE ie.tenant_id='LIVE' AND ie.incident_id=%s
                ORDER BY ie.linked_at
                """,
                (incident_id,),
            ).fetchall()
            result = dict(incident)
            result["evidence"] = [dict(row) for row in evidence]
            return result

    def update_case(
        self,
        incident_id: str,
        *,
        actor_id: str,
        actor_role: str,
        case_status: str | None = None,
        assigned_to: str | None = None,
    ) -> dict[str, Any] | None:
        """Update analyst workflow fields without changing the detector verdict."""
        allowed = {
            "NEW", "ACKNOWLEDGED", "INVESTIGATING",
            "ESCALATED", "RESOLVED", "CLOSED",
        }
        if case_status is not None and case_status not in allowed:
            raise ValueError("unsupported LIVE case status")
        if assigned_to is not None:
            assigned_to = assigned_to.strip()
            if not assigned_to or len(assigned_to) > 256:
                raise ValueError("assigned_to must contain 1-256 non-whitespace characters")
        if not actor_id.strip() or len(actor_id) > 256:
            raise ValueError("actor_id must contain 1-256 characters")
        transitions = {
            "NEW": {"ACKNOWLEDGED", "INVESTIGATING", "ESCALATED", "RESOLVED"},
            "ACKNOWLEDGED": {"INVESTIGATING", "ESCALATED", "RESOLVED"},
            "INVESTIGATING": {"ACKNOWLEDGED", "ESCALATED", "RESOLVED"},
            "ESCALATED": {"ACKNOWLEDGED", "INVESTIGATING", "RESOLVED"},
            "RESOLVED": {"INVESTIGATING", "CLOSED"},
            "CLOSED": set(),
        }
        with self.pool.connection() as conn:
            with conn.transaction():
                current = conn.execute(
                    """
                    SELECT incident_id, scenario_id, status, title, rationale,
                           confidence, matched_keys, severity, severity_score,
                           case_status, assigned_to, assigned_by, sla_due_at,
                           acknowledged_at, resolved_at, last_operator_update_at,
                           created_at, updated_at
                    FROM live_incidents
                    WHERE tenant_id='LIVE' AND incident_id=%s
                    FOR UPDATE
                    """,
                    (incident_id,),
                ).fetchone()
                if not current:
                    return None
                previous_case_status = str(current["case_status"])
                next_case_status = case_status or previous_case_status
                if case_status and case_status != previous_case_status:
                    if case_status not in transitions.get(previous_case_status, set()):
                        raise ValueError(
                            f"invalid case transition {previous_case_status} -> {case_status}"
                        )
                if previous_case_status == "CLOSED" and assigned_to is not None:
                    raise ValueError("a CLOSED case cannot be reassigned")
                actor_fingerprint = hashlib.sha256(actor_id.encode("utf-8")).hexdigest()
                updated = conn.execute(
                    """
                    UPDATE live_incidents
                    SET case_status=%s,
                        assigned_to=COALESCE(%s, assigned_to),
                        assigned_by=CASE WHEN %s IS NULL THEN assigned_by ELSE %s END,
                        acknowledged_at=CASE
                            WHEN %s='ACKNOWLEDGED' AND acknowledged_at IS NULL THEN now()
                            ELSE acknowledged_at END,
                        resolved_at=CASE
                            WHEN %s IN ('RESOLVED', 'CLOSED') AND resolved_at IS NULL THEN now()
                            WHEN %s='INVESTIGATING' THEN NULL
                            ELSE resolved_at END,
                        last_operator_update_at=now(),
                        updated_at=now()
                    WHERE tenant_id='LIVE' AND incident_id=%s
                    RETURNING incident_id, scenario_id, status, title, rationale,
                              confidence, matched_keys, severity, severity_score,
                              case_status, assigned_to, assigned_by, sla_due_at,
                              acknowledged_at, resolved_at, last_operator_update_at,
                              created_at, updated_at
                    """,
                    (
                        next_case_status,
                        assigned_to,
                        assigned_to,
                        actor_id,
                        next_case_status,
                        next_case_status,
                        next_case_status,
                        incident_id,
                    ),
                ).fetchone()
                details = {
                    "machine_verdict": current["status"],
                    "previous_case_status": previous_case_status,
                    "case_status": next_case_status,
                    "assigned_to": updated["assigned_to"],
                    "assigned_by": updated["assigned_by"],
                    "actor_role": actor_role,
                }
                self._append_audit(
                    conn,
                    action="case.updated",
                    actor_scope=f"case:{actor_role.lower()}",
                    actor_fingerprint=actor_fingerprint,
                    event_id=incident_id,
                    payload_sha256=hashlib.sha256(_canonical(details).encode()).hexdigest(),
                    details=details,
                )
                return dict(updated)

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        bounded = max(1, min(int(limit), 500))
        with self.pool.connection() as conn:
            rows = conn.execute(
                """
                SELECT event_id, event_type, scenario_id, occurred_at, received_at,
                       raw_sha256, raw_size_bytes, processing_status
                FROM live_events
                WHERE tenant_id='LIVE'
                ORDER BY received_at DESC
                LIMIT %s
                """,
                (bounded,),
            ).fetchall()
            return [dict(row) for row in rows]

    def consume_soar_rate_limit(
        self,
        playbook_id: str,
        operation: str,
        now_epoch: int,
        limit: int,
    ) -> bool:
        """Atomically reserve one LIVE SOAR slot per rolling hour."""
        if operation not in {"plan", "execute"}:
            raise ValueError("SOAR operation must be plan or execute")
        if not 1 <= int(limit) <= 120:
            raise ValueError("SOAR rate limit must be between 1 and 120")
        window_start = datetime.fromtimestamp(int(now_epoch) - 3600, timezone.utc)
        with self.pool.connection() as conn:
            lock_key = int.from_bytes(
                hashlib.sha256(f"LIVE:{playbook_id}:{operation}".encode()).digest()[:8],
                "big",
                signed=True,
            )
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (lock_key,))
            conn.execute(
                "DELETE FROM live_soar_rate_limits WHERE tenant_id='LIVE' "
                "AND playbook_id=%s AND operation=%s AND created_at < %s",
                (playbook_id, operation, window_start),
            )
            row = conn.execute(
                """
                SELECT COUNT(*) AS request_count
                FROM live_soar_rate_limits
                WHERE tenant_id='LIVE' AND playbook_id=%s AND operation=%s
                  AND created_at >= %s
                """,
                (playbook_id, operation, window_start),
            ).fetchone()
            if int(row["request_count"]) >= limit:
                return False
            conn.execute(
                """
                INSERT INTO live_soar_rate_limits(
                    tenant_id, playbook_id, operation, created_at
                ) VALUES ('LIVE', %s, %s, %s)
                """,
                (playbook_id, operation, datetime.fromtimestamp(int(now_epoch), timezone.utc)),
            )
            return True

    def record_soar_audit(self, plan: dict[str, Any]) -> None:
        """Persist a LIVE SOAR plan or enforcement state in the audit hash chain."""
        if not isinstance(plan, dict) or plan.get("tenant_id") != "LIVE":
            raise ValueError("SOAR audit records must be pinned to LIVE")
        action = f"soar.{str(plan.get('mode', 'unknown')).lower()}.{str(plan.get('status', 'unknown')).lower()}"[:128]
        actor_scope = str(plan.get("actor_role", "system"))[:64]
        fingerprint = plan.get("executed_by_sha256") or plan.get("actor_id_sha256")
        event_id = str(plan.get("incident_id", ""))[:128] or None
        payload_digest = hashlib.sha256(_canonical(plan).encode("utf-8")).hexdigest()
        with self.pool.connection() as conn:
            with conn.transaction():
                self._append_audit(
                    conn,
                    action=action,
                    actor_scope=actor_scope,
                    actor_fingerprint=fingerprint,
                    event_id=event_id,
                    payload_sha256=payload_digest,
                    details=plan,
                )

    def verify_audit_chain(self) -> dict[str, Any]:
        """Verify the append-only audit hash chain against stored row values."""
        with self.pool.connection() as conn:
            rows = conn.execute(
                """
                SELECT audit_id, tenant_id, action, actor_scope, actor_fingerprint, event_id,
                       payload_sha256, details, previous_hash, entry_hash, created_at
                FROM live_audit_log
                ORDER BY audit_id
                """
            ).fetchall()
        previous_hash: str | None = None
        for row in rows:
            created_at = row["created_at"].astimezone(timezone.utc)
            body = {
                "tenant_id": row["tenant_id"],
                "action": row["action"],
                "actor_scope": row["actor_scope"],
                "actor_fingerprint": row["actor_fingerprint"],
                "event_id": row["event_id"],
                "payload_sha256": row["payload_sha256"],
                "details": row["details"],
                "previous_hash": row["previous_hash"],
                "created_at": created_at.isoformat(),
            }
            actual_previous = row["previous_hash"]
            expected_hash = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
            if actual_previous != previous_hash or row["entry_hash"] != expected_hash:
                return {"valid": False, "entries": len(rows), "failed_audit_id": row["audit_id"]}
            previous_hash = row["entry_hash"]
        return {"valid": True, "entries": len(rows), "head_hash": previous_hash}


def apply_migrations(database_url: str, migrations_dir: str | Path | None = None) -> None:
    """Apply each SQL migration once and reject edited, already-applied migrations."""
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("install the live extra to apply PostgreSQL migrations") from exc
    directory = Path(migrations_dir) if migrations_dir else Path(__file__).with_name("migrations")
    with psycopg.connect(database_url) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS live_schema_migrations (
                version TEXT PRIMARY KEY,
                checksum_sha256 CHAR(64),
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        conn.execute(
            "ALTER TABLE live_schema_migrations ADD COLUMN IF NOT EXISTS checksum_sha256 CHAR(64)"
        )

    for path in sorted(directory.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
        with psycopg.connect(database_url) as conn:
            conn.execute("SELECT pg_advisory_xact_lock(731924611)")
            applied = conn.execute(
                "SELECT checksum_sha256 FROM live_schema_migrations WHERE version=%s",
                (path.stem,),
            ).fetchone()
            if applied and applied[0] is not None:
                if str(applied[0]).strip() != checksum:
                    raise RuntimeError(
                        f"applied LIVE migration {path.stem} has a different checksum; "
                        "create a new forward-only migration instead of editing history"
                    )
                continue
            # The SQL is idempotent. A legacy row with a NULL checksum is safely
            # replayed once and upgraded to a content-verified migration record.
            conn.execute(sql, prepare=False)
            conn.execute(
                """
                INSERT INTO live_schema_migrations(version, checksum_sha256)
                VALUES (%s, %s)
                ON CONFLICT (version) DO UPDATE
                SET checksum_sha256=EXCLUDED.checksum_sha256
                """,
                (path.stem, checksum),
            )
