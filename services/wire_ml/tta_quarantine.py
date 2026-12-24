"""Fail-closed quarantine for online pseudo-label adaptation candidates.

Candidates are never applied when observed. They remain quarantined until an
upstream authenticated reviewer explicitly approves a benign label. This
module does not authenticate reviewers; callers must validate identity,
authorization and audit-signature before passing reviewer_id.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
from typing import Any, Iterator, Sequence


@dataclass(frozen=True, slots=True)
class QuarantineDecision:
    candidate_id: str
    status: str
    reason: str
    committed_count: int
    features: tuple[float, ...] | None = None
    confidence: float | None = None


class PseudoLabelQuarantine:
    """Two-phase, append-only pseudo-label gate with explicit rollback.

    Stage is side-effect-free with respect to the adaptation baseline.
    Approval requires an authenticated reviewer identity and an explicit
    benign decision. Reject/rollback never changes the baseline.
    """

    def __init__(self, feature_count: int, *, max_pending: int = 256) -> None:
        if feature_count < 1 or max_pending < 1:
            raise ValueError("feature_count and max_pending must be positive")
        self.feature_count = feature_count
        self.max_pending = max_pending
        self._pending: dict[str, tuple[tuple[float, ...], float]] = {}
        self._committed: list[tuple[str, tuple[float, ...], str]] = []
        self._baseline: list[tuple[float, ...]] = []
        self._audit: list[dict[str, str]] = []

    def _validate(self, values: Sequence[float], score: float) -> tuple[tuple[float, ...], float]:
        sample = tuple(float(v) for v in values)
        score = float(score)
        if len(sample) != self.feature_count or not all(math.isfinite(v) for v in sample):
            raise ValueError("candidate features must be finite and match feature_count")
        if not math.isfinite(score) or not 0.0 <= score <= 1.0:
            raise ValueError("pseudo-label confidence must be finite and in [0, 1]")
        return sample, score

    @staticmethod
    def _id(sample: tuple[float, ...], score: float, source_event_id: str) -> str:
        if not source_event_id or not source_event_id.strip():
            raise ValueError("source_event_id is required")
        payload = json.dumps(
            {"features": sample, "confidence": score, "source_event_id": source_event_id},
            sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode()
        return hashlib.sha256(payload).hexdigest()

    def stage(self, values: Sequence[float], *, confidence: float, source_event_id: str) -> QuarantineDecision:
        sample, score = self._validate(values, confidence)
        candidate_id = self._id(sample, score, source_event_id)
        if candidate_id in self._pending or any(row[0] == candidate_id for row in self._committed):
            return QuarantineDecision(candidate_id, "duplicate", "candidate_already_seen", len(self._committed))
        if len(self._pending) >= self.max_pending:
            return QuarantineDecision(candidate_id, "rejected", "quarantine_capacity_exhausted", len(self._committed))
        self._pending[candidate_id] = (sample, score)
        self._audit.append({"candidate_id": candidate_id, "action": "quarantined", "reviewer_id": ""})
        return QuarantineDecision(candidate_id, "quarantined", "awaiting_trusted_review", len(self._committed))

    def approve(self, candidate_id: str, *, reviewer_id: str, benign_confirmed: bool,
                reviewer_authorized: bool) -> QuarantineDecision:
        if not reviewer_authorized or not reviewer_id or not reviewer_id.strip():
            return QuarantineDecision(candidate_id, "rejected", "reviewer_not_authorized", len(self._committed))
        if not benign_confirmed:
            return self.reject(candidate_id, reviewer_id=reviewer_id, reason="reviewer_did_not_confirm_benign")
        candidate = self._pending.pop(candidate_id, None)
        if candidate is None:
            return QuarantineDecision(candidate_id, "rejected", "candidate_not_pending", len(self._committed))
        sample, _confidence = candidate
        self._committed.append((candidate_id, sample, reviewer_id))
        self._baseline.append(sample)
        self._audit.append({"candidate_id": candidate_id, "action": "approved_benign", "reviewer_id": reviewer_id})
        return QuarantineDecision(candidate_id, "committed", "trusted_benign_feedback", len(self._committed), sample, candidate[1])

    def reject(self, candidate_id: str, *, reviewer_id: str = "", reason: str = "rejected") -> QuarantineDecision:
        if candidate_id not in self._pending:
            return QuarantineDecision(candidate_id, "rejected", "candidate_not_pending", len(self._committed))
        self._pending.pop(candidate_id)
        self._audit.append({"candidate_id": candidate_id, "action": "rejected", "reviewer_id": reviewer_id})
        return QuarantineDecision(candidate_id, "rejected", reason, len(self._committed))

    def rollback(self, *, reviewer_id: str, reviewer_authorized: bool) -> QuarantineDecision:
        if not reviewer_authorized or not reviewer_id or not reviewer_id.strip():
            return QuarantineDecision("all", "rejected", "reviewer_not_authorized", len(self._committed))
        count = len(self._committed)
        self._committed.clear()
        self._baseline.clear()
        self._audit.append({"candidate_id": "all", "action": "rollback_all", "reviewer_id": reviewer_id})
        return QuarantineDecision("all", "rolled_back", f"removed_{count}_committed_updates", 0)

    @property
    def baseline(self) -> tuple[tuple[float, ...], ...]:
        return tuple(self._baseline)

    @property
    def pending_count(self) -> int:
        return len(self._pending)

    @property
    def audit_log(self) -> tuple[dict[str, str], ...]:
        return tuple(dict(row) for row in self._audit)


class SQLitePseudoLabelQuarantine:
    """Durable SQLite-backed quarantine ledger with transactional review/rollback.

    The caller remains responsible for authenticating reviewer identity. Only
    the caller's trusted authorization result may be passed as
    `reviewer_authorized=True`; this class does not accept network requests or
    validate JWTs itself.
    """

    def __init__(self, database_path: str | Path, feature_count: int, *, max_pending: int = 256) -> None:
        if feature_count < 1 or max_pending < 1:
            raise ValueError("feature_count and max_pending must be positive")
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        existed = self.database_path.exists()
        self.feature_count = feature_count
        self.max_pending = max_pending
        self._initialize()
        if not existed:
            os.chmod(self.database_path, 0o600)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10.0, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA synchronous=FULL")
        if self.database_path.exists():
            os.chmod(self.database_path, 0o600)
        for suffix in ("-wal", "-shm"):
            sidecar = Path(f"{self.database_path}{suffix}")
            if sidecar.exists():
                os.chmod(sidecar, 0o600)
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS quarantine_candidates (
                    candidate_id TEXT PRIMARY KEY,
                    source_event_id TEXT NOT NULL,
                    features_json TEXT NOT NULL,
                    confidence REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
                    status TEXT NOT NULL CHECK(status IN ('pending','committed','rejected','rolled_back')),
                    reviewer_id TEXT NOT NULL DEFAULT '',
                    review_sequence INTEGER,
                    reason TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS quarantine_audit (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    candidate_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL DEFAULT '',
                    details_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_quarantine_status
                    ON quarantine_candidates(status);
                CREATE INDEX IF NOT EXISTS idx_quarantine_audit_candidate
                    ON quarantine_audit(candidate_id, sequence);
                """
            )
            columns = {
                row["name"] for row in connection.execute(
                    "PRAGMA table_info(quarantine_candidates)"
                ).fetchall()
            }
            if "review_sequence" not in columns:
                connection.execute("ALTER TABLE quarantine_candidates ADD COLUMN review_sequence INTEGER")
            connection.execute(
                "UPDATE quarantine_candidates SET review_sequence=rowid "
                "WHERE status='committed' AND review_sequence IS NULL"
            )

    def _validate(self, values: Sequence[float], confidence: float) -> tuple[tuple[float, ...], float]:
        sample = tuple(float(value) for value in values)
        score = float(confidence)
        if len(sample) != self.feature_count or not all(math.isfinite(value) for value in sample):
            raise ValueError("candidate features must be finite and match feature_count")
        if not math.isfinite(score) or not 0.0 <= score <= 1.0:
            raise ValueError("pseudo-label confidence must be finite and in [0, 1]")
        return sample, score

    @staticmethod
    def _candidate_id(sample: tuple[float, ...], confidence: float, source_event_id: str) -> str:
        return PseudoLabelQuarantine._id(sample, confidence, source_event_id)

    @staticmethod
    def _audit(connection: sqlite3.Connection, candidate_id: str, action: str,
               reviewer_id: str = "", details: dict[str, Any] | None = None) -> None:
        connection.execute(
            "INSERT INTO quarantine_audit(candidate_id, action, reviewer_id, details_json) VALUES(?,?,?,?)",
            (candidate_id, action, reviewer_id, json.dumps(details or {}, sort_keys=True, separators=(",", ":"))),
        )

    def stage(self, values: Sequence[float], *, confidence: float, source_event_id: str) -> QuarantineDecision:
        sample, score = self._validate(values, confidence)
        candidate_id = self._candidate_id(sample, score, source_event_id)
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT status FROM quarantine_candidates WHERE candidate_id=?", (candidate_id,)
            ).fetchone()
            if existing is not None:
                connection.execute("COMMIT")
                return QuarantineDecision(candidate_id, "duplicate", f"candidate_already_{existing['status']}", self.committed_count)
            pending = int(connection.execute(
                "SELECT COUNT(*) FROM quarantine_candidates WHERE status='pending'"
            ).fetchone()[0])
            if pending >= self.max_pending:
                self._audit(connection, candidate_id, "capacity_rejected", details={"max_pending": self.max_pending})
                connection.execute("COMMIT")
                return QuarantineDecision(candidate_id, "rejected", "quarantine_capacity_exhausted", self.committed_count)
            connection.execute(
                """INSERT INTO quarantine_candidates
                   (candidate_id, source_event_id, features_json, confidence, status)
                   VALUES(?,?,?,?, 'pending')""",
                (candidate_id, source_event_id, json.dumps(sample, allow_nan=False), score),
            )
            self._audit(connection, candidate_id, "quarantined", details={"confidence": score})
            connection.execute("COMMIT")
        return QuarantineDecision(candidate_id, "quarantined", "awaiting_trusted_review", self.committed_count)

    def approve(self, candidate_id: str, *, reviewer_id: str, benign_confirmed: bool,
                reviewer_authorized: bool) -> QuarantineDecision:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if not reviewer_authorized or not reviewer_id or not reviewer_id.strip():
                self._audit(connection, candidate_id, "approval_denied", reviewer_id,
                            {"reason": "reviewer_not_authorized"})
                connection.execute("COMMIT")
                return QuarantineDecision(candidate_id, "rejected", "reviewer_not_authorized", self.committed_count)
            row = connection.execute(
                "SELECT * FROM quarantine_candidates WHERE candidate_id=? AND status='pending'",
                (candidate_id,),
            ).fetchone()
            if row is None:
                self._audit(connection, candidate_id, "approval_denied", reviewer_id,
                            {"reason": "candidate_not_pending"})
                connection.execute("COMMIT")
                return QuarantineDecision(candidate_id, "rejected", "candidate_not_pending", self.committed_count)
            if not benign_confirmed:
                connection.execute(
                    "UPDATE quarantine_candidates SET status='rejected', reviewer_id=?, reason=?, updated_at=CURRENT_TIMESTAMP WHERE candidate_id=?",
                    (reviewer_id, "reviewer_did_not_confirm_benign", candidate_id),
                )
                self._audit(connection, candidate_id, "rejected", reviewer_id,
                            {"reason": "reviewer_did_not_confirm_benign"})
                connection.execute("COMMIT")
                return QuarantineDecision(candidate_id, "rejected", "reviewer_did_not_confirm_benign", self.committed_count)
            sample = tuple(float(value) for value in json.loads(row["features_json"]))
            confidence = float(row["confidence"])
            review_sequence = int(connection.execute(
                "SELECT COALESCE(MAX(review_sequence), 0) + 1 FROM quarantine_candidates"
            ).fetchone()[0])
            connection.execute(
                "UPDATE quarantine_candidates SET status='committed', reviewer_id=?, review_sequence=?, reason=?, updated_at=CURRENT_TIMESTAMP WHERE candidate_id=?",
                (reviewer_id, review_sequence, "trusted_benign_feedback", candidate_id),
            )
            self._audit(connection, candidate_id, "approved_benign", reviewer_id,
                        {"confidence": confidence})
            connection.execute("COMMIT")
        return QuarantineDecision(candidate_id, "committed", "trusted_benign_feedback",
                                  self.committed_count, sample, confidence)

    def reject(self, candidate_id: str, *, reviewer_id: str = "", reason: str = "rejected") -> QuarantineDecision:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT status FROM quarantine_candidates WHERE candidate_id=?", (candidate_id,)
            ).fetchone()
            if row is None or row["status"] != "pending":
                self._audit(connection, candidate_id, "reject_denied", reviewer_id,
                            {"reason": "candidate_not_pending"})
                connection.execute("COMMIT")
                return QuarantineDecision(candidate_id, "rejected", "candidate_not_pending", self.committed_count)
            connection.execute(
                "UPDATE quarantine_candidates SET status='rejected', reviewer_id=?, reason=?, updated_at=CURRENT_TIMESTAMP WHERE candidate_id=?",
                (reviewer_id, reason, candidate_id),
            )
            self._audit(connection, candidate_id, "rejected", reviewer_id, {"reason": reason})
            connection.execute("COMMIT")
        return QuarantineDecision(candidate_id, "rejected", reason, self.committed_count)

    def rollback(self, *, reviewer_id: str, reviewer_authorized: bool) -> QuarantineDecision:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if not reviewer_authorized or not reviewer_id or not reviewer_id.strip():
                self._audit(connection, "all", "rollback_denied", reviewer_id,
                            {"reason": "reviewer_not_authorized"})
                connection.execute("COMMIT")
                return QuarantineDecision("all", "rejected", "reviewer_not_authorized", self.committed_count)
            count = int(connection.execute(
                "SELECT COUNT(*) FROM quarantine_candidates WHERE status='committed'"
            ).fetchone()[0])
            pending = int(connection.execute(
                "SELECT COUNT(*) FROM quarantine_candidates WHERE status='pending'"
            ).fetchone()[0])
            connection.execute(
                "UPDATE quarantine_candidates SET status='rolled_back', reviewer_id=?, reason='operator_rollback', updated_at=CURRENT_TIMESTAMP WHERE status='committed'",
                (reviewer_id,),
            )
            connection.execute(
                "UPDATE quarantine_candidates SET status='rejected', reviewer_id=?, reason='operator_rollback_pending', updated_at=CURRENT_TIMESTAMP WHERE status='pending'",
                (reviewer_id,),
            )
            self._audit(connection, "all", "rollback_all", reviewer_id,
                        {"removed_committed_updates": count, "rejected_pending_candidates": pending})
            connection.execute("COMMIT")
        return QuarantineDecision(
            "all", "rolled_back",
            f"removed_{count}_committed_updates_rejected_{pending}_pending_candidates", 0,
        )

    @property
    def committed_count(self) -> int:
        with self._connect() as connection:
            return int(connection.execute(
                "SELECT COUNT(*) FROM quarantine_candidates WHERE status='committed'"
            ).fetchone()[0])

    @property
    def baseline(self) -> tuple[tuple[float, ...], ...]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT features_json FROM quarantine_candidates WHERE status='committed' ORDER BY review_sequence"
            ).fetchall()
        return tuple(tuple(float(value) for value in json.loads(row["features_json"])) for row in rows)

    @property
    def committed(self) -> tuple[dict[str, Any], ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT candidate_id, source_event_id, features_json, confidence, reviewer_id
                   FROM quarantine_candidates WHERE status='committed' ORDER BY created_at, candidate_id"""
            ).fetchall()
        return tuple({
            "candidate_id": row["candidate_id"],
            "source_event_id": row["source_event_id"],
            "features": tuple(float(value) for value in json.loads(row["features_json"])),
            "confidence": float(row["confidence"]),
            "reviewer_id": row["reviewer_id"],
        } for row in rows)

    @property
    def pending_count(self) -> int:
        with self._connect() as connection:
            return int(connection.execute(
                "SELECT COUNT(*) FROM quarantine_candidates WHERE status='pending'"
            ).fetchone()[0])

    @property
    def audit_log(self) -> tuple[dict[str, Any], ...]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT candidate_id, action, reviewer_id, details_json, created_at FROM quarantine_audit ORDER BY sequence"
            ).fetchall()
        return tuple({
            "candidate_id": row["candidate_id"],
            "action": row["action"],
            "reviewer_id": row["reviewer_id"],
            "details": json.loads(row["details_json"]),
            "created_at": row["created_at"],
        } for row in rows)
