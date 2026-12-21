"""Explicit provenance edges plus separately typed non-causal endpoint/time context."""
from __future__ import annotations

import hashlib
import json
import ipaddress
import math
from itertools import combinations
from typing import Iterable

from shared.schemas import (
    CodeSliceAlert,
    EncryptedFlowAlert,
    FlowDriftObservation,
    SandboxVerdict,
    SigmaRuleMatchEvent,
    SecurityTelemetryEvent,
    ZeekConnectionEvent,
)
from services.soc.models import (
    CorrelatedIncident,
    CorrelationEdge,
    ContextualAssociation,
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


def _normalise_transport(value: object) -> str | None:
    raw = str(getattr(value, "value", value)).strip().casefold()
    if raw == "quic":
        return "udp"
    return raw if raw in {"tcp", "udp"} else None


def _endpoint_context_key(record: SecurityTelemetryEvent | ZeekConnectionEvent) -> tuple | None:
    if isinstance(record, SecurityTelemetryEvent):
        src_ip, dst_ip = record.src_ip, record.dst_ip
        src_port, dst_port = record.src_port, record.dst_port
        transport = _normalise_transport(record.protocol)
    else:
        src_ip, dst_ip = record.src_ip, record.dst_ip
        src_port, dst_port = record.src_port, record.dst_port
        transport = _normalise_transport(record.transport_protocol)

    if None in (src_ip, dst_ip, src_port, dst_port) or transport is None:
        return None
    try:
        endpoints = sorted((
            (ipaddress.ip_address(str(src_ip)).compressed, int(src_port)),
            (ipaddress.ip_address(str(dst_ip)).compressed, int(dst_port)),
        ))
    except (TypeError, ValueError):
        return None
    return (transport, endpoints[0], endpoints[1])


def _build_contextual_associations(
    records: list[SocRecord],
    *,
    window_seconds: float,
) -> list[ContextualAssociation]:
    """Join only complete endpoint tuples and trusted source timestamps.

    These associations are intentionally not CorrelationEdge instances. Ambiguous
    port-reuse candidates are surfaced without selecting a target.
    """
    zeek_by_key: dict[tuple, list[ZeekConnectionEvent]] = {}
    for record in records:
        if isinstance(record, ZeekConnectionEvent):
            key = _endpoint_context_key(record)
            if key is not None:
                zeek_by_key.setdefault(key, []).append(record)

    for candidates in zeek_by_key.values():
        candidates.sort(key=lambda item: item.timestamp)

    associations: list[ContextualAssociation] = []
    for telemetry in records:
        if not isinstance(telemetry, SecurityTelemetryEvent):
            continue
        if telemetry.timestamp_quality != "source":
            continue
        key = _endpoint_context_key(telemetry)
        if key is None:
            continue

        matches = [
            candidate for candidate in zeek_by_key.get(key, [])
            if abs((telemetry.timestamp - candidate.timestamp).total_seconds()) <= window_seconds
        ]
        if not matches:
            continue

        candidate_ids = sorted(candidate.event_id for candidate in matches)
        is_ambiguous = len(candidate_ids) > 1
        target = None if is_ambiguous else candidate_ids[0]
        delta = None
        if target is not None:
            target_record = next(candidate for candidate in matches if candidate.event_id == target)
            delta = abs((telemetry.timestamp - target_record.timestamp).total_seconds())

        digest = hashlib.sha256(json.dumps(
            [telemetry.event_id, candidate_ids, window_seconds],
            separators=(",", ":"),
        ).encode("utf-8")).hexdigest()[:20]
        associations.append(ContextualAssociation(
            association_id=f"context-{digest}",
            source_record_id=telemetry.event_id,
            status="ambiguous" if is_ambiguous else "matched",
            target_record_id=target,
            candidate_record_ids=candidate_ids,
            matched_fields=[
                "source_and_destination_ip",
                "source_and_destination_port",
                "transport_protocol",
                "source_timestamp_within_window",
            ],
            time_delta_seconds=delta,
            window_seconds=window_seconds,
        ))

    return sorted(associations, key=lambda item: item.association_id)


class ProvenanceCorrelator:
    """Builds causal edges only from explicit identifiers; endpoint/time matches remain context."""

    def __init__(self, *, context_window_seconds: float = 5.0) -> None:
        if (
            isinstance(context_window_seconds, bool)
            or not isinstance(context_window_seconds, (int, float))
            or not math.isfinite(float(context_window_seconds))
            or not 0.0 < float(context_window_seconds) <= 300.0
        ):
            raise ValueError("context_window_seconds must be finite and in (0, 300]")
        self.context_window_seconds = float(context_window_seconds)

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
        contextual_associations = _build_contextual_associations(
            scenario_records,
            window_seconds=self.context_window_seconds,
        )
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
            contextual_associations=contextual_associations,
            evidence_refs=evidence_refs,
        )
