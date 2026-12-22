"""Typed SOC records and provenance-graph models."""
from __future__ import annotations

from typing import Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

from shared.schemas import (
    BuildScenarioEvent,
    CodeSliceAlert,
    CodeStaticCandidate,
    EncryptedFlowAlert,
    FlowDriftObservation,
    PullRequestEvent,
    SandboxVerdict,
    SecurityTelemetryEvent,
    SigmaRuleMatchEvent,
    ZeekConnectionEvent,
)


RECORD_MODELS = {
    "pull_request": PullRequestEvent,
    "build_scenario": BuildScenarioEvent,
    "zeek_connection": ZeekConnectionEvent,
    "code_alert": CodeSliceAlert,
    "code_static_candidate": CodeStaticCandidate,
    "flow_alert": EncryptedFlowAlert,
    "flow_drift_observation": FlowDriftObservation,
    "security_telemetry": SecurityTelemetryEvent,
    "sigma_rule_match": SigmaRuleMatchEvent,
    "sandbox_verdict": SandboxVerdict,
}

SocRecord = Union[
    PullRequestEvent,
    BuildScenarioEvent,
    ZeekConnectionEvent,
    CodeSliceAlert,
    CodeStaticCandidate,
    EncryptedFlowAlert,
    FlowDriftObservation,
    SecurityTelemetryEvent,
    SigmaRuleMatchEvent,
    SandboxVerdict,
]


class RecordInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_type: Literal[
        "pull_request",
        "build_scenario",
        "zeek_connection",
        "code_alert",
        "code_static_candidate",
        "flow_alert",
        "flow_drift_observation",
        "security_telemetry",
        "sigma_rule_match",
        "sandbox_verdict",
    ]
    payload: dict[str, Any]


class CodeStaticCandidateBatchInput(BaseModel):
    """A bounded collection of static candidates; payloads remain individually typed."""

    model_config = ConfigDict(extra="forbid")
    candidates: list[dict[str, Any]] = Field(min_length=1, max_length=100)


class CorrelateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: str = Field(min_length=1, max_length=128)


class CorrelationEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    edge_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    source_record_id: str = Field(min_length=1)
    target_record_id: str = Field(min_length=1)
    source_record_type: str = Field(min_length=1)
    target_record_type: str = Field(min_length=1)
    # Retained for compatibility with clients that consume the original edge contract.
    relation: Literal["explicit_provenance_match"] = "explicit_provenance_match"
    # More precise semantics; optional for old stored incidents created before this field.
    relation_type: Literal[
        "source_lineage",
        "execution_lineage",
        "evidence_reference",
        "verifier_binding",
    ] | None = None
    matched_keys: list[str] = Field(min_length=1)
    evidence_refs: list[str] = Field(default_factory=list)


class ContextualAssociation(BaseModel):
    """Non-causal endpoint/time association for analyst context only."""

    model_config = ConfigDict(extra="forbid")

    association_id: str = Field(min_length=1)
    source_record_id: str = Field(min_length=1)
    source_record_type: Literal["security_telemetry"] = "security_telemetry"
    target_record_type: Literal["zeek_connection"] = "zeek_connection"
    status: Literal["matched", "ambiguous"]
    relation: Literal["endpoint_tuple_within_time_window_non_causal"] = (
        "endpoint_tuple_within_time_window_non_causal"
    )
    target_record_id: str | None = None
    candidate_record_ids: list[str] = Field(min_length=1)
    matched_fields: list[str] = Field(min_length=1)
    time_delta_seconds: float | None = Field(default=None, ge=0.0)
    window_seconds: float = Field(gt=0.0)

    @model_validator(mode="after")
    def validate_contextual_status(self) -> "ContextualAssociation":
        if self.status == "matched":
            if not self.target_record_id or self.candidate_record_ids != [self.target_record_id]:
                raise ValueError("a matched contextual association must identify exactly one target")
            if self.time_delta_seconds is None:
                raise ValueError("a matched contextual association requires a time delta")
        elif self.target_record_id is not None or len(self.candidate_record_ids) < 2:
            raise ValueError("an ambiguous contextual association requires multiple candidates and no selected target")
        return self


class CorrelatedIncident(BaseModel):
    model_config = ConfigDict(extra="forbid")

    incident_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    record_ids: list[str] = Field(min_length=1)
    linked_alert_ids: list[str] = Field(min_length=1)
    code_alert_ids: list[str] = Field(default_factory=list)
    flow_alert_ids: list[str] = Field(default_factory=list)
    sandbox_verdict_ids: list[str] = Field(default_factory=list)
    drift_observation_ids: list[str] = Field(default_factory=list)
    sigma_match_ids: list[str] = Field(default_factory=list)
    edges: list[CorrelationEdge] = Field(default_factory=list)
    contextual_associations: list[ContextualAssociation] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)


class StoredRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1)
    record_type: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    payload: dict[str, Any]


def parse_soc_record(record_type: str, payload: dict[str, Any]) -> SocRecord:
    model = RECORD_MODELS.get(record_type)
    if model is None:
        raise ValueError(f"unsupported SOC record_type: {record_type}")
    return model.model_validate(payload)


def get_record_type(record: SocRecord) -> str:
    for name, model in RECORD_MODELS.items():
        if isinstance(record, model):
            return name
    raise TypeError(f"unsupported SOC record model: {type(record).__name__}")


def get_record_id(record: SocRecord) -> str:
    if isinstance(record, SandboxVerdict):
        return record.verdict_id
    return record.event_id


def get_scenario_id(record: SocRecord) -> str:
    return record.scenario_id


def get_alert_id(record: CodeSliceAlert | EncryptedFlowAlert | SigmaRuleMatchEvent) -> str:
    return record.alert_id or record.event_id



def summarize_record(record: SocRecord) -> dict[str, Any]:
    """Return a typed, UI-safe evidence summary without dumping arbitrary payloads."""
    record_timestamp = getattr(record, "timestamp", None)
    result: dict[str, Any] = {
        "record_id": get_record_id(record),
        "record_type": get_record_type(record),
        "scenario_id": record.scenario_id,
        "timestamp": record_timestamp.isoformat() if record_timestamp is not None else None,
        "evidence_refs": list(record.evidence_refs),
        "provenance": {
            "pr_id": getattr(record, "pr_id", None),
            "commit_sha": getattr(record, "commit_sha", None),
            "build_id": getattr(record, "build_id", None),
            "container_id": getattr(record, "container_id", None),
        },
        "details": {},
    }
    if isinstance(record, SecurityTelemetryEvent):
        result["details"] = {
            "source_name": record.source_name,
            "source_format": record.source_format,
            "category": record.category,
            "action": record.action,
            "severity": record.severity,
            "outcome": record.outcome,
            "host_name": record.host_name,
            "user_name": record.user_name,
            "process_name": record.process_name,
            "process_id": record.process_id,
            "parent_process_id": record.parent_process_id,
            "executable": record.executable,
            "source_ip": str(record.src_ip) if record.src_ip is not None else None,
            "source_port": record.src_port,
            "destination_ip": str(record.dst_ip) if record.dst_ip is not None else None,
            "destination_port": record.dst_port,
            "protocol": record.protocol,
            "timestamp_quality": record.timestamp_quality,
        }

    if isinstance(record, CodeStaticCandidate):
        result["details"] = {
            "repository": record.repository,
            "file_path": record.file_path,
            "language": record.language,
            "rule_id": record.rule_id,
            "sink_symbol": record.sink_symbol,
            "category": record.category,
            "code_graph_id": record.code_graph_id,
            "code_node_id": record.code_node_id,
            "line_start": record.line_start,
            "source_sha256": record.source_sha256,
            "candidate_evidence_sha256": record.candidate_evidence_sha256,
            "extractor_version": record.extractor_version,
            "candidate_status": record.candidate_status,
            "model_scored": record.model_scored,
            "verified": record.verified,
            "interpretation": (
                "Static parser/rule candidate only; not a detector alert, "
                "model score, verified vulnerability, or incident verdict."
            ),
        }
    elif isinstance(record, CodeSliceAlert):
        result["alert_id"] = get_alert_id(record)
        result["details"] = {
            "repository": record.repository,
            "file_path": record.file_path,
            "language": record.language,
            "sink_symbol": record.sink_symbol,
            "gnn_score": record.gnn_score,
            "sliced_code": record.sliced_code[:4000],
            "unresolved_dynamic_calls": list(record.unresolved_dynamic_calls),
            "graph_artifact_ref": record.graph_artifact_ref,
        }
    elif isinstance(record, EncryptedFlowAlert):
        result["alert_id"] = get_alert_id(record)
        result["details"] = {
            "source_ip": record.src_ip,
            "destination_ip": record.dst_ip,
            "destination_port": record.dst_port,
            "transport_protocol": str(record.transport_protocol),
            "application_protocol": str(record.application_protocol),
            "anomaly_score": record.anomaly_score,
            "ks_drift_pvalue": record.ks_drift_pvalue,
            "tta_adapted": record.tta_adapted,
            "model_version": record.model_version,
            "flow_feature_ref": record.flow_feature_ref,
        }
    elif isinstance(record, FlowDriftObservation):
        result["details"] = {
            "window_id": record.window_id,
            "detector": record.detector,
            "sample_count": record.sample_count,
            "feature_names": list(record.feature_names),
            "drift_features": list(record.drift_features),
            "feature_p_values": dict(record.feature_p_values),
            "family_alpha": record.family_alpha,
            "per_feature_alpha": record.per_feature_alpha,
            "dataset_id": record.dataset_id,
            "payload_bytes_used": record.payload_bytes_used,
            "attack_labels_present": record.attack_labels_present,
            "online_model_adaptation": record.online_model_adaptation,
            "interpretation": "distribution change only; not an attack verdict",
        }
    elif isinstance(record, SigmaRuleMatchEvent):
        result["alert_id"] = get_alert_id(record)
        result["details"] = {
            "source_event_id": record.source_event_id,
            "rule_id": record.rule_id,
            "rule_version": record.rule_version,
            "rule_title": record.rule_title,
            "rule_level": record.rule_level,
            "rule_status": record.rule_status,
            "rule_sha256": record.rule_sha256,
            "rule_tags": list(record.rule_tags),
            "matched_selections": list(record.matched_selections),
            "attack_tactics": list(record.attack_tactics),
            "attack_techniques": [
                item.model_dump(mode="json") for item in record.attack_techniques
            ],
            "source_name": record.source_name,
            "source_format": record.source_format,
            "source_timestamp": (
                record.source_timestamp.isoformat()
                if record.source_timestamp is not None else None
            ),
            "source_category": record.source_category,
            "source_action": record.source_action,
            "source_severity": record.source_severity,
            "source_host_name": record.source_host_name,
            "interpretation": "Sigma rule match context only; not independent proof of malicious activity",
        }
    elif isinstance(record, SecurityTelemetryEvent):
        result["details"] = {
            "source_name": record.source_name,
            "source_format": record.source_format,
            "category": record.category,
            "action": record.action,
            "severity": record.severity,
            "outcome": record.outcome,
            "host_name": record.host_name,
            "user_name": record.user_name,
            "process_name": record.process_name,
            "process_id": record.process_id,
            "parent_process_id": record.parent_process_id,
            "executable": record.executable,
            "command_line": record.command_line,
            "source_ip": str(record.src_ip) if record.src_ip is not None else None,
            "destination_ip": str(record.dst_ip) if record.dst_ip is not None else None,
            "source_port": record.src_port,
            "destination_port": record.dst_port,
            "protocol": record.protocol,
            "message": record.message,
            "timestamp_quality": record.timestamp_quality,
            "canonical_record_sha256": record.canonical_record_sha256,
            "attributes": record.attributes,
        }
    elif isinstance(record, SandboxVerdict):
        result["alert_id"] = record.alert_id
        result["details"] = {
            "verdict_id": record.verdict_id,
            "verdict": str(record.verdict),
            "sandbox_type": record.sandbox_type,
            "harness_version": record.harness_version,
            "exit_code": record.exit_code,
            "timed_out": record.timed_out,
            "execution_ms": record.execution_ms,
            "attempted_connections": list(record.attempted_connections),
            "successful_connections": list(record.successful_connections),
            "transferred_bytes": record.transferred_bytes,
            "syscalls_observed": list(record.syscalls_observed),
            "invariant_results": [
                item.model_dump(mode="json") for item in record.invariant_results
            ],
            "error_summary": record.error_summary,
        }
    elif isinstance(record, PullRequestEvent):
        result["details"] = {
            "repository": record.repository,
            "pr_number": record.pr_number,
            "action": record.action,
            "head_sha": record.head_sha,
            "base_sha": record.base_sha,
        }
    elif isinstance(record, BuildScenarioEvent):
        result["details"] = {
            "repository": record.repository,
            "commit_sha": record.commit_sha,
            "build_id": record.build_id,
            "container_id": record.container_id,
            "package_manager": record.package_manager,
            "scenario_kind": record.scenario_kind,
            "package_name": record.package_name,
            "package_version": record.package_version,
        }
    elif isinstance(record, ZeekConnectionEvent):
        result["details"] = {
            "zeek_uid": record.zeek_uid,
            "source_ip": str(record.src_ip),
            "source_port": record.src_port,
            "destination_ip": str(record.dst_ip),
            "destination_port": record.dst_port,
            "transport_protocol": str(record.transport_protocol),
            "application_protocol": str(record.application_protocol),
            "zeek_service": record.zeek_service,
            "duration_seconds": record.duration_seconds,
            "origin_bytes": record.orig_bytes,
            "response_bytes": record.resp_bytes,
            "origin_packets": record.orig_pkts,
            "response_packets": record.resp_pkts,
            "connection_state": record.conn_state,
        }
    return result
