"""Validate R1 third-party adjudication against two frozen reviewer files."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from eval.validate_r1_lineage_reviews import VERDICTS, _read

FIELDS = (
    "blind_sample_id", "reviewer_1_verdict", "reviewer_2_verdict",
    "adjudicator_id", "adjudicator_verdict", "adjudication_rationale",
    "evidence_reference", "adjudication_date_utc",
)


def validate_adjudication(reviewer_1: Path, reviewer_2: Path, adjudication: Path,
                          reviewer_1_id: str, reviewer_2_id: str) -> dict:
    if not reviewer_1_id or not reviewer_2_id or reviewer_1_id == reviewer_2_id:
        raise ValueError("two distinct reviewer IDs are required")
    one, two = _read(reviewer_1, 1), _read(reviewer_2, 2)
    if set(one) != set(two):
        raise ValueError("reviewers must have identical blind_sample_id sets")
    expected = {
        key for key in one
        if one[key]["reviewer_1_verdict"] != two[key]["reviewer_2_verdict"]
    }
    received = {}
    with adjudication.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("adjudication CSV does not match the frozen R1 adjudication schema")
        for line, raw in enumerate(reader, start=2):
            row = {key: (value or "").strip() for key, value in raw.items() if key}
            blind_id = row.get("blind_sample_id", "")
            if not blind_id or blind_id in received:
                raise ValueError(f"missing or duplicate blind_sample_id at line {line}")
            if row.get("adjudicator_id") in {"", reviewer_1_id, reviewer_2_id}:
                raise ValueError(f"adjudicator must be distinct from both reviewers at line {line}")
            if row.get("adjudicator_verdict") not in VERDICTS:
                raise ValueError(f"invalid adjudicator verdict at line {line}")
            for field in ("adjudication_rationale", "evidence_reference", "adjudication_date_utc"):
                if not row.get(field):
                    raise ValueError(f"missing {field} at line {line}")
            if blind_id not in expected:
                raise ValueError(f"adjudication supplied for non-disagreement or unknown ID: {blind_id}")
            if row["reviewer_1_verdict"] != one[blind_id]["reviewer_1_verdict"]:
                raise ValueError(f"reviewer 1 verdict mismatch for {blind_id}")
            if row["reviewer_2_verdict"] != two[blind_id]["reviewer_2_verdict"]:
                raise ValueError(f"reviewer 2 verdict mismatch for {blind_id}")
            received[blind_id] = row
    missing = sorted(expected - set(received))
    if missing:
        raise ValueError("missing adjudication for disagreements: " + ", ".join(missing))
    return {
        "reviewer_1_sha256": hashlib.sha256(reviewer_1.read_bytes()).hexdigest(),
        "reviewer_2_sha256": hashlib.sha256(reviewer_2.read_bytes()).hexdigest(),
        "adjudication_sha256": hashlib.sha256(adjudication.read_bytes()).hexdigest(),
        "reviewer_1_id": reviewer_1_id,
        "reviewer_2_id": reviewer_2_id,
        "adjudicated_disagreements": len(received),
        "unresolved_disagreements": [],
        "admission_decision": "NOT_ADMITTED_PENDING_PUBLISHER_TIMESTAMP_SEMANTICS_AND_CUSTODIAN_ATTESTATION",
        "limitations": [
            "the validator cannot authenticate reviewer or adjudicator identity",
            "the validator cannot verify the adjudication evidence reference or source bytes",
            "unresolved and ambiguous lineage rows remain unresolved; adjudication is not automatic source truth",
            "publisher/custodian timestamp semantics and source provenance confirmation remain required",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer-1", type=Path, required=True)
    parser.add_argument("--reviewer-2", type=Path, required=True)
    parser.add_argument("--adjudication", type=Path, required=True)
    parser.add_argument("--reviewer-1-id", required=True)
    parser.add_argument("--reviewer-2-id", required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/research/r1-adjudication-validation.json"))
    args = parser.parse_args()
    report = validate_adjudication(args.reviewer_1, args.reviewer_2, args.adjudication,
                                   args.reviewer_1_id, args.reviewer_2_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
