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
from sklearn.preprocessing import StandardScaler

from eval.run_tqh_c2_gnn import build_capture_graphs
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
