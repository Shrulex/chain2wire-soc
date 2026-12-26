"""River KSWIN adapter for per-feature encrypted-flow drift monitoring.

The class name is intentionally KSWIN (all caps), matching River's current API.
No online adaptation is performed by this detector; it only emits drift evidence.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from collections.abc import Callable, Mapping
from typing import Any


@dataclass(frozen=True, slots=True)
class DriftObservation:
    sample_count: int
    warmed_up: bool
    drift_detected: bool
    p_value: float | None
    value: float


class KSWINMonitor:
    def __init__(
        self,
        *,
        alpha: float = 0.005,
        window_size: int = 100,
        stat_size: int = 30,
        seed: int = 42,
        detector: Any | None = None,
    ) -> None:
        if not 0.0 < alpha < 0.01:
            raise ValueError("alpha must be >0 and <0.01")
        if window_size < 2 or stat_size < 1 or stat_size >= window_size:
            raise ValueError("require window_size >= 2 and 1 <= stat_size < window_size")
        self.alpha = alpha
        self.window_size = window_size
        self.stat_size = stat_size
        self.seed = seed
        if detector is None:
            try:
                from river.drift import KSWIN
            except ImportError as exc:
                raise RuntimeError(
                    "River is optional; install the drift extra to enable KSWIN"
                ) from exc
            detector = KSWIN(
                alpha=alpha,
                window_size=window_size,
                stat_size=stat_size,
                seed=seed,
            )
        self.detector = detector
        self.sample_count = 0

    def update(self, value: float) -> DriftObservation:
        numeric = float(value)
        if not math.isfinite(numeric):
            raise ValueError("drift monitor values must be finite")
        self.detector.update(numeric)
        self.sample_count += 1
        warmed_up = self.sample_count >= self.window_size
        p_value = getattr(self.detector, "p_value", None)
        if p_value is not None:
            p_value = float(p_value)
            if not math.isfinite(p_value):
                p_value = None
        drift_detected = bool(
            warmed_up and getattr(self.detector, "drift_detected", False)
        )
        return DriftObservation(
            sample_count=self.sample_count,
            warmed_up=warmed_up,
            drift_detected=drift_detected,
            p_value=p_value if warmed_up else None,
            value=numeric,
        )



FLOW_DRIFT_FEATURES = (
    "mean_packet_bytes",
    "p95_iat_ms",
    "source_destination_byte_ratio",
    "packets_per_second",
)


@dataclass(frozen=True, slots=True)
class FlowDriftSignal:
    sample_count: int
    window_id: str
    timestamp: float
    family_alpha: float
    per_feature_alpha: float
    drift_features: tuple[str, ...]
    observations: dict[str, DriftObservation]


class EncryptedFlowDriftMonitor:
    """Bonferroni-controlled per-feature monitor for payload-free flow statistics.

    The monitor reports distribution-change evidence only. It does not classify
    traffic as benign/malicious and does not adapt a downstream model.
    """

    def __init__(
        self,
        *,
        feature_names: tuple[str, ...] = FLOW_DRIFT_FEATURES,
        family_alpha: float = 0.01,
        window_size: int = 100,
        stat_size: int = 30,
        seed: int = 42,
        detector_factory: Callable[[str, float, int, int, int], Any] | None = None,
    ) -> None:
        if not feature_names or any(
            not isinstance(name, str) or not name.strip() for name in feature_names
        ):
            raise ValueError("feature_names must contain non-empty names")
        if len(set(feature_names)) != len(feature_names):
            raise ValueError("feature_names must be unique")
        if not 0.0 < family_alpha < 1.0:
            raise ValueError("family_alpha must be >0 and <1")
        self.feature_names = tuple(feature_names)
        self.family_alpha = family_alpha
        self.per_feature_alpha = family_alpha / len(self.feature_names)
        if self.per_feature_alpha >= 0.01:
            raise ValueError("family_alpha / number of features must be <0.01 for KSWIN")
        self.window_size = window_size
        self.stat_size = stat_size
        self.seed = seed
        self.monitors: dict[str, KSWINMonitor] = {}
        for index, name in enumerate(self.feature_names):
            detector = (
                detector_factory(
                    name,
                    self.per_feature_alpha,
                    window_size,
                    stat_size,
                    seed + index,
                )
                if detector_factory is not None
                else None
            )
            self.monitors[name] = KSWINMonitor(
                alpha=self.per_feature_alpha,
                window_size=window_size,
                stat_size=stat_size,
                seed=seed + index,
                detector=detector,
            )
        self.sample_count = 0

    def update(
        self,
        features: Mapping[str, float],
        *,
        window_id: str,
        timestamp: float,
    ) -> FlowDriftSignal:
        if not isinstance(window_id, str) or not window_id.strip():
            raise ValueError("window_id must be a non-empty string")
        if not isinstance(features, Mapping):
            raise ValueError("features must be a mapping of feature names to numeric values")
        numeric_timestamp = float(timestamp)
        if not math.isfinite(numeric_timestamp) or numeric_timestamp < 0:
            raise ValueError("timestamp must be finite and non-negative")
        missing = [name for name in self.feature_names if name not in features]
        if missing:
            raise ValueError(f"flow drift features are missing: {missing}")

        observations: dict[str, DriftObservation] = {}
        for name in self.feature_names:
            if isinstance(features[name], bool):
                raise ValueError(f"flow drift feature {name!r} must be numeric, not boolean")
            value = float(features[name])
            if not math.isfinite(value):
                raise ValueError(f"flow drift feature {name!r} must be finite")
            observations[name] = self.monitors[name].update(value)

        self.sample_count += 1
        drift_features = tuple(
            name for name, observation in observations.items()
            if observation.drift_detected
        )
        return FlowDriftSignal(
            sample_count=self.sample_count,
            window_id=window_id.strip(),
            timestamp=numeric_timestamp,
            family_alpha=self.family_alpha,
            per_feature_alpha=self.per_feature_alpha,
            drift_features=drift_features,
            observations=observations,
        )


def create_flow_drift_monitors(
    feature_names: tuple[str, ...] = (
        "mean_packet_bytes",
        "p95_iat_ms",
        "source_destination_byte_ratio",
        "packets_per_second",
    ),
    *,
    alpha: float = 0.005,
    window_size: int = 100,
    stat_size: int = 30,
    seed: int = 42,
) -> dict[str, KSWINMonitor]:
    """Create independent correctly named KSWIN detectors for selected features."""
    return {
        name: KSWINMonitor(
            alpha=alpha,
            window_size=window_size,
            stat_size=stat_size,
            seed=seed + index,
        )
        for index, name in enumerate(feature_names)
    }
