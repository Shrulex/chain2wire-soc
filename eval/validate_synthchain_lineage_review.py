"""Validate blinded SynthChain lineage reviewer submissions against the pinned archive."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from eval.build_synthchain_lineage_review_packet import (
    COMMON_FIELDS, TASK_VERDICTS, VERDICT_SCHEMA,
)

IDENTITY_FIELDS = [
    "blind_sample_id", "review_task", "step_file", "step_row",
    "step_event_row_sha256", "source_archive_member",
    "proposed_raw_line_number_1_indexed", "proposed_raw_line_sha256",
]
VERIFIED_FIELDS = [
    "verified_source_archive_member", "verified_raw_line_number_1_indexed",
    "verified_raw_line_sha256",
]
HASH_RE = re.compile(r"^[0-9a-f]{64}$")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: missing CSV header")
        return list(reader.fieldnames), list(reader)


def _kappa(left: list[str], right: list[str]) -> float | None:
    if not left:
        return None
    if len(left) != len(right):
        raise ValueError("paired verdict vectors have different lengths")
    n = len(left)
    observed = sum(a == b for a, b in zip(left, right)) / n
    labels = set(left) | set(right)
    expected = sum(
        (sum(value == label for value in left) / n)
        * (sum(value == label for value in right) / n)
        for label in labels
    )
    return None if expected == 1.0 else (observed - expected) / (1.0 - expected)


def _archive_line_hash(
    archive: zipfile.ZipFile, member: str, line_number: int,
    cache: dict[str, list[bytes]],
) -> str:
    if member not in cache:
        try:
            cache[member] = archive.read(member).splitlines(keepends=True)
        except KeyError as exc:
            raise ValueError(f"verified archive member does not exist: {member}") from exc
    lines = cache[member]
    if line_number < 1 or line_number > len(lines):
        raise ValueError(f"{member}: verified line number {line_number} is outside 1..{len(lines)}")
    return _sha256_bytes(lines[line_number - 1])


def validate_submissions(
    template_path: Path,
    reviewer_1_path: Path,
    reviewer_2_path: Path,
    archive_path: Path,
    manifest_path: Path,
    output_path: Path | None = None,
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    archive_sha256 = _sha256_bytes(archive_path.read_bytes())
    template_sha256 = _sha256_bytes(template_path.read_bytes())
    if manifest.get("source_archive_sha256") != archive_sha256:
        raise ValueError("pinned archive SHA-256 does not match reviewer packet manifest")
    if manifest.get("review_packet_sha256") != template_sha256:
        raise ValueError("custodian template SHA-256 does not match reviewer packet manifest")
    template_fields, template_rows = _read_csv(template_path)
    if not set(IDENTITY_FIELDS).issubset(template_fields):
        raise ValueError("custodian template is missing required identity fields")
    expected: dict[str, dict[str, str]] = {}
    for row in template_rows:
        sample_id = row.get("blind_sample_id", "")
        if not sample_id or sample_id in expected:
            raise ValueError("custodian template contains an empty or duplicate blind_sample_id")
        expected[sample_id] = row

    reviewers = {}
    for number, path in ((1, reviewer_1_path), (2, reviewer_2_path)):
        verdict_field = f"reviewer_{number}_verdict"
        forbidden = f"reviewer_{3 - number}_verdict"
        fields, rows = _read_csv(path)
        required = set(COMMON_FIELDS + [verdict_field, "review_notes"])
        if set(fields) != required:
            raise ValueError(
                f"reviewer {number} columns do not match the blinded schema; "
                f"missing={sorted(required - set(fields))}, extra={sorted(set(fields) - required)}"
            )
        if forbidden in fields:
            raise ValueError(f"reviewer {number} file exposes the other reviewer's verdict")
        indexed: dict[str, dict[str, str]] = {}
        for row in rows:
            sample_id = row.get("blind_sample_id", "")
            if not sample_id or sample_id in indexed:
                raise ValueError(f"reviewer {number} has an empty or duplicate blind_sample_id")
            if sample_id not in expected:
                raise ValueError(f"reviewer {number} has an unexpected blind_sample_id: {sample_id}")
            reference = expected[sample_id]
            for field in IDENTITY_FIELDS:
                if row.get(field, "") != reference.get(field, ""):
                    raise ValueError(
                        f"reviewer {number} changed identity field {field} for sample {sample_id}"
                    )
            task = row.get("review_task", "")
            verdict = row.get(verdict_field, "").strip()
            if task not in TASK_VERDICTS:
                raise ValueError(f"unknown review task for sample {sample_id}: {task}")
            if verdict not in TASK_VERDICTS[task]:
                raise ValueError(f"invalid reviewer {number} verdict {verdict!r} for task {task}")
            verified_member = row.get("verified_source_archive_member", "").strip()
            verified_line = row.get("verified_raw_line_number_1_indexed", "").strip()
            verified_hash = row.get("verified_raw_line_sha256", "").strip().lower()
            notes = row.get("review_notes", "").strip()
            if verdict == "VERIFIED_UNIQUE":
                if not verified_member or not verified_line or not HASH_RE.fullmatch(verified_hash):
                    raise ValueError(
                        f"VERIFIED_UNIQUE requires verified member, positive line number and SHA-256: {sample_id}"
                    )
                try:
                    line_number = int(verified_line)
                except ValueError as exc:
                    raise ValueError(f"verified line number is not an integer: {sample_id}") from exc
                if line_number < 1:
                    raise ValueError(f"verified line number must be positive: {sample_id}")
            else:
                if verified_member or verified_line or verified_hash:
                    raise ValueError(
                        f"verified-line fields must be blank unless verdict is VERIFIED_UNIQUE: {sample_id}"
                    )
                if not notes:
                    raise ValueError(f"review_notes is required for non-VERIFIED_UNIQUE verdict: {sample_id}")
            indexed[sample_id] = row
        if set(indexed) != set(expected):
            missing = sorted(set(expected) - set(indexed))
            extra = sorted(set(indexed) - set(expected))
            raise ValueError(
                f"reviewer {number} sample set mismatch; missing={missing[:5]}, extra={extra[:5]}"
            )
        reviewers[number] = indexed

    line_cache: dict[str, list[bytes]] = {}
    with zipfile.ZipFile(archive_path) as archive:
        archive_members = set(archive.namelist())
        for number, rows in reviewers.items():
            for sample_id, row in rows.items():
                if row[f"reviewer_{number}_verdict"].strip() != "VERIFIED_UNIQUE":
                    continue
                member = row["verified_source_archive_member"].strip()
                if member not in archive_members:
                    raise ValueError(f"verified source member is absent from pinned archive: {member}")
                line_number = int(row["verified_raw_line_number_1_indexed"])
                observed_hash = _archive_line_hash(archive, member, line_number, line_cache)
                expected_hash = row["verified_raw_line_sha256"].strip().lower()
                if observed_hash != expected_hash:
                    raise ValueError(
                        f"verified raw-line SHA-256 mismatch for reviewer {number}, sample {sample_id}"
                    )

    agreement = {}
    disagreements = []
    for task in sorted(TASK_VERDICTS):
        sample_ids = [
            sample_id for sample_id, row in expected.items()
            if row.get("review_task") == task
        ]
        left = [reviewers[1][sample_id]["reviewer_1_verdict"].strip() for sample_id in sample_ids]
        right = [reviewers[2][sample_id]["reviewer_2_verdict"].strip() for sample_id in sample_ids]
        mismatch_ids = [
            sample_id for sample_id, a, b in zip(sample_ids, left, right) if a != b
        ]
        disagreements.extend({
            "blind_sample_id": sample_id,
            "review_task": task,
            "reviewer_1_verdict": reviewers[1][sample_id]["reviewer_1_verdict"].strip(),
            "reviewer_2_verdict": reviewers[2][sample_id]["reviewer_2_verdict"].strip(),
        } for sample_id in mismatch_ids)
        agreement[task] = {
            "n": len(sample_ids),
            "raw_agreement": (
                sum(a == b for a, b in zip(left, right)) / len(sample_ids)
                if sample_ids else None
            ),
            "cohens_kappa": _kappa(left, right),
            "disagreement_count": len(mismatch_ids),
        }

    report = {
        "schema_version": "1.0.0",
        "source_archive_sha256": archive_sha256,
        "review_packet_manifest_sha256": _sha256_bytes(manifest_path.read_bytes()),
        "custodian_template_sha256": template_sha256,
        "reviewer_1_sha256": _sha256_bytes(reviewer_1_path.read_bytes()),
        "reviewer_2_sha256": _sha256_bytes(reviewer_2_path.read_bytes()),
        "reviewer_rows": len(expected),
        "verdict_schema": VERDICT_SCHEMA,
        "reviewer_1_verdict_counts": dict(Counter(
            row["reviewer_1_verdict"].strip() for row in reviewers[1].values()
        )),
        "reviewer_2_verdict_counts": dict(Counter(
            row["reviewer_2_verdict"].strip() for row in reviewers[2].values()
        )),
        "verified_raw_lines": {
            "reviewer_1": sum(row["reviewer_1_verdict"].strip() == "VERIFIED_UNIQUE" for row in reviewers[1].values()),
            "reviewer_2": sum(row["reviewer_2_verdict"].strip() == "VERIFIED_UNIQUE" for row in reviewers[2].values()),
        },
        "agreement": agreement,
        "disagreements_for_adjudication": disagreements,
        "admission_decision": "NOT_ADMITTED_PENDING_CUSTODIAN_ADJUDICATION_AND_R1_PROTOCOL_GATES",
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True, help="combined custodian-only R1 packet CSV")
    parser.add_argument("--reviewer-1", required=True)
    parser.add_argument("--reviewer-2", required=True)
    parser.add_argument("--archive", required=True, help="pinned SynthChain archive ZIP")
    parser.add_argument("--manifest", required=True, help="custodian R1 packet manifest")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = validate_submissions(
        Path(args.template), Path(args.reviewer_1), Path(args.reviewer_2),
        Path(args.archive), Path(args.manifest), Path(args.output),
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
