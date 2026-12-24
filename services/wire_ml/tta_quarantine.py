"""Fail-closed quarantine for online pseudo-label adaptation candidates.

Candidates are never applied when observed. They remain quarantined until an
upstream authenticated reviewer explicitly approves a benign label. This
module does not authenticate reviewers; callers must validate identity,
authorization and audit-signature before passing reviewer_id.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Sequence


@dataclass(frozen=True, slots=True)
class QuarantineDecision:
    candidate_id: str
    status: str
    reason: str
    committed_count: int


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
        return QuarantineDecision(candidate_id, "committed", "trusted_benign_feedback", len(self._committed))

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
