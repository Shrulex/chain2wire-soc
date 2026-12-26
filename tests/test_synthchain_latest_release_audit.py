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
