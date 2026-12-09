import json
import pytest

from eval.import_smartbugs_curated import build_dataset, _spdx_license_metadata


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
// SPDX-License-Identifier: MIT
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
    assert all(item["source_metadata"]["spdx_license_expressions"] == ["MIT"] for item in records)
    assert all(item["source_metadata"]["license_verified"] is False for item in records)
    assert report["source_license_review"]["license_verified"] is False
    assert report["source_license_review"]["per_file_spdx_expression_counts"] == {"MIT": 11}
    group_splits = {};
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

def test_spdx_extraction_reports_missing_single_and_multiple_expressions():
    assert _spdx_license_metadata("pragma solidity ^0.8.0;") == (
        [],
        "not_declared",
        0,
    )
    assert _spdx_license_metadata("// SPDX-License-Identifier: MIT\\n") == (
        ["MIT"],
        "single_expression",
        1,
    )
    expressions, status, count = _spdx_license_metadata(
        "// SPDX-License-Identifier: MIT\\n"
        "// SPDX-License-Identifier: GPL-3.0\\n"
    )
    assert expressions == ["GPL-3.0", "MIT"]
    assert status == "multiple_expressions_review_required"
    assert count == 2


def test_importer_writes_per_file_spdx_ledger_without_approving_licenses(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    root = tmp_path / "smartbugs"
    source_dir = root / "dataset" / "reentrancy"
    source_dir.mkdir(parents=True)
    source_template = """pragma solidity ^0.8.0;
contract Vault{index} {{
    function withdraw() public {{
        (bool ok,) = msg.sender.call(\"\");
        require(ok);
    }}
}}
"""
    metadata = []
    for index in range(11):
        content = source_template.format(index=index)
        if index == 1:
            content += "\\n// SPDX-License-Identifier: MIT\\n// SPDX-License-Identifier: GPL-3.0\\n"
        elif index != 0:
            content += "\\n// SPDX-License-Identifier: MIT\\n"
        name = f"vault_{index}.sol"
        (source_dir / name).write_text(content, encoding="utf-8")
        metadata.append({
            "path": f"dataset/reentrancy/{name}",
            "vulnerabilities": [{"lines": [4], "category": "reentrancy"}],
        })
    (root / "vulnerabilities.json").write_text(json.dumps(metadata), encoding="utf-8")
    output = tmp_path / "spdx.jsonl"

    report = build_dataset(root, output, seed=42)
    records = [
        json.loads(line)
        for line in output.read_text(encoding="utf-8").splitlines()
    ]
    ledger = report["source_license_review"]

    assert report["contracts_imported"] == 11
    assert ledger["status"] == "UNREVIEWED"
    assert ledger["license_verified"] is False
    assert ledger["per_file_spdx_declaration_status_counts"] == {
        "multiple_expressions_review_required": 1,
        "not_declared": 1,
        "single_expression": 9,
    }
    assert ledger["per_file_spdx_expression_counts"] == {
        "GPL-3.0": 1,
        "MIT": 10,
    }
    assert len(ledger["files_without_spdx_declaration"]) == 1
    assert len(ledger["files_with_multiple_spdx_expressions"]) == 1
    assert all(
        record["source_metadata"]["license_verified"] is False
        and record["source_metadata"]["license_review_status"] == "UNREVIEWED"
        for record in records
    )
\n