"""Temporal Convolutional Network + GraphSAGE encrypted-flow detector.

Input sequences contain packet-size, inter-arrival-time, and direction channels.
The topology graph contains communicating hosts and directed flow edges. The
model consumes no packet payload or decrypted application content.
"""
from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F
from torch import nn
from torch_geometric.nn import SAGEConv


class CausalTemporalBlock(nn.Module):
    def __init__(
        self,
        input_channels: int,
        output_channels: int,
        kernel_size: int,
        dilation: int,
        dropout: float,
    ) -> None:
        super().__init__()
        if kernel_size < 2 or dilation < 1:
            raise ValueError("kernel_size must be >=2 and dilation must be positive")
        padding = (kernel_size - 1) * dilation
        self.padding = padding
        self.conv1 = nn.Conv1d(
            input_channels,
            output_channels,
            kernel_size,
            dilation=dilation,
        )
        self.norm1 = nn.BatchNorm1d(output_channels)
        self.conv2 = nn.Conv1d(
            output_channels,
            output_channels,
            kernel_size,
            dilation=dilation,
        )
        self.norm2 = nn.BatchNorm1d(output_channels)
        self.dropout = nn.Dropout(dropout)
        self.residual = (
            nn.Identity()
            if input_channels == output_channels
            else nn.Conv1d(input_channels, output_channels, kernel_size=1)
        )

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        hidden = self.conv1(F.pad(values, (self.padding, 0)))
        hidden = self.dropout(F.gelu(self.norm1(hidden)))
        hidden = self.conv2(F.pad(hidden, (self.padding, 0)))
        hidden = self.dropout(self.norm2(hidden))
        return F.gelu(hidden + self.residual(values))


class TemporalConvEncoder(nn.Module):
    def __init__(
        self,
        input_channels: int = 3,
        hidden_channels: int = 64,
        levels: int = 3,
        kernel_size: int = 3,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        if levels < 1:
            raise ValueError("levels must be positive")
        blocks = []
        current = input_channels
        for level in range(levels):
            blocks.append(
                CausalTemporalBlock(
                    current,
                    hidden_channels,
                    kernel_size,
                    dilation=2 ** level,
                    dropout=dropout,
                )
            )
            current = hidden_channels
        self.network = nn.Sequential(*blocks)
        self.output_dim = hidden_channels

    def forward(
        self,
        sequences: torch.Tensor,
        mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        if sequences.ndim != 3:
            raise ValueError("sequences must have shape [batch, channels, time]")
        hidden = self.network(sequences)
        if mask is None:
            return hidden.mean(dim=-1)
        if mask.ndim != 2 or mask.shape != (hidden.shape[0], hidden.shape[-1]):
            raise ValueError("mask must have shape [batch, time]")
        weights = mask.to(dtype=hidden.dtype).unsqueeze(1)
        denominator = weights.sum(dim=-1).clamp_min(1.0)
        return (hidden * weights).sum(dim=-1) / denominator


class HostGraphSAGEEncoder(nn.Module):
    def __init__(
        self,
        input_dim: int = 8,
        hidden_dim: int = 64,
        output_dim: int = 64,
    ) -> None:
        super().__init__()
        self.conv1 = SAGEConv(input_dim, hidden_dim)
        self.conv2 = SAGEConv(hidden_dim, output_dim)
        self.output_dim = output_dim

    def forward(
        self,
        node_features: torch.Tensor,
        edge_index: torch.Tensor,
    ) -> torch.Tensor:
        if node_features.ndim != 2:
            raise ValueError("node_features must be [nodes, features]")
        if edge_index.ndim != 2 or edge_index.shape[0] != 2:
            raise ValueError("edge_index must have shape [2, edges]")
        hidden = F.gelu(self.conv1(node_features, edge_index))
        return F.gelu(self.conv2(hidden, edge_index))


class TemporalGraphFlowDetector(nn.Module):
    """Fuse TCN sequence embedding and GraphSAGE source/destination embeddings."""

    def __init__(
        self,
        sequence_channels: int = 3,
        host_feature_dim: int = 8,
        hidden_dim: int = 64,
        tcn_levels: int = 3,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.temporal = TemporalConvEncoder(
            input_channels=sequence_channels,
            hidden_channels=hidden_dim,
            levels=tcn_levels,
            dropout=dropout,
        )
        self.topology = HostGraphSAGEEncoder(
            input_dim=host_feature_dim,
            hidden_dim=hidden_dim,
            output_dim=hidden_dim,
        )
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim * 3, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1),
        )

    def forward(
        self,
        sequences: torch.Tensor,
        sequence_mask: torch.Tensor,
        host_features: torch.Tensor,
        edge_index: torch.Tensor,
        flow_src_index: torch.Tensor,
        flow_dst_index: torch.Tensor,
    ) -> torch.Tensor:
        temporal_embedding = self.temporal(sequences, sequence_mask)
        host_embeddings = self.topology(host_features, edge_index)
        source_embedding = host_embeddings[flow_src_index]
        destination_embedding = host_embeddings[flow_dst_index]
        topology_embedding = torch.cat(
            [
                source_embedding,
                destination_embedding,
                torch.abs(source_embedding - destination_embedding),
            ],
            dim=-1,
        )
        return self.classifier(
            torch.cat([temporal_embedding, topology_embedding], dim=-1)
        ).squeeze(-1)


def build_detector_from_checkpoint(checkpoint: dict[str, Any]) -> TemporalGraphFlowDetector:
    metadata = checkpoint.get("metadata", {})
    model = TemporalGraphFlowDetector(
        sequence_channels=int(metadata.get("sequence_channels", 3)),
        host_feature_dim=int(metadata.get("host_feature_dim", 8)),
        hidden_dim=int(metadata.get("hidden_dim", 64)),
        tcn_levels=int(metadata.get("tcn_levels", 3)),
        dropout=float(metadata.get("dropout", 0.1)),
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    return model
