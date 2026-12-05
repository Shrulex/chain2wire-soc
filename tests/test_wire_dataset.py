import json

import pytest

from services.wire_ml.dataset import load_flow_jsonl
from services.wire_ml.features import extract_flow_windows
from services.wire_ml.pcap import PacketObservation
from services.wire_ml.features import FlowAnnotation


def sample_window(group_id, split, target):
    packets = [
        PacketObservation(1.0, "192.0.2.1", 51000, "198.51.100.2", 443, "tcp", 100),
        PacketObservation(1.1, "198.51.100.2", 443, "192.0.2.1", 51000, "tcp", 140),
    ]
    key = "tcp|192.0.2.1:51000|198.51.100.2:443"
    annotation = FlowAnnotation(
        source_label="preserved-original-label",
        dataset_id="wire-test-v1",
        group_id=group_id,
        split=split,
        target_label=target,
    )
    return extract_flow_windows(
        packets, f"capture-{group_id}", f"scenario-{group_id}",
        annotations={key: annotation},
    )[0]


def test_flow_dataset_loads_explicit_labels_and_disjoint_groups(tmp_path):
    rows = []
    for group, split, label in (
        ("session-a", "train", 0),
        ("session-b", "validation", 1),
        ("session-c", "test", 0),
    ):
        window = sample_window(group, split, label)
        rows.append({
            "group_id": group,
            "split": split,
            "dataset_id": "wire-test-v1",
            "target_label": label,
            "window": window.to_dict(),
        })
    path = tmp_path / "flows.jsonl"
    path.write_text("\n".join(json.dumps(item) for item in rows), encoding="utf-8")

    samples = load_flow_jsonl(path)

    assert len(samples) == 3
    assert samples[1].target_label == 1
    assert samples[0].window.source_label == "preserved-original-label"


def test_flow_dataset_rejects_session_group_leakage(tmp_path):
    rows = []
    for split, label, capture in (
        ("train", 0, "capture-a"),
        ("validation", 1, "capture-b"),
        ("test", 0, "capture-c"),
    ):
        window = sample_window("same-session", split, label)
        rows.append({
            "group_id": "same-session",
            "split": split,
            "dataset_id": "wire-test-v1",
            "target_label": label,
            "window": window.to_dict(),
        })
    path = tmp_path / "leak.jsonl"
    path.write_text("\n".join(json.dumps(item) for item in rows), encoding="utf-8")

    with pytest.raises(ValueError, match="leakage"):
        load_flow_jsonl(path)


def test_flow_dataset_rejects_missing_or_invalid_target_labels(tmp_path):
    window = sample_window("session-x", "train", 0)
    record = {
        "group_id": "session-x",
        "split": "train",
        "dataset_id": "wire-test-v1",
        "target_label": 2,
        "window": window.to_dict(),
    }
    path = tmp_path / "invalid.jsonl"
    path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="target_label"):
        load_flow_jsonl(path)
