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

    batch_norm = model[1]
    running_mean_before = batch_norm.running_mean.detach().clone()
    running_var_before = batch_norm.running_var.detach().clone()
    batches_tracked_before = batch_norm.num_batches_tracked.detach().clone()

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
    assert torch.equal(batch_norm.running_mean, running_mean_before)
    assert torch.equal(batch_norm.running_var, running_var_before)
    assert torch.equal(batch_norm.num_batches_tracked, batches_tracked_before)
    assert batch_norm.track_running_stats is True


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


def test_tent_rolls_back_model_optimizer_and_gate_on_non_finite_update():
    model = make_model()
    gate = GatedFeatureAdapter(feature_count=1)
    gate.initialize([0.0])
    adapter = BatchNormTentAdapter(model, gate)
    model_before = {
        key: value.detach().clone()
        for key, value in model.state_dict().items()
    }
    gate_before = gate.state

    result = adapter.adapt(
        (torch.full((2, 3, 16), float("nan")),),
        [0.1],
        drift_detected=True,
        anomaly_score=0.01,
        analyst_confirmed_benign=True,
    )

    assert result.accepted is False
    assert result.reason.startswith("adaptation_rolled_back")
    assert adapter.adaptation_count == 0
    assert gate.state == gate_before
    assert all(
        torch.equal(before, after)
        for key, before in model_before.items()
        for after in [model.state_dict()[key]]
    )
    assert model[1].track_running_stats is True
