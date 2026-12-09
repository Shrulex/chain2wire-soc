"""Synthetic-only M7-E3 encrypted-flow distribution-drift experiment.

The generator creates payload-free flow summary statistics with a known abrupt
distribution change. It does not create attack labels and does not treat drift
as evidence of malicious activity. For real traffic, reviewers must first
approve source terms, label semantics, grouping and a chronological split.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any, Callable

from services.wire_ml.drift import (
    FLOW_DRIFT_FEATURES,
    EncryptedFlowDriftMonitor,
)


def generate_synthetic_flow_stream(
    *,
    baseline_windows: int = 400,
    shifted_windows: int = 400,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Generate a deterministic baseline followed by an abrupt feature shift."""
    if baseline_windows < 1 or shifted_windows < 1:
        raise ValueError("baseline_windows and shifted_windows must both be positive")
    rng = random.Random(seed)
    records: list[dict[str, Any]] = []

    for index in range(baseline_windows + shifted_windows):
        shifted = index >= baseline_windows
        if shifted:
            parameters = {
                "mean_packet_bytes": (1120.0, 48.0),
                "p95_iat_ms": (13.0, 2.5),
                "source_destination_byte_ratio": (2.6, 0.28),
                "packets_per_second": (28.0, 4.0),
            }
            phase = "shifted_distribution"
        else:
            parameters = {
                "mean_packet_bytes": (680.0, 36.0),
                "p95_iat_ms": (44.0, 5.5),
                "source_destination_byte_ratio": (0.82, 0.09),
                "packets_per_second": (7.5, 1.2),
            }
            phase = "baseline"

        features = {
            name: round(max(0.001, rng.gauss(mean, deviation)), 6)
            for name, (mean, deviation) in parameters.items()
        }
        records.append({
            "window_id": f"synthetic-flow-window-{index:06d}",
            "sequence_index": index,
            "timestamp_seconds": float(index),
            "phase": phase,
            "features": features,
        })
    return records


