import csv
import hashlib
import io
import json
import zipfile

import pytest

from eval.audit_synthchain_step_event_lineage import audit


STEP_PATH = "SynthChain-CCS26-AE/ana/case_evidence/SC1_step_events/INSTALL.csv"
RAW_PATH = "SynthChain-CCS26-AE/sanidata/sc1/windows/proc.csv"
SOURCE_FILE = "/Users/researcher/sanidata/sc1/windows/proc.csv"


def _fixture(tmp_path, *, raw_rows=1, step_rows=1):
    raw = io.StringIO(newline="")
    writer = csv.writer(raw)
    writer.writerow(["timestamp", "ProcessId", "CommandLine", "User"])
    for _ in range(raw_rows):
        writer.writerow(["2026-01-01T00:00:00Z", "42", "python setup.py", "builder"])
    step = io.StringIO(newline="")
    writer = csv.writer(step)
    writer.writerow(["ts", "source", "step", "cmdline", "user", "pid", "source_file"])
    for _ in range(step_rows):
        writer.writerow(["2026-01-01T00:00:00+00:00", "azure_process", "INSTALL",
                         "python setup.py", "builder", "42", SOURCE_FILE])
    raw_bytes, step_bytes = raw.getvalue().encode(), step.getvalue().encode()
    archive_path = tmp_path / "archive.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(RAW_PATH, raw_bytes)
        archive.writestr(STEP_PATH, step_bytes)
    members = [
        {"path": RAW_PATH, "directory": False, "sha256": hashlib.sha256(raw_bytes).hexdigest()},
        {"path": STEP_PATH, "directory": False, "sha256": hashlib.sha256(step_bytes).hexdigest()},
    ]
    manifest = {
        "files": {"SynthChain-CCS26-AE.zip": {"sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest()}},
        "members": members,
    }
    audit_path = tmp_path / "audit.json"
    audit_path.write_text(json.dumps(manifest), encoding="utf-8")
    return archive_path, audit_path


def test_exact_unique_event_linkage_candidate(tmp_path):
    archive, manifest = _fixture(tmp_path)
    result = audit(str(archive), str(manifest))
    assert result["step_event_rows"] == 1
    assert result["status_counts"] == {"CANDIDATE_UNIQUE": 1}
    assert result["exact_one_to_one_candidate_rows"] == 1
    row = result["rows"][0]
    assert row["status"] == "CANDIDATE_UNIQUE"
    assert row["raw_line_number_1_indexed"] == 2
    assert row["matched_fields"] == ["cmdline", "pid", "user"]


def test_duplicate_raw_records_remain_ambiguous(tmp_path):
    archive, manifest = _fixture(tmp_path, raw_rows=2)
    result = audit(str(archive), str(manifest))
    assert result["status_counts"] == {"AMBIGUOUS_MULTIPLE_RAW_RECORDS": 1}
    assert result["exact_one_to_one_candidate_rows"] == 0


def test_reused_raw_record_is_rejected_as_reverse_collision(tmp_path):
    archive, manifest = _fixture(tmp_path, step_rows=2)
    result = audit(str(archive), str(manifest))
    assert result["status_counts"] == {"REVERSE_COLLISION": 2}
    assert result["exact_one_to_one_candidate_rows"] == 0


def test_archive_hash_mismatch_fails_closed(tmp_path):
    archive, manifest = _fixture(tmp_path)
    data = json.loads(manifest.read_text())
    data["files"]["SynthChain-CCS26-AE.zip"]["sha256"] = "0" * 64
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="archive SHA-256"):
        audit(str(archive), str(manifest))
