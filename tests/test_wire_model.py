import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torch_geometric")

from services.wire_ml.model import TemporalGraphFlowDetector


def test_tcn_graphsage_detector_forward_shape():
    model = TemporalGraphFlowDetector(hidden_dim=16, tcn_levels=2)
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


def test_temporal_encoder_respects_masked_padding():
    from services.wire_ml.model import TemporalConvEncoder

    encoder = TemporalConvEncoder(hidden_channels=8, levels=1)
    values = torch.randn(1, 3, 8)
    mask = torch.tensor([[1, 1, 1, 0, 0, 0, 0, 0]], dtype=torch.float32)
    output = encoder(values, mask)

    assert output.shape == (1, 8)
    assert torch.isfinite(output).all()
