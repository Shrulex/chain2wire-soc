from __future__ import annotations

import csv
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from eval.build_synthchain_lineage_review_packet import COMMON_FIELDS, FIELDS
from eval.validate_synthchain_lineage_review import validate_submissions


def _write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _fixtures(tmp_path: Path):
    archive_path = tmp_path / "synthchain.zip"
    raw_line = b'{"event":"candidate"}\n'
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("logs/eve.json", raw_line + b'{"event":"other"}\n')
    line_hash = hashlib.sha256(raw_line).hexdigest()
    common = {
        "blind_sample_id": "sample-candidate",
        "review_task": "VERIFY_PROPOSED_LINK",
        "step_file": "SC4/OUTBOUND_CONN.csv",
        "step_row": "1",
        "step_event_row_sha256": "a" * 64,
        "source_archive_member": "logs/eve.json",
        "proposed_raw_line_number_1_indexed": "1",
        "proposed_raw_line_sha256": line_hash,
        "verified_source_archive_member": "logs/eve.json",
        "verified_raw_line_number_1_indexed": "1",
        "verified_raw_line_sha256": line_hash,
    }
    unresolved = {
        "blind_sample_id": "sample-unresolved",
        "review_task": "LOCATE_OR_EXPLAIN_UNRESOLVED",
        "step_file": "SC1/AUTH.csv",
        "step_row": "2",
        "step_event_row_sha256": "b" * 64,
        "source_archive_member": "logs/eve.json",
        "proposed_raw_line_number_1_indexed": "",
        "proposed_raw_line_sha256": "",
        "verified_source_archive_member": "",
        "verified_raw_line_number_1_indexed": "",
        "verified_raw_line_sha256": "",
    }
    template_rows = [
        {**common, "reviewer_1_verdict": "", "reviewer_2_verdict": "", "adjudicator_verdict": "", "review_notes": ""},
        {**unresolved, "reviewer_1_verdict": "", "reviewer_2_verdict": "", "adjudicator_verdict": "", "review_notes": ""},
    ]
    template = tmp_path / "R1_LINEAGE_BLINDED_REVIEW.csv"
    _write_csv(template, FIELDS, template_rows)
    reviewer1 = tmp_path / "R1_LINEAGE_REVIEWER_1.csv"
    reviewer2 = tmp_path / "R1_LINEAGE_REVIEWER_2.csv"
    rows1 = [
        {**common, "reviewer_1_verdict": "VERIFIED_UNIQUE", "review_notes": "Exact archive line hash verified."},
        {**unresolved, "reviewer_1_verdict": "NO_MATCH", "review_notes": "No exact event found in the referenced member."},
    ]
    rows2 = [
        {**common, "reviewer_2_verdict": "VERIFIED_UNIQUE", "review_notes": "Exact archive line hash verified."},
        {**unresolved, "reviewer_2_verdict": "AMBIGUOUS_MULTIPLE", "review_notes": "Two candidate records require adjudication."},
    ]
    _write_csv(reviewer1, COMMON_FIELDS + ["reviewer_1_verdict", "review_notes"], rows1)
    _write_csv(reviewer2, COMMON_FIELDS + ["reviewer_2_verdict", "review_notes"], rows2)
    manifest = tmp_path / "R1_LINEAGE_REVIEW_PACKET_MANIFEST.json"
    manifest.write_text(json.dumps({
        "source_archive_sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        "review_packet_sha256": hashlib.sha256(template.read_bytes()).hexdigest(),
    }), encoding="utf-8")
    return template, reviewer1, reviewer2, archive_path, manifest


def test_valid_reviewer_submissions_verify_raw_line_and_report_agreement(tmp_path):
    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    output = tmp_path / "validation.json"
    report = validate_submissions(template, reviewer1, reviewer2, archive, manifest, output)
    assert output.is_file()
    assert report["reviewer_rows"] == 2
    assert report["verified_raw_lines"] == {"reviewer_1": 1, "reviewer_2": 1}
    assert report["agreement"]["VERIFY_PROPOSED_LINK"]["raw_agreement"] == 1.0
    assert report["agreement"]["LOCATE_OR_EXPLAIN_UNRESOLVED"]["disagreement_count"] == 1
    assert report["admission_decision"].startswith("NOT_ADMITTED")


def test_reviewer_submission_rejects_raw_line_hash_mismatch(tmp_path):
    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    with reviewer1.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
        fields = list(rows[0])
    rows[0]["verified_raw_line_sha256"] = "0" * 64
    _write_csv(reviewer1, fields, rows)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        validate_submissions(template, reviewer1, reviewer2, archive, manifest)


def test_reviewer_submission_rejects_changed_identity_or_sample_set(tmp_path):
    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    with reviewer1.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
        fields = list(rows[0])
    rows[0]["step_row"] = "99"
    _write_csv(reviewer1, fields, rows)
    with pytest.raises(ValueError, match="changed identity field"):
        validate_submissions(template, reviewer1, reviewer2, archive, manifest)


def test_reviewer_submission_rejects_invalid_verdict_and_missing_evidence(tmp_path):
    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    with reviewer1.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
        fields = list(rows[0])
    rows[1]["reviewer_1_verdict"] = "MAYBE"
    _write_csv(reviewer1, fields, rows)
    with pytest.raises(ValueError, match="invalid reviewer 1 verdict"):
        validate_submissions(template, reviewer1, reviewer2, archive, manifest)

    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    with reviewer1.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
        fields = list(rows[0])
    rows[0]["verified_raw_line_sha256"] = ""
    _write_csv(reviewer1, fields, rows)
    with pytest.raises(ValueError, match="VERIFIED_UNIQUE requires"):
        validate_submissions(template, reviewer1, reviewer2, archive, manifest)


def test_reviewer_submission_rejects_cross_reviewer_verdict_column(tmp_path):
    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    with reviewer1.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
        fields = list(rows[0]) + ["reviewer_2_verdict"]
    for row in rows:
        row["reviewer_2_verdict"] = ""
    _write_csv(reviewer1, fields, rows)
    with pytest.raises(ValueError, match="columns do not match"):
        validate_submissions(template, reviewer1, reviewer2, archive, manifest)


def test_reviewer_submission_rejects_wrong_pinned_archive_or_template_manifest(tmp_path):
    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    manifest.write_text(json.dumps({
        "source_archive_sha256": "0" * 64,
        "review_packet_sha256": hashlib.sha256(template.read_bytes()).hexdigest(),
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="pinned archive SHA-256"):
        validate_submissions(template, reviewer1, reviewer2, archive, manifest)

    template, reviewer1, reviewer2, archive, manifest = _fixtures(tmp_path)
    manifest.write_text(json.dumps({
        "source_archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "review_packet_sha256": "0" * 64,
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="custodian template SHA-256"):
        validate_submissions(template, reviewer1, reviewer2, archive, manifest)
