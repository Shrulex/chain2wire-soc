"""Deterministic evidence tools used by the Investigator, Challenger, and Judge."""
from __future__ import annotations

from collections import Counter
from typing import Any

from shared.schemas import CodeSliceAlert, EncryptedFlowAlert, SandboxVerdict, VerificationVerdict
from services.soc.models import CorrelatedIncident, SocRecord, get_alert_id, get_record_id


def collect_evidence_inventory(incident: CorrelatedIncident, records: list[SocRecord]) -> dict[str, Any]:
    code_alerts = [r for r in records if isinstance(r, CodeSliceAlert)]
    flow_alerts = [r for r in records if isinstance(r, EncryptedFlowAlert)]
    verdicts = [r for r in records if isinstance(r, SandboxVerdict)]
    by_id = {get_record_id(r): r for r in records}
    cross_layer_edges = []
    for edge in incident.edges:
        left, right = by_id.get(edge.source_record_id), by_id.get(edge.target_record_id)
        if ((isinstance(left, CodeSliceAlert) and isinstance(right, EncryptedFlowAlert))
                or (isinstance(right, CodeSliceAlert) and isinstance(left, EncryptedFlowAlert))):
            cross_layer_edges.append(edge)
    return {
        "record_count": len(records),
        "code_alerts": code_alerts,
        "flow_alerts": flow_alerts,
        "sandbox_verdicts": verdicts,
        "cross_layer_edges": cross_layer_edges,
        "matched_provenance_keys": sorted({k for e in cross_layer_edges for k in e.matched_keys}),
        "linked_alert_ids": sorted({get_alert_id(r) for r in [*code_alerts, *flow_alerts]}),
        "evidence_refs": incident.evidence_refs,
    }


def summarize_verification(verdicts: list[SandboxVerdict]) -> dict[str, Any]:
    counts = Counter(v.verdict.value for v in verdicts)
    return {
        "count": len(verdicts),
        "counts": dict(sorted(counts.items())),
        "all_deterministic": bool(verdicts) and all(
            v.verdict in {VerificationVerdict.PASS_EXPLOIT, VerificationVerdict.NO_EXPLOIT}
            for v in verdicts
        ),
        "has_exploit": any(v.verdict == VerificationVerdict.PASS_EXPLOIT for v in verdicts),
        "has_no_exploit": any(v.verdict == VerificationVerdict.NO_EXPLOIT for v in verdicts),
    }


def investigator_tool(incident: CorrelatedIncident, records: list[SocRecord]) -> dict[str, Any]:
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
    else:
        hypothesis = "No typed code or encrypted-flow alert is available."
    return {
        "hypothesis": hypothesis,
        "inventory": inventory,
        "verification": summarize_verification(inventory["sandbox_verdicts"]),
    }


def challenger_tool(investigator: dict[str, Any]) -> dict[str, Any]:
    inventory = investigator["inventory"]
    verification = investigator["verification"]
    challenges: list[str] = []
    if inventory["code_alerts"] and inventory["flow_alerts"] and not inventory["cross_layer_edges"]:
        challenges.append("Code and flow alerts have no shared explicit provenance key.")
    if not verification["count"]:
        challenges.append("No deterministic sandbox verdict is attached.")
    elif not verification["all_deterministic"]:
        challenges.append("At least one verification result is TIMEOUT, HARNESS_ERROR, or INCONCLUSIVE.")
    if verification["has_exploit"] and verification["has_no_exploit"]:
        challenges.append("The scenario contains contradictory PASS_EXPLOIT and NO_EXPLOIT verdicts.")
    if verification["has_exploit"] and not inventory["cross_layer_edges"]:
        challenges.append("A positive sandbox result is not connected to a cross-layer provenance edge.")
    high_code = any(a.gnn_score >= 0.5 for a in inventory["code_alerts"])
    high_flow = any(a.anomaly_score >= 0.5 for a in inventory["flow_alerts"])
    if (high_code or high_flow) and verification["has_no_exploit"] and not verification["has_exploit"]:
        challenges.append("A high-scoring detector alert remains despite a NO_EXPLOIT result.")
    return {
        "challenges": challenges,
        "rebuttal": " ".join(challenges) if challenges else
            "No policy-level contradiction was found in the structured evidence.",
    }


def judge_tool(
    incident: CorrelatedIncident,
    investigator: dict[str, Any],
    challenger: dict[str, Any],
) -> dict[str, Any]:
    inventory = investigator["inventory"]
    verification = investigator["verification"]
    alerts = [*inventory["code_alerts"], *inventory["flow_alerts"]]
    verdicts = inventory["sandbox_verdicts"]
    contradiction = verification["has_exploit"] and verification["has_no_exploit"]
    cross_layer_confirmed = bool(
        inventory["code_alerts"] and inventory["flow_alerts"] and inventory["cross_layer_edges"]
    )
    if (cross_layer_confirmed and verification["has_exploit"]
            and not contradiction and verification["all_deterministic"]
            and not challenger["challenges"]):
        final, confidence = "ESCALATE_BLOCK", 0.95
        rationale = "Explicit code-to-flow provenance and positive deterministic verification agree."
    elif (verdicts and all(v.verdict == VerificationVerdict.NO_EXPLOIT for v in verdicts)
          and alerts
          and all(a.gnn_score < 0.5 for a in inventory["code_alerts"])
          and all(a.anomaly_score < 0.5 for a in inventory["flow_alerts"])
          and not contradiction
          and not challenger["challenges"]):
        final, confidence = "DISMISS_FP", 0.90
        rationale = "All verification results are NO_EXPLOIT and all present detector scores are below conservative dismissal thresholds."
    else:
        final, confidence = "NEEDS_HUMAN", 0.50
        rationale = "Evidence is incomplete, ambiguous, contradictory, insufficiently linked, or above automatic-dismissal thresholds."
    return {
        "final_verdict": final,
        "confidence": confidence,
        "rationale": rationale,
        "linked_alert_ids": inventory["linked_alert_ids"],
        "sandbox_verdicts": verdicts,
        "evidence_refs": inventory["evidence_refs"],
        "sarif_artifact_ref": f"sarif://{incident.incident_id}/results.sarif",
    }
