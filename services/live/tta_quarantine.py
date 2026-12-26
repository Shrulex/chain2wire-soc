"""Transactional PostgreSQL-backed LIVE TTA quarantine.

The only review authority accepted here is a verified SocPrincipal produced by
shared.jwt_rbac. No caller-supplied authorization booleans or reviewer IDs are
accepted. Candidate review, model-state mutation and append-only audit commit
in one PostgreSQL transaction.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Sequence

from shared.jwt_rbac import SocPrincipal


class TtaAuthorizationError(PermissionError):
    pass


class TtaStaleModelVersion(RuntimeError):
    pass


class TtaCandidateConflict(RuntimeError):
    pass


def _principal(principal: SocPrincipal, *, roles: tuple[str, ...]) -> None:
    if not isinstance(principal, SocPrincipal):
        raise TtaAuthorizationError("verified LIVE SocPrincipal required")
    if principal.tenant_id != "LIVE":
        raise TtaAuthorizationError("principal tenant is not authorized for LIVE TTA")
    if not principal.subject.strip() or not principal.token_id.strip():
        raise TtaAuthorizationError("principal identity is incomplete")
    if principal.role != "Admin" and principal.role not in roles:
        raise TtaAuthorizationError("principal role is not authorized for LIVE TTA")


def _features(values: Sequence[float], feature_count: int) -> list[float]:
    if any(isinstance(value, bool) for value in values):
        raise ValueError("feature values must be numeric, not boolean")
    result = [float(value) for value in values]
    if len(result) != feature_count or not all(math.isfinite(value) for value in result):
        raise ValueError("features must be finite and match the configured feature count")
    return result


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


class PostgresTtaQuarantine:
    """Durable tenant-scoped quarantine and adaptation-state repository."""

    def __init__(
        self,
        pool: Any,
        *,
        model_id: str,
        initial_mean: Sequence[float],
        feature_names: Sequence[str],
        initial_variance: Sequence[float] | None = None,
        learning_rate: float = 0.02,
        anomaly_score_threshold: float = 0.15,
        max_pending: int = 256,
        max_updates: int = 100,
        max_mean_step: float = 0.25,
    ) -> None:
        if not model_id or len(model_id) > 128:
            raise ValueError("model_id must be a non-empty string of at most 128 characters")
        self.pool = pool
        self.model_id = model_id
        self.initial_mean = [float(v) for v in initial_mean]
        self.feature_names = [str(name).strip() for name in feature_names]
        if not self.initial_mean or not all(math.isfinite(v) for v in self.initial_mean):
            raise ValueError("initial_mean must contain finite features")
        if (
            len(self.feature_names) != len(self.initial_mean)
            or any(not name for name in self.feature_names)
            or len(set(self.feature_names)) != len(self.feature_names)
        ):
            raise ValueError("feature_names must be unique, non-empty and match initial_mean order")
        self.initial_variance = [float(v) for v in (initial_variance or [1.0] * len(self.initial_mean))]
        if len(self.initial_variance) != len(self.initial_mean) or not all(
            math.isfinite(v) and v > 0 for v in self.initial_variance
        ):
            raise ValueError("initial_variance must contain positive finite values matching initial_mean")
        if not 0 < learning_rate <= 0.1 or not 0 <= anomaly_score_threshold <= 1:
            raise ValueError("invalid learning rate or anomaly threshold")
        if max_pending < 1 or max_updates < 0 or max_mean_step <= 0:
            raise ValueError("invalid TTA capacity or update bounds")
        self.learning_rate = learning_rate
        self.anomaly_score_threshold = anomaly_score_threshold
        self.max_pending = max_pending
        self.max_updates = max_updates
        self.max_mean_step = max_mean_step

    def initialize(self) -> dict[str, Any]:
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute(
                    """INSERT INTO live_tta_model_state
                       (tenant_id, model_id, initial_mean, initial_variance, feature_names,
                        current_mean, current_variance)
                       VALUES ('LIVE', %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb)
                       ON CONFLICT (tenant_id) DO NOTHING""",
                    (self.model_id, _canonical(self.initial_mean), _canonical(self.initial_variance),
                     _canonical(self.feature_names), _canonical(self.initial_mean),
                     _canonical(self.initial_variance)),
                )
                row = conn.execute(
                    "SELECT * FROM live_tta_model_state WHERE tenant_id='LIVE' FOR UPDATE"
                ).fetchone()
                if row["model_id"] != self.model_id:
                    raise TtaCandidateConflict("a different model already owns the LIVE TTA state")
                state = self._state(row)
                if state["feature_names"] != self.feature_names:
                    raise TtaCandidateConflict("LIVE TTA feature order differs from the persisted model contract")
                return state

    @staticmethod
    def _state(row: dict[str, Any]) -> dict[str, Any]:
        def decoded(value: Any) -> Any:
            return json.loads(value) if isinstance(value, str) else value
        return {
            "tenant_id": row["tenant_id"], "model_id": row["model_id"],
            "model_version": int(row["model_version"]),
            "mean": decoded(row["current_mean"]),
            "variance": decoded(row["current_variance"]),
            "initial_mean": decoded(row["initial_mean"]),
            "initial_variance": decoded(row["initial_variance"]),
            "feature_names": decoded(row["feature_names"]),
        }

    def state(self) -> dict[str, Any]:
        with self.pool.connection() as conn:
            row = conn.execute(
                "SELECT * FROM live_tta_model_state WHERE tenant_id='LIVE'"
            ).fetchone()
        if row is None:
            raise RuntimeError("LIVE TTA model state has not been initialized")
        return self._state(row)

    def _audit(self, conn: Any, *, candidate_id: str, action: str,
               principal: SocPrincipal, version: int, details: dict[str, Any]) -> None:
        previous = conn.execute(
            "SELECT entry_hash FROM live_tta_audit WHERE tenant_id='LIVE' ORDER BY sequence DESC LIMIT 1 FOR UPDATE"
        ).fetchone()
        previous_hash = previous["entry_hash"] if previous else None
        payload = {
            "tenant_id": "LIVE", "candidate_id": candidate_id, "action": action,
            "actor_subject": principal.subject, "actor_role": principal.role,
            "model_version": version, "details": details, "previous_hash": previous_hash,
        }
        entry_hash = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
        conn.execute(
            """INSERT INTO live_tta_audit
               (tenant_id,candidate_id,action,actor_subject,actor_role,model_version,details,previous_hash,entry_hash)
               VALUES ('LIVE',%s,%s,%s,%s,%s,%s::jsonb,%s,%s)""",
            (candidate_id, action, principal.subject, principal.role, version,
             _canonical(details), previous_hash, entry_hash),
        )

    def stage(self, values: Sequence[float], *, feature_names: Sequence[str],
              drift_event_id: str, anomaly_score: float,
              source_event_id: str, principal: SocPrincipal) -> dict[str, Any]:
        _principal(principal, roles=("Analyst",))
        if not source_event_id or len(source_event_id) > 512:
            raise ValueError("source_event_id is required and must be at most 512 characters")
        if not drift_event_id or len(drift_event_id) > 512:
            raise ValueError("drift_event_id is required and must be at most 512 characters")
        if drift_event_id == source_event_id:
            raise ValueError("drift observation and source flow alert must be distinct events")
        if isinstance(anomaly_score, bool):
            raise ValueError("anomaly_score must be numeric, not boolean")
        score = float(anomaly_score)
        if not math.isfinite(score) or not 0 <= score <= self.anomaly_score_threshold:
            raise ValueError("candidate anomaly score exceeds the TTA acceptance threshold")
        sample = _features(values, len(self.initial_mean))
        if list(feature_names) != self.feature_names:
            raise TtaCandidateConflict("candidate feature names/order do not match the persisted model contract")
        candidate_id = hashlib.sha256(_canonical({
            "tenant_id": principal.tenant_id, "source_event_id": source_event_id,
            "drift_event_id": drift_event_id, "feature_names": self.feature_names,
            "features": sample, "anomaly_score": score, "model_id": self.model_id,
        }).encode("utf-8")).hexdigest()
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute("SELECT pg_advisory_xact_lock(hashtext('chain2wire-live-tta'))")
                state = conn.execute(
                    "SELECT model_version FROM live_tta_model_state WHERE tenant_id='LIVE' FOR UPDATE"
                ).fetchone()
                source_event = conn.execute(
                    """SELECT event_type, payload FROM live_events
                       WHERE tenant_id='LIVE' AND event_id=%s""",
                    (source_event_id,),
                ).fetchone()
                if source_event is None or source_event["event_type"] != "flow_alert":
                    raise TtaCandidateConflict(
                        "TTA candidate must reference an existing persisted LIVE flow_alert event"
                    )
                event_payload = source_event["payload"]
                if isinstance(event_payload, str):
                    event_payload = json.loads(event_payload)
                drift_event = conn.execute(
                    """SELECT event_type, payload FROM live_events
                       WHERE tenant_id='LIVE' AND event_id=%s""",
                    (drift_event_id,),
                ).fetchone()
                if drift_event is None or drift_event["event_type"] != "flow_drift_observation":
                    raise TtaCandidateConflict(
                        "TTA candidate must reference a persisted LIVE flow_drift_observation"
                    )
                drift_payload = drift_event["payload"]
                if isinstance(drift_payload, str):
                    drift_payload = json.loads(drift_payload)
                if (
                    not isinstance(event_payload, dict)
                    or not isinstance(drift_payload, dict)
                    or drift_payload.get("scenario_id") != event_payload.get("scenario_id")
                    or not isinstance(drift_payload.get("drift_features"), list)
                    or not drift_payload["drift_features"]
                    or drift_payload.get("online_model_adaptation") is not False
                    or drift_payload.get("attack_labels_present") is not False
                    or drift_payload.get("payload_bytes_used") is not False
                ):
                    raise TtaCandidateConflict(
                        "persisted drift observation must be same-scenario distribution-only evidence with detected features"
                    )
                if (
                    drift_payload.get("feature_names") != self.feature_names
                    or not isinstance(drift_payload.get("feature_values"), dict)
                    or set(drift_payload["feature_values"]) != set(self.feature_names)
                ):
                    raise TtaCandidateConflict(
                        "persisted drift observation must match the ordered model feature contract and contain numeric feature values"
                    )
                persisted_features = [
                    float(drift_payload["feature_values"][name]) for name in self.feature_names
                ]
                if (
                    not all(math.isfinite(value) for value in persisted_features)
                    or any(
                        not math.isclose(observed, supplied, rel_tol=0.0, abs_tol=1e-12)
                        for observed, supplied in zip(persisted_features, sample, strict=True)
                    )
                ):
                    raise TtaCandidateConflict(
                        "candidate feature vector must exactly match the persisted drift-observation snapshot"
                    )
                persisted_score = event_payload.get("anomaly_score") if isinstance(event_payload, dict) else None
                if persisted_score is None or not math.isfinite(float(persisted_score)) or not math.isclose(
                    float(persisted_score), score, rel_tol=0.0, abs_tol=1e-9
                ):
                    raise TtaCandidateConflict(
                        "candidate anomaly score must match the persisted flow-alert score"
                    )
                if state is None:
                    raise RuntimeError("LIVE TTA model state has not been initialized")
                existing = conn.execute(
                    "SELECT candidate_id,status FROM live_tta_candidates WHERE tenant_id='LIVE' AND (candidate_id=%s OR source_event_id=%s OR drift_event_id=%s)",
                    (candidate_id, source_event_id, drift_event_id),
                ).fetchone()
                if existing:
                    return {"candidate_id": existing["candidate_id"], "status": "duplicate",
                            "reason": "source_event_or_candidate_already_seen",
                            "model_version": int(state["model_version"])}
                pending = conn.execute(
                    "SELECT count(*) AS n FROM live_tta_candidates WHERE tenant_id='LIVE' AND status='pending'"
                ).fetchone()
                if int(pending["n"]) >= self.max_pending:
                    return {"candidate_id": candidate_id, "status": "rejected",
                            "reason": "quarantine_capacity_exhausted",
                            "model_version": int(state["model_version"])}
                version = int(state["model_version"])
                conn.execute(
                    """INSERT INTO live_tta_candidates
                       (tenant_id,candidate_id,source_event_id,drift_event_id,features,anomaly_score,status,model_version_at_stage)
                       VALUES ('LIVE',%s,%s,%s,%s::jsonb,%s,'pending',%s)""",
                    (candidate_id, source_event_id, drift_event_id, _canonical(sample), score, version),
                )
                self._audit(conn, candidate_id=candidate_id, action="staged",
                            principal=principal, version=version,
                            details={
                                "source_event_id_sha256": hashlib.sha256(source_event_id.encode()).hexdigest(),
                                "drift_event_id_sha256": hashlib.sha256(drift_event_id.encode()).hexdigest(),
                                "feature_names_sha256": hashlib.sha256(_canonical(self.feature_names).encode("utf-8")).hexdigest(),
                                "feature_snapshot_sha256": hashlib.sha256(_canonical(persisted_features).encode("utf-8")).hexdigest(),
                            })
                return {"candidate_id": candidate_id, "status": "quarantined",
                        "reason": "awaiting_authenticated_review", "model_version": version}

    def review(self, candidate_id: str, *, principal: SocPrincipal,
               benign_confirmed: bool, review_reason: str,
               expected_model_version: int) -> dict[str, Any]:
        _principal(principal, roles=("Analyst",))
        if len(candidate_id) != 64 or any(c not in "0123456789abcdef" for c in candidate_id):
            raise ValueError("candidate_id must be a lowercase SHA-256 digest")
        if not isinstance(benign_confirmed, bool):
            raise ValueError("benign_confirmed must be an explicit boolean decision")
        if not isinstance(review_reason, str) or not 10 <= len(review_reason.strip()) <= 1000:
            raise ValueError("review_reason must contain 10 to 1000 non-whitespace characters")
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute("SELECT pg_advisory_xact_lock(hashtext('chain2wire-live-tta'))")
                state_row = conn.execute(
                    "SELECT * FROM live_tta_model_state WHERE tenant_id='LIVE' FOR UPDATE"
                ).fetchone()
                if state_row is None:
                    raise RuntimeError("LIVE TTA model state has not been initialized")
                state = self._state(state_row)
                version = state["model_version"]
                if version != expected_model_version:
                    raise TtaStaleModelVersion(
                        f"expected model version {expected_model_version}, current version is {version}"
                    )
                candidate = conn.execute(
                    "SELECT * FROM live_tta_candidates WHERE tenant_id='LIVE' AND candidate_id=%s FOR UPDATE",
                    (candidate_id,),
                ).fetchone()
                if candidate is None or candidate["status"] != "pending":
                    raise TtaCandidateConflict("candidate is not pending or does not exist")
                staged_by = conn.execute(
                    """SELECT actor_subject FROM live_tta_audit
                       WHERE tenant_id='LIVE' AND candidate_id=%s AND action='staged'
                       ORDER BY sequence ASC LIMIT 1""",
                    (candidate_id,),
                ).fetchone()
                if staged_by is None:
                    raise TtaCandidateConflict("candidate has no durable staging audit identity")
                if staged_by["actor_subject"] == principal.subject:
                    raise TtaAuthorizationError(
                        "candidate staging and approval require different authenticated operators"
                    )
                if int(candidate["model_version_at_stage"]) != version:
                    raise TtaStaleModelVersion("candidate was staged against a stale model version")
                if not benign_confirmed:
                    conn.execute(
                        """UPDATE live_tta_candidates SET status='rejected',reviewer_subject=%s,
                           reviewer_role=%s,review_reason=%s,reviewed_at=now()
                           WHERE tenant_id='LIVE' AND candidate_id=%s AND status='pending'""",
                        (principal.subject, principal.role, review_reason.strip(), candidate_id),
                    )
                    self._audit(conn, candidate_id=candidate_id, action="rejected",
                                principal=principal, version=version,
                                details={"reason": review_reason.strip(), "decision": "rejected"})
                    return {"candidate_id": candidate_id, "status": "rejected", "model_version": version}
                committed = conn.execute(
                    "SELECT count(*) AS n FROM live_tta_candidates WHERE tenant_id='LIVE' AND status='approved'"
                ).fetchone()
                if int(committed["n"]) >= self.max_updates:
                    raise TtaCandidateConflict("adaptation update budget exhausted")
                features = json.loads(candidate["features"]) if isinstance(candidate["features"], str) else candidate["features"]
                mean = list(state["mean"])
                variance = list(state["variance"])
                for index, value in enumerate(features):
                    delta = max(-self.max_mean_step, min(self.max_mean_step,
                                  self.learning_rate * (float(value) - mean[index])))
                    residual = float(value) - mean[index]
                    mean[index] += delta
                    variance[index] = max(1e-6, (1-self.learning_rate)*variance[index]
                                          + self.learning_rate*residual*residual)
                new_version = version + 1
                conn.execute(
                    """UPDATE live_tta_model_state SET current_mean=%s::jsonb,
                       current_variance=%s::jsonb,model_version=%s,updated_at=now()
                       WHERE tenant_id='LIVE' AND model_version=%s""",
                    (_canonical(mean), _canonical(variance), new_version, version),
                )
                changed = conn.execute(
                    """UPDATE live_tta_candidates SET status='approved',reviewer_subject=%s,
                       reviewer_role=%s,reviewed_model_version=%s,review_reason=%s,
                       reviewed_at=now() WHERE tenant_id='LIVE' AND candidate_id=%s AND status='pending'""",
                    (principal.subject, principal.role, new_version, review_reason.strip(), candidate_id),
                )
                if changed.rowcount != 1:
                    raise TtaCandidateConflict("candidate review lost a concurrent update")
                self._audit(conn, candidate_id=candidate_id, action="approved",
                            principal=principal, version=new_version,
                            details={"previous_model_version": version, "anomaly_score": float(candidate["anomaly_score"]),
                                     "review_reason": review_reason.strip()})
                return {"candidate_id": candidate_id, "status": "approved", "model_version": new_version}

    def rollback(self, *, principal: SocPrincipal, expected_model_version: int) -> dict[str, Any]:
        _principal(principal, roles=("Admin",))
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute("SELECT pg_advisory_xact_lock(hashtext('chain2wire-live-tta'))")
                row = conn.execute(
                    "SELECT * FROM live_tta_model_state WHERE tenant_id='LIVE' FOR UPDATE"
                ).fetchone()
                if row is None:
                    raise RuntimeError("LIVE TTA model state has not been initialized")
                state = self._state(row)
                if state["model_version"] != expected_model_version:
                    raise TtaStaleModelVersion("model version changed before rollback")
                new_version = expected_model_version + 1
                conn.execute(
                    """UPDATE live_tta_model_state SET current_mean=initial_mean,
                       current_variance=initial_variance,model_version=%s,updated_at=now()
                       WHERE tenant_id='LIVE' AND model_version=%s""",
                    (new_version, expected_model_version),
                )
                conn.execute(
                    """UPDATE live_tta_candidates SET status='rolled_back'
                       WHERE tenant_id='LIVE' AND status='approved'"""
                )
                self._audit(conn, candidate_id="0"*64, action="rollback",
                            principal=principal, version=new_version,
                            details={"previous_model_version": expected_model_version})
                return {"status": "rolled_back", "model_version": new_version}

    def list_candidates(self, *, status: str = "pending", limit: int = 100) -> list[dict[str, Any]]:
        """Return a bounded, tenant-pinned review queue for authenticated analysts."""
        if status not in {"pending", "approved", "rejected", "rolled_back"}:
            raise ValueError("unsupported TTA candidate status")
        if not 1 <= int(limit) <= 500:
            raise ValueError("candidate limit must be between 1 and 500")
        with self.pool.connection() as conn:
            rows = conn.execute(
                """SELECT candidate_id, source_event_id, drift_event_id, features, anomaly_score,
                          status, model_version_at_stage, reviewed_model_version,
                          reviewer_subject, reviewer_role, review_reason, created_at, reviewed_at
                   FROM live_tta_candidates
                   WHERE tenant_id='LIVE' AND status=%s
                   ORDER BY created_at, candidate_id
                   LIMIT %s""",
                (status, int(limit)),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            if isinstance(item["features"], str):
                item["features"] = json.loads(item["features"])
            for field in ("created_at", "reviewed_at"):
                if item[field] is not None and hasattr(item[field], "isoformat"):
                    item[field] = item[field].isoformat()
            result.append(item)
        return result

    def transform(self, values: Sequence[float]) -> list[float]:
        """Normalize features using the durable, currently approved LIVE model state."""
        state = self.state()
        sample = _features(values, len(state["mean"]))
        return [
            (value - float(state["mean"][index]))
            / math.sqrt(float(state["variance"][index]) + 1e-6)
            for index, value in enumerate(sample)
        ]

    def verify_audit_chain(self) -> dict[str, Any]:
        """Recompute the complete LIVE TTA hash chain from durable audit rows."""
        rows = self.audit_entries()
        previous_hash: str | None = None
        for row in rows:
            details = row["details"]
            if isinstance(details, str):
                details = json.loads(details)
            payload = {
                "tenant_id": row["tenant_id"],
                "candidate_id": row["candidate_id"],
                "action": row["action"],
                "actor_subject": row["actor_subject"],
                "actor_role": row["actor_role"],
                "model_version": int(row["model_version"]),
                "details": details,
                "previous_hash": row["previous_hash"],
            }
            expected = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
            if row["previous_hash"] != previous_hash or row["entry_hash"] != expected:
                return {
                    "valid": False,
                    "entries": len(rows),
                    "failed_sequence": row["sequence"],
                }
            previous_hash = row["entry_hash"]
        return {"valid": True, "entries": len(rows), "head_hash": previous_hash}

    def audit_entries(self) -> list[dict[str, Any]]:
        with self.pool.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM live_tta_audit WHERE tenant_id='LIVE' ORDER BY sequence"
            ).fetchall()
        return [dict(row) for row in rows]