import json

import pytest

from services.graph_ml.dataset import load_contract_training_jsonl
from services.graph_ml.extractor import extract_code_graph


def _graph_record(graph, sample_id, group_id, split, label, dataset_id="fixture-contracts"):
    return {
        "sample_id": sample_id,
        "group_id": group_id,
        "split": split,
        "dataset_id": dataset_id,
        "graph_label": label,
        "graph": graph.to_dict(),
    }


def _valid_rows(graph):
    rows = []
    for split in ("train", "validation", "test"):
        for label in (0, 1):
            for group_index in range(2):
                sample_id = f"{split}-{label}-{group_index}"
                group_id = f"group-{split}-{label}-{group_index}"
                rows.append(_graph_record(
                    graph, sample_id, group_id, split, label
                ))
    return rows


def _write_rows(path, rows):
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )


def _fixture_graph():
    pytest.importorskip("tree_sitter_language_pack")
    return extract_code_graph(
        """pragma solidity ^0.8.0;
contract Sample {
    uint256 value;
    function read() public view returns (uint256) {
        return value;
    }
}
""",
        "fixture.sol",
        language="solidity",
    )


def test_contract_graph_loader_accepts_group_disjoint_binary_data(tmp_path):
    graph = _fixture_graph()
    rows = _valid_rows(graph)
    path = tmp_path / "contracts.jsonl"
    _write_rows(path, rows)

    samples = load_contract_training_jsonl(path)
    assert len(samples) == 12
    assert {sample.split for sample in samples} == {"train", "validation", "test"}
    assert {sample.label for sample in samples} == {0, 1}
    assert {sample.dataset_id for sample in samples} == {"fixture-contracts"}


def test_contract_graph_loader_rejects_group_leakage(tmp_path):
    graph = _fixture_graph()
    rows = _valid_rows(graph)
    rows[-1]["group_id"] = rows[0]["group_id"]
    path = tmp_path / "leak.jsonl"
    _write_rows(path, rows)
    with pytest.raises(ValueError, match="group leakage"):
        load_contract_training_jsonl(path)


def test_contract_graph_loader_rejects_boolean_label_and_mixed_datasets(tmp_path):
    graph = _fixture_graph()
    rows = _valid_rows(graph)
    for row in rows:
        if row["graph_label"] == 0:
            row["dataset_id"] = "dataset-a"
        else:
            row["dataset_id"] = "dataset-b"
    path = tmp_path / "mixed.jsonl"
    _write_rows(path, rows)
    with pytest.raises(ValueError, match="exactly one dataset_id"):
        load_contract_training_jsonl(path)

    rows[0]["graph_label"] = True
    for row in rows:
        row["dataset_id"] = "dataset-a"
    _write_rows(path, rows)
    with pytest.raises(ValueError, match="graph_label"):
        load_contract_training_jsonl(path)


@pytest.mark.parametrize("field", ["sample_id", "group_id", "dataset_id"])
@pytest.mark.parametrize("bad_value", [None, 17, "   "])
def test_contract_graph_loader_rejects_non_string_identifiers(tmp_path, field, bad_value):
    graph = _fixture_graph()
    rows = _valid_rows(graph)
    rows[0][field] = bad_value
    path = tmp_path / "bad-identifier.jsonl"
    _write_rows(path, rows)
    with pytest.raises(ValueError, match=field):
        load_contract_training_jsonl(path)


def test_contract_graph_loader_allows_mixed_labels_inside_one_leakage_group(tmp_path):
    graph = _fixture_graph()
    rows = _valid_rows(graph)
    rows.extend([
        _graph_record(graph, "same-project-vulnerable", "same-project", "train", 1),
        _graph_record(graph, "same-project-patched", "same-project", "train", 0),
    ])
    path = tmp_path / "paired-project-versions.jsonl"
    _write_rows(path, rows)

    samples = load_contract_training_jsonl(path)
    paired = [sample for sample in samples if sample.group_id == "same-project"]
    assert {sample.label for sample in paired} == {0, 1}
    assert {sample.split for sample in paired} == {"train"}


def test_contract_graph_loader_rejects_class_supported_by_only_one_group(tmp_path):
    graph = _fixture_graph()
    rows = _valid_rows(graph)
    for row in rows:
        if row["split"] == "train" and row["graph_label"] == 1:
            row["group_id"] = "one-positive-group"
    path = tmp_path / "single-group-class.jsonl"
    _write_rows(path, rows)
    with pytest.raises(ValueError, match="at least two independent groups"):
        load_contract_training_jsonl(path)


def test_contract_graph_loader_rejects_empty_syntax_graph(tmp_path):
    graph = _fixture_graph()
    rows = _valid_rows(graph)
    rows[0]["graph"]["nodes"] = []
    rows[0]["graph"]["edges"] = []
    path = tmp_path / "empty-syntax.jsonl"
    _write_rows(path, rows)
    with pytest.raises(ValueError, match="at least one syntax node"):
        load_contract_training_jsonl(path)
