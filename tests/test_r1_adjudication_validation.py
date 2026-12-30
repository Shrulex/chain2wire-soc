import csv

import pytest

from eval.validate_r1_adjudication import FIELDS, validate_adjudication
from eval.validate_r1_lineage_reviews import COMMON


def _review(path, reviewer, decisions):
    fields = [*COMMON, f"reviewer_{reviewer}_verdict", "review_notes"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for blind_id, verdict in decisions:
            row = {field: "" for field in fields}
            row.update({"blind_sample_id": blind_id, "review_task": "VERIFY_PROPOSED_LINK",
                        "step_event_row_sha256": "a" * 64,
                        f"reviewer_{reviewer}_verdict": verdict})
            writer.writerow(row)


def _adjudication(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for blind_id, v1, v2, adjudicator in rows:
            writer.writerow({
                "blind_sample_id": blind_id, "reviewer_1_verdict": v1,
                "reviewer_2_verdict": v2, "adjudicator_id": adjudicator,
                "adjudicator_verdict": "CONFIRMED_EXACT",
                "adjudication_rationale": "source line independently inspected",
                "evidence_reference": "source://record/1",
                "adjudication_date_utc": "2026-12-31T00:00:00Z",
            })


def test_r1_adjudication_requires_and_validates_all_disagreements(tmp_path):
    one, two, adj = tmp_path / "one.csv", tmp_path / "two.csv", tmp_path / "adj.csv"
    _review(one, 1, [("a", "CONFIRMED_EXACT"), ("b", "UNRESOLVED")])
    _review(two, 2, [("a", "INCORRECT_LINK"), ("b", "UNRESOLVED")])
    _adjudication(adj, [("a", "CONFIRMED_EXACT", "INCORRECT_LINK", "reviewer-3")])
    result = validate_adjudication(one, two, adj, "reviewer-1", "reviewer-2")
    assert result["adjudicated_disagreements"] == 1
    assert result["admission_decision"].startswith("NOT_ADMITTED")


def test_r1_adjudication_fails_when_disagreement_missing(tmp_path):
    one, two, adj = tmp_path / "one.csv", tmp_path / "two.csv", tmp_path / "adj.csv"
    _review(one, 1, [("a", "CONFIRMED_EXACT")])
    _review(two, 2, [("a", "INCORRECT_LINK")])
    _adjudication(adj, [])
    with pytest.raises(ValueError, match="missing adjudication"):
        validate_adjudication(one, two, adj, "reviewer-1", "reviewer-2")


def test_r1_adjudicator_must_be_third_person(tmp_path):
    one, two, adj = tmp_path / "one.csv", tmp_path / "two.csv", tmp_path / "adj.csv"
    _review(one, 1, [("a", "CONFIRMED_EXACT")])
    _review(two, 2, [("a", "INCORRECT_LINK")])
    _adjudication(adj, [("a", "CONFIRMED_EXACT", "INCORRECT_LINK", "reviewer-1")])
    with pytest.raises(ValueError, match="distinct"):
        validate_adjudication(one, two, adj, "reviewer-1", "reviewer-2")
