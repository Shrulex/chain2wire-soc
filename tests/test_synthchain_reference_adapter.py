import hashlib
import json
from pathlib import Path

import pytest

from eval.adapt_synthchain_v4 import ARCHIVE_SHA256, EXPECTED, RECORD_ID, SCENARIOS, AdapterError, adapt


def _fixture(tmp_path: Path):
    audit_path = tmp_path / "audit.json"
    split_path = tmp_path / "split.json"
    scenario_manifest = json.loads(
        Path("docs/research/SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json").read_text(encoding="utf-8")
    )
    records = []
    scenario_counts = {
        "SC1": (612, 44), "SC2": (0, 0), "SC3": (288, 1),
        "SC4": (22, 29), "SC5": (334, 499), "SC6": (346, 31),
        "SC7": (550, 85),
    }
    index = 0
    blank_remaining = EXPECTED["empty_lines"]
    for scenario, (positive_count, unknown_count) in scenario_counts.items():
        for _ in range(positive_count):
            records.append({
                "scenario": scenario, "archive_member": f"sanidata/{scenario.lower()}/fixture.csv",
                "line_number_1_indexed": index + 1,
                "source_line_sha256": hashlib.sha256(f"fixture-source-line-{index}".encode()).hexdigest(),
                "ioc_types": ["FIXTURE_ONLY"], "literal_value_match": "literal_substring_match",
            })
            index += 1
        for _ in range(unknown_count):
            status = "empty" if blank_remaining else "no_literal_substring_match"
            if blank_remaining:
                blank_remaining -= 1
            records.append({
                "scenario": scenario, "archive_member": f"sanidata/{scenario.lower()}/fixture.csv",
                "line_number_1_indexed": index + 1,
                "source_line_sha256": hashlib.sha256(f"fixture-source-line-{index}".encode()).hexdigest(),
                "ioc_types": ["FIXTURE_ONLY"], "literal_value_match": status,
            })
            index += 1
    assert blank_remaining == 0 and len(records) == EXPECTED["mapped_lines"]
    file_reports = [{
        "scenario": "SC2", "archive_member": "sanidata/sc2/fixture.parquet",
        "unsupported_line_references": EXPECTED["unsupported_binary_line_references"],
        "line_indexing_status": "unsupported_binary_format",
    }]
    audit = {
        "record_id": RECORD_ID,
        "files": {"SynthChain-CCS26-AE.zip": {"sha256": ARCHIVE_SHA256}},
        "ioc_line_manifest": {
            "totals": {
                **EXPECTED, "missing_or_ambiguous_files": 0, "out_of_range_lines": 0,
            },
            "count_matches_publisher_metadata": True,
            "line_manifest": records,
            "file_reports": file_reports,
        },
    }
    audit_path.write_text(json.dumps(audit), encoding="utf-8")
    split_path.write_text(json.dumps(scenario_manifest), encoding="utf-8")
    return audit, scenario_manifest, audit_path, split_path


def test_adapter_preserves_all_positive_and_unknown_reference_counts(tmp_path):
    audit, split, audit_path, split_path = _fixture(tmp_path)
    result = adapt(audit, split, audit_path, split_path)
    assert result["counts"] == {
        "ioc_positive_text_references": 2152,
        "unknown_nonliteral_text_references": 685,
        "unknown_blank_text_references": 4,
        "unknown_binary_offsets": 78,
        "total_references": 2919,
    }
    assert sum(row["label"] == "IOC_POSITIVE" for row in result["records"]) == 2152
    assert sum(row["label"] == "UNKNOWN" for row in result["records"]) == 689
    assert result["per_scenario"]["SC2"]["IOC_POSITIVE"] == 0
    assert result["per_scenario"]["SC2"]["UNKNOWN_BINARY_OFFSETS"] == 78
    assert sum(row["UNKNOWN_TOTAL"] for row in result["per_scenario"].values()) == 767
    assert result["label_contract"]["negative_label_created"] is False
    assert result["label_contract"]["unknown_coerced_to_negative"] is False


def test_adapter_rejects_stale_archive_hash(tmp_path):
    audit, split, audit_path, split_path = _fixture(tmp_path)
    audit["files"]["SynthChain-CCS26-AE.zip"]["sha256"] = "0" * 64
    with pytest.raises(AdapterError, match="archive SHA-256"):
        adapt(audit, split, audit_path, split_path)


def test_adapter_rejects_event_level_or_leaking_split(tmp_path):
    audit, split, audit_path, split_path = _fixture(tmp_path)
    split["folds"][0]["train_scenarios"].append(split["folds"][0]["test_scenario"])
    with pytest.raises(AdapterError, match="overlapping or incomplete"):
        adapt(audit, split, audit_path, split_path)
