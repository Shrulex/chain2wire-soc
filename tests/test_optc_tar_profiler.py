from __future__ import annotations

import gzip
import io
import tarfile
from pathlib import Path

import pytest

from eval.optc_tar_profiler import profile_archive_members


def _add_file(archive: tarfile.TarFile, name: str, content: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(content)
    archive.addfile(info, io.BytesIO(content))


def _write_archive(path: Path, files: dict[str, bytes]) -> None:
    with tarfile.open(path, "w:") as archive:
        for name, content in files.items():
            _add_file(archive, name, content)


def test_streams_selected_members_and_reports_errata_without_labels(tmp_path):
    archive = tmp_path / "optc.tar"
    _write_archive(
        archive,
        {
            "host/ecar.jsonl": (
                b'{"id":"e1","hostname":"h1","object":"PROCESS","objectID":"p1","action":"PROCESS_CREATE","pid":0}\n'
                b'{"id":"e2","hostname":"h1","object":"MODULE","objectID":"m1","action":"MODULE_LOAD","hash":null}\n'
            ),
            "bridge/ecar-bro.jsonl": b'{"action":"FLOW-START","bro-id":"CXYZ"}\n',
            "network/bro.jsonl": b'{"uid":"CXYZ"}\n{"uid":"COTHER"}\n',
            "ignored.txt": b"not parsed",
        },
    )
    report = profile_archive_members(
        archive,
        ecar_members=["host/ecar.jsonl"],
        ecar_bro_members=["bridge/ecar-bro.jsonl"],
        bro_members=["network/bro.jsonl"],
    )
    assert report["ground_truth_admitted"] is False
    assert report["attack_or_benign_labels_assigned"] is False
    assert report["semantic_joins_validated"] is False
    assert report["extraction_to_filesystem_performed"] is False
    assert report["source_archive"]["sha256"]
    assert report["groups"]["ecar"]["records_profiled"] == 2
    assert report["groups"]["ecar"]["module_loads_missing_hash"] == 1
    assert report["groups"]["ecar"]["process_identifier_sentinels"] == {"pid": 1}
    assert report["candidate_bro_id_overlap"]["uid"]["distinct_exact_string_matches"] == 1
    assert report["candidate_bro_id_overlap"]["uid"]["semantic_join_validated"] is False
    assert report["groups"]["ecar"]["files"][0]["content_complete"] is True


def test_streams_gzip_jsonl_member_with_decompression_budget(tmp_path):
    archive = tmp_path / "compressed.tar"
    raw = b'{"id":"one","action":"EXEC"}\n{"id":"two","action":"EXEC"}\n'
    _write_archive(archive, {"events.jsonl.gz": gzip.compress(raw)})
    report = profile_archive_members(
        archive, ecar_members=["events.jsonl.gz"],
        max_uncompressed_bytes_per_member=len(raw),
    )
    item = report["groups"]["ecar"]["files"][0]
    assert item["compression"] == "gzip"
    assert item["records_profiled"] == 2
    assert item["uncompressed_bytes_read"] == len(raw)
    assert item["content_complete"] is True


def test_rejects_path_traversal_member(tmp_path):
    archive = tmp_path / "unsafe.tar"
    _write_archive(archive, {"../escape.jsonl": b'{"id":"x"}\n'})
    with pytest.raises(ValueError, match="unsafe TAR member path"):
        profile_archive_members(archive, ecar_members=["../escape.jsonl"])


def test_rejects_symlink_member(tmp_path):
    archive = tmp_path / "symlink.tar"
    with tarfile.open(archive, "w:") as stream:
        link = tarfile.TarInfo("events.jsonl")
        link.type = tarfile.SYMTYPE
        link.linkname = "../outside"
        stream.addfile(link)
    with pytest.raises(ValueError, match="not a regular file"):
        profile_archive_members(archive, ecar_members=["events.jsonl"])


def test_rejects_duplicate_member_names(tmp_path):
    archive = tmp_path / "duplicate.tar"
    with tarfile.open(archive, "w:") as stream:
        _add_file(stream, "events.jsonl", b'{"id":"one"}\n')
        _add_file(stream, "events.jsonl", b'{"id":"two"}\n')
    with pytest.raises(ValueError, match="must exist exactly once"):
        profile_archive_members(archive, ecar_members=["events.jsonl"])


def test_rejects_member_size_above_configured_cap(tmp_path):
    archive = tmp_path / "large-member.tar"
    _write_archive(archive, {"events.jsonl": b'{"id":"one"}\n'})
    with pytest.raises(ValueError, match="exceeds max_member_bytes"):
        profile_archive_members(archive, ecar_members=["events.jsonl"], max_member_bytes=4)


def test_record_limit_marks_prefix_hash_incomplete(tmp_path):
    archive = tmp_path / "limited.tar"
    _write_archive(archive, {"events.jsonl": b'{"id":"one"}\n{"id":"two"}\n'})
    report = profile_archive_members(
        archive, ecar_members=["events.jsonl"], max_records_per_member=1,
    )
    item = report["groups"]["ecar"]["files"][0]
    assert item["records_profiled"] == 1
    assert item["truncated_at_record_limit"] is True
    assert item["content_complete"] is False
    assert any("stopped at max_records_per_member=1" in warning for warning in report["warnings"])


def test_rejects_decompression_over_budget(tmp_path):
    archive = tmp_path / "gzip-budget.tar"
    raw = b'{"id":"one"}\n{"id":"two"}\n'
    _write_archive(archive, {"events.jsonl.gz": gzip.compress(raw)})
    first_line = len(b'{"id":"one"}\n')
    with pytest.raises(ValueError, match="uncompressed member exceeds"):
        profile_archive_members(
            archive, ecar_members=["events.jsonl.gz"],
            max_uncompressed_bytes_per_member=first_line,
        )


def test_rejects_invalid_jsonl_record_shape(tmp_path):
    archive = tmp_path / "array.tar"
    _write_archive(archive, {"events.jsonl": b'["not","an","object"]\n'})
    with pytest.raises(ValueError, match="must be an object"):
        profile_archive_members(archive, ecar_members=["events.jsonl"])


def test_rejects_total_member_budget_exhaustion(tmp_path):
    archive = tmp_path / "total-budget.tar"
    _write_archive(
        archive,
        {
            "a.jsonl": b'{"id":"one"}\n',
            "b.jsonl": b'{"id":"two"}\n',
        },
    )
    with pytest.raises(ValueError, match="selected members exceed max_total_uncompressed_bytes"):
        profile_archive_members(
            archive,
            ecar_members=["a.jsonl", "b.jsonl"],
            max_uncompressed_bytes_per_member=100,
            max_total_uncompressed_bytes=len(b'{"id":"one"}\n'),
        )
