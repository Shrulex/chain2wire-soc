"""Versioned shared contracts for Chain2Wire-SOC.

All timestamps are timezone-aware. Unknown or failed verification states remain
explicit. Event types are stable JSON contracts shared by every service.
"""
from __future__ import annotations

import math
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, Literal, Union
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.networks import IPvAnyAddress


SCHEMA_VERSION = "0.1.0"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)


class LayerSource(str, Enum):
    NPM_PKG = "npm_pkg"
    PYPI_PKG = "pypi_pkg"
    SOLIDITY = "solidity"
    WIRE_FLOW = "wire_flow"
    INGESTION = "ingestion"
    SANDBOX = "sandbox"
    SOC = "soc"
    TELEMETRY = "telemetry"


class TransportProtocol(str, Enum):
    TCP = "tcp"
    QUIC = "quic"
    UDP = "udp"
    UNKNOWN = "unknown"


class ApplicationProtocol(str, Enum):
    DOH = "doh"
    HTTP3 = "http3"
    HTTP2 = "http2"
    HTTPS = "https"
    DNS = "dns"
    UNKNOWN = "unknown"


class VerificationVerdict(str, Enum):
    PASS_EXPLOIT = "PASS_EXPLOIT"
    NO_EXPLOIT = "NO_EXPLOIT"
    HARNESS_ERROR = "HARNESS_ERROR"
    TIMEOUT = "TIMEOUT"
    INCONCLUSIVE = "INCONCLUSIVE"


class EventEnvelope(StrictModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1)
    schema_version: str = Field(default=SCHEMA_VERSION, min_length=1)
    scenario_id: str = Field(min_length=1)
    timestamp: datetime = Field(default_factory=utc_now)
    evidence_refs: list[str] = Field(default_factory=list)
    pr_id: str | None = None
    commit_sha: str | None = None
    build_id: str | None = None
    container_id: str | None = None
    alert_id: str | None = None

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")
        return value

    @field_validator("schema_version")
    @classmethod
    def supported_schema_version_only(cls, value: str) -> str:
        if value != SCHEMA_VERSION:
            raise ValueError(f"unsupported schema_version: {value}; expected {SCHEMA_VERSION}")
        return value


class PullRequestEvent(EventEnvelope):
    event_type: Literal["pull_request"] = "pull_request"
    source: LayerSource = LayerSource.INGESTION
    pr_id: str = Field(min_length=1)
    repository: str = Field(min_length=3)
    pr_number: int = Field(ge=1)
    action: Literal["opened", "synchronize", "reopened", "closed"]
    head_sha: str = Field(pattern=r"^[0-9a-fA-F]{7,64}$")
    base_sha: str = Field(pattern=r"^[0-9a-fA-F]{7,64}$")


class BuildScenarioEvent(EventEnvelope):
    event_type: Literal["build_scenario"] = "build_scenario"
    source: LayerSource = LayerSource.INGESTION
    repository: str = Field(min_length=3)
    commit_sha: str = Field(pattern=r"^[0-9a-fA-F]{7,64}$")
    build_id: str = Field(min_length=1)
    container_id: str = Field(min_length=1)
    package_manager: Literal["npm", "pypi", "foundry"]
    scenario_kind: Literal["benign", "suspicious_hook", "solidity_poc"]
    package_name: str | None = None
    package_version: str | None = None


class ZeekConnectionEvent(EventEnvelope):
    """Connection metadata derived from Zeek conn.log, not packet sequences."""

    event_type: Literal["zeek_connection"] = "zeek_connection"
    source: LayerSource = LayerSource.WIRE_FLOW
    zeek_uid: str = Field(min_length=1)
    src_ip: IPvAnyAddress
    src_port: int = Field(ge=1, le=65535)
    dst_ip: IPvAnyAddress
    dst_port: int = Field(ge=1, le=65535)
    transport_protocol: TransportProtocol
    application_protocol: ApplicationProtocol
    zeek_service: str | None = None
    duration_seconds: float | None = Field(default=None, ge=0.0)
    orig_bytes: int | None = Field(default=None, ge=0)
    resp_bytes: int | None = Field(default=None, ge=0)
    orig_pkts: int | None = Field(default=None, ge=0)
    resp_pkts: int | None = Field(default=None, ge=0)
    conn_state: str | None = None


