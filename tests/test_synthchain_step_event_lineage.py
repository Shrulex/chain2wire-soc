import csv
import hashlib
import io
import json
import zipfile

import pytest

from eval.audit_synthchain_step_event_lineage import audit, _publisher_timestamp_contract, _timestamp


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


def test_suricata_jsonl_exact_network_tuple_candidate(tmp_path):
    import hashlib
    import io
    import zipfile

    step_path = "SynthChain-CCS26-AE/ana/case_evidence/SC4_step_events/OUTBOUND_CONN.csv"
    raw_path = "SynthChain-CCS26-AE/sanidata/sc4/eve.json"
    source = "/Users/researcher/sanidata/sc4/eve.json"
    raw_line = (json.dumps({
        "timestamp": "2026-01-01T00:00:00Z",
        "src_ip": "192.0.2.10", "src_port": 50000,
        "dest_ip": "198.51.100.20", "dest_port": 443, "proto": "TCP"
    }) + "\n").encode()
    step = io.StringIO(newline="")
    writer = csv.writer(step)
    writer.writerow(["ts", "source", "step", "src_ip", "src_port", "dst_ip", "dst_port", "proto", "source_file"])
    writer.writerow(["2026-01-01T00:00:00+00:00", "suricata", "OUTBOUND_CONN",
                     "192.0.2.10", "50000", "198.51.100.20", "443", "TCP", source])
    step_bytes = step.getvalue().encode()
    archive_path = tmp_path / "jsonl.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(raw_path, raw_line)
        archive.writestr(step_path, step_bytes)
    members = [
        {"path": raw_path, "directory": False, "sha256": hashlib.sha256(raw_line).hexdigest()},
        {"path": step_path, "directory": False, "sha256": hashlib.sha256(step_bytes).hexdigest()},
    ]
    manifest = {
        "files": {"SynthChain-CCS26-AE.zip": {"sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest()}},
        "members": members,
    }
    audit_path = tmp_path / "jsonl-audit.json"
    audit_path.write_text(json.dumps(manifest), encoding="utf-8")
    result = audit(str(archive_path), str(audit_path))
    assert result["status_counts"] == {"CANDIDATE_UNIQUE": 1}
    assert result["rows"][0]["raw_line_number_1_indexed"] == 1
    assert result["rows"][0]["matched_fields"] == ["dst_ip", "dst_port", "proto", "src_ip", "src_port"]


def test_outbound_network_tuple_matches_at_shared_timestamp_precision(tmp_path):
    raw_path = "SynthChain-CCS26-AE/sanidata/sc4/eve.json"
    step_path = "SynthChain-CCS26-AE/ana/case_evidence/SC4_step_events/OUTBOUND_CONN.csv"
    source = "/Users/researcher/sanidata/sc4/eve.json"
    raw_line = (json.dumps({
        "timestamp": "2026-01-01T00:00:00.123456Z",
        "src_ip": "192.0.2.10", "src_port": 50000,
        "dest_ip": "198.51.100.20", "dest_port": 443, "proto": "TCP"
    }) + "\n").encode()
    step = io.StringIO(newline="")
    writer = csv.writer(step)
    writer.writerow(["ts", "source", "step", "src_ip", "src_port", "dst_ip", "dst_port", "proto", "source_file"])
    writer.writerow(["2026-01-01T00:00:00.123456789+00:00", "suricata", "OUTBOUND_CONN",
                     "192.0.2.10", "50000", "198.51.100.20", "443", "TCP", source])
    writer.writerow(["2026-01-01T00:00:00.123456789+00:00", "suricata", "OUTBOUND_CONN",
                     "192.0.2.10", "50000", "198.51.100.20", "443", "UDP", source])
    raw_bytes = raw_line
    step_bytes = step.getvalue().encode()
    archive_path = tmp_path / "precision.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(raw_path, raw_bytes)
        archive.writestr(step_path, step_bytes)
    members = [
        {"path": raw_path, "directory": False, "sha256": hashlib.sha256(raw_bytes).hexdigest()},
        {"path": step_path, "directory": False, "sha256": hashlib.sha256(step_bytes).hexdigest()},
    ]
    manifest = {
        "files": {"SynthChain-CCS26-AE.zip": {"sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest()}},
        "members": members,
    }
    audit_path = tmp_path / "precision-audit.json"
    audit_path.write_text(json.dumps(manifest), encoding="utf-8")
    result = audit(str(archive_path), str(audit_path))
    assert result["status_counts"] == {"CANDIDATE_UNIQUE": 1, "UNRESOLVED_NO_EXACT_CANDIDATE": 1}
    candidate = next(row for row in result["rows"] if row["status"] == "CANDIDATE_UNIQUE")
    assert candidate["timestamp_match_mode"] == "SHARED_PRECISION_6"
    assert candidate["timestamp_common_precision"] == 6


def test_timezone_naive_iso_and_azure_utc_columns_normalize_consistently():
    assert _timestamp("2025-12-15T14:59:38.427276") == _timestamp("2025-12-15T14:59:38.427276Z")
    assert _timestamp("22/04/2025, 14:17:00.474") == _timestamp("2025-04-22T14:17:00.474")

def test_publisher_timestamp_contract_is_hash_bound_and_explicit(tmp_path):
    archive_path = tmp_path / "publisher.zip"
    source = b"def parse_ts(values):\n    return pd.to_datetime(values, utc=True)\n"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("SynthChain-CCS26-AE/ana/parsing/utils.py", source)
    with zipfile.ZipFile(archive_path) as archive:
        result = _publisher_timestamp_contract(archive)
    assert result["status"] == "UTC_NORMALIZATION_EVIDENCE_FOUND"
    assert result["naive_iso_timestamps_interpreted_as_utc_by_publisher"] is True
    assert result["evidence"][0]["member_sha256"] == hashlib.sha256(source).hexdigest()
    assert result["evidence"][0]["utc_true_line_numbers"] == [2]


def test_publisher_timestamp_contract_fails_closed_when_no_utc_parser_is_found(tmp_path):
    archive_path = tmp_path / "publisher-no-utc.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("SynthChain-CCS26-AE/ana/parsing/utils.py", b"def parse_ts(values):\n    return pd.to_datetime(values)\n")
    with zipfile.ZipFile(archive_path) as archive:
        result = _publisher_timestamp_contract(archive)
    assert result["status"] == "UTC_NORMALIZATION_EVIDENCE_NOT_FOUND"
    assert result["naive_iso_timestamps_interpreted_as_utc_by_publisher"] is False
