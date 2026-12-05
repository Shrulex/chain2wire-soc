import pytest

from services.graph_ml.ir import CodeGraph, GraphEdge, GraphNode


def test_graph_validates_heterogeneous_node_and_edge_references():
    graph = CodeGraph(
        graph_id="cg-test",
        file_path="sample.py",
        language="python",
        source_sha256="a" * 64,
        extractor_version="test",
        nodes=[
            GraphNode("syntax-1", "syntax", "function_definition", "sample.py", 1, 2),
            GraphNode("call-1", "call", "call", "sample.py", 2, 2, "exec(cmd)"),
            GraphNode("symbol-1", "symbol", "read", "sample.py", 2, 2, "exec"),
        ],
        edges=[
            GraphEdge("syntax-1", "call-1", "contains_call"),
            GraphEdge("call-1", "symbol-1", "targets"),
        ],
    )
    graph.validate()
    assert graph.summary()["node_type_counts"] == {
        "syntax": 1, "call": 1, "symbol": 1
    }


def test_graph_rejects_edges_to_missing_nodes():
    graph = CodeGraph(
        graph_id="cg-test",
        file_path="sample.py",
        language="python",
        source_sha256="b" * 64,
        extractor_version="test",
        nodes=[
            GraphNode("syntax-1", "syntax", "module", "sample.py", 1, 1)
        ],
        edges=[GraphEdge("syntax-1", "missing", "contains")],
    )
    with pytest.raises(ValueError, match="missing node"):
        graph.validate()


def test_graph_json_round_trip_is_deterministic():
    graph = CodeGraph(
        graph_id="cg-json",
        file_path="sample.sol",
        language="solidity",
        source_sha256="c" * 64,
        extractor_version="test",
        nodes=[
            GraphNode("n1", "syntax", "contract", "sample.sol", 1, 3, "contract C {}")
        ],
    )
    graph.validate()
    restored = CodeGraph.from_dict(graph.to_dict())
    assert restored.to_json() == graph.to_json()
