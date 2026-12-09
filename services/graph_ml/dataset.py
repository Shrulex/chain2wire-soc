"""Dataset contract for code-graph supervised training.

Each JSONL line is one file graph with repository/package group identity,
a preassigned temporal/group split, and labels keyed to syntax nodes.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from services.graph_ml.ir import CodeGraph


@dataclass(slots=True)
class CodeTrainingSample:
    group_id: str
    split: str
    graph: CodeGraph
    labels: dict[str, int]
    dataset_id: str


def _require_training_text(value: Any, field: str, line_number: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"dataset line {line_number}: {field} must be a non-empty string"
        )
    return value.strip()


def parse_training_record(raw: dict[str, Any], line_number: int) -> CodeTrainingSample:
    required = {"group_id", "split", "graph", "labels", "dataset_id"}
    missing = required - set(raw)
    if missing:
        raise ValueError(f"dataset line {line_number} is missing fields: {sorted(missing)}")

    group_id = _require_training_text(raw["group_id"], "group_id", line_number)
    dataset_id = _require_training_text(raw["dataset_id"], "dataset_id", line_number)
    split = _require_training_text(raw["split"], "split", line_number)
    if split not in {"train", "validation", "test"}:
        raise ValueError(f"dataset line {line_number}: split must be train/validation/test")

    graph_raw = raw["graph"]
    if not isinstance(graph_raw, dict):
        raise ValueError(f"dataset line {line_number}: graph must be an object")
    graph = CodeGraph.from_dict(graph_raw)
    known_ids = {
        node.node_id for node in graph.nodes if node.node_type == "syntax"
    }
    if not known_ids:
        raise ValueError(
            f"dataset line {line_number}: graph must contain at least one syntax node"
        )

    labels_raw = raw["labels"]
    if not isinstance(labels_raw, dict):
        raise ValueError(f"dataset line {line_number}: labels must be an object")
    labels: dict[str, int] = {}
    for node_id, value in labels_raw.items():
        if node_id not in known_ids:
            raise ValueError(
                f"dataset line {line_number}: label refers to unknown/non-syntax node {node_id}"
            )
        if type(value) is not int or value not in (0, 1):
            raise ValueError(
                f"dataset line {line_number}: labels must be integer 0 or 1"
            )
        labels[node_id] = value

    if not labels:
        raise ValueError(f"dataset line {line_number}: at least one syntax-node label is required")
    return CodeTrainingSample(group_id, split, graph, labels, dataset_id)


def load_training_jsonl(path: str | Path) -> list[CodeTrainingSample]:
    samples: list[CodeTrainingSample] = []
    dataset_ids: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"invalid JSON on dataset line {line_number}: {exc.msg}"
                ) from exc
            if not isinstance(raw, dict):
                raise ValueError(f"dataset line {line_number} must be a JSON object")
            sample = parse_training_record(raw, line_number)
            samples.append(sample)
            dataset_ids.add(sample.dataset_id)

    if not samples:
        raise ValueError("graph localization dataset contains no samples")
    if len(dataset_ids) != 1:
        raise ValueError(
            "one graph localization dataset file must contain exactly one dataset_id"
        )
    validate_group_splits(samples)
    return samples


def validate_group_splits(samples: list[CodeTrainingSample]) -> None:
    groups_by_split: dict[str, set[str]] = {
        "train": set(), "validation": set(), "test": set()
    }
    for sample in samples:
        groups_by_split[sample.split].add(sample.group_id)

    splits = list(groups_by_split)
    for index, left in enumerate(splits):
        for right in splits[index + 1:]:
            overlap = groups_by_split[left] & groups_by_split[right]
            if overlap:
                raise ValueError(
                    f"group leakage between {left} and {right}: {sorted(overlap)[:5]}"
                )
    for required_split in ("train", "validation", "test"):
        if not groups_by_split[required_split]:
            raise ValueError(f"dataset requires a non-empty {required_split} split")


@dataclass(slots=True)
class ContractTrainingSample:
    """One graph-level contract/property assessment."""

    sample_id: str
    group_id: str
    split: str
    graph: CodeGraph
    label: int
    dataset_id: str


def _require_contract_text(value: Any, field: str, line_number: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"contract dataset line {line_number}: {field} must be a non-empty string"
        )
    return value.strip()


def parse_contract_training_record(
    raw: dict[str, Any], line_number: int
) -> ContractTrainingSample:
    required = {"sample_id", "group_id", "split", "graph", "graph_label", "dataset_id"}
    missing = required - set(raw)
    if missing:
        raise ValueError(
            f"contract dataset line {line_number} is missing fields: {sorted(missing)}"
        )

    sample_id = _require_contract_text(raw["sample_id"], "sample_id", line_number)
    group_id = _require_contract_text(raw["group_id"], "group_id", line_number)
    dataset_id = _require_contract_text(raw["dataset_id"], "dataset_id", line_number)
    split = _require_contract_text(raw["split"], "split", line_number)
    label = raw["graph_label"]
    if split not in {"train", "validation", "test"}:
        raise ValueError(
            f"contract dataset line {line_number}: split must be train/validation/test"
        )
    if type(label) is not int or label not in (0, 1):
        raise ValueError(
            f"contract dataset line {line_number}: graph_label must be integer 0 or 1"
        )
    graph_raw = raw["graph"]
    if not isinstance(graph_raw, dict):
        raise ValueError(f"contract dataset line {line_number}: graph must be an object")
    graph = CodeGraph.from_dict(graph_raw)
    if not any(node.node_type == "syntax" for node in graph.nodes):
        raise ValueError(
            f"contract dataset line {line_number}: graph must contain at least one syntax node"
        )
    return ContractTrainingSample(
        sample_id=sample_id,
        group_id=group_id,
        split=split,
        graph=graph,
        label=label,
        dataset_id=dataset_id,
    )


def load_contract_training_jsonl(path: str | Path) -> list[ContractTrainingSample]:
    """Load graph-level labels and enforce unique IDs, consistent groups, and split isolation."""
    samples: list[ContractTrainingSample] = []
    seen_sample_ids: set[str] = set()
    dataset_ids: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"invalid JSON on contract dataset line {line_number}: {exc.msg}"
                ) from exc
            if not isinstance(raw, dict):
                raise ValueError(
                    f"contract dataset line {line_number} must be a JSON object"
                )
            sample = parse_contract_training_record(raw, line_number)
            if sample.sample_id in seen_sample_ids:
                raise ValueError(f"duplicate contract sample_id: {sample.sample_id}")
            seen_sample_ids.add(sample.sample_id)
            dataset_ids.add(sample.dataset_id)
            samples.append(sample)

    if not samples:
        raise ValueError("contract training dataset contains no samples")
    if len(dataset_ids) != 1:
        raise ValueError("one contract training file must contain exactly one dataset_id")

    group_labels_by_split: dict[str, dict[str, set[int]]] = {
        "train": {}, "validation": {}, "test": {}
    }
    for sample in samples:
        labels = group_labels_by_split[sample.split].setdefault(sample.group_id, set())
        labels.add(sample.label)

    groups_by_split = {
        split: set(groups) for split, groups in group_labels_by_split.items()
    }
    for left, right in (
        ("train", "validation"), ("train", "test"), ("validation", "test")
    ):
        overlap = groups_by_split[left] & groups_by_split[right]
        if overlap:
            raise ValueError(
                f"group leakage between {left} and {right}: {sorted(overlap)[:5]}"
            )

    for split in ("train", "validation", "test"):
        group_labels = group_labels_by_split[split]
        if not group_labels:
            raise ValueError(f"contract dataset requires a non-empty {split} split")
        groups_per_class = {
            label: {
                group_id
                for group_id, labels in group_labels.items()
                if label in labels
            }
            for label in (0, 1)
        }
        underrepresented = {
            label: len(group_ids)
            for label, group_ids in groups_per_class.items()
            if len(group_ids) < 2
        }
        if underrepresented:
            raise ValueError(
                f"contract dataset {split} split must represent each class in at "
                "least two independent groups; group counts="
                f"{underrepresented}"
            )
    return samples
