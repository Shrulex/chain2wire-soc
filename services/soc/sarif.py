"""Generate SARIF 2.1.0 from typed incident evidence and SOC disposition."""
from __future__ import annotations

from typing import Any

from shared.schemas import (
    CodeSliceAlert, DialecticalDecision, EncryptedFlowAlert,
    FlowDriftObservation, SandboxVerdict, SigmaRuleMatchEvent, VerificationVerdict,
)
from services.soc.models import CorrelatedIncident, SocRecord, get_alert_id


SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"


def build_sarif(
    incident: CorrelatedIncident,
    decision: DialecticalDecision,
    records: list[SocRecord],
) -> dict[str, Any]:
    rules = [
        {"id": "C2W.CODE.SUSPICIOUS_SINK", "shortDescription": {"text": "Potentially dangerous code sink"}},
        {"id": "C2W.FLOW.ENCRYPTED_ANOMALY", "shortDescription": {"text": "Encrypted-flow anomaly"}},
        {"id": "C2W.SANDBOX.VERIFICATION", "shortDescription": {"text": "Deterministic verification result"}},
        {"id": "C2W.FLOW.DISTRIBUTION_DRIFT_CONTEXT", "shortDescription": {"text": "Flow distribution drift context (not an attack verdict)"}},
        {"id": "C2W.SIGMA.RULE_MATCH_CONTEXT", "shortDescription": {"text": "Sigma rule match context (not independently verified malicious activity)"}},
    ]
    results: list[dict[str, Any]] = []
    for record in records:
        if isinstance(record, CodeSliceAlert):
            result = {
                "ruleId": "C2W.CODE.SUSPICIOUS_SINK",
                "level": "error" if record.gnn_score >= 0.8 else "warning",
                "message": {"text": f"Code sink candidate {record.sink_symbol} scored {record.gnn_score:.3f} in {record.file_path}."},
                "properties": {
                    "scenarioId": incident.scenario_id, "incidentId": incident.incident_id,
                    "alertId": get_alert_id(record), "gnnScore": record.gnn_score,
                    "evidenceRefs": record.evidence_refs,
                },
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": record.file_path}}}],
            }
            results.append(result)
        elif isinstance(record, EncryptedFlowAlert):
            results.append({
                "ruleId": "C2W.FLOW.ENCRYPTED_ANOMALY",
                "level": "error" if record.anomaly_score >= 0.8 else "warning",
                "message": {"text": f"Encrypted-flow anomaly scored {record.anomaly_score:.3f}; transport={record.transport_protocol}, application={record.application_protocol}."},
                "properties": {
                    "scenarioId": incident.scenario_id, "incidentId": incident.incident_id,
                    "alertId": get_alert_id(record), "anomalyScore": record.anomaly_score,
                    "sourceIp": record.src_ip, "destinationIp": record.dst_ip,
                    "destinationPort": record.dst_port, "evidenceRefs": record.evidence_refs,
                },
            })
        elif isinstance(record, FlowDriftObservation):
            drift_text = (
                ", ".join(record.drift_features)
                if record.drift_features
                else "no feature triggered"
            )
            results.append({
                "ruleId": "C2W.FLOW.DISTRIBUTION_DRIFT_CONTEXT",
                "level": "note",
                "message": {
                    "text": (
                        f"Flow distribution drift observation for window {record.window_id}: "
                        f"{drift_text}. This is distribution context only, not an attack or benign verdict."
                    )
                },
                "properties": {
                    "scenarioId": incident.scenario_id,
                    "incidentId": incident.incident_id,
                    "observationId": record.event_id,
                    "windowId": record.window_id,
                    "contextOnly": True,
                    "maliciousnessVerdict": False,
                    "driftFeatures": record.drift_features,
                    "featurePValues": record.feature_p_values,
                    "familyAlpha": record.family_alpha,
                    "perFeatureAlpha": record.per_feature_alpha,
                    "payloadBytesUsed": False,
                    "attackLabelsPresent": False,
                    "onlineModelAdaptation": False,
                    "datasetId": record.dataset_id,
                    "evidenceRefs": record.evidence_refs,
                },
            })
        elif isinstance(record, SigmaRuleMatchEvent):
            results.append({
                "ruleId": "C2W.SIGMA.RULE_MATCH_CONTEXT",
                "level": "note",
                "message": {
                    "text": (
                        f"Sigma rule {record.rule_title!r} matched normalized source "
                        f"event {record.source_event_id}. This is rule-derived context "
                        "only, not independent proof of malicious activity."
                    )
                },
                "properties": {
                    "scenarioId": incident.scenario_id,
                    "incidentId": incident.incident_id,
                    "alertId": get_alert_id(record),
                    "sourceEventId": record.source_event_id,
                    "ruleId": record.rule_id,
                    "ruleVersion": record.rule_version,
                    "ruleSha256": record.rule_sha256,
                    "ruleLevel": record.rule_level,
                    "ruleStatus": record.rule_status,
                    "matchedSelections": record.matched_selections,
                    "attackTacticsFromRule": record.attack_tactics,
                    "attackTechniquesFromRule": [
                        item.model_dump(mode="json") for item in record.attack_techniques
                    ],
                    "contextOnly": True,
                    "independentMaliciousnessVerdict": False,
                    "evidenceRefs": record.evidence_refs,
                },
            })
        elif isinstance(record, SandboxVerdict):
            exploit = record.verdict == VerificationVerdict.PASS_EXPLOIT
            results.append({
                "ruleId": "C2W.SANDBOX.VERIFICATION",
                "level": "error" if exploit else "note",
                "message": {"text": f"Sandbox verification returned {str(record.verdict)} for alert {record.alert_id}."},
                "properties": {
                    "scenarioId": record.scenario_id, "incidentId": incident.incident_id,
                    "alertId": record.alert_id, "verdictId": record.verdict_id,
                    "verificationVerdict": str(record.verdict),
                    "transferredBytes": record.transferred_bytes,
                    "invariantResults": [item.model_dump(mode="json") for item in record.invariant_results],
                    "evidenceRefs": record.evidence_refs,
                },
            })
    return {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": "Chain2Wire-SOC",
                "informationUri": "https://github.com/Shrulex/chain2wire-soc",
                "rules": rules,
            }},
            "results": results,
            "properties": {
                "incidentId": incident.incident_id,
                "scenarioId": incident.scenario_id,
                "finalVerdict": decision.final_verdict,
                "correlationEdgeIds": [edge.edge_id for edge in incident.edges],
                "evidenceRefs": decision.evidence_refs,
            },
        }],
    }
