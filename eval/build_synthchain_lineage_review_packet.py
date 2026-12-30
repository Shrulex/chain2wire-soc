"""Build a small, hash-only human review packet for SynthChain lineage candidates."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

COMMON_FIELDS = [
    "blind_sample_id", "review_task", "step_file", "step_row",
    "step_event_row_sha256", "source_archive_member",
    "proposed_raw_line_number_1_indexed", "proposed_raw_line_sha256",
    "candidate_count", "candidate_raw_record_locators_json",
]
FIELDS = COMMON_FIELDS + [
    "reviewer_1_verdict", "reviewer_2_verdict", "adjudicator_verdict", "review_notes",
]


def _sample(rows: list[dict[str, Any]], count: int, seed: int) -> list[dict[str, Any]]:
    if count <= 0 or not rows:
        return []
    rng = random.Random(seed)
    if len(rows) <= count:
        return sorted(rows, key=lambda item: (item["step_file"], item["step_row"]))
    return sorted(rng.sample(rows, count), key=lambda item: (item["step_file"], item["step_row"]))


def build_packet(audit_path: Path, output_dir: Path, *, seed: int = 20261230,
                 candidate_count: int = 100, ambiguous_count: int = 100,
                 unresolved_count: int = 100,
                 code_sha: str = "unspecified") -> dict[str, Any]:
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    rows = audit.get("rows", [])
    candidates = [row for row in rows if row.get("status") == "CANDIDATE_UNIQUE"]
    ambiguous = [row for row in rows if row.get("status") == "AMBIGUOUS_MULTIPLE_RAW_RECORDS"]
    unresolved = [row for row in rows if row.get("status") in {
        "UNRESOLVED_NO_EXACT_CANDIDATE", "UNRESOLVED_RAW_SCHEMA",
        "UNRESOLVED_RAW_FORMAT", "UNRESOLVED_MEMBER",
        "INSUFFICIENT_SHARED_IDENTIFIERS", "REVERSE_COLLISION",
    }]
    chosen_candidates = _sample(candidates, candidate_count, seed)
    chosen_ambiguous = _sample(ambiguous, ambiguous_count, seed + 1)
    chosen_unresolved = _sample(unresolved, unresolved_count, seed + 2)
    output_dir.mkdir(parents=True, exist_ok=True)
    combined = []
    task_groups = (
        ("VERIFY_PROPOSED_LINK", chosen_candidates),
        ("REVIEW_AMBIGUOUS_CANDIDATES", chosen_ambiguous),
        ("LOCATE_OR_EXPLAIN_UNRESOLVED", chosen_unresolved),
    )
    for task, chosen in task_groups:
        for row in chosen:
            identity = row["step_event_row_sha256"]
            blind_id = hashlib.sha256(f"{seed}:{identity}".encode()).hexdigest()[:20]
            if task == "VERIFY_PROPOSED_LINK":
                candidate_locators = [{
                    "raw_line_number_1_indexed": row.get("raw_line_number_1_indexed"),
                    "raw_line_sha256": row.get("raw_line_sha256"),
                    "matched_fields": row.get("matched_fields", []),
                }]
            else:
                candidate_locators = row.get("candidate_raw_records", [])
            combined.append({
                "blind_sample_id": blind_id,
                "review_task": task,
                "step_file": row["step_file"],
                "step_row": row["step_row"],
                "step_event_row_sha256": identity,
                "source_archive_member": row.get("source_archive_member", ""),
                "proposed_raw_line_number_1_indexed": row.get("raw_line_number_1_indexed", ""),
                "proposed_raw_line_sha256": row.get("raw_line_sha256", ""),
                "candidate_count": row.get("candidate_count", len(candidate_locators)),
                "candidate_raw_record_locators_json": json.dumps(candidate_locators, sort_keys=True, separators=(",", ":")),
                "reviewer_1_verdict": "",
                "reviewer_2_verdict": "",
                "adjudicator_verdict": "",
                "review_notes": "",
            })
    ordered = sorted(combined, key=lambda item: item["blind_sample_id"])
    output_path = output_dir / "R1_LINEAGE_BLINDED_REVIEW.csv"
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(ordered)

    reviewer_files = {}
    for reviewer_number in (1, 2):
        verdict_field = f"reviewer_{reviewer_number}_verdict"
        reviewer_path = output_dir / f"R1_LINEAGE_REVIEWER_{reviewer_number}.csv"
        reviewer_fields = COMMON_FIELDS + [verdict_field, "review_notes"]
        with reviewer_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=reviewer_fields)
            writer.writeheader()
            for row in ordered:
                writer.writerow({field: row.get(field, "") for field in reviewer_fields})
        reviewer_files[f"reviewer_{reviewer_number}"] = {
            "file": reviewer_path.name,
            "sha256": hashlib.sha256(reviewer_path.read_bytes()).hexdigest(),
            "rows": len(ordered),
            "included_verdict_field": verdict_field,
            "excluded_other_reviewer_verdict": f"reviewer_{3 - reviewer_number}_verdict",
        }
    manifest = {
        "schema_version": "1.0.0",
        "source_archive_sha256": audit.get("archive_sha256"),
        "source_audit_schema_version": audit.get("schema_version"),
        "review_packet_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "reviewer_files": reviewer_files,
        "generation_code_sha": code_sha,
        "seed": seed,
        "requested_candidate_sample": candidate_count,
        "requested_ambiguous_sample": ambiguous_count,
        "requested_unresolved_sample": unresolved_count,
        "actual_candidate_sample": len(chosen_candidates),
        "actual_ambiguous_sample": len(chosen_ambiguous),
        "actual_unresolved_sample": len(chosen_unresolved),
        "sampled_tasks": dict(Counter(row["review_task"] for row in combined)),
        "reviewer_instructions": [
            "Distribute reviewer 1 and reviewer 2 CSV files separately; never share a filled file or expose the other reviewer's verdict column.",
            "Each reviewer independently verifies every proposed raw-line link against the pinned archive.",
            "For ambiguous rows, inspect every listed raw-line locator and determine whether ambiguity is genuine or whether exactly one record can be confirmed.",
            "For unresolved rows, reviewers record whether an exact source record can be located and the evidence used.",
            "Reviewers must not see verifier predictions, model scores or the graph/tabular arm outputs.",
            "A third independent adjudicator resolves disagreements; unknown remains unknown.",
            "This packet is not an admission decision and does not create benign labels.",
        ],
        "admission_decision": "NOT_ADMITTED_PENDING_INDEPENDENT_REVIEW_AND_CUSTODIAN_ATTESTATION",
    }
    manifest_path = output_dir / "R1_LINEAGE_REVIEW_PACKET_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--seed", type=int, default=20261230)
    parser.add_argument("--candidate-count", type=int, default=100)
    parser.add_argument("--ambiguous-count", type=int, default=100)
    parser.add_argument("--unresolved-count", type=int, default=100)
    parser.add_argument("--code-sha", default="unspecified")
    args = parser.parse_args()
    manifest = build_packet(Path(args.audit), Path(args.output_dir), seed=args.seed,
                            candidate_count=args.candidate_count,
                            ambiguous_count=args.ambiguous_count,
                            unresolved_count=args.unresolved_count, code_sha=args.code_sha)
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
