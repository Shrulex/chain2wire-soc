from __future__ import annotations

import base64
import gzip
import json
import zipfile
from pathlib import Path

import pytest

from eval.ait_lds import AitDatasetError, export_ait_archive


def _build_archive(path: Path, *, label_text: str | None = None, include_pair: bool = True) -> Path:
    labels = label_text
    if labels is None:
        labels = (
            json.dumps({
                "line": 2,
                "labels": ["attacker_change_user", "escalate"],
                "rules": {
                    "attacker_change_user": ["attacker.escalate.audit.su.login"],
                    "escalate": ["attacker.escalate.audit.su.login"],
                },
            })
            + "\n"
            + json.dumps({
                "line": 3,
                "labels": ["remote_command_execution"],
                "rules": {"remote_command_execution": ["attacker.exec.audit.shell"]},
            })
            + "\n"
        )

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "shaw/gather/intranet_server/logs/audit/audit.log",
            "boot\nuser escalated\nshell opened\nnormal shutdown\n",
        )
        archive.writestr(
            "shaw/labels/intranet_server/logs/audit/audit.log",
            labels,
        )
        if include_pair:
            archive.writestr(
                "shaw/gather/web_server/logs/apache/access.log",
                "GET /\nPOST /login\n200 /\n",
            )
            archive.writestr(
                "shaw/labels/web_server/logs/apache/access.log",
                "",
            )
        archive.writestr(
            "shaw/gather/unpaired_host/logs/unlabelled.log",
            "must not be silently called normal\n",
        )
    return path


