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


def test_contract_graph_loader_accepts_group_disjoint_binary_data(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    graph = extract_code_graph(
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
    rows = []
    for label in (0, 1):
        for index in range(10):
            split = "train" if index < 7 else ("validation" if index == 7 else "test")
            sample_id = f"{label}-{index}"
            rows.append(_graph_record(
                graph, sample_id, f"group-{label}-{index}", split, label
            ))
    path = tmp_path / "contracts.jsonl"
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )

    samples = load_contract_training_jsonl(path)
    assert len(samples) == 20
    assert {sample.split for sample in samples} == {"train", "validation", "test"}
    assert {sample.label for sample in samples} == {0, 1}
    assert {sample.dataset_id for sample in samples} == {"fixture-contracts"}


def test_contract_graph_loader_rejects_group_leakage(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    graph = extract_code_graph(
        "pragma solidity ^0.8.0; contract Sample { function f() public {} }",
        "fixture.sol",
        language="solidity",
    )
    rows = []
    for label in (0, 1):
        for index in range(10):
            split = "train" if index < 7 else ("validation" if index == 7 else "test")
            rows.append(_graph_record(
                graph, f"{label}-{index}", f"group-{label}-{index}", split, label
            ))
    rows[-1]["group_id"] = rows[0]["group_id"]
    path = tmp_path / "leak.jsonl"
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="group leakage"):
        load_contract_training_jsonl(path)


def test_contract_graph_loader_rejects_boolean_label_and_mixed_datasets(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    graph = extract_code_graph(
        "pragma solidity ^0.8.0; contract Sample { function f() public {} }",
        "fixture.sol",
        language="solidity",
    )
    rows = []
    for label in (0, 1):
        for index in range(10):
            split = "train" if index < 7 else ("validation" if index == 7 else "test")
            dataset = "dataset-a" if label == 0 else "dataset-b"
            rows.append(_graph_record(
                graph, f"{label}-{index}", f"group-{label}-{index}", split, label,
                dataset_id=dataset,
            ))
    path = tmp_path / "mixed.jsonl"
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="exactly one dataset_id"):
        load_contract_training_jsonl(path)

    rows[0]["graph_label"] = True
    rows = [dict(row, dataset_id="dataset-a") for row in rows]
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="graph_label"):
        load_contract_training_jsonl(path)
