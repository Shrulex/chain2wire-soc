from __future__ import annotations

import json
from pathlib import Path


MANIFEST = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "research"
    / "SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json"
)


def test_synthchain_split_manifest_is_frozen_and_pinned() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["status"] == (
        "FROZEN_DESIGN_ONLY_DATASET_NOT_ADMITTED_EXPERIMENT_NOT_RUN"
    )
    assert manifest["source"]["record_id"] == 23884315
    assert manifest["source"]["archive_sha256"] == (
        "b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893"
    )
    assert manifest["grouping_unit"] == "whole_scenario"
    assert manifest["label_contract"]["positive_only"] is True
    assert manifest["label_contract"]["binary_fpr_or_specificity_permitted"] is False


def test_every_scenario_is_tested_and_validated_once_without_group_leakage() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    scenarios = set(manifest["scenario_ids"])
    folds = manifest["folds"]
    assert len(scenarios) == 7
    assert len(folds) == 7

    test_groups: list[str] = []
    validation_groups: list[str] = []
    for fold in folds:
        train = set(fold["train_scenarios"])
        validation = fold["validation_scenario"]
        test = fold["test_scenario"]
        assert len(train) == 5
        assert train.isdisjoint({validation, test})
        assert validation != test
        assert train | {validation, test} == scenarios
        test_groups.append(test)
        validation_groups.append(validation)

    assert set(test_groups) == scenarios
    assert len(test_groups) == len(set(test_groups))
    assert set(validation_groups) == scenarios
    assert len(validation_groups) == len(set(validation_groups))


def test_graph_and_tabular_arms_share_the_same_evidence_contract() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    comparison = manifest["comparison_contract"]
    assert comparison["tabular_and_graph_same_records"] is True
    assert comparison["tabular_and_graph_same_features"] is True
    assert comparison["tabular_and_graph_same_labels"] is True
    assert comparison["tabular_and_graph_same_group_splits"] is True
    assert comparison["no_publisher_output_as_ground_truth"] is True
    assert "timestamp proximity or previous-event ordering" in comparison["context_only"]
    assert "PID/PPID equality without validated host-scoped process-lifetime resolution" in comparison["context_only"]
    assert "repository pull request identity" in comparison["unavailable_layers"]
    assert "Do not label these as causal provenance" in comparison["note"]
