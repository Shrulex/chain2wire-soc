"""Two-stage heterogeneous R-GCN + relation-specific GATv2 sink scorer.

Imports are lazy at the package/service level. This module requires the optional
PyTorch/PyG stack and is not needed by the CPU graph extraction path.
"""
from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F
from torch import nn
from torch_geometric.nn import GATv2Conv, RGCNConv


def relation_key(edge_type: tuple[str, str, str]) -> str:
    return "__".join(edge_type)


class HeterogeneousCodeSliceScorer(nn.Module):
    """R-GCN over typed relation IDs followed by typed GATv2 message passing."""

    def __init__(
        self,
        node_types: list[str] | tuple[str, ...],
        edge_types: list[tuple[str, str, str]] | tuple[tuple[str, str, str], ...],
        feature_dim: int = 32,
        hidden_dim: int = 64,
        heads: int = 2,
    ) -> None:
        super().__init__()
        if not node_types or not edge_types:
            raise ValueError("node_types and edge_types must be non-empty")
        self.node_types = tuple(node_types)
        self.edge_types = tuple(tuple(edge_type) for edge_type in edge_types)
        self.feature_dim = int(feature_dim)
        self.hidden_dim = int(hidden_dim)

        self.input_projection = nn.ModuleDict({
            node_type: nn.Linear(self.feature_dim, self.hidden_dim)
            for node_type in self.node_types
        })
        relation_count = len(self.edge_types)
        self.rgcn = RGCNConv(
            self.hidden_dim,
            self.hidden_dim,
            num_relations=relation_count,
            num_bases=min(8, relation_count),
        )
        self.relation_attention = nn.ModuleDict({
            relation_key(edge_type): GATv2Conv(
                (self.hidden_dim, self.hidden_dim),
                self.hidden_dim,
                heads=heads,
                concat=False,
                add_self_loops=False,
                share_weights=False,
            )
            for edge_type in self.edge_types
        })
        # Labels are defined on syntax nodes. Call candidates inherit the score
        # of their corresponding call-expression syntax node in the API.
        self.sink_head = nn.Linear(self.hidden_dim, 1)
        # Graph-level output supports contract/property classification datasets
        # with audited contract labels (separate from syntax-node localization).
        self.graph_head = nn.Linear(self.hidden_dim, 1)

    def forward(self, data: Any) -> tuple[dict[str, torch.Tensor], dict[str, torch.Tensor]]:
        actual_node_types, actual_edge_types = data.metadata()
        actual_node_types = tuple(actual_node_types)
        actual_edge_types = tuple(tuple(item) for item in actual_edge_types)
        if actual_node_types != self.node_types or actual_edge_types != self.edge_types:
            raise ValueError(
                "input HeteroData metadata does not match the model's typed graph schema"
            )

        homogeneous = data.to_homogeneous()
        node_type_ids = homogeneous.node_type
        projected = homogeneous.x.new_zeros(
            (homogeneous.x.size(0), self.hidden_dim)
        )
        for index, node_type in enumerate(self.node_types):
            mask = node_type_ids == index
            if bool(mask.any()):
                projected[mask] = self.input_projection[node_type](
                    homogeneous.x[mask]
                )

        # to_homogeneous preserves node_type and edge_type IDs in metadata order.
        hidden = F.gelu(
            self.rgcn(
                projected,
                homogeneous.edge_index,
                homogeneous.edge_type,
            )
        )
        hidden_by_type: dict[str, torch.Tensor] = {}
        for index, node_type in enumerate(self.node_types):
            mask = node_type_ids == index
            hidden_by_type[node_type] = hidden[mask]

        aggregated = {
            node_type: torch.zeros_like(hidden_by_type[node_type])
            for node_type in self.node_types
        }
        attention_weights: dict[str, torch.Tensor] = {}

        # Every relation has its own attention parameters. This is not a
        # homogeneous GAT applied to a flattened graph.
        for edge_type in self.edge_types:
            source_type, relation, target_type = edge_type
            edge_index = data[edge_type].edge_index
            if edge_index.numel() == 0:
                continue
            output, (_, alpha) = self.relation_attention[relation_key(edge_type)](
                (
                    hidden_by_type[source_type],
                    hidden_by_type[target_type],
                ),
                edge_index,
                return_attention_weights=True,
            )
            aggregated[target_type] = aggregated[target_type] + output
            attention_weights[relation_key(edge_type)] = alpha

        syntax_hidden = F.gelu(
            hidden_by_type["syntax"] + aggregated["syntax"]
        )
        syntax_logits = self.sink_head(syntax_hidden).squeeze(-1)
        graph_embedding = syntax_hidden.mean(dim=0, keepdim=True)
        graph_logits = self.graph_head(graph_embedding).squeeze(-1)
        logits = {"syntax": syntax_logits, "graph": graph_logits}
        return logits, attention_weights


def build_scorer_from_checkpoint(
    checkpoint: dict[str, Any],
    map_location: str | torch.device = "cpu",
) -> HeterogeneousCodeSliceScorer:
    metadata = checkpoint.get("metadata", {})
    model = HeterogeneousCodeSliceScorer(
        node_types=metadata["node_types"],
        edge_types=[tuple(item) for item in metadata["edge_types"]],
        feature_dim=int(metadata.get("feature_dim", 32)),
        hidden_dim=int(metadata.get("hidden_dim", 64)),
        heads=int(metadata.get("heads", 2)),
    )
    missing, unexpected = model.load_state_dict(
        checkpoint["model_state_dict"], strict=False
    )
    # Earlier node-localization checkpoints predate the graph head. They remain
    # loadable for syntax scoring; the newly initialized graph head is not a
    # trained contract classifier unless explicitly fine-tuned.
    allowed_missing = {"graph_head.weight", "graph_head.bias"}
    if set(missing) - allowed_missing or unexpected:
        raise ValueError(
            f"checkpoint/model parameter mismatch; missing={missing}, unexpected={unexpected}"
        )
    model.to(map_location)
    model.eval()
    return model
