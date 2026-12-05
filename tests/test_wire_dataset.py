import json
from dataclasses import replace

import pytest

from services.wire_ml.dataset import (
    FlowTrainingSample,
    group_samples_by_session,
    load_flow_jsonl,
)
from services.wire_ml.features import FlowAnnotation, extract_flow_windows
from services.wire_ml.pcap import PacketObservation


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
    for split, label in (
        ("train", 0),
        ("validation", 1),
        ("test", 0),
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


def test_session_grouping_combines_multiple_flow_windows():
    first_window = sample_window("session-train", "train", 0)
    second_window = replace(
        first_window,
        flow_id="flow-second",
        window_id="window-second",
        src_ip="198.51.100.10",
        dst_ip="203.0.113.10",
    )
    first = FlowTrainingSample(
        "session-train", "train", "wire-test-v1", 0, first_window
    )
    second = FlowTrainingSample(
        "session-train", "train", "wire-test-v1", 1, second_window
    )

    groups = group_samples_by_session([first, second])

    assert len(groups) == 1
    assert len(groups[0]) == 2
    assert {item.window.flow_id for item in groups[0]} == {
        "flow-second",
        first_window.flow_id,
    }


def test_flow_dataset_rejects_non_finite_features(tmp_path):
    window = sample_window("session-finite", "train", 0)
    record = {
        "group_id": "session-finite",
        "split": "train",
        "dataset_id": "wire-test-v1",
        "target_label": 0,
        "window": window.to_dict(),
    }
    record["window"]["summary_features"]["mean_packet_bytes"] = float("nan")
    path = tmp_path / "non-finite.jsonl"
    path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="finite"):
        load_flow_jsonl(path)


def test_flow_dataset_rejects_packet_size_direction_mismatch(tmp_path):
    window = sample_window("session-direction", "train", 0)
    packet_sizes = list(window.packet_size_signed_log)
    packet_sizes[1] = abs(packet_sizes[1])
    corrupted = replace(
        window,
        packet_size_signed_log=tuple(packet_sizes),
    )
    record = {
        "group_id": "session-direction",
        "split": "train",
        "dataset_id": "wire-test-v1",
        "target_label": 0,
        "window": corrupted.to_dict(),
    }
    path = tmp_path / "direction-mismatch.jsonl"
    path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="sign must agree"):
        load_flow_jsonl(path)
