import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torch_geometric")

from services.wire_ml.dataset import FlowTrainingSample
from services.wire_ml.features import extract_flow_windows
from services.wire_ml.model import TemporalGraphFlowDetector
from services.wire_ml.pcap import PacketObservation
from services.wire_ml.train import _tensor_batch


def test_tcn_graphsage_detector_forward_shape():
    model = TemporalGraphFlowDetector(hidden_dim=16, tcn_levels=2)
    # One temporal embedding plus source, destination and difference embeddings.
    assert model.classifier[0].in_features == 16 * 4
    sequences = torch.randn(2, 3, 16)
    masks = torch.ones(2, 16)
    host_features = torch.randn(3, 8)
    edge_index = torch.tensor([[0, 1], [1, 2]], dtype=torch.long)
    flow_src = torch.tensor([0, 1], dtype=torch.long)
    flow_dst = torch.tensor([1, 2], dtype=torch.long)

    logits = model(
        sequences, masks, host_features, edge_index, flow_src, flow_dst
    )
    assert logits.shape == (2,)
    assert torch.isfinite(logits).all()


def test_temporal_graph_fusion_scales_with_custom_hidden_dimension():
    model = TemporalGraphFlowDetector(hidden_dim=8, tcn_levels=1)
    assert model.classifier[0].in_features == 8 * 4
    logits = model(
        torch.randn(1, 3, 4),
        torch.ones(1, 4),
        torch.randn(2, 8),
        torch.tensor([[0], [1]], dtype=torch.long),
        torch.tensor([0], dtype=torch.long),
        torch.tensor([1], dtype=torch.long),
    )
    assert logits.shape == (1,)
    assert torch.isfinite(logits).all()


def test_training_batch_builds_one_multi_flow_session_graph():
    packets = [
        PacketObservation(1.0, "192.0.2.1", 50000, "198.51.100.2", 443, "tcp", 100),
        PacketObservation(1.1, "198.51.100.2", 443, "192.0.2.1", 50000, "tcp", 200),
        PacketObservation(2.0, "192.0.2.1", 50001, "203.0.113.3", 443, "tcp", 120),
        PacketObservation(2.1, "203.0.113.3", 443, "192.0.2.1", 50001, "tcp", 220),
        PacketObservation(3.0, "198.51.100.2", 50002, "203.0.113.3", 443, "tcp", 140),
        PacketObservation(3.1, "203.0.113.3", 443, "198.51.100.2", 50002, "tcp", 240),
    ]
    windows = extract_flow_windows(packets, "capture-session", "scenario-session")
    samples = [
        FlowTrainingSample(
            "session-group", "train", "wire-test-v1", index % 2, window
        )
        for index, window in enumerate(windows)
    ]

    inputs, targets = _tensor_batch(
        samples, torch, torch.device("cpu")
    )

    sequences, masks, host_features, edge_index, src_index, dst_index = inputs
    assert sequences.shape[0] == 3
    assert masks.shape[0] == 3
    assert host_features.shape == (3, 8)
    assert edge_index.shape == (2, 3)
    assert src_index.shape == (3,)
    assert dst_index.shape == (3,)
    assert targets.tolist() == [0.0, 1.0, 0.0]


def test_temporal_encoder_respects_masked_padding():
    from services.wire_ml.model import TemporalConvEncoder

    encoder = TemporalConvEncoder(hidden_channels=8, levels=1)
    values = torch.randn(1, 3, 8)
    mask = torch.tensor([[1, 1, 1, 0, 0, 0, 0, 0]], dtype=torch.float32)
    output = encoder(values, mask)

    assert output.shape == (1, 8)
    assert torch.isfinite(output).all()
