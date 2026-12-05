"""Adapter from the framework-neutral CodeGraph into PyG HeteroData."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from services.graph_ml.ir import CodeGraph


NODE_TYPES = ("syntax", "symbol", "call", "hook")
EDGE_TYPES = (
    ("syntax", "contains", "syntax"),
    ("syntax", "cfg_next", "syntax"),
    ("syntax", "data_dep", "syntax"),
    ("syntax", "defines", "symbol"),
    ("syntax", "reads", "symbol"),
    ("syntax", "contains_call", "call"),
    ("call", "targets", "symbol"),
    ("hook", "executes", "syntax"),
    ("hook", "declares", "syntax"),
    ("syntax", "slither_reads", "symbol"),
    ("syntax", "slither_defines", "symbol"),
    ("symbol", "slither_data_dep", "symbol"),
)
FEATURE_DIM = 32


@dataclass(slots=True)
class PyGGraphBundle:
    data: Any
    node_ids_by_type: dict[str, list[str]]
    edge_types: tuple[tuple[str, str, str], ...]


def _hash_bucket(value: str, modulo: int) -> int:
    digest = hashlib.blake2b(value.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big") % modulo


def _node_features(node: Any) -> list[float]:
    values = [0.0] * FEATURE_DIM
    values[NODE_TYPES.index(node.node_type)] = 1.0
    values[4 + _hash_bucket(node.kind, 12)] = 1.0

    text = (node.text or "").lower()
    tokens = [
        token for token in text.replace("(", " ").replace(")", " ")
        .replace(".", " ").replace(",", " ").replace(":", " ").split()
        if token
    ][:12]
    for token in tokens:
        index = 16 + _hash_bucket(token, 12)
        values[index] += 1.0
    values[28] = min(len(text) / 512.0, 1.0)
    values[29] = min(node.line_start / 10_000.0, 1.0)
    values[30] = min(node.line_end / 10_000.0, 1.0)
    values[31] = min(float(node.attributes.get("depth", 0)) / 64.0, 1.0)
    return values


def to_pyg_heterodata(graph: CodeGraph) -> PyGGraphBundle:
    """Convert typed node/edge stores; import PyTorch/PyG only when called."""
    graph.validate()
    try:
        import torch
        from torch_geometric.data import HeteroData
    except ImportError as exc:
        raise RuntimeError(
            "PyTorch and PyG are optional; install the gnn extra to tensorize graphs"
        ) from exc

    data = HeteroData()
    node_ids_by_type: dict[str, list[str]] = {name: [] for name in NODE_TYPES}
    index_by_id: dict[str, tuple[str, int]] = {}

    for node_type in NODE_TYPES:
        typed_nodes = [node for node in graph.nodes if node.node_type == node_type]
        node_ids_by_type[node_type] = [node.node_id for node in typed_nodes]
        for index, node in enumerate(typed_nodes):
            index_by_id[node.node_id] = (node_type, index)
        features = [_node_features(node) for node in typed_nodes]
        data[node_type].x = (
            torch.tensor(features, dtype=torch.float32)
            if features
            else torch.empty((0, FEATURE_DIM), dtype=torch.float32)
        )
        data[node_type].num_nodes = len(typed_nodes)

    edge_map: dict[tuple[str, str, str], list[tuple[int, int]]] = {
        edge_type: [] for edge_type in EDGE_TYPES
    }
    for edge in graph.edges:
        source_type, source_index = index_by_id[edge.source]
        target_type, target_index = index_by_id[edge.target]
        edge_type = (source_type, edge.relation, target_type)
        if edge_type not in edge_map:
            raise ValueError(f"unsupported heterogeneous relation: {edge_type}")
        edge_map[edge_type].append((source_index, target_index))

    for edge_type, pairs in edge_map.items():
        if pairs:
            edge_index = torch.tensor(pairs, dtype=torch.long).t().contiguous()
        else:
            edge_index = torch.empty((2, 0), dtype=torch.long)
        data[edge_type].edge_index = edge_index

    data.graph_id = graph.graph_id
    data.file_path = graph.file_path
    data.extractor_version = graph.extractor_version
    return PyGGraphBundle(
        data=data,
        node_ids_by_type=node_ids_by_type,
        edge_types=EDGE_TYPES,
    )
