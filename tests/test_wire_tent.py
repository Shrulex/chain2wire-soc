import pytest

torch = pytest.importorskip("torch")
nn = torch.nn

from services.wire_ml.tta import GatedFeatureAdapter
from services.wire_ml.tent import BatchNormTentAdapter


def make_model():
    return nn.Sequential(
        nn.Conv1d(3, 4, kernel_size=1),
        nn.BatchNorm1d(4),
        nn.AdaptiveAvgPool1d(1),
        nn.Flatten(),
        nn.Linear(4, 1),
    )


def test_tent_updates_only_batchnorm_affine_after_trusted_gate():
    model = make_model()
    gate = GatedFeatureAdapter(feature_count=2, max_updates=2)
    gate.initialize([0.0, 0.0])
    adapter = BatchNormTentAdapter(model, gate, learning_rate=1e-4)

    non_bn_parameters = [
        parameter for name, parameter in model.named_parameters()
        if "1.weight" not in name and "1.bias" not in name
    ]
    assert all(parameter.requires_grad is False for parameter in non_bn_parameters)

    inputs = (torch.randn(2, 3, 16),)
    result = adapter.adapt(
        inputs,
        [0.1, 0.2],
        drift_detected=True,
        anomaly_score=0.02,
        analyst_confirmed_benign=True,
    )

    assert result.accepted is True
    assert result.reason == "trusted_benign_tent_update"
    assert result.adaptation_count == 1
    assert result.entropy_before is not None
    assert result.entropy_after is not None


def test_tent_does_not_adapt_without_trusted_feedback():
    model = make_model()
    gate = GatedFeatureAdapter(feature_count=1)
    gate.initialize([0.0])
    adapter = BatchNormTentAdapter(model, gate)
    before = [
        parameter.detach().clone()
        for parameter in adapter.trainable_parameters
    ]

    result = adapter.adapt(
        (torch.randn(2, 3, 16),),
        [1.0],
        drift_detected=True,
        anomaly_score=0.01,
        analyst_confirmed_benign=False,
    )

    assert result.accepted is False
    assert result.reason == "missing_trusted_benign_feedback"
    assert all(
        torch.equal(left, right)
        for left, right in zip(before, adapter.trainable_parameters)
    )


def test_tent_rolls_back_non_finite_update():
    model = make_model()
    gate = GatedFeatureAdapter(feature_count=1)
    gate.initialize([0.0])
    adapter = BatchNormTentAdapter(model, gate)
    before = [
        parameter.detach().clone()
        for parameter in adapter.trainable_parameters
    ]

    result = adapter.adapt(
        (torch.full((2, 3, 16), float("nan")),),
        [0.1],
        drift_detected=True,
        anomaly_score=0.01,
        analyst_confirmed_benign=True,
    )

    assert result.accepted is False
    assert result.reason.startswith("adaptation_rolled_back")
    assert all(
        torch.equal(left, right)
        for left, right in zip(before, adapter.trainable_parameters)
    )
