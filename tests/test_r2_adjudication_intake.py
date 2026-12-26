import csv
import hashlib

import pytest

from eval.validate_r2_adjudication_intake import EXPECTED_COLUMNS, validate_intake


def _write_protocol(path):
    path.write_text("frozen protocol\n", encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _row(protocol_sha):
    return {
        "protocol_id": "R2-v1",
        "protocol_sha256": protocol_sha,
        "execution_group_id": "group-001",
        "case_id": "case-001",
        "source_uri": "https://example.invalid/source",
        "source_license": "CC0-1.0",
        "source_sha256": "a" * 64,
        "execution_manifest_sha256": "b" * 64,
        "ground_truth_label": "malicious",
        "adjudication_basis": "independent source-level review",
        "label_evidence_uri": "https://example.invalid/evidence",
        "label_evidence_sha256": "c" * 64,
        "reviewer_1_id": "reviewer-a",
        "reviewer_1_label": "malicious",
        "reviewer_2_id": "reviewer-b",
        "reviewer_2_label": "malicious",
        "reviewers_blinded_to_verifier": "true",
        "verifier_outputs_withheld_from_labelers": "true",
        "adjudicator_id": "",
        "adjudicator_label": "",
        "split": "train",
    }


def _write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EXPECTED_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def test_header_only_template_is_explicitly_not_admitted(tmp_path):
    protocol = tmp_path / "protocol.md"
    _write_protocol(protocol)
    intake = tmp_path / "intake.csv"
    _write_csv(intake, [])

    report = validate_intake(intake, protocol)

    assert report["rows"] == 0
    assert report["intake_status"] == "EMPTY_NO_ADJUDICATIONS"
    assert report["admission_decision"] == "NOT_ADMITTED"


def test_valid_metadata_stays_pending_independent_custodian_review(tmp_path):
    protocol = tmp_path / "protocol.md"
    digest = _write_protocol(protocol)
    intake = tmp_path / "intake.csv"
    _write_csv(intake, [_row(digest)])

    report = validate_intake(intake, protocol)

    assert report["rows"] == 1
    assert report["distinct_execution_groups"] == 1
    assert report["label_counts"] == {"malicious": 1}
    assert report["intake_status"] == "METADATA_VALID_PENDING_INDEPENDENT_CUSTODIAN_REVIEW"
    assert report["admission_decision"] == "NOT_ADMITTED"


def test_rejects_reused_execution_group_and_source_hash(tmp_path):
    protocol = tmp_path / "protocol.md"
    digest = _write_protocol(protocol)
    intake = tmp_path / "intake.csv"
    first = _row(digest)
    second = _row(digest)
    second["case_id"] = "case-002"
    second["execution_manifest_sha256"] = "d" * 64
    _write_csv(intake, [first, second])

    with pytest.raises(ValueError, match="duplicate execution group"):
        validate_intake(intake, protocol)


def test_disagreement_requires_distinct_third_adjudicator(tmp_path):
    protocol = tmp_path / "protocol.md"
    digest = _write_protocol(protocol)
    intake = tmp_path / "intake.csv"
    row = _row(digest)
    row["reviewer_2_label"] = "benign"
    row["ground_truth_label"] = "malicious"
    row["adjudicator_id"] = "reviewer-a"
    _write_csv(intake, [row])

    with pytest.raises(ValueError, match="distinct third adjudicator"):
        validate_intake(intake, protocol)


def test_rejects_non_blinded_review_and_wrong_protocol_hash(tmp_path):
    protocol = tmp_path / "protocol.md"
    digest = _write_protocol(protocol)
    intake = tmp_path / "intake.csv"
    row = _row(digest)
    row["protocol_sha256"] = "0" * 64
    row["reviewers_blinded_to_verifier"] = "false"
    _write_csv(intake, [row])

    with pytest.raises(ValueError, match="protocol_sha256.*blinded_to_verifier"):
        validate_intake(intake, protocol)


def test_disagreement_accepts_distinct_third_adjudicator(tmp_path):
    protocol = tmp_path / "protocol.md"
    digest = _write_protocol(protocol)
    intake = tmp_path / "intake.csv"
    row = _row(digest)
    row["reviewer_2_label"] = "benign"
    row["adjudicator_id"] = "reviewer-c"
    row["adjudicator_label"] = "unknown"
    row["ground_truth_label"] = "unknown"
    _write_csv(intake, [row])

    report = validate_intake(intake, protocol)

    assert report["label_counts"] == {"unknown": 1}
    assert report["admission_decision"] == "NOT_ADMITTED"