class CodeSliceAlert(EventEnvelope):
    source: LayerSource
    repository: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    language: str = Field(min_length=1)
    sink_symbol: str = Field(min_length=1)
    gnn_score: float = Field(ge=0.0, le=1.0)
    sliced_code: str
    unresolved_dynamic_calls: list[str] = Field(default_factory=list)
    graph_artifact_ref: str | None = None


class CodeStaticCandidate(EventEnvelope):
    """Unverified parser/rule candidate; never a detector or vulnerability verdict."""

    event_id: str = Field(pattern=r"^static-candidate:[0-9a-f]{64}$")
    event_type: Literal["code_static_candidate"] = "code_static_candidate"
    source: LayerSource
    repository: str = Field(min_length=3, max_length=256)
    file_path: str = Field(min_length=1, max_length=1024)
    language: str = Field(min_length=1, max_length=32)
    rule_id: str = Field(min_length=1, max_length=64)
    sink_symbol: str = Field(min_length=1, max_length=128)
    category: Literal[
        "process_execution",
        "dynamic_code",
        "external_call",
        "destructive_operation",
    ]
    code_graph_id: str = Field(min_length=1, max_length=64)
    code_node_id: str = Field(min_length=1, max_length=128)
    line_start: int = Field(ge=1)
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    candidate_evidence_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    extractor_version: str = Field(min_length=1, max_length=64)
    candidate_status: Literal["static_candidate_not_a_verdict"] = (
        "static_candidate_not_a_verdict"
    )
    # Optional trained GNN output is a secondary probability only. A candidate
    # remains unverified and is never promoted to a detector alert by its score.
    model_scored: bool = False
    gnn_score: float | None = Field(default=None, ge=0.0, le=1.0)
    model_version: str | None = Field(default=None, min_length=1, max_length=128)
    verified: Literal[False] = False

    @model_validator(mode="after")
    def enforce_candidate_only_contract(self) -> "CodeStaticCandidate":
        if self.alert_id is not None:
            raise ValueError("static code candidates must not carry alert_id")
        if self.model_scored:
            if self.gnn_score is None or not self.model_version:
                raise ValueError("a scored candidate requires gnn_score and model_version")
        elif self.gnn_score is not None or self.model_version is not None:
            raise ValueError("unscored candidates must not carry model outputs")
        if self.source not in {
            LayerSource.NPM_PKG.value,
            LayerSource.PYPI_PKG.value,
            LayerSource.SOLIDITY.value,
        }:
            raise ValueError("static code candidate source must be a code layer")
        required_refs = {
            f"codegraph:{self.code_graph_id}",
            f"rule:{self.rule_id}",
            f"candidate-evidence-sha256:{self.candidate_evidence_sha256}",
        }
        if not required_refs.issubset(set(self.evidence_refs)):
            raise ValueError("static code candidate is missing exact graph/rule/hash references")
        return self


class EncryptedFlowAlert(EventEnvelope):
    source: LayerSource = LayerSource.WIRE_FLOW
    src_ip: str | None = None
    dst_ip: str | None = None
    dst_port: int | None = Field(default=None, ge=1, le=65535)
    transport_protocol: TransportProtocol
    application_protocol: ApplicationProtocol
    anomaly_score: float = Field(ge=0.0, le=1.0)
    ks_drift_pvalue: float | None = Field(default=None, ge=0.0, le=1.0)
    tta_adapted: bool = False
    model_version: str = Field(min_length=1)
    flow_feature_ref: str


