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
    assert model.heads == 2
    logits, attention = model(bundle.data)

    assert logits["syntax"].shape[0] == len(bundle.node_ids_by_type["syntax"])
    assert logits["graph"].shape == (1,)
    assert "call" not in logits
    assert attention


def test_legacy_node_checkpoint_remains_loadable_after_graph_head_addition():
    import pytest
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    from services.graph_ml.extractor import extract_code_graph
    from services.graph_ml.model import (
        HeterogeneousCodeSliceScorer,
        build_scorer_from_checkpoint,
    )
    from services.graph_ml.pyg_adapter import FEATURE_DIM, to_pyg_heterodata

    graph = extract_code_graph(
        "pragma solidity ^0.8.0; contract Sample { function f() public {} }",
        "fixture.sol",
        language="solidity",
    )
    bundle = to_pyg_heterodata(graph)
    node_types, edge_types = bundle.data.metadata()
    model = HeterogeneousCodeSliceScorer(
        node_types=node_types, edge_types=edge_types, feature_dim=FEATURE_DIM
    )
    legacy_state = {
        key: value for key, value in model.state_dict().items()
        if not key.startswith("graph_head.")
    }
    checkpoint = {
        "model_state_dict": legacy_state,
        "metadata": {
            "node_types": list(node_types),
            "edge_types": [list(item) for item in edge_types],
            "feature_dim": FEATURE_DIM,
            "hidden_dim": model.hidden_dim,
            "heads": model.heads,
        },
    }
    loaded = build_scorer_from_checkpoint(checkpoint, map_location="cpu")
    logits, _ = loaded(bundle.data)
    assert logits["syntax"].shape[0] == len(bundle.node_ids_by_type["syntax"])
    assert logits["graph"].shape == (1,)

def test_model_rejects_nonpositive_attention_head_count():
    graph = extract_code_graph(
        "def f(cmd):\\n    subprocess.run(cmd)\\n",
        "worker.py",
    )
    bundle = to_pyg_heterodata(graph)
    node_types, edge_types = bundle.data.metadata()
    with pytest.raises(ValueError, match="must be positive"):
        HeterogeneousCodeSliceScorer(
            node_types=node_types,
            edge_types=edge_types,
            hidden_dim=16,
            heads=0,
        )
\n