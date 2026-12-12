"""Deterministic evidence tools used by the Investigator, Challenger, and Judge."""
from __future__ import annotations

from collections import Counter
from typing import Any

from shared.schemas import (
    CodeSliceAlert,
    CodeStaticCandidate,
    EncryptedFlowAlert,
    FlowDriftObservation,
    SandboxVerdict,
    SigmaRuleMatchEvent,
    VerificationVerdict,
)
from services.soc.models import (
    CorrelatedIncident,
    SocRecord,
    get_alert_id,
    get_record_id,
)


def collect_evidence_inventory(
    incident: CorrelatedIncident,
    records: list[SocRecord],
) -> dict[str, Any]:
    code_alerts = [r for r in records if isinstance(r, CodeSliceAlert)]
    static_code_candidates = [
        r for r in records if isinstance(r, CodeStaticCandidate)
    ]
    flow_alerts = [r for r in records if isinstance(r, EncryptedFlowAlert)]
    sigma_matches = [r for r in records if isinstance(r, SigmaRuleMatchEvent)]
    drift_observations = [
        r for r in records if isinstance(r, FlowDriftObservation)
    ]
    verdicts = [r for r in records if isinstance(r, SandboxVerdict)]
    by_id = {get_record_id(r): r for r in records}

    cross_layer_edges = []
    cross_layer_alert_ids: set[str] = set()
    for edge in incident.edges:
        left = by_id.get(edge.source_record_id)
        right = by_id.get(edge.target_record_id)
        if (
            isinstance(left, CodeSliceAlert)
            and isinstance(right, EncryptedFlowAlert)
        ) or (
            isinstance(right, CodeSliceAlert)
            and isinstance(left, EncryptedFlowAlert)
        ):
            cross_layer_edges.append(edge)
            cross_layer_alert_ids.update(
                {get_alert_id(left), get_alert_id(right)}
            )

    # Drift observations are distribution context, never detector alerts.
    # They are considered linked context only when an explicit provenance or
    # exact evidence-reference edge connects them to a typed code/flow alert.
    drift_context_edges = []
    linked_drift_observation_ids: set[str] = set()
    for edge in incident.edges:
        left = by_id.get(edge.source_record_id)
        right = by_id.get(edge.target_record_id)
        if isinstance(left, FlowDriftObservation) and isinstance(
            right, (CodeSliceAlert, EncryptedFlowAlert)
        ):
            drift_context_edges.append(edge)
            linked_drift_observation_ids.add(left.event_id)
        elif isinstance(right, FlowDriftObservation) and isinstance(
            left, (CodeSliceAlert, EncryptedFlowAlert)
        ):
            drift_context_edges.append(edge)
            linked_drift_observation_ids.add(right.event_id)

    # A verdict counts toward the decision only when its event_id or alert_id
    # explicitly identifies an alert that participates in a code<->flow edge.
    explicitly_linked_verdict_ids: set[str] = set()
    verifier_linked_alert_ids: set[str] = set()
    for edge in incident.edges:
        left = by_id.get(edge.source_record_id)
        right = by_id.get(edge.target_record_id)
        if isinstance(left, SandboxVerdict) and isinstance(
            right, (CodeSliceAlert, EncryptedFlowAlert)
        ):
            verdict, alert = left, right
        elif isinstance(right, SandboxVerdict) and isinstance(
            left, (CodeSliceAlert, EncryptedFlowAlert)
        ):
            verdict, alert = right, left
        else:
            continue

        explicit_verifier_link = bool(
            {"sandbox.event_id", "sandbox.alert_id"} & set(edge.matched_keys)
        )
        alert_id = get_alert_id(alert)
        if explicit_verifier_link and alert_id in cross_layer_alert_ids:
            explicitly_linked_verdict_ids.add(verdict.verdict_id)
            verifier_linked_alert_ids.add(alert_id)

    detector_alert_ids = {
        get_alert_id(alert) for alert in [*code_alerts, *flow_alerts]
    }
    unbound_detector_alert_ids = detector_alert_ids - verifier_linked_alert_ids
    linked_verdicts = [
        verdict for verdict in verdicts
        if verdict.verdict_id in explicitly_linked_verdict_ids
    ]
    unlinked_verdicts = [
        verdict for verdict in verdicts
        if verdict.verdict_id not in explicitly_linked_verdict_ids
    ]

    return {
        "record_count": len(records),
        "code_alerts": code_alerts,
        "static_code_candidates": static_code_candidates,
        "static_code_candidate_count": len(static_code_candidates),
        "flow_alerts": flow_alerts,
        "sigma_matches": sigma_matches,
        "sandbox_verdicts": verdicts,
        "drift_observations": drift_observations,
        "linked_drift_observations": [
            observation for observation in drift_observations
            if observation.event_id in linked_drift_observation_ids
        ],
        "unlinked_drift_observations": [
            observation for observation in drift_observations
            if observation.event_id not in linked_drift_observation_ids
        ],
        "drift_context_edges": drift_context_edges,
        "distribution_drift_summary": {
            "observation_count": len(drift_observations),
            "observations_with_detected_features": sum(
                bool(observation.drift_features)
                for observation in drift_observations
            ),
            "detected_features": sorted({
                feature
                for observation in drift_observations
                for feature in observation.drift_features
            }),
            "interpretation": "distribution change only; not an attack verdict or benign verdict",
        },
        "linked_sandbox_verdicts": linked_verdicts,
        "unlinked_sandbox_verdicts": unlinked_verdicts,
        "verifier_linked_alert_ids": sorted(verifier_linked_alert_ids),
        "unbound_detector_alert_ids": sorted(unbound_detector_alert_ids),
        "cross_layer_edges": cross_layer_edges,
        "cross_layer_alert_ids": sorted(cross_layer_alert_ids),
        "matched_provenance_keys": sorted({
            key for edge in cross_layer_edges for key in edge.matched_keys
        }),
        "linked_alert_ids": sorted({
            get_alert_id(record) for record in [*code_alerts, *flow_alerts, *sigma_matches]
        }),
        "evidence_refs": incident.evidence_refs,
    }