class FlowDriftObservation(EventEnvelope):
    """Non-alert distribution-drift context; never an attack or benign verdict."""

    event_type: Literal["flow_drift_observation"] = "flow_drift_observation"
    source: LayerSource = LayerSource.WIRE_FLOW
    window_id: str = Field(min_length=1)
    detector: Literal["river_kswin"] = "river_kswin"
    sample_count: int = Field(ge=1)
    feature_names: list[str] = Field(min_length=1)
    drift_features: list[str] = Field(default_factory=list)
    feature_values: dict[str, float] = Field(default_factory=dict)
    feature_p_values: dict[str, float | None]
    family_alpha: float = Field(gt=0.0, lt=1.0)
    per_feature_alpha: float = Field(gt=0.0, lt=0.01)
    dataset_id: str | None = None
    payload_bytes_used: Literal[False] = False
    attack_labels_present: Literal[False] = False
    online_model_adaptation: Literal[False] = False

    @field_validator("feature_values", mode="before")
    @classmethod
    def feature_values_must_not_be_booleans(cls, value: Any) -> Any:
        if isinstance(value, dict) and any(isinstance(item, bool) for item in value.values()):
            raise ValueError("feature values must be numeric, not boolean")
        return value

    @field_validator("feature_p_values", mode="before")
    @classmethod
    def p_values_must_not_be_booleans(cls, value: Any) -> Any:
        if isinstance(value, dict) and any(
            isinstance(item, bool) for item in value.values()
        ):
            raise ValueError("feature p-values must be numeric, not boolean")
        return value

    @model_validator(mode="after")
    def validate_distribution_only_contract(self) -> "FlowDriftObservation":
        if len(set(self.feature_names)) != len(self.feature_names):
            raise ValueError("feature_names must be unique")
        if any(not name.strip() for name in self.feature_names):
            raise ValueError("feature_names must not contain blank names")
        if len(set(self.drift_features)) != len(self.drift_features):
            raise ValueError("drift_features must be unique")
        if not set(self.drift_features).issubset(self.feature_names):
            raise ValueError("drift_features must be a subset of feature_names")
        if set(self.feature_p_values) != set(self.feature_names):
            raise ValueError("feature_p_values must contain exactly one entry per feature")
        if self.feature_values:
            if set(self.feature_values) != set(self.feature_names):
                raise ValueError("feature_values must contain exactly one numeric value per feature")
            if any(
                isinstance(value, bool) or not math.isfinite(float(value))
                for value in self.feature_values.values()
            ):
                raise ValueError("feature_values must be finite numeric values, not booleans")
        for feature, value in self.feature_p_values.items():
            if value is not None and (
                not math.isfinite(value) or not 0.0 <= value <= 1.0
            ):
                raise ValueError(f"p-value for {feature!r} must be between 0 and 1")
        expected_alpha = self.family_alpha / len(self.feature_names)
        if not math.isclose(
            self.per_feature_alpha, expected_alpha, rel_tol=1e-6, abs_tol=1e-12
        ):
            raise ValueError(
                "per_feature_alpha must equal family_alpha divided by feature count"
            )
        return self


