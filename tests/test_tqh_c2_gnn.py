import pytest

pytest.importorskip("numpy")
pytest.importorskip("pandas")
pytest.importorskip("pyarrow")
pytest.importorskip("river")
pytest.importorskip("torch")
pytest.importorskip("torch_geometric")
pytest.importorskip("sklearn")

import numpy as np
import pandas as pd
import torch
from torch_geometric.data import Data
from sklearn.preprocessing import StandardScaler

from eval.run_tqh_c2_gnn import (
    _paired_group_bootstrap_f1_difference,
    build_capture_graphs,
    build_tabular_flow_features,
    _mask_graph_node_features,
    _checkpoint_filename,
    _train_one_seed,
)
from services.wire_ml.flow_gnn import FlowInteractionGraphSAGE


def _frame():
    return pd.DataFrame({
        "capture_id": ["cell-1"] * 4,
        "ts": [1.0, 2.0, 3.0, 4.0],
        "orig_h": ["10.0.0.1", "10.0.0.1", "10.0.0.2", "10.0.0.2"],
        "resp_h": ["10.0.0.2", "10.0.0.3", "10.0.0.1", "10.0.0.3"],
        "orig_p": [40001, 40002, 443, 443],
        "resp_p": [443, 443, 40001, 40002],
        "orig_bytes": [100, 200, 50, 60],
        "resp_bytes": [200, 100, 50, 60],
        "orig_pkts": [3, 4, 2, 2],
        "resp_pkts": [4, 3, 2, 2],
        "duration": [1.0, 2.0, 1.5, 1.2],
    })


def test_flow_graph_uses_ephemeral_endpoint_indices_and_per_flow_targets():
    features = np.array([
        [1.0, 2.0, 3.0, 4.0, 0.1],
        [2.0, 3.0, 4.0, 5.0, 0.2],
        [1.5, 2.5, 3.5, 4.5, 0.3],
        [2.5, 3.5, 4.5, 5.5, 0.4],
    ])
    labels = np.array([0, 1, 0, 1])
    record = build_capture_graphs(_frame(), features, labels)[0]
    assert record.node_features.shape == (3, 8)
    assert record.edge_index.shape == (2, 2)
    assert record.edge_label_index.shape == (2, 3)
    assert record.edge_features.shape == (3, 5)
    assert record.labels.tolist() == [1, 0, 1]
    assert record.context_flow_count == 1
    assert record.unseen_endpoint_count == 2
    assert np.all(record.node_features[2] == 0.0)
    assert np.isfinite(record.node_features).all()
    assert all(isinstance(value, (float, np.floating)) for value in record.node_features.ravel())


def test_graphsage_edge_classifier_forward_shape():
    features = np.ones((4, 5), dtype=np.float64)
    labels = np.array([0, 1, 0, 1])
    record = build_capture_graphs(_frame(), features, labels)[0]
    node_scaler = StandardScaler().fit(record.node_features)
    edge_scaler = StandardScaler().fit(record.edge_features)
    data = record.to_data(node_scaler, edge_scaler)
    model = FlowInteractionGraphSAGE(hidden_dim=16, dropout=0.0)
    logits = model(data)
    assert logits.shape == (3,)
    assert torch.isfinite(logits).all()
    assert data.capture_id == "cell-1"



def test_matched_tabular_features_use_edge_and_warmup_endpoint_context_without_adjacency():
    features = np.array([
        [1.0, 2.0, 3.0, 4.0, 0.1],
        [2.0, 3.0, 4.0, 5.0, 0.2],
        [1.5, 2.5, 3.5, 4.5, 0.3],
        [2.5, 3.5, 4.5, 5.5, 0.4],
    ])
    labels = np.array([0, 1, 0, 1])
    record = build_capture_graphs(_frame(), features, labels)[0]
    node_scaler = StandardScaler().fit(record.node_features)
    edge_scaler = StandardScaler().fit(record.edge_features)
    graph = record.to_data(node_scaler, edge_scaler)

    rows = build_tabular_flow_features(graph)
    source, destination = graph.edge_label_index.numpy()

    assert rows.shape == (3, 29)
    assert np.isfinite(rows).all()
    np.testing.assert_allclose(rows[:, :5], graph.edge_attr.numpy())
    np.testing.assert_allclose(rows[:, 5:13], graph.x.numpy()[source])
    np.testing.assert_allclose(rows[:, 13:21], graph.x.numpy()[destination])
    np.testing.assert_allclose(
        rows[:, 21:29],
        np.abs(graph.x.numpy()[source] - graph.x.numpy()[destination]),
    )