def summarize_verification(verdicts: list[SandboxVerdict]) -> dict[str, Any]:
    counts = Counter(str(verdict.verdict) for verdict in verdicts)
    return {
        "count": len(verdicts),
        "counts": dict(sorted(counts.items())),
        "all_deterministic": bool(verdicts) and all(
            verdict.verdict in {
                VerificationVerdict.PASS_EXPLOIT,
                VerificationVerdict.NO_EXPLOIT,
            }
            for verdict in verdicts
        ),
        "has_exploit": any(
            verdict.verdict == VerificationVerdict.PASS_EXPLOIT
            for verdict in verdicts
        ),
        "has_no_exploit": any(
            verdict.verdict == VerificationVerdict.NO_EXPLOIT
            for verdict in verdicts
        ),
    }


def investigator_tool(
    incident: CorrelatedIncident,
    records: list[SocRecord],
) -> dict[str, Any]:
    inventory = collect_evidence_inventory(incident, records)
    if inventory["code_alerts"] and inventory["flow_alerts"]:
        if inventory["cross_layer_edges"]:
            hypothesis = (
                "Code and encrypted-flow alerts share explicit provenance keys: "
                + ", ".join(inventory["matched_provenance_keys"])
                + ". This is a cross-layer candidate requiring deterministic verification."
            )
        else:
            hypothesis = (
                "Code and flow alerts coexist, but no explicit identifier connects them. "
                "Scenario or temporal proximity alone is not causal evidence."
            )
    elif inventory["code_alerts"]:
        hypothesis = "A code alert exists, but no runtime encrypted-flow alert is present."
    elif inventory["flow_alerts"]:
        hypothesis = "A runtime encrypted-flow alert exists, but no code alert is present."
    elif inventory["sigma_matches"]:
        rule_titles = sorted({match.rule_title for match in inventory["sigma_matches"]})
        hypothesis = (
            "One or more Sigma rule matches exist for normalized telemetry: "
            + ", ".join(rule_titles[:5])
            + ". This is rule-based context only; no independent code/flow alert or verifier establishes malicious activity."
        )
    else:
        hypothesis = "No typed code or encrypted-flow alert is available."
    if inventory["static_code_candidate_count"]:
        hypothesis += (
            f" {inventory['static_code_candidate_count']} static code sink candidate(s) "
            "are present as unverified context only."
        )

    return {
        "hypothesis": hypothesis,
        "inventory": inventory,
        "verification": summarize_verification(
            inventory["linked_sandbox_verdicts"]
        ),
    }


