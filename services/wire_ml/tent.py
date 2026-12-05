"""Guarded entropy-minimization TTA on BatchNorm affine parameters only.

Adaptation requires drift, a low independent anomaly score, and explicit
trusted-benign feedback. BatchNorm uses batch statistics during the update,
but running-stat buffers are frozen. Any failed update restores model,
optimizer, gate, and module tracking state.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any

from services.wire_ml.tta import GatedFeatureAdapter


@dataclass(frozen=True, slots=True)
class TentUpdateResult:
    accepted: bool
    reason: str
    adaptation_count: int
    entropy_before: float | None = None
    entropy_after: float | None = None


class BatchNormTentAdapter:
    def __init__(
        self,
        model: Any,
        gate: GatedFeatureAdapter,
        *,
        learning_rate: float = 1e-4,
        steps_per_update: int = 1,
        gradient_clip: float = 1.0,
    ) -> None:
        if not 0.0 < learning_rate <= 1e-3:
            raise ValueError("learning_rate must be in (0, 1e-3]")
        if steps_per_update < 1 or steps_per_update > 3:
            raise ValueError("steps_per_update must be between 1 and 3")
        if gradient_clip <= 0:
            raise ValueError("gradient_clip must be positive")
        try:
            import torch
            from torch.nn.modules.batchnorm import _BatchNorm
        except ImportError as exc:
            raise RuntimeError("PyTorch is optional; install the wire-model extra") from exc

        self.torch = torch
        self.model = model
        self.gate = gate
        self.steps_per_update = steps_per_update
        self.gradient_clip = gradient_clip
        self.adaptation_count = 0
        self.bn_modules = [
            module for module in model.modules()
            if isinstance(module, _BatchNorm) and module.affine
        ]
        if not self.bn_modules:
            raise ValueError("TENT requires at least one affine BatchNorm module")

        self._original_track_running_stats = {
            id(module): bool(module.track_running_stats)
            for module in self.bn_modules
        }
        for parameter in model.parameters():
            parameter.requires_grad_(False)
        self.trainable_parameters = []
        for module in self.bn_modules:
            module.weight.requires_grad_(True)
            module.bias.requires_grad_(True)
            self.trainable_parameters.extend([module.weight, module.bias])
        self.optimizer = torch.optim.Adam(
            self.trainable_parameters,
            lr=learning_rate,
        )
        self.model.eval()

    def _set_batchnorm_train_only(self) -> None:
        self.model.eval()
        for module in self.bn_modules:
            # Batch statistics are used for entropy adaptation, but the
            # persistent running_mean/var and num_batches_tracked buffers
            # must not be updated as part of an affine-only TENT strategy.
            module.track_running_stats = False
            module.train()

    def _restore_batchnorm_tracking(self) -> None:
        for module in self.bn_modules:
            module.track_running_stats = self._original_track_running_stats[id(module)]

    def _logits(self, inputs: tuple[Any, ...]) -> Any:
        result = self.model(*inputs)
        if isinstance(result, dict):
            if "logits" in result:
                return result["logits"]
            if "anomaly_logits" in result:
                return result["anomaly_logits"]
            raise ValueError("TENT model output dictionary has no logits key")
        if isinstance(result, tuple):
            result = result[0]
        if not hasattr(result, "ndim"):
            raise ValueError("TENT model must return a tensor of logits")
        return result

    def _entropy(self, logits: Any) -> Any:
        probabilities = self.torch.sigmoid(logits)
        probabilities = probabilities.clamp(1e-6, 1.0 - 1e-6)
        return -(
            probabilities * probabilities.log()
            + (1.0 - probabilities) * (1.0 - probabilities).log()
        ).mean()

    def adapt(
        self,
        inputs: tuple[Any, ...],
        gate_features: list[float] | tuple[float, ...],
        *,
        drift_detected: bool,
        anomaly_score: float,
        analyst_confirmed_benign: bool,
    ) -> TentUpdateResult:
        # Snapshot before the gate update. If model adaptation fails, the
        # trusted-feature baseline must roll back with the model and optimizer.
        gate_snapshot = copy.deepcopy(self.gate.__dict__)
        decision = self.gate.observe(
            gate_features,
            drift_detected=drift_detected,
            anomaly_score=anomaly_score,
            analyst_confirmed_benign=analyst_confirmed_benign,
        )
        if not decision.accepted:
            return TentUpdateResult(
                False,
                decision.reason,
                self.adaptation_count,
            )

        torch = self.torch
        model_snapshot = {
            key: value.detach().clone()
            for key, value in self.model.state_dict().items()
        }
        optimizer_snapshot = copy.deepcopy(self.optimizer.state_dict())
        entropy_before: float | None = None
        entropy_after: float | None = None

        try:
            for _ in range(self.steps_per_update):
                self._set_batchnorm_train_only()
                self.optimizer.zero_grad(set_to_none=True)
                logits = self._logits(inputs)
                loss = self._entropy(logits)
                if not torch.isfinite(loss):
                    raise FloatingPointError("non-finite entropy loss")
                if entropy_before is None:
                    entropy_before = float(loss.detach().cpu().item())
                loss.backward()
                torch.nn.utils.clip_grad_norm_(
                    self.trainable_parameters,
                    self.gradient_clip,
                )
                self.optimizer.step()

            if not all(
                torch.isfinite(parameter).all()
                for parameter in self.trainable_parameters
            ):
                raise FloatingPointError("non-finite BatchNorm parameters")

            self._restore_batchnorm_tracking()
            self.model.eval()
            with torch.no_grad():
                entropy_tensor = self._entropy(self._logits(inputs))
                if not torch.isfinite(entropy_tensor):
                    raise FloatingPointError("non-finite post-update entropy")
                entropy_after = float(entropy_tensor.cpu().item())

            self.adaptation_count += 1
            return TentUpdateResult(
                True,
                "trusted_benign_tent_update",
                self.adaptation_count,
                entropy_before,
                entropy_after,
            )
        except Exception as exc:
            self.model.load_state_dict(model_snapshot)
            self.optimizer.load_state_dict(optimizer_snapshot)
            self.gate.__dict__.clear()
            self.gate.__dict__.update(gate_snapshot)
            self._restore_batchnorm_tracking()
            self.model.eval()
            return TentUpdateResult(
                False,
                f"adaptation_rolled_back:{type(exc).__name__}",
                self.adaptation_count,
                entropy_before,
                entropy_after,
            )
