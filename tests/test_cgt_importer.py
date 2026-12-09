import csv
import json

import pytest

from eval.import_cgt_ethor_reentrancy import DATASET_ID, build_dataset
from services.graph_ml.dataset import load_contract_training_jsonl


def _write_cgt_fixture(root, *, include_conflict=False):
    source_dir = root / "source"
    source_dir.mkdir(parents=True)
    header = [
        "dataset", "id", "property", "property_holds", "chain", "addr",
        "contractname", "fp_sol", "fp_sol2", "fp_bytecode", "fp_runtime",
        "swc", "dasp",
    ]
    rows = []
    source = """pragma solidity ^0.8.0;
contract Vault {
    uint256 private balance;
    function withdraw(uint256 amount) public {
        require(amount <= balance);
        balance -= amount;
    }
}
"""
    for index in range(20):
        fp_sol = f"{index + 1:032x}"
        fp_sol2 = f"{index + 1001:032x}"
        code = source.replace("contract Vault", f"contract Vault{index}")
        (source_dir / f"{fp_sol}.sol").write_text(code, encoding="utf-8")
        rows.append({
            "dataset": "eThor",
            "id": f"fixture-{index}",
            "property": "reentrancy",
            "property_holds": "t" if index < 10 else "f",
            "chain": "main",
            "addr": "",
            "contractname": f"Vault{index}",
            "fp_sol": fp_sol,
            "fp_sol2": fp_sol2,
            "fp_bytecode": "",
            "fp_runtime": "",
            "swc": "107",
            "dasp": "1",
        })
    if include_conflict:
        conflict = dict(rows[0])
        conflict["id"] = "duplicate-conflicting-label"
        conflict["property_holds"] = "f"
        rows.append(conflict)
    with (root / "consolidated.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header, delimiter=";", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def test_cgt_importer_builds_stratified_group_disjoint_contract_graphs(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    source_root = tmp_path / "cgt"
    source_root.mkdir()
    _write_cgt_fixture(source_root)
    output = tmp_path / "cgt.jsonl"

    report = build_dataset(source_root, output, seed=42)
    samples = load_contract_training_jsonl(output)

    assert report["dataset_id"] == DATASET_ID
    assert report["samples_imported"] == 20
    assert report["conflicting_groups"] == 0
    assert report["license_verified"] is False
    assert report["labels_verified"] is False
    assert len(samples) == 20
    assert {sample.split for sample in samples} == {"train", "validation", "test"}
    assert {sample.label for sample in samples} == {0, 1}
    assert all(sample.dataset_id == DATASET_ID for sample in samples)

    groups_by_split = {}
    for sample in samples:
        groups_by_split.setdefault(sample.group_id, set()).add(sample.split)
    assert all(len(split_names) == 1 for split_names in groups_by_split.values())

    split_counts = report["split_counts"]
    for split in ("train", "validation", "test"):
        assert split_counts[split]["positive"] > 0
        assert split_counts[split]["negative"] > 0


def test_cgt_importer_rejects_conflicting_labels_for_same_normalized_source(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    source_root = tmp_path / "cgt"
    source_root.mkdir()
    _write_cgt_fixture(source_root, include_conflict=True)
    report = build_dataset(source_root, tmp_path / "cgt.jsonl", seed=42)
    assert report["conflicting_groups"] == 1
    assert report["skipped_count"] == 1