def test_paired_capture_bootstrap_preserves_capture_groups():
    labels = np.tile(np.array([0, 1], dtype=np.int64), 4)
    groups = np.repeat(np.array(["capture-a", "capture-b", "capture-c", "capture-d"]), 2)
    perfect_probabilities = np.tile(np.array([0.1, 0.9]), 4)
    all_negative_probabilities = np.full(8, 0.1)

    result = _paired_group_bootstrap_f1_difference(
        labels,
        groups,
        perfect_probabilities,
        0.5,
        all_negative_probabilities,
        0.5,
        seed=7,
        replicates=500,
    )

    assert result["capture_group_count"] == 4
    assert result["replicates"] == 500
    assert result["mean_f1_delta"] == pytest.approx(1.0)
    assert result["ci95_lower"] == pytest.approx(1.0)
    assert result["ci95_upper"] == pytest.approx(1.0)
    assert result["probability_delta_positive"] == pytest.approx(1.0)



def test_node_feature_family_mask_is_applied_to_copy_without_mutating_source():
    features = np.ones((4, 5), dtype=np.float64)
    labels = np.array([0, 1, 0, 1])
    record = build_capture_graphs(_frame(), features, labels)[0]
    node_scaler = StandardScaler().fit(record.node_features)
    edge_scaler = StandardScaler().fit(record.edge_features)
    graph = record.to_data(node_scaler, edge_scaler)
    original = graph.x.clone()

    masked = _mask_graph_node_features([graph], (1, 1, 0, 0, 1, 1, 1, 1))[0]

    assert torch.equal(graph.x, original)
    assert torch.all(masked.x[:, 2:4] == 0)
    assert torch.equal(masked.x[:, [0, 1, 4, 5, 6, 7]], original[:, [0, 1, 4, 5, 6, 7]])
    assert masked.edge_index.equal(graph.edge_index)
    assert masked.edge_attr.equal(graph.edge_attr)


def test_node_feature_family_mask_rejects_invalid_width_and_all_zero_mask():
    features = np.ones((4, 5), dtype=np.float64)
    labels = np.array([0, 1, 0, 1])
    record = build_capture_graphs(_frame(), features, labels)[0]
    node_scaler = StandardScaler().fit(record.node_features)
    edge_scaler = StandardScaler().fit(record.edge_features)
    graph = record.to_data(node_scaler, edge_scaler)

    with pytest.raises(ValueError, match="8 binary values"):
        _mask_graph_node_features([graph], (1, 1))
    with pytest.raises(ValueError, match="at least one node feature"):
        _mask_graph_node_features([graph], (0, 0, 0, 0, 0, 0, 0, 0))



def _toy_capture_graph(capture_id: str) -> Data:
    return Data(
        x=torch.tensor([
            [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
            [0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1],
            [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
            [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2],
        ], dtype=torch.float32),
        edge_index=torch.tensor([[0, 1, 2, 3], [1, 2, 3, 0]], dtype=torch.long),
        edge_label_index=torch.tensor([[0, 1, 2, 3], [1, 2, 3, 0]], dtype=torch.long),
        edge_attr=torch.tensor([
            [0.1, 0.2, 0.3, 0.4, 0.5],
            [0.5, 0.4, 0.3, 0.2, 0.1],
            [0.2, 0.3, 0.4, 0.5, 0.6],
            [0.6, 0.5, 0.4, 0.3, 0.2],
        ], dtype=torch.float32),
        y=torch.tensor([0.0, 1.0, 0.0, 1.0], dtype=torch.float32),
        num_nodes=4,
        capture_id=capture_id,
    )


def test_seed_training_executes_node_feature_ablation_with_frozen_test_groups(tmp_path):
    train = [_toy_capture_graph("train-a"), _toy_capture_graph("train-b")]
    validation = [_toy_capture_graph("validation-a")]
    test = [_toy_capture_graph("test-a"), _toy_capture_graph("test-b")]

    result = _train_one_seed(
        train,
        validation,
        test,
        seed=42,
        args={
            "hidden_dim": 8,
            "dropout": 0.0,
            "learning_rate": 0.001,
            "weight_decay": 0.0,
            "batch_size": 2,
            "epochs": 2,
            "early_stopping_patience": 2,
        },
        output_dir=tmp_path,
        scaler_metadata={"node_mean": [0.0] * 8, "node_scale": [1.0] * 8,
                         "edge_mean": [0.0] * 5, "edge_scale": [1.0] * 5},
        dataset_hashes=[],
        node_feature_mask=(1, 1, 0, 0, 1, 1, 1, 1),
        ablation_name="minus-byte-volume",
    )

    assert result["ablation_name"] == "minus-byte-volume"
    assert result["node_feature_mask"] == [1, 1, 0, 0, 1, 1, 1, 1]
    assert result["test_groups"] == ["test-a"] * 4 + ["test-b"] * 4
    assert result["checkpoint_sha256"]
    assert (tmp_path / result["checkpoint"]).is_file()



def test_full_graphsage_checkpoint_name_remains_compatible_with_cesnet_consumer():
    assert _checkpoint_filename("full", 42) == "flow-graphsage-seed-42.pt"
    assert _checkpoint_filename("minus-byte_volume", 42) == "flow-graphsage-minus-byte_volume-seed-42.pt"
