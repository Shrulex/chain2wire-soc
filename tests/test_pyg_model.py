import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torch_geometric")

from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.model import HeterogeneousCodeSliceScorer
from services.graph_ml.pyg_adapter import to_pyg_heterodata


def test_pyg_adapter_preserves_multiple_node_and_edge_types():
    graph = extract_code_graph(
        "def f(cmd):\n    subprocess.run(cmd)\n    return cmd\n",
        "worker.py",
    )
    bundle = to_pyg_heterodata(graph)
    node_types, edge_types = bundle.data.metadata()

    assert set(node_types) == {"syntax", "symbol", "call", "hook"}
    assert ("syntax", "contains", "syntax") in edge_types
    assert ("syntax", "data_dep", "syntax") in edge_types
    assert ("syntax", "contains_call", "call") in edge_types


def test_rgcn_gatv2_model_runs_with_typed_relation_attention():
    graph = extract_code_graph(
        "def f(cmd):\n    subprocess.run(cmd)\n    return cmd\n",
        "worker.py",
    )
    bundle = to_pyg_heterodata(graph)
    node_types, edge_types = bundle.data.metadata()
    model = HeterogeneousCodeSliceScorer(
        node_types=node_types,
        edge_types=edge_types,
        hidden_dim=16,
        heads=2,
    )
    logits, attention = model(bundle.data)

    assert logits["syntax"].shape[0] == len(bundle.node_ids_by_type["syntax"])
    assert logits["call"].shape[0] == len(bundle.node_ids_by_type["call"])
    assert attention
