"""FastAPI service for M3 encrypted-flow sequence scoring."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from services.wire_ml.features import FlowWindow
from services.wire_ml.topology import build_host_interaction_graph
from shared.schemas import (
    ApplicationProtocol,
    EncryptedFlowAlert,
    TransportProtocol,
)


class FlowWindowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flow_id: str = Field(min_length=1)
    window_id: str = Field(min_length=1)
    capture_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    src_ip: str = Field(min_length=1)
    src_port: int = Field(ge=1, le=65535)
    dst_ip: str = Field(min_length=1)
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
        if sum(value > 0 for value in self.mask) < self.packet_count:
            raise ValueError("mask valid count cannot be smaller than packet_count")
        if any(value not in (0.0, 1.0) for value in self.mask):
            raise ValueError("mask values must be 0 or 1")
        if self.packet_count > len(self.mask):
            raise ValueError("packet_count exceeds sequence length")
        if self.timestamp_end < self.timestamp_start:
            raise ValueError("timestamp_end must be >= timestamp_start")
        return self

    def to_domain(self) -> FlowWindow:
        return FlowWindow(
            flow_id=self.flow_id,
            window_id=self.window_id,
            capture_id=self.capture_id,
            scenario_id=self.scenario_id,
            src_ip=self.src_ip,
            src_port=self.src_port,
            dst_ip=self.dst_ip,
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


def create_app(checkpoint_path: str | None = None) -> FastAPI:
    app = FastAPI(
        title="Chain2Wire-SOC Encrypted Flow API",
        version="0.1.0",
        description=(
            "Payload-free packet sequence and host topology scoring. "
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
                    "model_version", "tcn-graphsage-unversioned"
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
        model = app.state.model
        if model is None:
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
            topology = build_host_interaction_graph([window])
            sequence = torch.tensor(
                [[
                    list(window.packet_size_signed_log),
                    list(window.inter_arrival_log_ms),
                    list(window.direction),
                ]],
                dtype=torch.float32,
            )
            mask = torch.tensor(
                [list(window.mask)], dtype=torch.float32
            )
            host_features = torch.tensor(
                topology.node_features, dtype=torch.float32
            )
            edge_index = torch.tensor(topology.edge_index, dtype=torch.long)
            src_index = torch.tensor(
                topology.flow_src_index, dtype=torch.long
            )
            dst_index = torch.tensor(
                topology.flow_dst_index, dtype=torch.long
            )

            model.eval()
            with torch.no_grad():
                logit = model(
                    sequence,
                    mask,
                    host_features,
                    edge_index,
                    src_index,
                    dst_index,
                )
                score = float(torch.sigmoid(logit)[0].item())

            return EncryptedFlowAlert(
                scenario_id=window.scenario_id,
                source="wire_flow",
                src_ip=window.src_ip,
                dst_ip=window.dst_ip,
                dst_port=window.dst_port,
                transport_protocol=window.transport_protocol,
                application_protocol=window.application_protocol,
                anomaly_score=score,
                ks_drift_pvalue=None,
                tta_adapted=False,
                model_version=app.state.model_version or "unversioned",
                flow_feature_ref=f"feature://{window.capture_id}/{window.window_id}",
                evidence_refs=[
                    f"capture:{window.capture_id}",
                    f"flow:{window.flow_id}",
                    f"window:{window.window_id}",
                ],
            )
        except HTTPException:
            raise
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return app


app = create_app()