def challenger_tool(investigator: dict[str, Any]) -> dict[str, Any]:
    inventory = investigator["inventory"]
    verification = investigator["verification"]
    challenges: list[str] = []

    if inventory["sigma_matches"] and not (inventory["code_alerts"] or inventory["flow_alerts"]):
        challenges.append(
            "A Sigma rule match is a rule-based telemetry signal, not independent proof of malicious activity; no code/flow corroboration is present."
        )
    if (
        inventory["code_alerts"]
        and inventory["flow_alerts"]
        and not inventory["cross_layer_edges"]
    ):
        challenges.append(
            "Code and flow alerts have no shared explicit provenance key."
        )
    if not verification["count"]:
        challenges.append(
            "No deterministic sandbox verdict is explicitly linked to the cross-layer alert chain."
        )
    elif inventory["unbound_detector_alert_ids"]:
        challenges.append(
            "One or more code/flow alerts lack an explicit deterministic verifier binding: "
            + ", ".join(inventory["unbound_detector_alert_ids"])
            + "."
        )
    if verification["count"] and not verification["all_deterministic"]:
        challenges.append(
            "At least one linked verification result is TIMEOUT, HARNESS_ERROR, or INCONCLUSIVE."
        )
    if inventory["unlinked_sandbox_verdicts"]:
        challenges.append(
            "One or more sandbox verdicts are not explicitly linked to an alert in the cross-layer evidence chain."
        )
    if verification["has_exploit"] and verification["has_no_exploit"]:
        challenges.append(
            "The linked verifier results contain contradictory PASS_EXPLOIT and NO_EXPLOIT verdicts."
        )
    if verification["has_exploit"] and not inventory["cross_layer_edges"]:
        challenges.append(
            "A positive sandbox result is not connected to a cross-layer provenance edge."
        )

    high_code = any(
        alert.gnn_score >= 0.5 for alert in inventory["code_alerts"]
    )
    high_flow = any(
        alert.anomaly_score >= 0.5 for alert in inventory["flow_alerts"]
    )
    if (
        (high_code or high_flow)
        and verification["has_no_exploit"]
        and not verification["has_exploit"]
    ):
        challenges.append(
            "A high-scoring detector alert remains despite a linked NO_EXPLOIT result."
        )

    context_notes: list[str] = []
    if inventory["static_code_candidate_count"]:
        context_notes.append(
            "Static code sink candidates are parser/rule context only. They are not "
            "detector alerts, GNN scores, verified vulnerabilities or automatic-verdict evidence."
        )
    if inventory["drift_observations"]:
        context_notes.append(
            "Encrypted-flow drift observations are distribution-change context only. "
            "They are not maliciousness or benignness verdicts and do not independently "
            "justify escalation or dismissal."
        )

    rebuttal_parts = (
        [" ".join(challenges)]
        if challenges
        else ["No policy-level contradiction was found in the structured evidence."]
    )
    rebuttal_parts.extend(context_notes)
    return {
        "challenges": challenges,
        "context_notes": context_notes,
        "rebuttal": " ".join(rebuttal_parts),
    }


def judge_tool(
    incident: CorrelatedIncident,
    investigator: dict[str, Any],
    challenger: dict[str, Any],
) -> dict[str, Any]:
    inventory = investigator["inventory"]
    verification = investigator["verification"]
    alerts = [*inventory["code_alerts"], *inventory["flow_alerts"]]
    all_verdicts = inventory["sandbox_verdicts"]
    linked_verdicts = inventory["linked_sandbox_verdicts"]
    contradiction = (
        verification["has_exploit"] and verification["has_no_exploit"]
    )
    no_orphan_verdicts = not inventory["unlinked_sandbox_verdicts"]
    cross_layer_confirmed = bool(
        inventory["code_alerts"]
        and inventory["flow_alerts"]
        and inventory["cross_layer_edges"]
    )
    all_detector_alerts_bound = bool(alerts) and not inventory[
        "unbound_detector_alert_ids"
    ]

    if (
        cross_layer_confirmed
        and all_detector_alerts_bound
        and verification["has_exploit"]
        and not contradiction
        and verification["all_deterministic"]
        and no_orphan_verdicts
        and not challenger["challenges"]
    ):
        final, confidence = "ESCALATE_BLOCK", 0.95
        rationale = (
            "Explicit code-to-flow provenance and a positively verified sandbox "
            "result attached to that alert chain agree."
        )
    elif (
        linked_verdicts
        and all_detector_alerts_bound
        and all(
            verdict.verdict == VerificationVerdict.NO_EXPLOIT
            for verdict in linked_verdicts
        )
        and no_orphan_verdicts
        and alerts
        and all(
            alert.gnn_score < 0.5 for alert in inventory["code_alerts"]
        )
        and all(
            alert.anomaly_score < 0.5 for alert in inventory["flow_alerts"]
        )
        and not contradiction
        and not challenger["challenges"]
    ):
        final, confidence = "DISMISS_FP", 0.90
        rationale = (
            "Every explicitly linked verifier result is NO_EXPLOIT and all "
            "present detector scores are below conservative dismissal thresholds."
        )
    else:
        final, confidence = "NEEDS_HUMAN", 0.50
        rationale = (
            "Evidence is incomplete, ambiguous, contradictory, insufficiently "
            "linked, or above automatic-disposition thresholds."
        )

    return {
        "final_verdict": final,
        "confidence": confidence,
        "rationale": rationale,
        "linked_alert_ids": inventory["linked_alert_ids"],
        "sandbox_verdicts": all_verdicts,
        "evidence_refs": inventory["evidence_refs"],
        "sarif_artifact_ref": f"sarif://{incident.incident_id}/results.sarif",
    }
