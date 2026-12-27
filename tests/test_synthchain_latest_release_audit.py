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

def test_ioc_line_manifest_binds_one_indexed_positive_lines_to_exact_archive_bytes():
    import hashlib
    import io
    import zipfile

    from eval.acquire_synthchain_latest_release import build_ioc_line_manifest

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("SynthChain-CCS26-AE/sanidata/sc1/a.csv", "header\nmalicious.example,443\nbenign.example,80\n")
    archive_bytes.seek(0)
    payload = {
        "_metadata": {"total_unique_ioc_records": 1, "line_indexing": "one-indexed"},
        "sc1": {"files": {"a.csv": {"iocs": [
            {"type": "domain", "value": "malicious.example", "lines": [2, 2]}
        ]}}},
    }
    with zipfile.ZipFile(archive_bytes) as archive:
        members = [{"path": info.filename, "directory": info.is_dir()} for info in archive.infolist()]
        result = build_ioc_line_manifest(payload, archive, members)
    assert result["count_matches_publisher_metadata"] is True
    assert result["all_references_resolve"] is True, result
    assert result["totals"]["mapped_lines"] == 1
    line = result["line_manifest"][0]
    assert line["line_number_1_indexed"] == 2
    assert line["source_line_sha256"] == hashlib.sha256(b"malicious.example,443\n").hexdigest()
    assert line["literal_value_match"] == "literal_substring_match"


def test_ioc_line_manifest_does_not_guess_ambiguous_or_out_of_range_lines():
    import io
    import zipfile

    from eval.acquire_synthchain_latest_release import build_ioc_line_manifest

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("one/sanidata/sc1/a.csv", "header\npositive\n")
        archive.writestr("two/sanidata/sc1/a.csv", "header\npositive\n")
    archive_bytes.seek(0)
    payload = {
        "_metadata": {"total_unique_ioc_records": 1},
        "sc1": {"files": {"a.csv": {"iocs": [
            {"type": "hash", "value": "positive", "lines": [9]}
        ]}}},
    }
    with zipfile.ZipFile(archive_bytes) as archive:
        members = [{"path": info.filename, "directory": info.is_dir()} for info in archive.infolist()]
        result = build_ioc_line_manifest(payload, archive, members)
    assert result["all_references_resolve"] is False
    assert result["totals"]["missing_or_ambiguous_files"] == 1
    assert result["totals"]["mapped_lines"] == 0


def test_ioc_line_manifest_flags_blank_annotation_without_shifting_its_line_number():
    import io
    import zipfile

    from eval.acquire_synthchain_latest_release import build_ioc_line_manifest

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("root/sanidata/sc1/a.csv", "header\nknown-indicator\n\nbenign\n")
    archive_bytes.seek(0)
    payload = {
        "_metadata": {"total_unique_ioc_records": 1},
        "sc1": {"files": {"a.csv": {"iocs": [
            {"type": "domain", "value": "known-indicator", "lines": [3]}
        ]}}},
    }
    with zipfile.ZipFile(archive_bytes) as archive:
        members = [{"path": info.filename, "directory": info.is_dir()} for info in archive.infolist()]
        result = build_ioc_line_manifest(payload, archive, members)
    assert result["all_references_resolve"] is True
    assert result["all_references_are_nonempty"] is False
    blank = result["file_reports"][0]["empty_line_references"][0]
    assert blank["line_number_1_indexed"] == 3
    assert blank["previous_literal_indicator_match"] is True
    assert blank["next_literal_indicator_match"] is False


def test_ioc_line_manifest_does_not_treat_parquet_byte_offsets_as_record_lines():
    import io
    import zipfile

    from eval.acquire_synthchain_latest_release import build_ioc_line_manifest

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("root/sanidata/sc2/azure_events.parquet", b"PAR1\\x00\\x01\\x02")
    archive_bytes.seek(0)
    payload = {
        "_metadata": {"total_unique_ioc_records": 1},
        "sc2": {"files": {"azure_events.parquet": {"iocs": [
            {"type": "process", "value": "indicator", "lines": [1]}
        ]}}},
    }
    with zipfile.ZipFile(archive_bytes) as archive:
        members = [{"path": info.filename, "directory": info.is_dir()} for info in archive.infolist()]
        result = build_ioc_line_manifest(payload, archive, members)
    assert result["all_archive_members_unique"] is True
    assert result["all_text_line_references_in_range"] is True
    assert result["all_references_resolve"] is False
    assert result["totals"]["unsupported_binary_line_references"] == 1
    assert result["totals"]["mapped_lines"] == 0
    assert result["file_reports"][0]["line_indexing_status"] == "unsupported_binary_format"


def test_ioc_line_manifest_rejects_boolean_and_fractional_line_offsets():
    import io
    import zipfile

    from eval.acquire_synthchain_latest_release import build_ioc_line_manifest

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("root/sanidata/sc1/a.csv", "header\nvalid\n")
    archive_bytes.seek(0)
    payload = {
        "_metadata": {"total_unique_ioc_records": 1},
        "sc1": {"files": {"a.csv": {"iocs": [
            {"type": "domain", "value": "valid", "lines": [True, 2.5, "2.0", 0, "2"]}
        ]}}},
    }
    with zipfile.ZipFile(archive_bytes) as archive:
        members = [{"path": info.filename, "directory": info.is_dir()} for info in archive.infolist()]
        result = build_ioc_line_manifest(payload, archive, members)

    assert result["totals"]["invalid_line_references"] == 4
    assert result["totals"]["mapped_lines"] == 1
    assert result["line_manifest"][0]["line_number_1_indexed"] == 2


def test_ioc_line_manifest_fails_closed_on_malformed_file_or_ioc_entries():
    import io
    import zipfile

    from eval.acquire_synthchain_latest_release import AuditError, build_ioc_line_manifest

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("root/sanidata/sc1/a.csv", "header\nvalid\n")
    archive_bytes.seek(0)
    malformed_payloads = [
        {"sc1": {"files": {"a.csv": "not-an-object"}}},
        {"sc1": {"files": {"a.csv": {"iocs": ["not-an-object"]}}}},
    ]
    with zipfile.ZipFile(archive_bytes) as archive:
        members = [{"path": info.filename, "directory": info.is_dir()} for info in archive.infolist()]
        for payload in malformed_payloads:
            try:
                build_ioc_line_manifest(payload, archive, members)
            except AuditError:
                continue
            raise AssertionError("malformed publisher annotation entries must fail closed")


def test_ioc_line_manifest_fails_closed_on_malformed_scenario_metadata():
    import io
    import zipfile

    from eval.acquire_synthchain_latest_release import AuditError, build_ioc_line_manifest

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w"):
        pass
    archive_bytes.seek(0)
    with zipfile.ZipFile(archive_bytes) as archive:
        try:
            build_ioc_line_manifest({"sc1": ["not-an-object"]}, archive, [])
        except AuditError as exc:
            assert "scenario metadata must be an object" in str(exc)
        else:
            raise AssertionError("malformed scenario metadata must fail closed")
