"""Group-disjoint, label-audited encrypted-flow window dataset loader."""
from __future__ import annotations

import ipaddress
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from services.wire_ml.features import FlowWindow


@dataclass(frozen=True, slots=True)
class FlowTrainingSample:
    group_id: str
    split: str
    dataset_id: str
    target_label: int
    window: FlowWindow


def _parse_window(raw: dict[str, Any]) -> FlowWindow:
    tuple_fields = (
        "packet_size_signed_log",
        "inter_arrival_log_ms",
        "direction",
        "mask",
    )
    prepared = dict(raw)
    for key in tuple_fields:
        prepared[key] = tuple(float(value) for value in prepared[key])
    window = FlowWindow(**prepared)

    lengths = {
        len(window.packet_size_signed_log),
        len(window.inter_arrival_log_ms),
        len(window.direction),
        len(window.mask),
    }
    if len(lengths) != 1:
        raise ValueError("flow sequence channels and mask must have equal lengths")
    if not window.mask or not any(value > 0 for value in window.mask):
        raise ValueError("flow window must contain at least one unmasked packet")
    if any(value not in (0.0, 1.0) for value in window.mask):
        raise ValueError("flow mask values must be 0 or 1")
    if sum(window.mask) != window.packet_count:
        raise ValueError("flow mask count must equal packet_count")

    numeric_values = (
        *window.packet_size_signed_log,
        *window.inter_arrival_log_ms,
        *window.direction,
        window.timestamp_start,
        window.timestamp_end,
        *window.summary_features.values(),
    )
    if any(not math.isfinite(float(value)) for value in numeric_values):
        raise ValueError("flow window features and timestamps must be finite")
    if window.timestamp_end < window.timestamp_start:
        raise ValueError("flow timestamp_end must be >= timestamp_start")
    if any(value not in (-1.0, 0.0, 1.0) for value in window.direction):
        raise ValueError("flow direction values must be -1, 0, or 1")
    if any(value < 0.0 for value in window.inter_arrival_log_ms):
        raise ValueError("flow inter-arrival values must be non-negative")
    for size, interval, direction, mask in zip(
        window.packet_size_signed_log,
        window.inter_arrival_log_ms,
        window.direction,
        window.mask,
    ):
        if mask == 0.0:
            if size != 0.0 or interval != 0.0 or direction != 0.0:
                raise ValueError("padded sequence values must all be zero")
        elif direction == 0.0 or size * direction <= 0.0:
            raise ValueError("packet-size sign must agree with packet direction")
    if window.packet_count < 1 or window.packet_count > len(window.mask):
        raise ValueError("flow packet_count is outside the sequence length")
    if (
        "packet_count" in window.summary_features
        and window.summary_features["packet_count"] != float(window.packet_count)
    ):
        raise ValueError("summary packet_count must match packet_count")
    try:
        ipaddress.ip_address(window.src_ip)
        ipaddress.ip_address(window.dst_ip)
    except ValueError as exc:
        raise ValueError("flow source and destination must be valid IP addresses") from exc
    if window.split not in {None, "train", "validation", "test"}:
        raise ValueError("window split must be train, validation, test, or None")
    return window


def parse_flow_record(raw: dict[str, Any], line_number: int) -> FlowTrainingSample:
    required = {"group_id", "split", "dataset_id", "target_label", "window"}
    missing = required - set(raw)
    if missing:
        raise ValueError(
            f"traffic dataset line {line_number} missing fields: {sorted(missing)}"
        )
    group_id = str(raw["group_id"]).strip()
    dataset_id = str(raw["dataset_id"]).strip()
    split = str(raw["split"])
    target_label = raw["target_label"]
    if not group_id or not dataset_id:
        raise ValueError(
            f"traffic dataset line {line_number}: group_id and dataset_id are required"
        )
    if split not in {"train", "validation", "test"}:
        raise ValueError(f"traffic dataset line {line_number}: invalid split")
    if type(target_label) is not int or target_label not in (0, 1):
        raise ValueError(
            f"traffic dataset line {line_number}: target_label must be integer 0 or 1"
        )
    if not isinstance(raw["window"], dict):
        raise ValueError(f"traffic dataset line {line_number}: window must be an object")

    window = _parse_window(raw["window"])
    if window.group_id is not None and window.group_id != group_id:
        raise ValueError(f"traffic dataset line {line_number}: window group_id mismatch")
    if window.split is not None and window.split != split:
        raise ValueError(f"traffic dataset line {line_number}: window split mismatch")
    if window.target_label is not None and window.target_label != target_label:
        raise ValueError(f"traffic dataset line {line_number}: target label mismatch")
    return FlowTrainingSample(group_id, split, dataset_id, target_label, window)


def validate_group_splits(samples: list[FlowTrainingSample]) -> None:
    groups = {name: set() for name in ("train", "validation", "test")}
    for sample in samples:
        groups[sample.split].add(sample.group_id)
    names = list(groups)
    for index, left in enumerate(names):
        for right in names[index + 1:]:
            overlap = groups[left] & groups[right]
            if overlap:
                raise ValueError(
                    f"session/group leakage between {left} and {right}: "
                    f"{sorted(overlap)[:5]}"
                )
    for split in names:
        if not groups[split]:
            raise ValueError(f"traffic dataset requires a non-empty {split} split")


def group_samples_by_session(
    samples: list[FlowTrainingSample],
) -> list[list[FlowTrainingSample]]:
    """Group windows so GraphSAGE can see all flows in the same session group."""
    grouped: dict[tuple[str, str], list[FlowTrainingSample]] = {}
    for sample in samples:
        grouped.setdefault((sample.split, sample.group_id), []).append(sample)

    result: list[list[FlowTrainingSample]] = []
    for key in sorted(grouped):
        group = grouped[key]
        dataset_ids = {sample.dataset_id for sample in group}
        if len(dataset_ids) != 1:
            raise ValueError(
                f"session group {key[1]!r} contains multiple dataset IDs"
            )
        lengths = {
            len(sample.window.packet_size_signed_log)
            for sample in group
        }
        if len(lengths) != 1:
            raise ValueError(
                f"session group {key[1]!r} contains inconsistent sequence lengths"
            )
        result.append(group)
    return result


def load_flow_jsonl(path: str | Path) -> list[FlowTrainingSample]:
    samples: list[FlowTrainingSample] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"invalid JSON on traffic dataset line {line_number}: {exc.msg}"
                ) from exc
            if not isinstance(raw, dict):
                raise ValueError(f"traffic dataset line {line_number} must be an object")
            samples.append(parse_flow_record(raw, line_number))
    validate_group_splits(samples)
    group_samples_by_session(samples)
    return samples
