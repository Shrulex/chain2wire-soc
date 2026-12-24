"""Edge-classification GraphSAGE model for encrypted-flow interaction graphs."""
from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn
from torch_geometric.nn import SAGEConv


class FlowInteractionGraphSAGE(nn.Module):
    """GraphSAGE endpoint encoder with a directed per-flow edge classifier.

    IP addresses are used only to construct per-capture node indices. They are
    not numerical features, embeddings, checkpoint metadata, or predictions.
    """

    def __init__(
        self,
        node_feature_dim: int = 8,
        edge_feature_dim: int = 5,
        hidden_dim: int = 32,
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        if node_feature_dim < 1 or edge_feature_dim < 1 or hidden_dim < 8:
            raise ValueError("feature dimensions must be positive and hidden_dim >= 8")
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")
        self.conv1 = SAGEConv(node_feature_dim, hidden_dim)
        self.conv2 = SAGEConv(hidden_dim, hidden_dim)
        self.edge_classifier = nn.Sequential(
            nn.Linear(hidden_dim * 3 + edge_feature_dim, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1),
        )
        self.dropout = dropout

    def encode(self, node_features: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        hidden = F.gelu(self.conv1(node_features, edge_index))
        hidden = F.dropout(hidden, p=self.dropout, training=self.training)
        return F.gelu(self.conv2(hidden, edge_index))

    def forward(self, data) -> torch.Tensor:
        embeddings = self.encode(data.x, data.edge_index)
        source, destination = data.edge_label_index
        source_embedding = embeddings[source]
        destination_embedding = embeddings[destination]
        edge_embedding = torch.cat(
            [
                source_embedding,
                destination_embedding,
                torch.abs(source_embedding - destination_embedding),
                data.edge_attr,
            ],
            dim=-1,
        )
        return self.edge_classifier(edge_embedding).squeeze(-1)
