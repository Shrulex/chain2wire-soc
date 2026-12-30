import csv

import pytest

from eval.validate_r1_lineage_reviews import COMMON, compare_reviews


def _write(path, reviewer, verdicts):
    fieldnames = [*COMMON, f"reviewer_{reviewer}_verdict", "review_notes"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for blind_id, verdict in verdicts:
            row = {field: "" for field in fieldnames}
            row.update({
                "blind_sample_id": blind_id,
                "review_task": "VERIFY_PROPOSED_LINK",
                "step_file": "case.csv",
                "step_row": "1",
                "step_event_row_sha256": "a" * 64,
                "source_archive_member": "SC4/example.csv",
                "candidate_count": "1",
                f"reviewer_{reviewer}_verdict": verdict,
            })
            writer.writerow(row)


def test_review_agreement_and_disagreement_are_reported(tmp_path):
    one, two = tmp_path / "r1.csv", tmp_path / "r2.csv"
    _write(one, 1, [("a", "CONFIRMED_EXACT"), ("b", "UNRESOLVED")])
    _write(two, 2, [("a", "CONFIRMED_EXACT"), ("b", "INCORRECT_LINK")])
    report = compare_reviews(one, two)
    assert report["common_blind_sample_ids"] == 2
    assert report["raw_percent_agreement"] == 0.5
    assert report["disagreement_count"] == 1
    assert report["admission_decision"].startswith("NOT_ADMITTED")


def test_reviewer_packets_must_have_same_blind_ids(tmp_path):
    one, two = tmp_path / "r1.csv", tmp_path / "r2.csv"
    _write(one, 1, [("a", "CONFIRMED_EXACT")])
    _write(two, 2, [("b", "CONFIRMED_EXACT")])
    with pytest.raises(ValueError, match="same blind_sample_id"):
        compare_reviews(one, two)


def test_invalid_verdict_fails_closed(tmp_path):
    one, two = tmp_path / "r1.csv", tmp_path / "r2.csv"
    _write(one, 1, [("a", "YES")])
    _write(two, 2, [("a", "CONFIRMED_EXACT")])
    with pytest.raises(ValueError, match="invalid/missing"):
        compare_reviews(one, two)
