"""River KSWIN adapter for per-feature encrypted-flow drift monitoring.

The class name is intentionally KSWIN (all caps), matching River's current API.
No online adaptation is performed by this detector; it only emits drift evidence.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class DriftObservation:
    sample_count: int
    warmed_up: bool
    drift_detected: bool
    p_value: float | None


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
