"""Explicit-identifier provenance correlation; never links by time proximity."""
from __future__ import annotations

import hashlib
import json
from itertools import combinations
from typing import Iterable

from shared.schemas import (
    CodeSliceAlert,
    EncryptedFlowAlert,
    FlowDriftObservation,
    SandboxVerdict,
    SigmaRuleMatchEvent,
)
from services.soc.models import (
    CorrelatedIncident,
    CorrelationEdge,
    SocRecord,
    get_alert_id,
    get_record_id,
    get_record_type,
)


PROVENANCE_FIELDS = ("pr_id", "commit_sha", "build_id", "container_id")
SOURCE_LINEAGE_FIELDS = {"pr_id", "commit_sha"}
EXECUTION_LINEAGE_FIELDS = {"build_id", "container_id"}


def _relation_type(matched_keys: list[str]) -> str:
    """Classify the strongest evidenced relation without changing edge creation."""
    keys = set(matched_keys)
    if any(key.startswith("sandbox.") for key in keys):
        return "verifier_binding"
    if keys & EXECUTION_LINEAGE_FIELDS:
        return "execution_lineage"
    if keys & SOURCE_LINEAGE_FIELDS:
        return "source_lineage"
    if "evidence_refs" in keys or "sigma.source_event_id" in keys:
        return "evidence_reference"
    raise ValueError("cannot classify an edge without an explicit match key")


def _explicit_matches(left: SocRecord, right: SocRecord) -> tuple[list[str], list[str]]:
    matched: list[str] = []
    shared_refs = sorted(set(left.evidence_refs) & set(right.evidence_refs))
    for field in PROVENANCE_FIELDS:
        left_value = getattr(left, field, None)
        right_value = getattr(right, field, None)
        if left_value and right_value and left_value == right_value:
            matched.append(field)

    if shared_refs:
        matched.append("evidence_refs")

    if isinstance(left, SigmaRuleMatchEvent) and left.source_event_id == getattr(right, "event_id", None):
        matched.append("sigma.source_event_id")
    if isinstance(right, SigmaRuleMatchEvent) and right.source_event_id == getattr(left, "event_id", None):
        matched.append("sigma.source_event_id")

    # A deterministic verifier must point to a specific source alert/event.
    if isinstance(left, SandboxVerdict):
        if left.event_id == getattr(right, "event_id", None):
            matched.append("sandbox.event_id")
        if left.alert_id in {
            getattr(right, "event_id", None),
            getattr(right, "alert_id", None),
        }:
            matched.append("sandbox.alert_id")
    if isinstance(right, SandboxVerdict):
        if right.event_id == getattr(left, "event_id", None):
            matched.append("sandbox.event_id")
        if right.alert_id in {
            getattr(left, "event_id", None),
            getattr(left, "alert_id", None),
        }:
            matched.append("sandbox.alert_id")

    return sorted(set(matched)), shared_refs


class ProvenanceCorrelator:
    """Builds edges only from explicit identifiers or exact evidence references."""

    def correlate(self, records: Iterable[SocRecord], scenario_id: str) -> CorrelatedIncident:
        scenario_records = [
            record for record in records if record.scenario_id == scenario_id
        ]
        if not scenario_records:
            raise ValueError(f"no records found for scenario_id {scenario_id!r}")

        code_alerts = [r for r in scenario_records if isinstance(r, CodeSliceAlert)]
        flow_alerts = [r for r in scenario_records if isinstance(r, EncryptedFlowAlert)]
        sandbox_verdicts = [r for r in scenario_records if isinstance(r, SandboxVerdict)]
        drift_observations = [
            r for r in scenario_records if isinstance(r, FlowDriftObservation)
        ]
        sigma_matches = [r for r in scenario_records if isinstance(r, SigmaRuleMatchEvent)]
        linked_alerts = [*code_alerts, *flow_alerts, *sigma_matches]
        if not linked_alerts:
            raise ValueError("at least one code or encrypted-flow alert (or Sigma rule-match alert) is required")

        edges: list[CorrelationEdge] = []
        for left, right in combinations(scenario_records, 2):
            matched_keys, shared_refs = _explicit_matches(left, right)
            if not matched_keys:
                continue
            left_id = get_record_id(left)
            right_id = get_record_id(right)
            source_id, target_id = sorted((left_id, right_id))
            edge_digest = hashlib.sha256(
                json.dumps(
                    [scenario_id, source_id, target_id, matched_keys],
                    separators=(",", ":"),
                ).encode("utf-8")
            ).hexdigest()[:20]
            edges.append(
                CorrelationEdge(
                    edge_id=f"edge-{edge_digest}",
                    scenario_id=scenario_id,
                    source_record_id=source_id,
                    target_record_id=target_id,
                    source_record_type=(
                        get_record_type(left) if get_record_id(left) == source_id
                        else get_record_type(right)
                    ),
                    target_record_type=(
                        get_record_type(right) if get_record_id(right) == target_id
                        else get_record_type(left)
                    ),
                    matched_keys=matched_keys,
                    relation_type=_relation_type(matched_keys),
                    evidence_refs=shared_refs,
                )
            )

        record_ids = sorted({get_record_id(record) for record in scenario_records})
        incident_digest = hashlib.sha256(
            json.dumps(
                [scenario_id, record_ids],
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()[:24]
        evidence_refs = sorted({
            reference
            for record in scenario_records
            for reference in record.evidence_refs
        })
        return CorrelatedIncident(
            incident_id=f"incident-{incident_digest}",
            scenario_id=scenario_id,
            record_ids=record_ids,
            linked_alert_ids=sorted({get_alert_id(r) for r in linked_alerts}),
            code_alert_ids=sorted({get_alert_id(r) for r in code_alerts}),
            flow_alert_ids=sorted({get_alert_id(r) for r in flow_alerts}),
            sandbox_verdict_ids=sorted({r.verdict_id for r in sandbox_verdicts}),
            drift_observation_ids=sorted({
                r.event_id for r in drift_observations
            }),
            sigma_match_ids=sorted({r.event_id for r in sigma_matches}),
            edges=sorted(edges, key=lambda edge: edge.edge_id),
            evidence_refs=evidence_refs,
        )
