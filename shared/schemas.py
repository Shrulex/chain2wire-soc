"""Versioned shared contracts for Chain2Wire-SOC.

Keep these models independent of service implementations. All timestamps are
timezone-aware UTC. Unknown or failed verification states must remain explicit.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
