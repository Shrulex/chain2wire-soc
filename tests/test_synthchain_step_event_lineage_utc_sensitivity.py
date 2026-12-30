import csv
import hashlib
import io
import json
import zipfile

from eval.audit_synthchain_step_event_lineage_utc_sensitivity import audit_sensitivity


RAW_PATH = "SynthChain-CCS26-AE/sanidata/sc1/windows/proc.csv"
STEP_PATH = "SynthChain-CCS26-AE/ana/case_evidence/SC1_step_events/INSTALL.csv"
SOURCE_FILE = "/Users/researcher/sanidata/sc1/windows/proc.csv"


def _fixture(tmp_path, raw_timestamp, step_timestamp):
    raw = io.StringIO(newline="")
    writer = csv.writer(raw)
    writer.writerow(["timestamp", "ProcessId", "CommandLine", "User"])
    writer.writerow([raw_timestamp, "42", "python setup.py", "builder"])
    step = io.StringIO(newline="")
    writer = csv.writer(step)
    writer.writerow(["ts", "source", "step", "cmdline", "user", "pid", "source_file"])
    writer.writerow([step_timestamp, "azure_process", "INSTALL", "python setup.py", "builder", "42", SOURCE_FILE])
    raw_bytes, step_bytes = raw.getvalue().encode(), step.getvalue().encode()
    archive_path = tmp_path / "archive.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(RAW_PATH, raw_bytes)
        archive.writestr(STEP_PATH, step_bytes)
    manifest = {
        "files": {"SynthChain-CCS26-AE.zip": {"sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest()}},
        "members": [
            {"path": RAW_PATH, "directory": False, "sha256": hashlib.sha256(raw_bytes).hexdigest()},
            {"path": STEP_PATH, "directory": False, "sha256": hashlib.sha256(step_bytes).hexdigest()},
        ],
    }
    audit_path = tmp_path / "audit.json"
    audit_path.write_text(json.dumps(manifest), encoding="utf-8")
    return archive_path, audit_path


def test_naive_step_timestamp_utc_assumption_is_measured_not_hidden(tmp_path):
    archive, manifest = _fixture(
        tmp_path,
        raw_timestamp="2026-01-01T00:00:00Z",
        step_timestamp="2026-01-01T00:00:00",
    )
    result = audit_sensitivity(str(archive), str(manifest))
    assert result["utc_policy"]["exact_one_to_one_candidate_rows"] == 1
    assert result["distinct_policy"]["exact_one_to_one_candidate_rows"] == 0
    assert result["candidate_overlap"] == {
        "shared_unique_candidate_rows": 0,
        "utc_only_unique_candidate_rows": 1,
        "distinct_only_unique_candidate_rows": 0,
    }
    assert result["utc_normalization_assumption"]["status"] == "ASSUMPTION_REQUIRES_INDEPENDENT_REVIEW"
    assert result["conservative_policy"]["status"] == "NAIVE_TIMESTAMPS_KEPT_SEPARATE"
    assert result["admission_decision"] == "NOT_ADMITTED"


def test_same_naive_time_basis_matches_without_cross_zone_assumption(tmp_path):
    archive, manifest = _fixture(
        tmp_path,
        raw_timestamp="2026-01-01T00:00:00",
        step_timestamp="2026-01-01T00:00:00",
    )
    result = audit_sensitivity(str(archive), str(manifest))
    assert result["utc_policy"]["exact_one_to_one_candidate_rows"] == 1
    assert result["distinct_policy"]["exact_one_to_one_candidate_rows"] == 1
    assert result["candidate_overlap"]["shared_unique_candidate_rows"] == 1
    assert result["candidate_overlap"]["utc_only_unique_candidate_rows"] == 0
