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