def _read_events(path: Path) -> list[dict]:
    with gzip.open(path / "events.jsonl.gz", "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def test_ait_adapter_pairs_label_files_streams_logs_and_marks_only_explicit_pairs_normal(tmp_path: Path):
    archive = _build_archive(tmp_path / "shaw_no-pcaps.zip")
    output = tmp_path / "out"
    report = export_ait_archive(archive, output, testbed="shaw")

    assert report["paired_log_file_count"] == 2
    assert report["event_count"] == 7
    assert report["attack_event_count"] == 2
    assert report["normal_event_count"] == 5
    assert report["dataset_kind"] == "synthetic_testbed"
    assert report["evaluation_boundary"]["real_telemetry"] is False
    assert report["evaluation_boundary"]["eligible_for_primary_real_world_detection_claims"] is False

    records = _read_events(output)
    assert len(records) == 7
    audit = [row for row in records if row["source_log_path"].endswith("audit.log")]
    assert [row["label_name"] for row in audit] == ["normal", "attack", "attack", "normal"]
    assert audit[1]["attack_step_labels"] == ["attacker_change_user", "escalate"]
    assert audit[1]["labeling_rules"]["escalate"] == ["attacker.escalate.audit.su.login"]
    assert base64.b64decode(audit[1]["raw_event_base64"]) == b"user escalated"
    assert {row["group_id"] for row in records} == {"shaw"}
    assert not any("unpaired_host" in row["source_log_path"] for row in records)

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["source_archive_sha256"] == report["source_archive_sha256"]
    assert len(manifest["events_jsonl_gzip_sha256"]) == 64
    assert manifest["events_jsonl_gzip_size_bytes"] == (output / "events.jsonl.gz").stat().st_size
    assert manifest["archive_member_count"] == 5
    assert manifest["label_row_count"] == 2
    assert len(manifest["file_manifest"]) == 2
    assert all(len(row["log_sha256"]) == 64 for row in manifest["file_manifest"])
    assert all(len(row["labels_sha256"]) == 64 for row in manifest["file_manifest"])
    assert (output / "events.jsonl.gz").stat().st_size > 0


def test_ait_adapter_rejects_existing_output_directory_without_overwriting(tmp_path: Path):
    archive = _build_archive(tmp_path / "archive.zip")
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "sentinel.txt"
    sentinel.write_text("preserve", encoding="utf-8")

    with pytest.raises(AitDatasetError, match="already exists"):
        export_ait_archive(archive, output, testbed="shaw")

    assert sentinel.read_text(encoding="utf-8") == "preserve"


def test_ait_adapter_rejects_label_file_without_exact_gather_pair(tmp_path: Path):
    archive_path = tmp_path / "missing-pair.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("shaw/labels/host/logs/audit.log", "")
    with pytest.raises(AitDatasetError, match="no mirrored gather log"):
        export_ait_archive(archive_path, tmp_path / "out", testbed="shaw")


@pytest.mark.parametrize(
    "label_text,error",
    [
        ('{"line": 0, "labels": ["attack"]}\n', "positive integer"),
        ('{"line": true, "labels": ["attack"]}\n', "positive integer"),
        ('{"line": 1, "labels": []}\n', "unique non-empty strings"),
        ('{"line": 1, "labels": ["attack"], "labels": ["other"]}\n', "duplicate JSON object key"),
        ('{"line": 99, "labels": ["attack"]}\n', "exceeds"),
        ('{"line": 1, "labels": ["attack"], "rules": {"other": ["rule"]}}\n', "do not match labels"),
    ],
)
def test_ait_adapter_rejects_malformed_or_out_of_range_ground_truth(
    tmp_path: Path, label_text: str, error: str
):
    archive = _build_archive(tmp_path / "invalid.zip", label_text=label_text, include_pair=False)
    with pytest.raises(AitDatasetError, match=error):
        export_ait_archive(archive, tmp_path / "out", testbed="shaw")
    assert not (tmp_path / "out").exists()


def test_ait_adapter_rejects_noncanonical_zip_paths(tmp_path: Path):
    archive_path = tmp_path / "traversal.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("../shaw/labels/host/logs/audit.log", "")
    with pytest.raises(AitDatasetError, match="not canonical"):
        export_ait_archive(archive_path, tmp_path / "out", testbed="shaw")


def test_ait_adapter_enforces_archive_and_expanded_member_budgets(tmp_path: Path):
    archive = _build_archive(tmp_path / "bounded.zip")
    with pytest.raises(AitDatasetError, match="compressed-byte limit"):
        export_ait_archive(
            archive, tmp_path / "out-archive", testbed="shaw", max_archive_bytes=10
        )
    with pytest.raises(AitDatasetError, match="expanded-byte budget"):
        export_ait_archive(
            archive, tmp_path / "out-expanded", testbed="shaw", max_total_expanded_bytes=20
        )
    assert not (tmp_path / "out-archive").exists()
    assert not (tmp_path / "out-expanded").exists()


def test_ait_adapter_rejects_invalid_testbed_identifier(tmp_path: Path):
    archive = _build_archive(tmp_path / "testbed.zip")
    with pytest.raises(AitDatasetError, match="simple lowercase identifier"):
        export_ait_archive(archive, tmp_path / "out", testbed="../shaw")



def test_ait_adapter_rejects_oversized_log_line(tmp_path: Path):
    archive = tmp_path / "large-line.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr("shaw/gather/host/logs/audit.log", "123456789\n")
        zipped.writestr("shaw/labels/host/logs/audit.log", "")
    with pytest.raises(AitDatasetError, match="log line exceeds"):
        export_ait_archive(archive, tmp_path / "out", testbed="shaw", max_event_line_bytes=8)
    assert not (tmp_path / "out").exists()


def test_ait_adapter_rejects_oversized_label_line(tmp_path: Path):
    archive = tmp_path / "large-label-line.zip"
    oversized = json.dumps({"line": 1, "labels": ["attack"]}) + (" " * 30) + "\n"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr("shaw/gather/host/logs/audit.log", "event\n")
        zipped.writestr("shaw/labels/host/logs/audit.log", oversized)
    with pytest.raises(AitDatasetError, match="ground-truth line exceeds"):
        export_ait_archive(archive, tmp_path / "out", testbed="shaw", max_event_line_bytes=16)
    assert not (tmp_path / "out").exists()


def test_ait_adapter_rejects_label_row_limit_before_emitting_output(tmp_path: Path):
    archive = _build_archive(tmp_path / "label-count.zip")
    with pytest.raises(AitDatasetError, match="record limit"):
        export_ait_archive(archive, tmp_path / "out", testbed="shaw", max_label_rows_per_file=1)
    assert not (tmp_path / "out").exists()


def test_ait_adapter_rejects_total_event_limit_before_emitting_output(tmp_path: Path):
    archive = _build_archive(tmp_path / "event-count.zip")
    with pytest.raises(AitDatasetError, match="event limit"):
        export_ait_archive(archive, tmp_path / "out", testbed="shaw", max_total_events=2)
    assert not (tmp_path / "out").exists()


def test_ait_adapter_bounds_zip_central_directory_member_count(tmp_path: Path):
    archive = _build_archive(tmp_path / "many-members.zip")
    with pytest.raises(AitDatasetError, match="member limit"):
        export_ait_archive(archive, tmp_path / "out", testbed="shaw", max_archive_members=2)
    assert not (tmp_path / "out").exists()


def test_ait_adapter_rejects_archive_symlink(tmp_path: Path):
    archive = _build_archive(tmp_path / "original.zip")
    symlink = tmp_path / "linked.zip"
    try:
        symlink.symlink_to(archive)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    with pytest.raises(AitDatasetError, match="symbolic link"):
        export_ait_archive(symlink, tmp_path / "out", testbed="shaw")



def test_ait_adapter_refuses_archive_with_multiple_testbed_roots(tmp_path: Path):
    archive = tmp_path / "multi-testbed.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr("shaw/gather/host/logs/audit.log", "one\n")
        zipped.writestr("shaw/labels/host/logs/audit.log", "")
        zipped.writestr("wilson/gather/host/logs/audit.log", "two\n")
        zipped.writestr("wilson/labels/host/logs/audit.log", "")
    with pytest.raises(AitDatasetError, match="do not match the requested testbed"):
        export_ait_archive(archive, tmp_path / "out", testbed="shaw")
    assert not (tmp_path / "out").exists()


def test_ait_adapter_preserves_non_utf8_source_line_bytes(tmp_path: Path):
    archive = tmp_path / "binary-line.zip"
    raw = b"event-with-invalid-utf8-" + bytes([255, 254]) + b"\n"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr("shaw/gather/host/logs/audit.log", raw)
        zipped.writestr("shaw/labels/host/logs/audit.log", "")
    output = tmp_path / "out"
    export_ait_archive(archive, output, testbed="shaw")
    row = _read_events(output)[0]
    assert base64.b64decode(row["raw_event_base64"]) == raw.rstrip(b"\r\n")
    assert "\ufffd" in row["raw_event"]



def test_ait_adapter_enforces_global_label_row_budget_across_files(tmp_path: Path):
    archive = tmp_path / "global-label-row-limit.zip"
    one_label = json.dumps({"line": 1, "labels": ["attack"], "rules": {}}) + "\n"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        for host in ("host-a", "host-b"):
            zipped.writestr(f"shaw/gather/{host}/logs/audit.log", "event\n")
            zipped.writestr(f"shaw/labels/{host}/logs/audit.log", one_label)
    with pytest.raises(AitDatasetError, match="archive exceeds the 1-label-row limit"):
        export_ait_archive(
            archive,
            tmp_path / "out",
            testbed="shaw",
            max_label_rows_per_file=10,
            max_total_label_rows=1,
        )
    assert not (tmp_path / "out").exists()
