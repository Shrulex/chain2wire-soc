"""Evidence-preserving source slice extraction around graph nodes."""
from __future__ import annotations

from collections import defaultdict, deque

from services.graph_ml.ir import CodeGraph


def k_hop_node_ids(
    graph: CodeGraph,
    seed_node_ids: list[str],
    hops: int = 2,
) -> set[str]:
    if hops < 0:
        raise ValueError("hops must be non-negative")
    known = {node.node_id for node in graph.nodes}
    seeds = set(seed_node_ids)
    missing = seeds - known
    if missing:
        raise ValueError(f"unknown seed node IDs: {sorted(missing)}")

    adjacency: dict[str, set[str]] = defaultdict(set)
    for edge in graph.edges:
        adjacency[edge.source].add(edge.target)
        adjacency[edge.target].add(edge.source)

    visited = set(seeds)
    queue = deque((node_id, 0) for node_id in seeds)
    while queue:
        current, distance = queue.popleft()
        if distance >= hops:
            continue
        for neighbor in adjacency[current]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, distance + 1))
    return visited


def extract_source_slice(
    graph: CodeGraph,
    source_code: str,
    seed_node_ids: list[str],
    hops: int = 2,
    context_lines: int = 1,
) -> str:
    """Return unique line spans for graph nodes in the selected k-hop neighborhood."""
    selected = k_hop_node_ids(graph, seed_node_ids, hops=hops)
    lines = source_code.splitlines()
    selected_nodes = [
        node for node in graph.nodes
        if node.node_id in selected and node.node_type in {"syntax", "call"}
    ]
    line_numbers: set[int] = set()
    for node in selected_nodes:
        start = max(1, node.line_start - context_lines)
        end = min(len(lines), node.line_end + context_lines)
        line_numbers.update(range(start, end + 1))
    return "\n".join(
        f"{line_number}: {lines[line_number - 1]}"
        for line_number in sorted(line_numbers)
    )
