from eval.acquire_synthchain_latest_release import AuditError, get_file_entries


def test_latest_zenodo_metadata_accepts_list_shaped_files():
    entries = [{"key": "data.zip", "size": 12}]
    assert get_file_entries({"files": entries}) == entries


def test_latest_zenodo_metadata_accepts_entries_object():
    entries = [{"key": "data.zip", "size": 12}]
    assert get_file_entries({"files": {"entries": entries}}) == entries


def test_latest_zenodo_metadata_rejects_unsupported_file_shape():
    try:
        get_file_entries({"files": "unexpected"})
    except AuditError as exc:
        assert "unsupported shape" in str(exc)
    else:
        raise AssertionError("unsupported Zenodo file metadata shape must fail closed")



def test_ioc_summary_reports_schema_without_exporting_raw_indicators():
    from eval.acquire_synthchain_latest_release import summarize_ioc_ground_truth

    result = summarize_ioc_ground_truth({
        "indicators": [
            {"scenario_id": "SC1", "ioc_type": "domain", "value": "example.invalid"},
            {"scenario_id": "SC2", "ioc_type": "hash", "value": "deadbeef"},
        ]
    })
    assert result["list_lengths"]["$.indicators"] == 2
    assert result["safe_categorical_counts"]["scenario_id"] == {"SC1": 1, "SC2": 1}
    assert result["raw_indicator_values_exported"] is False
    assert "example.invalid" not in str(result)


def test_ioc_summary_handles_nested_lists_and_unknown_shapes():
    from eval.acquire_synthchain_latest_release import summarize_ioc_ground_truth

    result = summarize_ioc_ground_truth([{"tactic": "Execution"}, {"tactic": "Persistence"}])
    assert result["root_type"] == "list"
    assert result["safe_categorical_counts"]["tactic"] == {"Execution": 1, "Persistence": 1}



def test_ioc_summary_counts_unique_file_line_records_per_scenario():
    from eval.acquire_synthchain_latest_release import summarize_ioc_ground_truth

    result = summarize_ioc_ground_truth({
        "_metadata": {"total_unique_ioc_records": 3, "line_indexing": "one-indexed"},
        "sc1": {
            "files": {
                "a.csv": {"iocs": [{"type": "ip", "lines": [1, 2, 2]}]},
                "b.csv": {"iocs": []},
            }
        },
        "sc2": {"files": {"c.json": {"iocs": [{"type": "hash", "lines": [4]}]}}},
    })
    assert result["metadata_summary"]["total_unique_ioc_records"] == 3
    assert result["scenario_stats"]["SC1"]["unique_file_line_records"] == 2
    assert result["scenario_stats"]["SC1"]["annotated_line_references"] == 3
    assert result["scenario_stats"]["SC1"]["files_without_iocs"] == 1
    assert result["scenario_stats"]["SC2"]["unique_file_line_records"] == 1


def test_source_file_path_resolves_to_one_archive_member_without_trusting_absolute_prefix():
    from eval.acquire_synthchain_latest_release import resolve_source_file_member

    members = [
        {"path": "SynthChain-CCS26-AE/sanidata/sc4/eve.json", "directory": False},
        {"path": "SynthChain-CCS26-AE/sanidata/sc4/zeek_conn.csv", "directory": False},
    ]
    assert resolve_source_file_member(
        "/Users/publisher/synthchain/sanidata/sc4/eve.json", members
    ) == ["SynthChain-CCS26-AE/sanidata/sc4/eve.json"]


def test_source_file_path_does_not_guess_missing_or_ambiguous_members():
    from eval.acquire_synthchain_latest_release import resolve_source_file_member

    members = [
        {"path": "archive-a/sanidata/sc4/eve.json", "directory": False},
        {"path": "archive-b/sanidata/sc4/eve.json", "directory": False},
    ]
    assert resolve_source_file_member("/Users/publisher/sanidata/sc4/missing.json", members) == []
    assert len(resolve_source_file_member("/Users/publisher/sanidata/sc4/eve.json", members)) == 2
