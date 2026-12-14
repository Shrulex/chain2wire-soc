from __future__ import annotations

import hashlib
import io
import json
import tarfile
from pathlib import Path

import pytest

from eval.optc_tar_inventory import inventory_archive, main


def _write_tar(path: Path, entries: list[tuple[str, bytes]]) -> None:
    with tarfile.open(path, "w") as archive:
        for name, payload in entries:
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))


def test_tar_inventory_hashes_archive_and_reports_header_metadata_only(tmp_path):
    archive_path = tmp_path / "op tc sample.tar"
    _write_tar(
        archive_path,
        [
            ("ecar/events.jsonl", b'{"id":"one"}\n'),
            ("bro/flows.ndjson.gz", b"not decompressed or inspected"),
            ("ecar/", b""),
        ],
    )

    with tarfile.open(archive_path, "a") as archive:
        link = tarfile.TarInfo("ecar/escape-link")
        link.type = tarfile.SYMTYPE
        link.linkname = "../../outside.jsonl"
        archive.addfile(link)
        traversal = tarfile.TarInfo("../outside.jsonl")
        traversal.size = 0
        archive.addfile(traversal)

    report = inventory_archive(archive_path)
    assert report["profile_type"] == "optc_tar_metadata_inventory_only"
    assert report["source_archive"]["sha256"] == hashlib.sha256(archive_path.read_bytes()).hexdigest()
    assert report["inventory_complete"] is True
    assert report["members_profiled"] == 5
    assert report["summary"]["jsonl_candidate_members_by_filename_only"] == 2
    assert report["summary"]["unsafe_member_count"] == 2
    assert report["summary"]["unsafe_link_target_count"] == 1
    assert report["archive_bytes_hashed"] is True
    assert report["member_payloads_interpreted"] is False
    assert report["member_contents_parsed"] is False
    assert report["extraction_performed"] is False
    assert report["execution_performed"] is False
    assert report["labels_assigned"] is False

    link_record = next(item for item in report["members"] if item["name"] == "ecar/escape-link")
    assert link_record["kind"] == "symlink"
    assert link_record["unsafe_link_target"] is True
    traversal_record = next(item for item in report["members"] if item["name"] == "../outside.jsonl")
    assert traversal_record["unsafe_path"] is True
    # Candidate classification is based on member names only, not payload bytes.
    candidate = next(item for item in report["members"] if item["name"] == "bro/flows.ndjson.gz")
    assert candidate["jsonl_candidate_by_name_only"] is True


def test_tar_inventory_marks_member_limit_as_incomplete(tmp_path):
    archive_path = tmp_path / "many.tar"
    _write_tar(
        archive_path,
        [(f"events/{index}.jsonl", b"{}") for index in range(4)],
    )

    report = inventory_archive(archive_path, max_members=2)
    assert report["members_profiled"] == 2
    assert report["inventory_complete"] is False
    assert report["member_limit_reached"] is True
    assert any("incomplete" in item for item in report["warnings"])


def test_tar_inventory_accepts_exact_member_limit_when_archive_ends_there(tmp_path):
    archive_path = tmp_path / "exact.tar"
    _write_tar(archive_path, [("a.jsonl", b"{}"), ("b.ndjson", b"{}")])

    report = inventory_archive(archive_path, max_members=2)
    assert report["members_profiled"] == 2
    assert report["inventory_complete"] is True
    assert report["member_limit_reached"] is False


def test_tar_inventory_rejects_archive_over_configured_size_before_hashing(tmp_path):
    archive_path = tmp_path / "over-limit.tar"
    _write_tar(archive_path, [("small.jsonl", b"small")])

    with pytest.raises(ValueError, match="exceeds max_archive_bytes=1"):
        inventory_archive(archive_path, max_archive_bytes=1)


@pytest.mark.parametrize(
    "max_archive_bytes,max_members,expected",
    [
        (0, 5, "max_archive_bytes"),
        (5, 0, "max_members"),
    ],
)
def test_tar_inventory_rejects_non_positive_limits(tmp_path, max_archive_bytes, max_members, expected):
    archive_path = tmp_path / "limits.tar"
    _write_tar(archive_path, [("one.jsonl", b"{}")])
    with pytest.raises(ValueError, match=expected):
        inventory_archive(
            archive_path,
            max_archive_bytes=max_archive_bytes,
            max_members=max_members,
        )


def test_tar_inventory_rejects_gzip_compressed_tar(tmp_path):
    archive_path = tmp_path / "compressed.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        info = tarfile.TarInfo("one.jsonl")
        info.size = 2
        archive.addfile(info, io.BytesIO(b"{}"))

    with pytest.raises(ValueError, match="could not inventory TAR headers"):
        inventory_archive(archive_path)


def test_tar_inventory_rejects_symlink_input_and_corrupt_archive(tmp_path):
    source = tmp_path / "source.tar"
    _write_tar(source, [("one.jsonl", b"{}")])
    symlink = tmp_path / "linked.tar"
    symlink.symlink_to(source)
    with pytest.raises(ValueError, match="symbolic link"):
        inventory_archive(symlink)

    corrupt = tmp_path / "corrupt.tar"
    corrupt.write_bytes(b"not a tar archive")
    with pytest.raises(ValueError, match="could not inventory TAR headers"):
        inventory_archive(corrupt)


def test_tar_inventory_cli_writes_report_without_overwriting_archive(tmp_path, capsys):
    archive_path = tmp_path / "source.tar"
    _write_tar(archive_path, [("one.jsonl", b"{}")])
    report_path = tmp_path / "report.json"

    assert main([str(archive_path), "--output", str(report_path)]) == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["members_profiled"] == 1

    assert main([str(archive_path), "--output", str(archive_path)]) == 2
    captured = capsys.readouterr()
    assert "must not overwrite" in captured.err
