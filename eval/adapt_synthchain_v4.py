"""Adapt the pinned SynthChain v4 byte-audit into a positive-only reference dataset.

This is a source-line reference adapter, not a normalized event/attack classifier.
It preserves all unresolved references as UNKNOWN and emits no raw IOC values.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

RECORD_ID = 23884315
ARCHIVE_SHA256 = "b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893"
EXPECTED = {
    "unique_file_line_records": 2919,
    "mapped_lines": 2841,
    "unsupported_binary_line_references": 78,
    "empty_lines": 4,
    "lines_with_indicator_substring_match": 2152,
    "lines_without_indicator_substring_match": 685,
}
SCENARIOS = tuple(f"SC{i}" for i in range(1, 8))


class AdapterError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _scenario_fold_roles(split_manifest: dict[str, Any]) -> dict[str, dict[str, str]]:
    if split_manifest.get("source", {}).get("record_id") != RECORD_ID:
        raise AdapterError("scenario split manifest record ID mismatch")
    if split_manifest.get("source", {}).get("archive_sha256") != ARCHIVE_SHA256:
        raise AdapterError("scenario split manifest archive SHA-256 mismatch")
    if split_manifest.get("grouping_unit") != "whole_scenario":
        raise AdapterError("only whole-scenario grouping is permitted")
    if set(split_manifest.get("scenario_ids", [])) != set(SCENARIOS):
        raise AdapterError("scenario manifest must contain exactly SC1-SC7")
    folds = split_manifest.get("folds", [])
    if len(folds) != len(SCENARIOS):
        raise AdapterError("expected exactly seven frozen outer folds")
    roles: dict[str, dict[str, str]] = {}
    test_seen: list[str] = []
    validation_seen: list[str] = []
    for fold in folds:
        train = set(fold.get("train_scenarios", []))
        validation = fold.get("validation_scenario")
        test = fold.get("test_scenario")
        if len(train) != 5 or train & {validation, test} or validation == test:
            raise AdapterError("fold contains overlapping or incomplete scenario groups")
        if train | {validation, test} != set(SCENARIOS):
            raise AdapterError("fold does not partition all seven scenarios")
        test_seen.append(test)
        validation_seen.append(validation)
        roles[fold["fold"]] = {
            **{scenario: "train" for scenario in train},
            validation: "validation",
            test: "test",
        }
    if set(test_seen) != set(SCENARIOS) or len(test_seen) != len(set(test_seen)):
        raise AdapterError("every scenario must be held out exactly once for test")
    if set(validation_seen) != set(SCENARIOS) or len(validation_seen) != len(set(validation_seen)):
        raise AdapterError("every scenario must be held out exactly once for validation")
    return roles


def adapt(audit: dict[str, Any], split_manifest: dict[str, Any],
          audit_path: Path, split_path: Path) -> dict[str, Any]:
    if audit.get("record_id") != RECORD_ID:
        raise AdapterError("audit record ID mismatch")
    files = audit.get("files", {})
    if isinstance(files, dict):
        archive_entry = files.get("SynthChain-CCS26-AE.zip")
    elif isinstance(files, list):
        matches = [item for item in files if item.get("key") == "SynthChain-CCS26-AE.zip"]
        archive_entry = matches[0] if len(matches) == 1 else None
    else:
        archive_entry = None
    if not isinstance(archive_entry, dict) or archive_entry.get("sha256") != ARCHIVE_SHA256:
        raise AdapterError("audit does not prove the pinned SynthChain archive SHA-256")
    ioc = audit.get("ioc_line_manifest", {})
    totals = ioc.get("totals", {})
    for key, expected in EXPECTED.items():
        if totals.get(key) != expected:
            raise AdapterError(f"audit total {key} mismatch: expected {expected}, got {totals.get(key)}")
    if not ioc.get("count_matches_publisher_metadata"):
        raise AdapterError("publisher unique file-line count did not reconcile")
    if totals.get("missing_or_ambiguous_files") != 0 or totals.get("out_of_range_lines") != 0:
        raise AdapterError("source references contain unresolved or out-of-range text lines")
    roles = _scenario_fold_roles(split_manifest)
    line_rows = ioc.get("line_manifest", [])
    if len(line_rows) != EXPECTED["mapped_lines"]:
        raise AdapterError("line manifest row count differs from verified mapped text-line count")

    records: list[dict[str, Any]] = []
    scenario_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in line_rows:
        scenario = row.get("scenario")
        status = row.get("literal_value_match")
        if scenario not in SCENARIOS:
            raise AdapterError(f"unexpected scenario in line manifest: {scenario}")
        if status == "literal_substring_match":
            label = "IOC_POSITIVE"
        elif status in {"no_literal_substring_match", "no_literal_value_in_metadata", "empty"}:
            label = "UNKNOWN"
        else:
            raise AdapterError(f"unrecognized line-level label state: {status}")
        if not isinstance(row.get("line_number_1_indexed"), int) or row["line_number_1_indexed"] < 1:
            raise AdapterError("invalid one-indexed source line locator")
        if len(row.get("source_line_sha256", "")) != 64:
            raise AdapterError("source line is missing its SHA-256")
        record = {
            "scenario": scenario,
            "archive_member": row["archive_member"],
            "line_number_1_indexed": row["line_number_1_indexed"],
            "source_line_sha256": row["source_line_sha256"],
            "ioc_types": row.get("ioc_types", []),
            "label": label,
            "label_reason": status,
        }
        records.append(record)
        scenario_counts[scenario][label] += 1

    if sum(item["label"] == "IOC_POSITIVE" for item in records) != EXPECTED["lines_with_indicator_substring_match"]:
        raise AdapterError("literal IOC-positive rows do not reconcile")
    if sum(item["label"] == "UNKNOWN" for item in records) != EXPECTED["lines_without_indicator_substring_match"] + EXPECTED["empty_lines"]:
        raise AdapterError("non-literal and empty text references must remain UNKNOWN")

    binary_unknowns = []
    for file_report in ioc.get("file_reports", []):
        count = file_report.get("unsupported_line_references", 0)
        if count:
            if file_report.get("line_indexing_status") != "unsupported_binary_format":
                raise AdapterError("unsupported references are not explicitly marked as binary")
            scenario = file_report.get("scenario")
            if scenario not in SCENARIOS or not isinstance(count, int) or count < 1:
                raise AdapterError("binary unknown reference summary has an invalid scenario or count")
            binary_unknowns.append({
                "scenario": scenario,
                "archive_member": file_report.get("archive_member"),
                "count": count,
                "label": "UNKNOWN",
                "reason": "binary columnar offsets lack a verified row-index contract",
            })
            scenario_counts[scenario]["UNKNOWN_BINARY"] += count
    if sum(item["count"] for item in binary_unknowns) != EXPECTED["unsupported_binary_line_references"]:
        raise AdapterError("Parquet/binary unknown-reference count does not reconcile")

    fold_summaries = {}
    for fold_name, scenario_roles in roles.items():
        fold_summaries[fold_name] = {
            role: {
                "scenarios": sorted(s for s, value in scenario_roles.items() if value == role),
                "ioc_positive_references": sum(
                    count["IOC_POSITIVE"] for scenario, count in scenario_counts.items()
                    if scenario_roles[scenario] == role
                ),
                "unknown_text_references": sum(
                    count["UNKNOWN"] for scenario, count in scenario_counts.items()
                    if scenario_roles[scenario] == role
                ),
                "unknown_binary_offsets": sum(
                    count["UNKNOWN_BINARY"] for scenario, count in scenario_counts.items()
                    if scenario_roles[scenario] == role
                ),
                "unknown_total": sum(
                    count["UNKNOWN"] + count["UNKNOWN_BINARY"]
                    for scenario, count in scenario_counts.items()
                    if scenario_roles[scenario] == role
                ),
            }
            for role in ("train", "validation", "test")
        }

    return {
        "schema_version": "1.0.0",
        "adapter": "synthchain-v4-byte-audit-positive-only-reference-adapter",
        "source_record_id": RECORD_ID,
        "archive_sha256": ARCHIVE_SHA256,
        "audit_report_sha256": sha256_file(audit_path),
        "scenario_split_manifest_sha256": sha256_file(split_path),
        "grouping_unit": "whole_scenario",
        "label_contract": {
            "IOC_POSITIVE": "literal IOC substring found at exact audited source-file/line reference",
            "UNKNOWN": "non-literal text reference, blank line, or unsupported binary offset",
            "negative_label_created": False,
            "unknown_coerced_to_negative": False,
        },
        "counts": {
            "ioc_positive_text_references": EXPECTED["lines_with_indicator_substring_match"],
            "unknown_nonliteral_text_references": EXPECTED["lines_without_indicator_substring_match"],
            "unknown_blank_text_references": EXPECTED["empty_lines"],
            "unknown_binary_offsets": EXPECTED["unsupported_binary_line_references"],
            "total_references": EXPECTED["unique_file_line_records"],
        },
        "per_scenario": {
            scenario: {
                "IOC_POSITIVE": scenario_counts[scenario]["IOC_POSITIVE"],
                "UNKNOWN_TEXT": scenario_counts[scenario]["UNKNOWN"],
                "UNKNOWN_BINARY_OFFSETS": scenario_counts[scenario]["UNKNOWN_BINARY"],
                "UNKNOWN_TOTAL": (
                    scenario_counts[scenario]["UNKNOWN"]
                    + scenario_counts[scenario]["UNKNOWN_BINARY"]
                ),
            }
            for scenario in SCENARIOS
        },
        "folds": fold_summaries,
        "binary_unknown_reference_summaries": binary_unknowns,
        "records": records,
        "research_boundary": (
            "This adapter produces an audited positive-only source-line reference corpus. "
            "It does not create benign labels, resolve step-event rows to raw source lines, "
            "or implement a graph/tabular detector experiment. No FPR, specificity, "
            "precision over all telemetry, or detection-lift claim is permitted."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--split", type=Path, default=Path("docs/research/SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json"))
    parser.add_argument("--output", type=Path, default=Path("synthchain-v4-adapted-references.json"))
    args = parser.parse_args()
    result = adapt(
        json.loads(args.audit.read_text(encoding="utf-8")),
        json.loads(args.split.read_text(encoding="utf-8")),
        args.audit,
        args.split,
    )
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "records"}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
