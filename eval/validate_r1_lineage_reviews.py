"""Validate two independent R1 reviewer CSVs and calculate agreement.

This checks file integrity and reviewer agreement only. It cannot authenticate
reviewers, verify source bytes, establish publisher timestamp semantics, or
admit the SynthChain dataset.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

COMMON = (
    "blind_sample_id", "review_task", "step_file", "step_row",
    "step_event_row_sha256", "source_archive_member",
    "proposed_raw_line_number_1_indexed", "proposed_raw_line_sha256",
    "candidate_count", "candidate_raw_record_locators_json",
)
VERDICTS = {
    "CONFIRMED_EXACT", "INCORRECT_LINK", "AMBIGUOUS_MULTIPLE",
    "UNRESOLVED", "INSUFFICIENT_EVIDENCE",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path, reviewer: int) -> dict[str, dict[str, str]]:
    verdict = f"reviewer_{reviewer}_verdict"
    expected = (*COMMON, verdict, "review_notes")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != expected:
            raise ValueError(f"{path}: columns do not match reviewer {reviewer} schema")
        rows: dict[str, dict[str, str]] = {}
        for line, row in enumerate(reader, start=2):
            blind_id = (row.get("blind_sample_id") or "").strip()
            decision = (row.get(verdict) or "").strip()
            if not blind_id or blind_id in rows:
                raise ValueError(f"{path}: missing or duplicate blind_sample_id at line {line}")
            if decision not in VERDICTS:
                raise ValueError(f"{path}: invalid/missing reviewer {reviewer} verdict at line {line}")
            rows[blind_id] = {key: (value or "").strip() for key, value in row.items() if key}
    return rows


def _kappa(a: list[str], b: list[str]) -> float | None:
    if not a:
        return None
    labels = sorted(VERDICTS)
    observed = sum(x == y for x, y in zip(a, b)) / len(a)
    pa = {label: sum(x == label for x in a) / len(a) for label in labels}
    pb = {label: sum(x == label for x in b) / len(b) for label in labels}
    expected = sum(pa[label] * pb[label] for label in labels)
    return (observed - expected) / (1 - expected) if expected < 1 else (1.0 if observed == 1 else 0.0)


def compare_reviews(reviewer_1_path: Path, reviewer_2_path: Path) -> dict[str, Any]:
    one = _read(reviewer_1_path, 1)
    two = _read(reviewer_2_path, 2)
    if set(one) != set(two):
        raise ValueError("reviewer files must contain exactly the same blind_sample_id set")
    ids = sorted(one)
    for blind_id in ids:
        for field in COMMON:
            if one[blind_id].get(field, "") != two[blind_id].get(field, ""):
                raise ValueError(f"reviewer metadata mismatch for {blind_id}: {field}")
    a = [one[item]["reviewer_1_verdict"] for item in ids]
    b = [two[item]["reviewer_2_verdict"] for item in ids]
    disagreements = [
        {"blind_sample_id": item, "reviewer_1_verdict": one[item]["reviewer_1_verdict"],
         "reviewer_2_verdict": two[item]["reviewer_2_verdict"]}
        for item in ids if one[item]["reviewer_1_verdict"] != two[item]["reviewer_2_verdict"]
    ]
    raw = 1 - len(disagreements) / len(ids) if ids else None
    return {
        "reviewer_1_sha256": sha256(reviewer_1_path),
        "reviewer_2_sha256": sha256(reviewer_2_path),
        "common_blind_sample_ids": len(ids),
        "raw_percent_agreement": raw,
        "cohen_kappa": _kappa(a, b),
        "verdict_counts_reviewer_1": {label: a.count(label) for label in sorted(VERDICTS)},
        "verdict_counts_reviewer_2": {label: b.count(label) for label in sorted(VERDICTS)},
        "disagreement_count": len(disagreements),
        "disagreements": disagreements,
        "admission_decision": "NOT_ADMITTED_PENDING_THIRD_PARTY_ADJUDICATION_AND_CUSTODIAN_ATTESTATION",
        "limitations": [
            "agreement statistics do not authenticate reviewer identity or independence",
            "agreement does not prove source-record linkage correctness",
            "publisher/custodian timestamp semantics confirmation remains required",
            "a distinct third adjudicator must resolve disagreements; unresolved cases remain unresolved",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer-1", type=Path, required=True)
    parser.add_argument("--reviewer-2", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/research/r1-review-agreement.json"))
    args = parser.parse_args()
    report = compare_reviews(args.reviewer_1, args.reviewer_2)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
