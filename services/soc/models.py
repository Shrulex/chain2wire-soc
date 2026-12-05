"""Typed SOC records and provenance-graph models."""
from __future__ import annotations

from typing import Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field

from shared.schemas import (
    BuildScenarioEvent,
    CodeSliceAlert,
    EncryptedFlowAlert,
    PullRequestEvent,
    SandboxVerdict,
    ZeekConnectionEvent,
)


RECORD_MODELS = {
    "pull_request": PullRequestEvent,
    "build_scenario": BuildScenarioEvent,
    "zeek_connection": ZeekConnectionEvent,
    "code_alert": CodeSliceAlert,
    "flow_alert": EncryptedFlowAlert,
    "sandbox_verdict": SandboxVerdict,
}

SocRecord = Union[
    PullRequestEvent,
    BuildScenarioEvent,
    ZeekConnectionEvent,
    CodeSliceAlert,
    EncryptedFlowAlert,
    SandboxVerdict,
]


class RecordInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_type: Literal[
        "pull_request",
        "build_scenario",
        "zeek_connection",
        "code_alert",
        "flow_alert",
        "sandbox_verdict",
    ]
    payload: dict[str, Any]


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
    relation: Literal["explicit_provenance_match"] = "explicit_provenance_match"
    matched_keys: list[str] = Field(min_length=1)
    evidence_refs: list[str] = Field(default_factory=list)


class CorrelatedIncident(BaseModel):
    model_config = ConfigDict(extra="forbid")

    incident_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    record_ids: list[str] = Field(min_length=1)
    linked_alert_ids: list[str] = Field(min_length=1)
    code_alert_ids: list[str] = Field(default_factory=list)
    flow_alert_ids: list[str] = Field(default_factory=list)
    sandbox_verdict_ids: list[str] = Field(default_factory=list)
    edges: list[CorrelationEdge] = Field(default_factory=list)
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


def get_alert_id(record: CodeSliceAlert | EncryptedFlowAlert) -> str:
    return record.alert_id or record.event_id
