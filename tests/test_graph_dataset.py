import json

import pytest

from services.graph_ml.dataset import load_training_jsonl
from services.graph_ml.extractor import extract_code_graph


def record(group_id, split, graph):
    return {
        "group_id": group_id,
        "split": split,
        "dataset_id": "synthetic-test-v1",
        "graph": graph.to_dict(),
        "labels": {graph.nodes[0].node_id: 1},
    }


def test_graph_dataset_requires_disjoint_group_splits(tmp_path):
    first = extract_code_graph("x = 1\n", "a.py")
    second = extract_code_graph("x = 2\n", "b.py")
    third = extract_code_graph("x = 3\n", "c.py")
    rows = [
        record("package-a", "train", first),
        record("package-b", "validation", second),
        record("package-c", "test", third),
    ]
    path = tmp_path / "graphs.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    assert len(load_training_jsonl(path)) == 3


def test_graph_dataset_rejects_group_leakage(tmp_path):
    first = extract_code_graph("x = 1\n", "a.py")
    second = extract_code_graph("x = 2\n", "b.py")
    third = extract_code_graph("x = 3\n", "c.py")
    rows = [
        record("same-package", "train", first),
        record("same-package", "validation", second),
        record("third-package", "test", third),
    ]
    path = tmp_path / "leak.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="group leakage"):
        load_training_jsonl(path)
