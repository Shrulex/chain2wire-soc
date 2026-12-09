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


@pytest.mark.parametrize("field", ["group_id", "dataset_id", "split"])
@pytest.mark.parametrize("bad_value", [None, 17, "   "])
def test_graph_dataset_rejects_non_string_identifiers(tmp_path, field, bad_value):
    graph = extract_code_graph("x = 1\\n", "a.py")
    rows = [
        record("package-a", "train", graph),
        record("package-b", "validation", extract_code_graph("x = 2\\n", "b.py")),
        record("package-c", "test", extract_code_graph("x = 3\\n", "c.py")),
    ]
    rows[0][field] = bad_value
    path = tmp_path / "bad-identifier.jsonl"
    path.write_text(
        "\\n".join(json.dumps(row) for row in rows) + "\\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=field):
        load_training_jsonl(path)


def test_graph_dataset_rejects_boolean_node_labels(tmp_path):
    graph = extract_code_graph("x = 1\\n", "a.py")
    rows = [
        record("package-a", "train", graph),
        record("package-b", "validation", extract_code_graph("x = 2\\n", "b.py")),
        record("package-c", "test", extract_code_graph("x = 3\\n", "c.py")),
    ]
    node_id = next(iter(rows[0]["labels"]))
    rows[0]["labels"][node_id] = True
    path = tmp_path / "boolean-label.jsonl"
    path.write_text(
        "\\n".join(json.dumps(row) for row in rows) + "\\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="integer 0 or 1"):
        load_training_jsonl(path)


def test_graph_dataset_rejects_non_object_and_empty_syntax_graphs(tmp_path):
    graph = extract_code_graph("x = 1\\n", "a.py")
    rows = [
        record("package-a", "train", graph),
        record("package-b", "validation", extract_code_graph("x = 2\\n", "b.py")),
        record("package-c", "test", extract_code_graph("x = 3\\n", "c.py")),
    ]
    rows[0]["graph"] = []
    path = tmp_path / "non-object-graph.jsonl"
    path.write_text(
        "\\n".join(json.dumps(row) for row in rows) + "\\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="graph must be an object"):
        load_training_jsonl(path)

    rows[0]["graph"] = graph.to_dict()
    rows[0]["graph"]["nodes"] = []
    rows[0]["graph"]["edges"] = []
    path.write_text(
        "\\n".join(json.dumps(row) for row in rows) + "\\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="at least one syntax node"):
        load_training_jsonl(path)


def test_graph_dataset_rejects_mixed_dataset_ids(tmp_path):
    rows = [
        record("package-a", "train", extract_code_graph("x = 1\\n", "a.py")),
        record("package-b", "validation", extract_code_graph("x = 2\\n", "b.py")),
        record("package-c", "test", extract_code_graph("x = 3\\n", "c.py")),
    ]
    rows[2]["dataset_id"] = "different-dataset-v1"
    path = tmp_path / "mixed-datasets.jsonl"
    path.write_text(
        "\\n".join(json.dumps(row) for row in rows) + "\\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="exactly one dataset_id"):
        load_training_jsonl(path)


def test_graph_dataset_rejects_empty_file(tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="contains no samples"):
        load_training_jsonl(path)

