from services.graph_ml.ir import CodeGraph, GraphEdge, GraphNode
from services.graph_ml.slices import extract_source_slice, k_hop_node_ids


def test_k_hop_neighborhood_and_source_slice_are_deterministic():
    graph = CodeGraph(
        graph_id="cg-slice",
        file_path="sample.py",
        language="python",
        source_sha256="d" * 64,
        extractor_version="test",
        nodes=[
            GraphNode("n1", "syntax", "function_definition", "sample.py", 1, 4),
            GraphNode("n2", "syntax", "call", "sample.py", 2, 2, "exec(cmd)"),
            GraphNode("n3", "call", "call", "sample.py", 2, 2, "exec(cmd)"),
            GraphNode("n4", "symbol", "read", "sample.py", 2, 2, "exec"),
            GraphNode("n5", "syntax", "return_statement", "sample.py", 3, 3, "return"),
        ],
        edges=[
            GraphEdge("n1", "n2", "contains"),
            GraphEdge("n2", "n3", "contains_call"),
            GraphEdge("n3", "n4", "targets"),
            GraphEdge("n2", "n5", "cfg_next"),
        ],
    )
    graph.validate()
    assert k_hop_node_ids(graph, ["n3"], hops=1) == {"n2", "n3", "n4"}

    source = "def f():\n    exec(cmd)\n    return None"
    result = extract_source_slice(graph, source, ["n3"], hops=2, context_lines=0)
    assert "exec(cmd)" in result
    assert "return None" in result


def test_slice_rejects_unknown_seed_ids():
    graph = CodeGraph(
        graph_id="cg-empty",
        file_path="sample.py",
        language="python",
        source_sha256="e" * 64,
        extractor_version="test",
    )
    graph.validate()
    try:
        k_hop_node_ids(graph, ["missing"])
    except ValueError as exc:
        assert "unknown seed" in str(exc)
    else:
        raise AssertionError("expected ValueError")
