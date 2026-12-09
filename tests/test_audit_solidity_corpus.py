import json

import pytest

from eval.audit_solidity_corpus import build_inventory, write_inventory


def _write_solidity(path, label, marker, spdx="GPL-3.0"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"// SPDX-License-Identifier: {spdx}\npragma solidity ^0.8.0;\n// {marker}\ncontract Fixture {{}}\n",
        encoding="utf-8",
    )


def _make_fixture(root):
    for label, suffix in ((1, "ree"), (0, "safe")):
        for index in range(6):
            name = f"Scenario{index}_{suffix}1.sol"
            # Identical scenario paths across compiler folders are one group.
            _write_solidity(root / "0_8" / "single-function" / name, label, f"{label}-{index}-0.8")
            _write_solidity(root / "0_5" / "single-function" / name, label, f"{label}-{index}-0.5")
    # A filename suffix, not its category folder, supplies the binary target.
    _write_solidity(
        root / "0_8" / "safe-by-design" / "ProtectedReentry_ree1.sol",
        1,
        "positive-example-under-safe-by-design-category",
    )


def test_inventory_groups_compiler_variants_and_extracts_spdx(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    records, summary, assignments = build_inventory(
        root,
        dataset_id="fixture-reentrancy",
        seed=42,
    )

    scenario = [
        row for row in records
        if row["source_file"].endswith("Scenario0_ree1.sol")
    ]
    assert len(scenario) == 2
    assert scenario[0]["group_id"] == scenario[1]["group_id"]
    assert scenario[0]["split"] == scenario[1]["split"]
    assert scenario[0]["spdx_license"] == "GPL-3.0"
    for row in scenario:
        source_path = root / row["source_file"]
        assert row["source_size_bytes"] == source_path.stat().st_size
    assert summary["source_bytes_total"] == sum(row["source_size_bytes"] for row in records)
    assert summary["license_verified"] is False
    assert summary["labels_verified"] is False
    assert summary["multi_version_group_count"] == 12
    assert len(assignments) == 13


def test_filename_suffix_overrides_category_name(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    records, _, _ = build_inventory(root, dataset_id="fixture-reentrancy")
    positive = next(row for row in records if row["source_file"].endswith("ProtectedReentry_ree1.sol"))
    assert positive["category"] == "safe-by-design"
    assert positive["label"] == 1


def test_split_manifest_is_deterministic_and_group_disjoint(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    records_a, summary_a, assignments_a = build_inventory(
        root, dataset_id="fixture-reentrancy", seed=17
    )
    records_b, summary_b, assignments_b = build_inventory(
        root, dataset_id="fixture-reentrancy", seed=17
    )
    assert assignments_a == assignments_b
    assert summary_a["independent_groups_by_split_and_label"] == summary_b["independent_groups_by_split_and_label"]
    for group_id, split in assignments_a.items():
        rows = [row for row in records_a if row["group_id"] == group_id]
        assert {row["split"] for row in rows} == {split}


def test_inventory_writes_hash_bound_outputs_and_candidate_only_status(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    records, summary, assignments = build_inventory(root, dataset_id="fixture-reentrancy")
    output_paths = write_inventory(records, summary, assignments, tmp_path / "out")
    inventory_rows = [
        json.loads(line)
        for line in (tmp_path / "out" / "source_inventory.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    split_manifest = json.loads((tmp_path / "out" / "group_split_manifest.json").read_text(encoding="utf-8"))
    audit_summary = json.loads((tmp_path / "out" / "audit_summary.json").read_text(encoding="utf-8"))
    assert len(inventory_rows) == len(records)
    assert split_manifest["license_verified"] is False
    assert split_manifest["labels_verified"] is False
    assert len(audit_summary["source_inventory_sha256"]) == 64
    assert set(output_paths) == {"inventory", "auxiliary_inventory", "split_manifest", "summary"}


def test_inventory_records_unlabelled_sources_as_auxiliary(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    _write_solidity(root / "0_8" / "single-function" / "Unknown.sol", 0, "unknown")

    records, summary, _ = build_inventory(root, dataset_id="fixture-reentrancy")
    assert not any(row["source_file"].endswith("Unknown.sol") for row in records)
    auxiliary = next(row for row in summary["auxiliary_sources"] if row["source_file"].endswith("Unknown.sol"))
    assert auxiliary["record_role"] == "unlabelled_auxiliary_source"
    assert "label" not in auxiliary


def test_inventory_rejects_exact_duplicate_sources_with_conflicting_labels(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    duplicate = root / "0_8" / "cross-function" / "Cloned_safe1.sol"
    duplicate.parent.mkdir(parents=True, exist_ok=True)
    source = (root / "0_8" / "single-function" / "Scenario0_ree1.sol").read_text(encoding="utf-8")
    duplicate.write_text(source, encoding="utf-8")
    with pytest.raises(ValueError, match="conflicting filename labels"):
        build_inventory(root, dataset_id="fixture-reentrancy")


def test_inventory_rejects_insufficient_independent_groups(tmp_path):
    root = tmp_path / "dataset"
    for index in range(5):
        _write_solidity(root / "0_8" / "single-function" / f"Only{index}_ree1.sol", 1, f"positive-{index}")
    for index in range(6):
        _write_solidity(root / "0_8" / "single-function" / f"Safe{index}_safe1.sol", 0, f"negative-{index}")
    with pytest.raises(ValueError, match="independent groups"):
        build_inventory(root, dataset_id="insufficient-reentrancy", minimum_groups_per_class_per_split=2)


def test_inventory_can_filter_to_one_compiler_version(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    records, summary, assignments = build_inventory(
        root, dataset_id="fixture-reentrancy", compiler_version="0.8"
    )
    assert len(records) == 13
    assert set(summary["compiler_versions"]) == {"0_8"}
    assert len(assignments) == 13


def test_inventory_resolves_local_imports_and_records_auxiliary_license(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    source_path = root / "0_8" / "single-function" / "Scenario0_ree1.sol"
    source = source_path.read_text(encoding="utf-8")
    source = source.replace(
        "pragma solidity ^0.8.0;\n",
        "pragma solidity ^0.8.0;\n"
        'import "./Shared.sol";\n'
        'import "@openzeppelin/contracts/access/Ownable.sol";\n'
        '// import "./CommentOnly.sol";\n',
    )
    source_path.write_text(source, encoding="utf-8")
    helper_path = root / "0_8" / "single-function" / "Shared.sol"
    helper_path.write_text(
        "// SPDX-License-Identifier: MIT\n"
        "pragma solidity ^0.8.0;\n"
        "library Shared {}\n",
        encoding="utf-8",
    )

    records, summary, _ = build_inventory(root, dataset_id="fixture-imports")
    sample = next(
        row for row in records
        if row["source_file"].startswith("0_8/")
        and row["source_file"].endswith("Scenario0_ree1.sol")
    )

    assert sample["import_specifiers"] == [
        "./Shared.sol",
        "@openzeppelin/contracts/access/Ownable.sol",
    ]
    local = next(ref for ref in sample["import_references"] if ref["specifier"] == "./Shared.sol")
    assert local["resolution_status"] == "RESOLVED_LOCAL_SOURCE"
    assert local["resolved_source_file"] == "0_8/single-function/Shared.sol"
    assert local["resolved_spdx_declarations"] == ["MIT"]
    assert local["resolved_target_labelled"] is False

    external = next(
        ref for ref in sample["import_references"]
        if ref["specifier"].startswith("@openzeppelin/")
    )
    assert external["resolution_status"] == "NOT_FETCHED"
    assert len(summary["auxiliary_sources"]) == 1
    assert summary["auxiliary_sources"][0]["source_file"] == "0_8/single-function/Shared.sol"
    assert summary["auxiliary_sources"][0]["spdx_license"] == "MIT"
    assert summary["auxiliary_source_count"] == 1
    assert summary["license_verified"] is False


def test_import_scanner_ignores_comment_only_imports(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    source_path = root / "0_8" / "single-function" / "Scenario0_ree1.sol"
    source = source_path.read_text(encoding="utf-8")
    source = source.replace(
        "contract Fixture {}",
        """contract Fixture { string constant note = "text import './StringOnly.sol';"; }""",
    )
    source_path.write_text(source, encoding="utf-8")
    with source_path.open("a", encoding="utf-8") as handle:
        handle.write('// import "./NotARealImport.sol";\n')
        handle.write('/* import "./AlsoNotARealImport.sol"; */\n')

    records, _, _ = build_inventory(root, dataset_id="fixture-comment-imports")
    sample = next(
        row for row in records
        if row["source_file"].startswith("0_8/")
        and row["source_file"].endswith("Scenario0_ree1.sol")
    )
    assert sample["import_specifiers"] == []


def test_inventory_marks_missing_relative_imports_without_fetching(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    source_path = root / "0_8" / "single-function" / "Scenario0_ree1.sol"
    with source_path.open("a", encoding="utf-8") as handle:
        handle.write('import "./Missing.sol";\n')

    records, summary, _ = build_inventory(root, dataset_id="fixture-missing-import")
    sample = next(
        row for row in records
        if row["source_file"].startswith("0_8/")
        and row["source_file"].endswith("Scenario0_ree1.sol")
    )
    reference = sample["import_references"][0]
    assert reference["resolution_status"] == "MISSING_RELATIVE_IMPORT"
    assert reference["resolved_source_file"] is None
    assert summary["import_resolution_counts"]["MISSING_RELATIVE_IMPORT"] == 1


def test_multiple_spdx_declarations_are_flagged_for_manual_review(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    source_path = root / "0_8" / "single-function" / "Scenario0_ree1.sol"
    source = source_path.read_text(encoding="utf-8")
    source_path.write_text(
        "// SPDX-License-Identifier: MIT\n"
        "// SPDX-License-Identifier: GPL-3.0\n" + source,
        encoding="utf-8",
    )

    records, summary, _ = build_inventory(root, dataset_id="fixture-multiple-spdx")
    sample = next(
        row for row in records
        if row["source_file"].startswith("0_8/")
        and row["source_file"].endswith("Scenario0_ree1.sol")
    )
    assert sample["spdx_license"] is None
    assert sample["license_declaration_status"] == "MULTIPLE_DISTINCT_DECLARATIONS_REVIEW_REQUIRED"
    assert summary["license_declaration_status_counts"]["MULTIPLE_DISTINCT_DECLARATIONS_REVIEW_REQUIRED"] == 1


def test_inventory_writes_auxiliary_import_audit_separately(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    helper_path = root / "0_8" / "single-function" / "Shared.sol"
    helper_path.write_text("// SPDX-License-Identifier: MIT\nlibrary Shared {}\n", encoding="utf-8")
    records, summary, assignments = build_inventory(root, dataset_id="fixture-aux-output")
    output_paths = write_inventory(records, summary, assignments, tmp_path / "out")

    auxiliary_rows = [
        json.loads(line)
        for line in (tmp_path / "out" / "auxiliary_source_inventory.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    audit_summary = json.loads((tmp_path / "out" / "audit_summary.json").read_text(encoding="utf-8"))
    assert len(auxiliary_rows) == 1
    assert auxiliary_rows[0]["record_role"] == "unlabelled_auxiliary_source"
    assert audit_summary["auxiliary_source_inventory_sha256"]
    assert set(output_paths) == {"inventory", "auxiliary_inventory", "split_manifest", "summary"}

def test_relative_import_path_escape_is_blocked(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    source_path = root / "0_8" / "single-function" / "Scenario0_ree1.sol"
    with source_path.open("a", encoding="utf-8") as handle:
        handle.write('import "../../../outside.sol";\n')

    records, summary, _ = build_inventory(root, dataset_id="fixture-import-path-escape")
    sample = next(
        row for row in records
        if row["source_file"].startswith("0_8/")
        and row["source_file"].endswith("Scenario0_ree1.sol")
    )
    reference = sample["import_references"][0]
    assert reference["resolution_status"] == "BLOCKED_OUTSIDE_COMPILER_ROOT"
    assert reference["resolved_source_file"] is None
    assert summary["import_resolution_counts"]["BLOCKED_OUTSIDE_COMPILER_ROOT"] == 1

def _write_lineage_manifest(path, source_files, dataset_id="fixture-lineage"):
    path.write_text(
        json.dumps({
            "schema_version": "1.0",
            "dataset_id": dataset_id,
            "lineage_groups": [
                {
                    "lineage_id": "shared-reviewed-family",
                    "reason": "Reviewed common source lineage for leakage prevention.",
                    "source_files": source_files,
                }
            ],
        }, indent=2),
        encoding="utf-8",
    )


def test_reviewed_lineage_groups_join_different_files_and_labels(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    lineage = tmp_path / "lineage.json"
    _write_lineage_manifest(
        lineage,
        [
            "0_8/single-function/Scenario0_ree1.sol",
            "0_8/single-function/Scenario0_safe1.sol",
        ],
    )

    records, summary, assignments = build_inventory(
        root,
        dataset_id="fixture-lineage",
        lineage_manifest_path=lineage,
        seed=23,
    )
    positive = next(
        row for row in records
        if row["source_file"] == "0_8/single-function/Scenario0_ree1.sol"
    )
    safe = next(
        row for row in records
        if row["source_file"] == "0_8/single-function/Scenario0_safe1.sol"
    )

    assert positive["group_id"] == safe["group_id"]
    assert positive["split"] == safe["split"]
    assert positive["reviewed_lineage_group_ids"] == ["shared-reviewed-family"]
    assert safe["reviewed_lineage_group_ids"] == ["shared-reviewed-family"]
    assert summary["reviewed_lineage_group_count"] == 1
    assert summary["lineage_manifest_sha256"] == __import__("hashlib").sha256(lineage.read_bytes()).hexdigest()
    assert len(assignments) == summary["group_count"] == 12
    assert all(
        len({row["split"] for row in records if row["group_id"] == group_id}) == 1
        for group_id in assignments
    )
    # A mixed-label lineage group is counted as an independent group for both classes.
    assert all(
        summary["independent_groups_by_split_and_label"][split][label] >= 2
        for split in ("train", "validation", "test")
        for label in ("0", "1")
    )


def test_reviewed_lineage_group_assignment_is_deterministic(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    lineage = tmp_path / "lineage.json"
    _write_lineage_manifest(
        lineage,
        [
            "0_8/single-function/Scenario1_ree1.sol",
            "0_8/single-function/Scenario2_safe1.sol",
        ],
    )

    first = build_inventory(
        root, dataset_id="fixture-lineage", lineage_manifest_path=lineage, seed=91
    )
    second = build_inventory(
        root, dataset_id="fixture-lineage", lineage_manifest_path=lineage, seed=91
    )
    assert first[2] == second[2]
    assert [
        (row["source_file"], row["group_id"], row["split"])
        for row in first[0]
    ] == [
        (row["source_file"], row["group_id"], row["split"])
        for row in second[0]
    ]


def test_lineage_manifest_rejects_unknown_or_unlabelled_source_paths(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    lineage = tmp_path / "lineage.json"
    _write_lineage_manifest(
        lineage,
        [
            "0_8/single-function/Scenario0_ree1.sol",
            "0_8/single-function/NotInCorpus_safe1.sol",
        ],
    )
    with pytest.raises(ValueError, match="unknown or unlabelled sample paths"):
        build_inventory(
            root, dataset_id="fixture-lineage", lineage_manifest_path=lineage
        )


def test_lineage_manifest_rejects_wrong_dataset_id(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    lineage = tmp_path / "lineage.json"
    _write_lineage_manifest(
        lineage,
        [
            "0_8/single-function/Scenario0_ree1.sol",
            "0_8/single-function/Scenario0_safe1.sol",
        ],
        dataset_id="different-dataset",
    )
    with pytest.raises(ValueError, match="dataset_id"):
        build_inventory(
            root, dataset_id="fixture-lineage", lineage_manifest_path=lineage
        )


def test_split_manifest_records_reviewed_lineage_manifest_hash(tmp_path):
    root = tmp_path / "dataset"
    _make_fixture(root)
    lineage = tmp_path / "lineage.json"
    _write_lineage_manifest(
        lineage,
        [
            "0_8/single-function/Scenario0_ree1.sol",
            "0_8/single-function/Scenario0_safe1.sol",
        ],
    )
    records, summary, assignments = build_inventory(
        root, dataset_id="fixture-lineage", lineage_manifest_path=lineage
    )
    outputs = write_inventory(records, summary, assignments, tmp_path / "out")
    split_manifest = json.loads(
        (tmp_path / "out" / "group_split_manifest.json").read_text(encoding="utf-8")
    )
    assert split_manifest["lineage_manifest_sha256"] == summary["lineage_manifest_sha256"]
    assert split_manifest["reviewed_lineage_group_count"] == 1
    assert outputs["split_manifest"].endswith("group_split_manifest.json")

