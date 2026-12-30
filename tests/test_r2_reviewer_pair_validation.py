import csv

import pytest

from eval.validate_r2_reviewer_pair import COMMON, compare_reviews


def _write(path, reviewer, rows):
    fields = [*COMMON, f"reviewer_{reviewer}_id", f"reviewer_{reviewer}_label"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for group, label in rows:
            row = {field: "" for field in fields}
            row.update({
                "protocol_id": "r2-v1",
                "protocol_sha256": "a" * 64,
                "execution_group_id": group,
                "case_id": "case-" + group,
                "source_uri": "https://example.invalid/" + group,
                "source_license": "CC-BY-4.0",
                "source_sha256": "b" * 64 if group == "g1" else "c" * 64,
                "execution_manifest_sha256": "d" * 64 if group == "g1" else "e" * 64,
                "adjudication_basis": "independent source evidence",
                "label_evidence_uri": "https://example.invalid/evidence/" + group,
                "label_evidence_sha256": "f" * 64 if group == "g1" else "0" * 64,
                "reviewers_blinded_to_verifier": "true",
                "verifier_outputs_withheld_from_labelers": "true",
                "split": "test",
                f"reviewer_{reviewer}_id": f"reviewer-{reviewer}",
                f"reviewer_{reviewer}_label": label,
            })
            writer.writerow(row)


def test_r2_pair_reports_agreement_and_disagreement(tmp_path):
    one, two = tmp_path / "one.csv", tmp_path / "two.csv"
    _write(one, 1, [("g1", "malicious"), ("g2", "benign")])
    _write(two, 2, [("g1", "malicious"), ("g2", "unknown")])
    report = compare_reviews(one, two)
    assert report["raw_percent_agreement"] == 0.5
    assert report["disagreement_count"] == 1
    assert report["admission_decision"].startswith("NOT_ADMITTED")


def test_r2_pair_rejects_different_group_sets(tmp_path):
    one, two = tmp_path / "one.csv", tmp_path / "two.csv"
    _write(one, 1, [("g1", "malicious")])
    _write(two, 2, [("g2", "malicious")])
    with pytest.raises(ValueError, match="same execution_group_id"):
        compare_reviews(one, two)


def test_r2_pair_rejects_metadata_mismatch(tmp_path):
    one, two = tmp_path / "one.csv", tmp_path / "two.csv"
    _write(one, 1, [("g1", "malicious")])
    _write(two, 2, [("g1", "malicious")])
    rows = list(csv.DictReader(two.open(encoding="utf-8")))
    rows[0]["source_sha256"] = "9" * 64
    with two.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ValueError, match="metadata mismatch"):
        compare_reviews(one, two)


def test_r2_pair_rejects_same_reviewer_identity(tmp_path):
    one, two = tmp_path / "one.csv", tmp_path / "two.csv"
    _write(one, 1, [("g1", "malicious")])
    _write(two, 2, [("g1", "malicious")])
    rows = list(csv.DictReader(two.open(encoding="utf-8")))
    rows[0]["reviewer_2_id"] = "reviewer-1"
    with two.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ValueError, match="distinct reviewer"):
        compare_reviews(one, two)
