"""Attention-weighted k-hop code-slice selection."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from services.graph_ml.ir import CodeGraph
from services.graph_ml.pyg_adapter import PyGGraphBundle
def _relation_key(edge_type: tuple[str, str, str]) -> str:
    return "__".join(edge_type)


@dataclass(frozen=True, slots=True)
class AttentionEdge:
    source: str
    target: str
    weight: float
    relation: str


def attention_edges_from_pyg(
    bundle: PyGGraphBundle,
    attention_weights: dict[str, Any],
) -> list[AttentionEdge]:
    """Map PyG per-relation GAT attention coefficients back to stable node IDs."""
    edges: list[AttentionEdge] = []
    for edge_type in bundle.edge_types:
        key = _relation_key(edge_type)
        alpha = attention_weights.get(key)
        if alpha is None:
            continue
        edge_index = bundle.data[edge_type].edge_index
        if edge_index.numel() == 0:
            continue

        # GATv2 returns one coefficient per head for each edge; average heads
        # to obtain a stable scalar used for neighborhood ranking.
        if hasattr(alpha, "mean"):
            try:
                weights = alpha.mean(dim=-1).detach().cpu().tolist()
            except TypeError:
                weights = alpha.detach().cpu().tolist()
        else:
            weights = list(alpha)
        pairs = edge_index.detach().cpu().t().tolist()
        source_ids = bundle.node_ids_by_type[edge_type[0]]
        target_ids = bundle.node_ids_by_type[edge_type[2]]
        for pair, weight in zip(pairs, weights):
            source_index, target_index = int(pair[0]), int(pair[1])
            if source_index >= len(source_ids) or target_index >= len(target_ids):
                continue
            edges.append(
                AttentionEdge(
                    source=source_ids[source_index],
                    target=target_ids[target_index],
                    weight=float(weight),
                    relation=key,
                )
            )
    return edges


def attention_guided_node_ids(
    graph: CodeGraph,
    seed_node_ids: list[str],
    attention_edges: list[AttentionEdge],
    *,
    hops: int = 2,
    top_k_per_hop: int = 12,
) -> set[str]:
    """Expand from seed nodes using highest attention-weighted neighbors per hop."""
    if hops < 0 or top_k_per_hop < 1:
        raise ValueError("hops must be non-negative and top_k_per_hop positive")
    known_ids = {node.node_id for node in graph.nodes}
    seeds = set(seed_node_ids)
    missing = seeds - known_ids
    if missing:
        raise ValueError(f"unknown seed node IDs: {sorted(missing)}")

    adjacency: dict[str, list[tuple[str, float]]] = {}
    for edge in attention_edges:
        if edge.source not in known_ids or edge.target not in known_ids:
            continue
        adjacency.setdefault(edge.source, []).append((edge.target, edge.weight))
        adjacency.setdefault(edge.target, []).append((edge.source, edge.weight))

    selected = set(seeds)
    frontier = set(seeds)
    for _ in range(hops):
        scores: dict[str, float] = {}
        for current in frontier:
            for neighbor, weight in adjacency.get(current, []):
                if neighbor in selected:
                    continue
                scores[neighbor] = max(scores.get(neighbor, float("-inf")), weight)
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        next_frontier = {node_id for node_id, _ in ranked[:top_k_per_hop]}
        if not next_frontier:
            break
        selected.update(next_frontier)
        frontier = next_frontier
    return selected


def extract_attention_guided_slice(
    graph: CodeGraph,
    source_code: str,
    seed_node_ids: list[str],
    attention_edges: list[AttentionEdge],
    *,
    hops: int = 2,
    top_k_per_hop: int = 12,
    context_lines: int = 1,
) -> str:
    selected = attention_guided_node_ids(
        graph,
        seed_node_ids,
        attention_edges,
        hops=hops,
        top_k_per_hop=top_k_per_hop,
    )
    lines = source_code.splitlines()
    line_numbers: set[int] = set()
    for node in graph.nodes:
        if node.node_id not in selected or node.node_type not in {"syntax", "call"}:
            continue
        start = max(1, node.line_start - context_lines)
        end = min(len(lines), node.line_end + context_lines)
        line_numbers.update(range(start, end + 1))
    return "\n".join(
        f"{line_number}: {lines[line_number - 1]}"
        for line_number in sorted(line_numbers)
    )
