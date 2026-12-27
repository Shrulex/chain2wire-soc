"""Adapter from River flow-drift signals to typed SOC context evidence.

The produced record is deliberately not an EncryptedFlowAlert. It carries
distribution-change metadata only and cannot create an incident by itself.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from services.wire_ml.drift import FlowDriftSignal
from shared.schemas import FlowDriftObservation


def to_soc_drift_observation(
    signal: FlowDriftSignal,
    *,
    scenario_id: str,
    dataset_id: str | None = None,
    evidence_refs: Sequence[str] = (),
    pr_id: str | None = None,
    commit_sha: str | None = None,
    build_id: str | None = None,
    container_id: str | None = None,
) -> FlowDriftObservation:
    """Convert a monitor signal to non-alert SOC evidence.

    Provenance fields are included only when the caller has an explicit,
    verified association. A scenario ID alone is not a correlation key.
    """
    if not scenario_id.strip():
        raise ValueError("scenario_id must not be empty")
    feature_names = sorted(signal.observations)
    if not feature_names:
        raise ValueError("signal must contain at least one feature observation")

    return FlowDriftObservation(
        scenario_id=scenario_id,
        timestamp=datetime.fromtimestamp(float(signal.timestamp), tz=timezone.utc),
        evidence_refs=list(evidence_refs),
        pr_id=pr_id,
        commit_sha=commit_sha,
        build_id=build_id,
        container_id=container_id,
        window_id=signal.window_id,
        detector="river_kswin",
        sample_count=signal.sample_count,
        feature_names=feature_names,
        drift_features=sorted(signal.drift_features),
        feature_values={
            name: signal.observations[name].value
            for name in feature_names
        },
        feature_p_values={
            name: signal.observations[name].p_value
            for name in feature_names
        },
        family_alpha=signal.family_alpha,
        per_feature_alpha=signal.per_feature_alpha,
        dataset_id=dataset_id,
        payload_bytes_used=False,
        attack_labels_present=False,
        online_model_adaptation=False,
    )
