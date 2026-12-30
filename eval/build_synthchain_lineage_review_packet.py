"""Build hash-only, blinded, reviewer-separated SynthChain lineage packets."""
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
    "verified_source_archive_member", "verified_raw_line_number_1_indexed",
    "verified_raw_line_sha256",
]
FIELDS = COMMON_FIELDS + [
    "reviewer_1_verdict", "reviewer_2_verdict", "adjudicator_verdict", "review_notes",
]
VERDICT_SCHEMA = {
    "VERIFIED_UNIQUE": "One exact raw archive line was independently located and verified.",
    "NOT_VERIFIED": "The proposed candidate line does not match the step event.",
    "AMBIGUOUS_MULTIPLE": "More than one raw line remains plausible.",
    "NO_MATCH": "No exact raw line could be located.",
    "INSUFFICIENT_FIELDS": "The available fields do not uniquely identify a raw line.",
    "UNSUPPORTED_FORMAT": "The source format cannot be reliably inspected.",
    "UNABLE_TO_REVIEW": "The reviewer cannot reach a defensible conclusion.",
}
TASK_VERDICTS = {
    "VERIFY_PROPOSED_LINK": {
        "VERIFIED_UNIQUE", "NOT_VERIFIED", "AMBIGUOUS_MULTIPLE", "UNABLE_TO_REVIEW",
    },
    "LOCATE_OR_EXPLAIN_UNRESOLVED": {
        "VERIFIED_UNIQUE", "AMBIGUOUS_MULTIPLE", "NO_MATCH",
        "INSUFFICIENT_FIELDS", "UNSUPPORTED_FORMAT", "UNABLE_TO_REVIEW",
    },
}


def _sample(rows: list[dict[str, Any]], count: int, seed: int) -> list[dict[str, Any]]:
    if count <= 0 or not rows:
        return []
    rng = random.Random(seed)
    if len(rows) <= count:
        return sorted(rows, key=lambda item: (item["step_file"], item["step_row"]))
    return sorted(rng.sample(rows, count), key=lambda item: (item["step_file"], item["step_row"]))


def build_packet(audit_path: Path, output_dir: Path, *, seed: int = 20261230,
                 candidate_count: int = 100, unresolved_count: int = 100,
                 code_sha: str = "unspecified") -> dict[str, Any]:
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    rows = audit.get("rows", [])
    candidates = [row for row in rows if row.get("status") == "CANDIDATE_UNIQUE"]
    unresolved = [row for row in rows if row.get("status") in {
        "UNRESOLVED_NO_EXACT_CANDIDATE", "UNRESOLVED_RAW_SCHEMA",
        "UNRESOLVED_RAW_FORMAT", "UNRESOLVED_MEMBER",
        "INSUFFICIENT_SHARED_IDENTIFIERS", "AMBIGUOUS_MULTIPLE_RAW_RECORDS",
        "REVERSE_COLLISION",
    }]
    chosen_candidates = _sample(candidates, candidate_count, seed)
    chosen_unresolved = _sample(unresolved, unresolved_count, seed + 1)
    output_dir.mkdir(parents=True, exist_ok=True)
    combined = []
    for task, chosen in (("VERIFY_PROPOSED_LINK", chosen_candidates),
                         ("LOCATE_OR_EXPLAIN_UNRESOLVED", chosen_unresolved)):
        for row in chosen:
            identity = row["step_event_row_sha256"]
            blind_id = hashlib.sha256(f"{seed}:{identity}".encode()).hexdigest()[:20]
            combined.append({
                "blind_sample_id": blind_id,
                "review_task": task,
                "step_file": row["step_file"],
                "step_row": row["step_row"],
                "step_event_row_sha256": identity,
                "source_archive_member": row.get("source_archive_member", ""),
                "proposed_raw_line_number_1_indexed": row.get("raw_line_number_1_indexed", ""),
                "proposed_raw_line_sha256": row.get("raw_line_sha256", ""),
                "verified_source_archive_member": "",
                "verified_raw_line_number_1_indexed": "",
                "verified_raw_line_sha256": "",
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
        "schema_version": "1.1.0",
        "source_archive_sha256": audit.get("archive_sha256"),
        "source_audit_schema_version": audit.get("schema_version"),
        "review_packet_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "reviewer_files": reviewer_files,
        "generation_code_sha": code_sha,
        "seed": seed,
        "requested_candidate_sample": candidate_count,
        "requested_unresolved_sample": unresolved_count,
        "actual_candidate_sample": len(chosen_candidates),
        "actual_unresolved_sample": len(chosen_unresolved),
        "sampled_tasks": dict(Counter(row["review_task"] for row in combined)),
        "sampled_status_counts": {
            "candidate": dict(Counter(row.get("status", "UNKNOWN") for row in chosen_candidates)),
            "unresolved": dict(Counter(row.get("status", "UNKNOWN") for row in chosen_unresolved)),
        },
        "candidate_match_mode_counts": dict(Counter(
            row.get("timestamp_match_mode", "UNSPECIFIED") for row in chosen_candidates
        )),
        "verdict_schema": VERDICT_SCHEMA,
        "task_verdicts": {task: sorted(values) for task, values in TASK_VERDICTS.items()},
        "verified_line_fields_required_for": "VERIFIED_UNIQUE",
        "reviewer_instructions": [
            "Distribute reviewer 1 and reviewer 2 CSV files separately; never share a filled file or expose the other reviewer's verdict column.",
            "For VERIFIED_UNIQUE, fill verified_source_archive_member, verified_raw_line_number_1_indexed and verified_raw_line_sha256.",
            "For every other verdict, leave all verified-line fields blank and explain the decision in review_notes.",
            "Reviewers independently inspect the pinned archive and must not see verifier predictions, model scores or graph/tabular arm outputs.",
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
    parser.add_argument("--unresolved-count", type=int, default=100)
    parser.add_argument("--code-sha", default="unspecified")
    args = parser.parse_args()
    manifest = build_packet(Path(args.audit), Path(args.output_dir), seed=args.seed,
                            candidate_count=args.candidate_count,
                            unresolved_count=args.unresolved_count, code_sha=args.code_sha)
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
