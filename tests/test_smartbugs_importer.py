import json
import pytest

from eval.import_smartbugs_curated import build_dataset


def test_importer_maps_vulnerable_lines_and_writes_grouped_records(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    root = tmp_path / "smartbugs"
    source_dir = root / "dataset" / "reentrancy"
    source_dir.mkdir(parents=True)
    source = """pragma solidity ^0.8.0;
contract Vault {
    mapping(address => uint) balances;
    function withdraw(uint amount) public {
        (bool ok,) = msg.sender.call{value: amount}("");
        require(ok);
        balances[msg.sender] -= amount;
    }
}
"""
    metadata = []
    for index in range(11):
        name = f"vault_{index}.sol"
        path = source_dir / name
        path.write_text(source.replace("contract Vault", f"contract Vault{index}"), encoding="utf-8")
        metadata.append({
            "name": name, "path": f"dataset/reentrancy/{name}",
            "vulnerabilities": [{"lines": [5], "category": "reentrancy"}],
        })
    (root / "vulnerabilities.json").write_text(json.dumps(metadata), encoding="utf-8")

    output = tmp_path / "out.jsonl"
    report = build_dataset(root, output, seed=3)
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["contracts_imported"] == 11
    assert set(report["split_contract_counts"]) == {"train", "validation", "test"}
    assert all(item["label_semantics"].startswith("weakly_supervised") for item in records)
    assert all(sum(item["labels"].values()) > 0 for item in records)
    group_splits = {}
    for item in records:
        group_splits.setdefault(item["group_id"], set()).add(item["split"])
    assert all(len(splits) == 1 for splits in group_splits.values())


def test_importer_rejects_path_traversal(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    root = tmp_path / "smartbugs"
    root.mkdir()
    (root / "vulnerabilities.json").write_text(json.dumps([{
        "path": "dataset/../../outside.sol",
        "vulnerabilities": [{"lines": [1], "category": "test"}],
    }]), encoding="utf-8")
    with pytest.raises(ValueError, match="escapes"):
        build_dataset(root, tmp_path / "out.jsonl")

def test_imported_jsonl_passes_existing_graph_training_loader(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    from services.graph_ml.dataset import load_training_jsonl

    root = tmp_path / "smartbugs"
    source_dir = root / "dataset" / "reentrancy"
    source_dir.mkdir(parents=True)
    source = """pragma solidity ^0.8.0;
contract Vault {
    function withdraw() public {
        (bool ok,) = msg.sender.call("");
        require(ok);
    }
}
"""
    metadata = []
    for index in range(11):
        name = f"vault_{index}.sol"
        (source_dir / name).write_text(
            source.replace("contract Vault", f"contract Vault{index}"),
            encoding="utf-8",
        )
        metadata.append({
            "path": f"dataset/reentrancy/{name}",
            "vulnerabilities": [{"lines": [4], "category": "reentrancy"}],
        })
    (root / "vulnerabilities.json").write_text(json.dumps(metadata), encoding="utf-8")
    output = tmp_path / "graph.jsonl"
    build_dataset(root, output, seed=42)
    samples = load_training_jsonl(output)
    assert len(samples) == 11
    assert {sample.split for sample in samples} == {"train", "validation", "test"}


def test_node_labels_prefer_statement_nodes_over_deeper_expression_leaves():
    from types import SimpleNamespace
    from services.graph_ml.ir import GraphNode
    from eval.import_smartbugs_curated import _node_labels

    nodes = [
        GraphNode("root", "syntax", "source_file", "sample.sol", 1, 10,
                  attributes={"depth": 0}),
        GraphNode("statement", "syntax", "expression_statement", "sample.sol", 5, 5,
                  attributes={"depth": 4}),
        GraphNode("call", "syntax", "call_expression", "sample.sol", 5, 5,
                  attributes={"depth": 5}),
        GraphNode("identifier", "syntax", "identifier", "sample.sol", 5, 5,
                  attributes={"depth": 6}),
    ]
    labels, unmapped = _node_labels(SimpleNamespace(nodes=nodes), {5})
    assert labels == {"root": 0, "statement": 1, "call": 0, "identifier": 0}
    assert unmapped == []
