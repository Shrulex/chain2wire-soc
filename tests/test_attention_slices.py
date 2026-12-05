from services.graph_ml.attention_slices import (
    AttentionEdge,
    attention_guided_node_ids,
    extract_attention_guided_slice,
)
from services.graph_ml.ir import CodeGraph, GraphEdge, GraphNode


def sample_graph():
    graph = CodeGraph(
        graph_id="cg-attn",
        file_path="example.py",
        language="python",
        source_sha256="f" * 64,
        extractor_version="test",
        nodes=[
            GraphNode("seed", "call", "call", "example.py", 2, 2, "exec(cmd)"),
            GraphNode("high", "syntax", "argument_list", "example.py", 2, 2, "cmd"),
            GraphNode("low", "syntax", "comment", "example.py", 1, 1, "# low"),
            GraphNode("far", "syntax", "identifier", "example.py", 3, 3, "token"),
        ],
        edges=[
            GraphEdge("seed", "high", "contains_call"),
            GraphEdge("seed", "low", "contains_call"),
            GraphEdge("high", "far", "contains"),
        ],
    )
    graph.validate()
    return graph


def test_attention_guided_expansion_prefers_high_attention_neighbors():
    graph = sample_graph()
    attention = [
        AttentionEdge("seed", "high", 0.91, "syntax__contains_call__call"),
        AttentionEdge("seed", "low", 0.12, "syntax__contains_call__call"),
        AttentionEdge("high", "far", 0.88, "syntax__contains__syntax"),
    ]
    selected = attention_guided_node_ids(
        graph, ["seed"], attention, hops=2, top_k_per_hop=1
    )
    assert selected == {"seed", "high", "far"}


def test_attention_guided_source_slice_contains_selected_lines():
    graph = sample_graph()
    attention = [AttentionEdge("seed", "high", 0.9, "contains_call")]
    source = "def f():\n    exec(cmd)\n    return token"
    sliced = extract_attention_guided_slice(
        graph, source, ["seed"], attention, hops=1, top_k_per_hop=1, context_lines=0
    )
    assert "exec(cmd)" in sliced