class SecurityTelemetryEvent(EventEnvelope):
    """Normalized, payload-minimized security telemetry from external sources."""

    event_type: Literal["security_telemetry"] = "security_telemetry"
    source: LayerSource = LayerSource.TELEMETRY
    source_name: str = Field(min_length=1, max_length=256)
    source_format: Literal[
        "json", "jsonl", "ocsf-json", "ecs-json", "gelf-json",
        "suricata-eve-json", "ci-webhook-json", "csv", "tsv", "zeek-jsonl", "zeek-tsv",
        "cef", "syslog-rfc5424", "xml", "pcap"
    ]
    canonical_record_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    timestamp_quality: Literal["source", "assumed_utc", "ingest_time"] = "source"
    category: str = Field(default="unknown", min_length=1, max_length=64)
    action: str | None = Field(default=None, max_length=256)
    severity: int | None = Field(default=None, ge=0, le=10)
    outcome: Literal["success", "failure", "unknown"] = "unknown"
    host_name: str | None = Field(default=None, max_length=256)
    user_name: str | None = Field(default=None, max_length=256)
    process_name: str | None = Field(default=None, max_length=256)
    process_id: int | None = Field(default=None, ge=0)
    parent_process_id: int | None = Field(default=None, ge=0)
    executable: str | None = Field(default=None, max_length=1024)
    command_line: str | None = Field(default=None, max_length=2000)
    src_ip: IPvAnyAddress | None = None
    dst_ip: IPvAnyAddress | None = None
    src_port: int | None = Field(default=None, ge=1, le=65535)
    dst_port: int | None = Field(default=None, ge=1, le=65535)
    protocol: str | None = Field(default=None, max_length=64)
    message: str | None = Field(default=None, max_length=4000)
    pr_id: str | None = Field(default=None, max_length=256)
    commit_sha: str | None = Field(default=None, max_length=256)
    build_id: str | None = Field(default=None, max_length=256)
    container_id: str | None = Field(default=None, max_length=256)
    attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator("pr_id", "commit_sha", "build_id", "container_id", mode="before")
    @classmethod
    def normalize_linkage_identifiers(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ValueError("provenance identifiers must be strings or integers")
        normalized = str(value).strip()
        if not normalized:
            return None
        if any(ord(character) < 32 or ord(character) == 127 for character in normalized):
            raise ValueError("provenance identifiers must not contain control characters")
        return normalized

    @field_validator("attributes")
    @classmethod
    def bound_attributes(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(value) > 40:
            raise ValueError("attributes may contain at most 40 fields")
        encoded = json.dumps(value, ensure_ascii=False, default=str)
        if len(encoded.encode("utf-8")) > 12_000:
            raise ValueError("attributes exceed the 12 KiB limit")
        return value

    @field_validator("src_port", "dst_port", "process_id", "parent_process_id", mode="before")
    @classmethod
    def reject_boolean_integers(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("integer telemetry fields must not be booleans")
        return value


class SigmaTechniqueReference(StrictModel):
    """Bounded MITRE ATT&CK reference copied from a validated Sigma rule tag."""

    tag: str = Field(min_length=1, max_length=128)
    technique_id: str = Field(pattern=r"^T[0-9]{4}(\.[0-9]{3})?$")
    url: str = Field(min_length=1, max_length=256)
    source: Literal["sigma_rule_tag"] = "sigma_rule_tag"


class SigmaRuleMatchEvent(EventEnvelope):
    """Derived rule-match evidence; never accepted as raw external ingestion."""

    event_type: Literal["sigma_rule_match"] = "sigma_rule_match"
    source: LayerSource = LayerSource.TELEMETRY
    source_event_id: str = Field(min_length=1, max_length=512)
    rule_id: str = Field(min_length=1, max_length=128)
    rule_version: int = Field(ge=1)
    rule_title: str = Field(min_length=1, max_length=256)
    rule_level: Literal["informational", "low", "medium", "high", "critical"]
    rule_status: Literal["stable", "test", "experimental", "deprecated", "unsupported"]
    rule_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    rule_tags: list[str] = Field(default_factory=list, max_length=100)
    matched_selections: list[str] = Field(min_length=1, max_length=20)
    attack_tactics: list[str] = Field(default_factory=list, max_length=50)
    attack_techniques: list[SigmaTechniqueReference] = Field(default_factory=list, max_length=50)
    source_name: str = Field(min_length=1, max_length=256)
    source_format: str = Field(min_length=1, max_length=64)
    source_timestamp: datetime | None = None
    source_category: str = Field(default="unknown", min_length=1, max_length=64)
    source_action: str | None = Field(default=None, max_length=256)
    source_severity: int | None = Field(default=None, ge=0, le=10)
    source_host_name: str | None = Field(default=None, max_length=256)



IngestionEvent = Annotated[
    Union[
        PullRequestEvent,
        BuildScenarioEvent,
        ZeekConnectionEvent,
        FlowDriftObservation,
        SecurityTelemetryEvent,
    ],
    Field(discriminator="event_type"),
]


class InvariantResult(StrictModel):
    invariant_id: str = Field(min_length=1)
    description: str
    passed: bool
    before_value: str | None = None
    after_value: str | None = None


class SandboxVerdict(StrictModel):
    verdict_id: str = Field(default_factory=lambda: str(uuid4()))
    event_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    alert_id: str = Field(min_length=1)
    sandbox_type: str = Field(min_length=1)
    verdict: VerificationVerdict
    harness_version: str = Field(min_length=1)
    exit_code: int | None = None
    timed_out: bool = False
    execution_ms: int = Field(ge=0)
    attempted_connections: list[str] = Field(default_factory=list)
    successful_connections: list[str] = Field(default_factory=list)
    transferred_bytes: int = Field(default=0, ge=0)
    syscalls_observed: list[str] = Field(default_factory=list)
    invariant_results: list[InvariantResult] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    error_summary: str | None = None


class DialecticalDecision(StrictModel):
    incident_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    linked_alert_ids: list[str] = Field(min_length=1)
    investigator_hypothesis: str
    challenger_rebuttal: str
    sandbox_verdicts: list[SandboxVerdict] = Field(default_factory=list)
    final_verdict: str = Field(pattern=r"^(ESCALATE_BLOCK|DISMISS_FP|NEEDS_HUMAN)$")
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_refs: list[str] = Field(default_factory=list)
    sarif_artifact_ref: str | None = None
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("created_at")
    @classmethod
    def created_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")
        return value


class HealthResponse(StrictModel):
    status: str = "ok"
    service: str
    schema_version: str = SCHEMA_VERSION
    details: dict[str, Any] = Field(default_factory=dict)