def _hash_stream(records: list[dict[str, Any]]) -> str:
    digest = hashlib.sha256()
    for record in records:
        digest.update(
            (json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
        )
    return digest.hexdigest()


def evaluate_synthetic_drift_stream(
    records: list[dict[str, Any]],
    *,
    change_point_index: int,
    family_alpha: float = 0.01,
    window_size: int = 100,
    stat_size: int = 30,
    seed: int = 42,
    detector_factory: Callable[[str, float, int, int, int], Any] | None = None,
) -> dict[str, Any]:
    """Run independent per-feature KSWIN detectors and report change-point diagnostics."""
    if not records:
        raise ValueError("records must not be empty")
    if not 0 < change_point_index < len(records):
        raise ValueError("change_point_index must lie inside the stream")
    required_features = set(FLOW_DRIFT_FEATURES)
    seen_window_ids: set[str] = set()
    previous_timestamp = -1.0
    for expected_index, record in enumerate(records):
        if record.get("sequence_index") != expected_index:
            raise ValueError("stream sequence_index values must be contiguous and start at zero")
        if "target_label" in record or "attack_label" in record:
            raise ValueError("distribution-drift stream must not contain attack or target labels")
        window_id = record.get("window_id")
        if not isinstance(window_id, str) or not window_id.strip():
            raise ValueError(f"stream record {expected_index} requires a non-empty window_id")
        if window_id in seen_window_ids:
            raise ValueError(f"duplicate window_id: {window_id}")
        seen_window_ids.add(window_id)
        try:
            timestamp = float(record.get("timestamp_seconds", float("nan")))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"stream record {expected_index} timestamp must be numeric") from exc
        if not math.isfinite(timestamp) or timestamp < 0 or timestamp < previous_timestamp:
            raise ValueError("stream timestamps must be finite, non-negative, and chronological")
        previous_timestamp = timestamp
        if not isinstance(record.get("features"), dict):
            raise ValueError(f"stream record {expected_index} must contain a features object")
        missing = sorted(required_features - set(record["features"]))
        if missing:
            raise ValueError(f"stream record {expected_index} is missing features: {missing}")
        expected_phase = "baseline" if expected_index < change_point_index else "shifted_distribution"
        if record.get("phase") != expected_phase:
            raise ValueError(f"stream record {expected_index} phase does not match the declared change point")

    monitor = EncryptedFlowDriftMonitor(
        feature_names=FLOW_DRIFT_FEATURES,
        family_alpha=family_alpha,
        window_size=window_size,
        stat_size=stat_size,
        seed=seed,
        detector_factory=detector_factory,
    )
    feature_state = {
        name: {
            "first_detection_index": None,
            "first_detection_p_value": None,
            "first_detection_before_change": None,
            "first_detection_after_change": None,
            "detection_count_before_change": 0,
            "detection_count_after_change": 0,
        }
        for name in FLOW_DRIFT_FEATURES
    }
    first_any_detection_index = None

    for record in records:
        index = record["sequence_index"]
        signal = monitor.update(
            record["features"],
            window_id=record["window_id"],
            timestamp=record["timestamp_seconds"],
        )
        if signal.drift_features and first_any_detection_index is None:
            first_any_detection_index = index

        for feature_name, observation in signal.observations.items():
            if not observation.drift_detected:
                continue
            state = feature_state[feature_name]
            if state["first_detection_index"] is None:
                state["first_detection_index"] = index
                state["first_detection_p_value"] = observation.p_value
            if index < change_point_index:
                state["detection_count_before_change"] += 1
                if state["first_detection_before_change"] is None:
                    state["first_detection_before_change"] = index
            else:
                state["detection_count_after_change"] += 1
                if state["first_detection_after_change"] is None:
                    state["first_detection_after_change"] = index

    for state in feature_state.values():
        first_after = state["first_detection_after_change"]
        state["detection_delay_windows"] = (
            first_after - change_point_index if first_after is not None else None
        )
        state["false_alarm_before_change"] = (
            state["first_detection_before_change"] is not None
        )
        state["detected_after_change"] = first_after is not None

    any_first_after = [
        state["first_detection_after_change"]
        for state in feature_state.values()
        if state["first_detection_after_change"] is not None
    ]
    any_detection_delay = (
        min(any_first_after) - change_point_index if any_first_after else None
    )

    return {
        "experiment_id": "m7-e3-synthetic-encrypted-flow-drift-v1",
        "task": "distribution_shift_detection_only",
        "status": "SYNTHETIC_MECHANISM_SMOKE_TEST",
        "dataset": {
            "dataset_id": "chain2wire-synthetic-flow-drift-v1",
            "synthetic": True,
            "window_count": len(records),
            "baseline_windows": change_point_index,
            "shifted_windows": len(records) - change_point_index,
            "change_point_index": change_point_index,
            "stream_sha256": _hash_stream(records),
            "feature_names": list(FLOW_DRIFT_FEATURES),
            "payload_bytes_used": False,
            "attack_labels_present": False,
        },
        "detector": {
            "name": "River KSWIN",
            "family_alpha": family_alpha,
            "per_feature_alpha_bonferroni": monitor.per_feature_alpha,
            "window_size": window_size,
            "stat_size": stat_size,
            "seed": seed,
            "online_model_adaptation": False,
        },
        "results": {
            "per_feature": feature_state,
            "first_any_detection_index": first_any_detection_index,
            "first_any_detection_delay_windows": any_detection_delay,
            "any_false_alarm_before_change": any(
                state["false_alarm_before_change"] for state in feature_state.values()
            ),
        },
        "interpretation": [
            "A drift signal indicates a feature-distribution change only; it is not a malicious-activity verdict.",
            "This controlled synthetic result does not establish real-network detection accuracy or false-positive rates.",
            "CESNET-QUIC22 service labels are not malicious-exfiltration ground truth.",
            "Public traffic evaluation remains blocked until per-source licence, label semantics, and chronological session-group split are reviewed.",
        ],
    }


def run_synthetic_experiment(
    *,
    baseline_windows: int = 400,
    shifted_windows: int = 400,
    family_alpha: float = 0.01,
    window_size: int = 100,
    stat_size: int = 30,
    seed: int = 42,
    detector_factory: Callable[[str, float, int, int, int], Any] | None = None,
) -> dict[str, Any]:
    records = generate_synthetic_flow_stream(
        baseline_windows=baseline_windows,
        shifted_windows=shifted_windows,
        seed=seed,
    )
    return evaluate_synthetic_drift_stream(
        records,
        change_point_index=baseline_windows,
        family_alpha=family_alpha,
        window_size=window_size,
        stat_size=stat_size,
        seed=seed,
        detector_factory=detector_factory,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a synthetic-only encrypted-flow distribution-drift experiment."
    )
    parser.add_argument("--baseline-windows", type=int, default=400)
    parser.add_argument("--shifted-windows", type=int, default=400)
    parser.add_argument("--family-alpha", type=float, default=0.01)
    parser.add_argument("--window-size", type=int, default=100)
    parser.add_argument("--stat-size", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output",
        default="artifacts/drift/m7_e3_synthetic_drift.json",
    )
    args = parser.parse_args()

    result = run_synthetic_experiment(
        baseline_windows=args.baseline_windows,
        shifted_windows=args.shifted_windows,
        family_alpha=args.family_alpha,
        window_size=args.window_size,
        stat_size=args.stat_size,
        seed=args.seed,
    )
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
