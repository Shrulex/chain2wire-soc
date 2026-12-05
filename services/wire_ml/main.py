"""FastAPI service for M3 encrypted-flow sequence scoring."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, model_validator

from services.wire_ml.features import FlowWindow
from services.wire_ml.topology import build_host_interaction_graph
from shared.schemas import (
    ApplicationProtocol,
    EncryptedFlowAlert,
    TransportProtocol,
)


class FlowWindowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    flow_id: str = Field(min_length=1)
    window_id: str = Field(min_length=1)
    capture_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    src_ip: IPvAnyAddress
    src_port: int = Field(ge=1, le=65535)
    dst_ip: IPvAnyAddress
    dst_port: int = Field(ge=1, le=65535)
    transport_protocol: TransportProtocol
    application_protocol: ApplicationProtocol = ApplicationProtocol.UNKNOWN
    feature_version: Literal["0.1.0"]
    window_index: int = Field(ge=0)
    timestamp_start: float
    timestamp_end: float
    packet_count: int = Field(ge=1)
    packet_size_signed_log: list[float] = Field(min_length=2, max_length=512)
    inter_arrival_log_ms: list[float] = Field(min_length=2, max_length=512)
    direction: list[float] = Field(min_length=2, max_length=512)
    mask: list[float] = Field(min_length=2, max_length=512)
    summary_features: dict[str, float]
    source_label: str | None = None
    dataset_id: str | None = None
    group_id: str | None = None
    split: Literal["train", "validation", "test"] | None = None
    target_label: Literal[0, 1] | None = None
    # Provenance fields are carried through to the SOC alert envelope.
    pr_id: str | None = None
    commit_sha: str | None = None
    build_id: str | None = None
    container_id: str | None = None
    alert_id: str | None = None

    @model_validator(mode="after")
    def validate_sequence_shape(self):
        sizes = {
            len(self.packet_size_signed_log),
            len(self.inter_arrival_log_ms),
            len(self.direction),
            len(self.mask),
        }
        if len(sizes) != 1:
            raise ValueError("sequence channels and mask must have equal lengths")
        if any(value not in (0.0, 1.0) for value in self.mask):
            raise ValueError("mask values must be 0 or 1")
        if sum(self.mask) != self.packet_count:
            raise ValueError("mask valid count must equal packet_count")
        if self.packet_count > len(self.mask):
            raise ValueError("packet_count exceeds sequence length")
        if any(value not in (-1.0, 0.0, 1.0) for value in self.direction):
            raise ValueError("direction values must be -1, 0, or 1")
        if any(value < 0.0 for value in self.inter_arrival_log_ms):
            raise ValueError("inter-arrival values must be non-negative")
        for size, interval, direction, mask in zip(
            self.packet_size_signed_log,
            self.inter_arrival_log_ms,
            self.direction,
            self.mask,
        ):
            if mask == 0.0:
                if size != 0.0 or interval != 0.0 or direction != 0.0:
                    raise ValueError("padded sequence values must all be zero")
            elif direction == 0.0 or size * direction <= 0.0:
                raise ValueError("packet-size sign must agree with packet direction")
        if self.timestamp_end < self.timestamp_start:
            raise ValueError("timestamp_end must be >= timestamp_start")
        if (
            "packet_count" in self.summary_features
            and self.summary_features["packet_count"] != float(self.packet_count)
        ):
            raise ValueError("summary packet_count must match packet_count")
        return self

    def to_domain(self) -> FlowWindow:
        return FlowWindow(
            flow_id=self.flow_id,
            window_id=self.window_id,
            capture_id=self.capture_id,
            scenario_id=self.scenario_id,
            src_ip=str(self.src_ip),
            src_port=self.src_port,
            dst_ip=str(self.dst_ip),
            dst_port=self.dst_port,
            transport_protocol=self.transport_protocol.value,
            application_protocol=self.application_protocol.value,
            feature_version=self.feature_version,
            window_index=self.window_index,
            timestamp_start=self.timestamp_start,
            timestamp_end=self.timestamp_end,
            packet_count=self.packet_count,
            packet_size_signed_log=tuple(self.packet_size_signed_log),
            inter_arrival_log_ms=tuple(self.inter_arrival_log_ms),
            direction=tuple(self.direction),
            mask=tuple(self.mask),
            summary_features=self.summary_features,
            source_label=self.source_label,
            dataset_id=self.dataset_id,
            group_id=self.group_id,
            split=self.split,
            target_label=self.target_label,
        )


class FlowWindowBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    windows: list[FlowWindowRequest] = Field(min_length=2, max_length=512)

    @model_validator(mode="after")
    def validate_session_batch(self):
        scenario_ids = {window.scenario_id for window in self.windows}
        group_ids = {window.group_id for window in self.windows}
        sequence_lengths = {len(window.mask) for window in self.windows}
        window_ids = [window.window_id for window in self.windows]
        if len(scenario_ids) != 1:
            raise ValueError("all windows in a batch must share one scenario_id")
        if (
            len(group_ids) != 1
            or None in group_ids
            or any(not group_id or not group_id.strip() for group_id in group_ids)
        ):
            raise ValueError("all windows in a batch require the same non-empty group_id")
        if len(sequence_lengths) != 1:
            raise ValueError("all windows in a batch must have equal sequence length")
        if len(set(window_ids)) != len(window_ids):
            raise ValueError("window_id values must be unique within a batch")
        return self


def _score_windows(
    windows: list[FlowWindow],
    model: Any,
    torch: Any,
) -> list[float]:
    if not windows:
        raise ValueError("at least one flow window is required")
    sequence_lengths = {
        len(window.packet_size_signed_log) for window in windows
    }
    if len(sequence_lengths) != 1:
        raise ValueError("all windows must have equal sequence length")

    topology = build_host_interaction_graph(windows)
    sequence = torch.tensor(
        [
            [
                list(window.packet_size_signed_log),
                list(window.inter_arrival_log_ms),
                list(window.direction),
            ]
            for window in windows
        ],
        dtype=torch.float32,
    )
    mask = torch.tensor(
        [list(window.mask) for window in windows], dtype=torch.float32
    )
    host_features = torch.tensor(
        topology.node_features, dtype=torch.float32
    )
    edge_index = torch.tensor(topology.edge_index, dtype=torch.long)
    src_index = torch.tensor(topology.flow_src_index, dtype=torch.long)
    dst_index = torch.tensor(topology.flow_dst_index, dtype=torch.long)

    model.eval()
    with torch.no_grad():
        logits = model(
            sequence,
            mask,
            host_features,
            edge_index,
            src_index,
            dst_index,
        )
        return torch.sigmoid(logits).detach().cpu().tolist()


def _to_alert(
    window: FlowWindow,
    score: float,
    model_version: str,
    provenance: FlowWindowRequest,
) -> EncryptedFlowAlert:
    return EncryptedFlowAlert(
        scenario_id=window.scenario_id,
        pr_id=provenance.pr_id,
        commit_sha=provenance.commit_sha,
        build_id=provenance.build_id,
        container_id=provenance.container_id,
        alert_id=provenance.alert_id,
        source="wire_flow",
        src_ip=window.src_ip,
        dst_ip=window.dst_ip,
        dst_port=window.dst_port,
        transport_protocol=window.transport_protocol,
        application_protocol=window.application_protocol,
        anomaly_score=score,
        ks_drift_pvalue=None,
        tta_adapted=False,
        model_version=model_version,
        flow_feature_ref=f"feature://{window.capture_id}/{window.window_id}",
        evidence_refs=[
            f"capture:{window.capture_id}",
            f"flow:{window.flow_id}",
            f"window:{window.window_id}",
        ],
    )


def create_app(checkpoint_path: str | None = None) -> FastAPI:
    app = FastAPI(
        title="Chain2Wire-SOC Encrypted Flow API",
        version="0.2.0",
        description=(
            "Payload-free packet sequence and session-context host topology scoring. "
            "Application protocol labels must come from explicit annotations."
        ),
    )
    app.state.model = None
    app.state.model_version = None

    path_value = checkpoint_path or os.getenv("WIRE_MODEL_CHECKPOINT")
    if path_value:
        path = Path(path_value)
        if not path.is_file():
            raise RuntimeError(f"WIRE_MODEL_CHECKPOINT does not exist: {path}")
        try:
            import torch
            from services.wire_ml.model import build_detector_from_checkpoint

            checkpoint = torch.load(path, map_location="cpu", weights_only=False)
            app.state.model = build_detector_from_checkpoint(checkpoint)
            app.state.model_version = str(
                checkpoint.get("metadata", {}).get(
                    "model_version", "tcn-session-graphsage-unversioned"
                )
            )
        except Exception as exc:
            raise RuntimeError(
                f"failed to load encrypted-flow checkpoint: {type(exc).__name__}"
            ) from exc

    @app.get("/healthz")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "wire-ml",
            "model_loaded": app.state.model is not None,
            "model_version": app.state.model_version,
        }

    @app.post("/analyze/window")
    def analyze_window(request: FlowWindowRequest) -> dict[str, Any]:
        window = request.to_domain()
        return {
            "flow_id": window.flow_id,
            "window_id": window.window_id,
            "scenario_id": window.scenario_id,
            "transport_protocol": window.transport_protocol,
            "application_protocol": window.application_protocol,
            "packet_count": window.packet_count,
            "feature_version": window.feature_version,
            "summary_features": window.summary_features,
            "source_label": window.source_label,
            "model_score_available": app.state.model is not None,
        }

    @app.post("/score/window", response_model=EncryptedFlowAlert)
    def score_window(request: FlowWindowRequest) -> EncryptedFlowAlert:
        if app.state.model is None:
            raise HTTPException(
                status_code=503,
                detail=(
                    "No trained TCN+GraphSAGE checkpoint is configured. "
                    "Run the documented flow training workflow before requesting model scores."
                ),
            )
        try:
            import torch

            window = request.to_domain()
            score = _score_windows([window], app.state.model, torch)[0]
            return _to_alert(
                window,
                score,
                app.state.model_version or "unversioned",
                request,
            )
        except HTTPException:
            raise
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/score/windows", response_model=list[EncryptedFlowAlert])
    def score_session_windows(
        request: FlowWindowBatchRequest,
    ) -> list[EncryptedFlowAlert]:
        if app.state.model is None:
            raise HTTPException(
                status_code=503,
                detail=(
                    "No trained TCN+GraphSAGE checkpoint is configured. "
                    "Run the documented flow training workflow before requesting model scores."
                ),
            )
        try:
            import torch

            windows = [item.to_domain() for item in request.windows]
            scores = _score_windows(windows, app.state.model, torch)
            version = app.state.model_version or "unversioned"
            return [
                _to_alert(window, score, version, source_request)
                for window, score, source_request in zip(
                    windows, scores, request.windows
                )
            ]
        except HTTPException:
            raise
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return app


app = create_app()
