"""Group-disjoint, label-audited encrypted-flow window dataset loader."""
from __future__ import annotations

import json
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
    if window.split not in {None, "train", "validation", "test"}:
        raise ValueError("window split must be train, validation, test, or None")
    return window


def parse_flow_record(raw: dict[str, Any], line_number: int) -> FlowTrainingSample:
    required = {"group_id", "split", "dataset_id", "target_label", "window"}
    missing = required - set(raw)
    if missing:
        raise ValueError(f"traffic dataset line {line_number} missing fields: {sorted(missing)}")
    group_id = str(raw["group_id"]).strip()
    dataset_id = str(raw["dataset_id"]).strip()
    split = str(raw["split"])
    target_label = raw["target_label"]
    if not group_id or not dataset_id:
        raise ValueError(f"traffic dataset line {line_number}: group_id and dataset_id are required")
    if split not in {"train", "validation", "test"}:
        raise ValueError(f"traffic dataset line {line_number}: invalid split")
    if target_label not in (0, 1):
        raise ValueError(f"traffic dataset line {line_number}: target_label must be 0 or 1")
    if not isinstance(raw["window"], dict):
        raise ValueError(f"traffic dataset line {line_number}: window must be an object")

    window = _parse_window(raw["window"])
    if window.group_id is not None and window.group_id != group_id:
        raise ValueError(f"traffic dataset line {line_number}: window group_id mismatch")
    if window.split is not None and window.split != split:
        raise ValueError(f"traffic dataset line {line_number}: window split mismatch")
    if window.target_label is not None and window.target_label != target_label:
        raise ValueError(f"traffic dataset line {line_number}: target label mismatch")
    return FlowTrainingSample(group_id, split, dataset_id, int(target_label), window)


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
    return samples
