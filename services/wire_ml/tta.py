"""Conservative, feedback-gated feature adaptation for drifting flow streams.

Drift is a warning, not a label. Adaptation requires an explicit trusted-benign
signal (e.g. an analyst-reviewed scenario label) and a low independent anomaly
score. Unreviewed or suspicious windows are never used to update the baseline.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from services.wire_ml.tta_quarantine import QuarantineDecision, SQLitePseudoLabelQuarantine


@dataclass(frozen=True, slots=True)
class AdaptationDecision:
    accepted: bool
    reason: str
    adaptation_count: int
    drift_detected: bool


class GatedFeatureAdapter:
    """Bounded online mean/variance calibration with an explicit trust gate.

    This is an input-normalization adaptation baseline, not a learned detector
    update. A future TENT/BN strategy can implement the same update contract
    without weakening the trust gate.
    """

    def __init__(
        self,
        feature_count: int,
        *,
        anomaly_score_threshold: float = 0.15,
        learning_rate: float = 0.02,
        max_updates: int = 100,
        max_mean_step: float = 0.25,
        epsilon: float = 1e-6,
    ) -> None:
        if feature_count < 1:
            raise ValueError("feature_count must be positive")
        if not 0.0 <= anomaly_score_threshold <= 1.0:
            raise ValueError("anomaly_score_threshold must be in [0, 1]")
        if not 0.0 < learning_rate <= 0.1:
            raise ValueError("learning_rate must be in (0, 0.1]")
        if max_updates < 0 or max_mean_step <= 0:
            raise ValueError("max_updates must be non-negative and max_mean_step positive")
        self.feature_count = feature_count
        self.anomaly_score_threshold = anomaly_score_threshold
        self.learning_rate = learning_rate
        self.max_updates = max_updates
        self.max_mean_step = max_mean_step
        self.epsilon = epsilon
        self._mean = [0.0] * feature_count
        self._variance = [1.0] * feature_count
        self._baseline_mean = [0.0] * feature_count
        self._baseline_variance = [1.0] * feature_count
        self._initialized = False
        self.adaptation_count = 0

    def initialize(self, trusted_baseline: Sequence[float]) -> None:
        values = [float(value) for value in trusted_baseline]
        self._validate(values)
        self._mean = values[:]
        self._baseline_mean = values[:]
        self._variance = [1.0] * self.feature_count
        self._baseline_variance = [1.0] * self.feature_count
        self._initialized = True
        self.adaptation_count = 0

    def _validate(self, values: Sequence[float]) -> None:
        if len(values) != self.feature_count:
            raise ValueError(
                f"expected {self.feature_count} features, received {len(values)}"
            )
        if not all(math.isfinite(float(value)) for value in values):
            raise ValueError("feature values must all be finite")

    def observe(
        self,
        values: Sequence[float],
        *,
        drift_detected: bool,
        anomaly_score: float,
        analyst_confirmed_benign: bool,
    ) -> AdaptationDecision:
        sample = [float(value) for value in values]
        self._validate(sample)
        score = float(anomaly_score)
        if not math.isfinite(score) or not 0.0 <= score <= 1.0:
            raise ValueError("anomaly_score must be finite and in [0, 1]")

        if not self._initialized:
            return AdaptationDecision(False, "baseline_not_initialized", self.adaptation_count, drift_detected)
        if not drift_detected:
            return AdaptationDecision(False, "no_drift", self.adaptation_count, False)
        if not analyst_confirmed_benign:
            return AdaptationDecision(False, "missing_trusted_benign_feedback", self.adaptation_count, True)
        if score > self.anomaly_score_threshold:
            return AdaptationDecision(False, "anomaly_score_above_threshold", self.adaptation_count, True)
        if self.adaptation_count >= self.max_updates:
            return AdaptationDecision(False, "adaptation_budget_exhausted", self.adaptation_count, True)

        for index, value in enumerate(sample):
            proposed_delta = self.learning_rate * (value - self._mean[index])
            bounded_delta = max(
                -self.max_mean_step,
                min(self.max_mean_step, proposed_delta),
            )
            new_mean = self._mean[index] + bounded_delta
            residual = value - self._mean[index]
            new_variance = (
                (1.0 - self.learning_rate) * self._variance[index]
                + self.learning_rate * residual * residual
            )
            self._mean[index] = new_mean
            self._variance[index] = max(self.epsilon, new_variance)

        self.adaptation_count += 1
        return AdaptationDecision(True, "trusted_benign_drift_adapted", self.adaptation_count, True)

    def rollback(self) -> None:
        """Restore the immutable initialized baseline and clear update count."""
        if not self._initialized:
            raise RuntimeError("initialize the trusted baseline before rollback")
        self._mean = self._baseline_mean[:]
        self._variance = self._baseline_variance[:]
        self.adaptation_count = 0

    @property
    def can_update(self) -> bool:
        return self._initialized and self.adaptation_count < self.max_updates

    def transform(self, values: Sequence[float]) -> list[float]:
        sample = [float(value) for value in values]
        self._validate(sample)
        if not self._initialized:
            raise RuntimeError("initialize the trusted baseline before transform")
        return [
            (value - self._mean[index]) / math.sqrt(self._variance[index] + self.epsilon)
            for index, value in enumerate(sample)
        ]

    @property
    def state(self) -> dict[str, object]:
        return {
            "feature_count": self.feature_count,
            "initialized": self._initialized,
            "adaptation_count": self.adaptation_count,
            "mean": list(self._mean),
            "variance": list(self._variance),
            "baseline_mean": list(self._baseline_mean),
            "baseline_variance": list(self._baseline_variance),
        }


class QuarantinedFeatureAdapter:
    """Apply feature adaptation only after durable, authorized benign review.

    The caller must authenticate/authorize the reviewer before setting
    `reviewer_authorized=True`. Candidate observations are persisted but never
    affect the adapter until `review_candidate` commits them. The SQLite
    quarantine ledger is the source of truth across process restarts.
    """

    def __init__(
        self,
        adapter: GatedFeatureAdapter,
        quarantine: SQLitePseudoLabelQuarantine,
    ) -> None:
        if not adapter.state["initialized"]:
            raise RuntimeError("initialize the feature adapter before attaching quarantine")
        self.adapter = adapter
        self.quarantine = quarantine
        # Rehydrate previously reviewed benign updates after a process restart.
        for row in quarantine.committed:
            decision = adapter.observe(
                row["features"],
                drift_detected=True,
                anomaly_score=float(row["confidence"]),
                analyst_confirmed_benign=True,
            )
            if not decision.accepted:
                raise RuntimeError("persisted trusted update could not be replayed safely")

    def stage_candidate(
        self,
        values: Sequence[float],
        *,
        drift_detected: bool,
        anomaly_score: float,
        source_event_id: str,
    ) -> QuarantineDecision:
        if not drift_detected:
            return QuarantineDecision("none", "rejected", "no_drift", self.adapter.adaptation_count)
        score = float(anomaly_score)
        if not math.isfinite(score) or not 0.0 <= score <= 1.0:
            raise ValueError("anomaly_score must be finite and in [0, 1]")
        if not self.adapter.can_update:
            return QuarantineDecision("none", "rejected", "adaptation_budget_exhausted", self.adapter.adaptation_count)
        if score > self.adapter.anomaly_score_threshold:
            return QuarantineDecision("none", "rejected", "anomaly_score_above_threshold", self.adapter.adaptation_count)
        return self.quarantine.stage(
            values, confidence=score, source_event_id=source_event_id,
        )

    def review_candidate(
        self,
        candidate_id: str,
        *,
        reviewer_id: str,
        reviewer_authorized: bool,
        benign_confirmed: bool,
    ) -> QuarantineDecision:
        decision = self.quarantine.approve(
            candidate_id,
            reviewer_id=reviewer_id,
            reviewer_authorized=reviewer_authorized,
            benign_confirmed=benign_confirmed,
        )
        if decision.status != "committed" or decision.features is None or decision.confidence is None:
            return decision
        applied = self.adapter.observe(
            decision.features,
            drift_detected=True,
            anomaly_score=decision.confidence,
            analyst_confirmed_benign=True,
        )
        if applied.accepted:
            return decision
        # A stale budget/state must never leave an un-applied item marked active.
        self.quarantine.rollback(reviewer_id=reviewer_id, reviewer_authorized=reviewer_authorized)
        self.adapter.rollback()
        return QuarantineDecision(candidate_id, "rejected", "adapter_commit_failed_and_rolled_back",
                                  self.adapter.adaptation_count)

    def transform(self, values: Sequence[float]) -> list[float]:
        return self.adapter.transform(values)

    def rollback(self, *, reviewer_id: str, reviewer_authorized: bool) -> QuarantineDecision:
        decision = self.quarantine.rollback(
            reviewer_id=reviewer_id, reviewer_authorized=reviewer_authorized,
        )
        if decision.status == "rolled_back":
            self.adapter.rollback()
        return decision

    @property
    def state(self) -> dict[str, object]:
        return self.adapter.state
