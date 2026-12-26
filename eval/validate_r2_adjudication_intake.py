"""Validate R2 reviewer intake metadata without claiming independent admission.

This validator checks completeness, consistency and group separation in the
human-supplied CSV. It cannot verify reviewer identity, source rights, evidence
contents, or whether adjudication was genuinely independent. A passing report
therefore remains pending independent custodian review.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

EXPECTED_COLUMNS = (
    "protocol_id", "protocol_sha256", "execution_group_id", "case_id",
    "source_uri", "source_license", "source_sha256",
    "execution_manifest_sha256", "ground_truth_label", "adjudication_basis",
    "label_evidence_uri", "label_evidence_sha256", "reviewer_1_id",
    "reviewer_1_label", "reviewer_2_id", "reviewer_2_label",
    "reviewers_blinded_to_verifier", "verifier_outputs_withheld_from_labelers",
    "adjudicator_id", "adjudicator_label", "split",
)
LABELS = {"malicious", "benign", "unknown"}
SPLITS = {"train", "validation", "test"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _is_true(value: str) -> bool:
    return value.strip().lower() == "true"


def validate_intake(csv_path: Path, protocol_path: Path) -> dict[str, Any]:
    protocol_digest = hashlib.sha256(protocol_path.read_bytes()).hexdigest()
    errors: list[str] = []
    rows: list[dict[str, str]] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV is missing its header")
        if tuple(reader.fieldnames) != EXPECTED_COLUMNS:
            raise ValueError("CSV columns do not exactly match the frozen R2 intake template")
        for line_number, raw in enumerate(reader, start=2):
            row = {key: (value or "").strip() for key, value in raw.items() if key}
            if not any(row.values()):
                continue
            rows.append(row)
            prefix = f"line {line_number}"
            optional_fields = {"adjudicator_id", "adjudicator_label"}
            for field in EXPECTED_COLUMNS:
                if field not in optional_fields and not row.get(field):
                    errors.append(f"{prefix}: missing {field}")
            if row.get("protocol_sha256") != protocol_digest:
                errors.append(f"{prefix}: protocol_sha256 does not match the supplied frozen protocol")
            if row.get("ground_truth_label") not in LABELS:
                errors.append(f"{prefix}: invalid ground_truth_label")
            if row.get("reviewer_1_label") not in LABELS or row.get("reviewer_2_label") not in LABELS:
                errors.append(f"{prefix}: reviewer labels must be malicious, benign or unknown")
            if row.get("split") not in SPLITS:
                errors.append(f"{prefix}: split must be train, validation or test")
            for field in ("source_sha256", "execution_manifest_sha256", "label_evidence_sha256"):
                if not SHA256_RE.fullmatch(row.get(field, "").lower()):
                    errors.append(f"{prefix}: {field} must be a 64-character SHA-256")
            if not row.get("source_uri", "").startswith(("https://", "file://")):
                errors.append(f"{prefix}: source_uri must identify a stable HTTPS or controlled file reference")
            if not row.get("label_evidence_uri", "").startswith(("https://", "file://")):
                errors.append(f"{prefix}: label_evidence_uri must identify a stable HTTPS or controlled file reference")
            if not _is_true(row.get("reviewers_blinded_to_verifier", "")):
                errors.append(f"{prefix}: reviewers_blinded_to_verifier must be true")
            if not _is_true(row.get("verifier_outputs_withheld_from_labelers", "")):
                errors.append(f"{prefix}: verifier_outputs_withheld_from_labelers must be true")
            reviewer_1 = row.get("reviewer_1_id", "")
            reviewer_2 = row.get("reviewer_2_id", "")
            adjudicator = row.get("adjudicator_id", "")
            if reviewer_1 and reviewer_2 and reviewer_1 == reviewer_2:
                errors.append(f"{prefix}: reviewer identities must be distinct")
            disagreement = row.get("reviewer_1_label") != row.get("reviewer_2_label")
            if disagreement:
                if not adjudicator or adjudicator in {reviewer_1, reviewer_2}:
                    errors.append(f"{prefix}: disagreement requires a distinct third adjudicator")
                if row.get("adjudicator_label") not in LABELS:
                    errors.append(f"{prefix}: disagreement requires an adjudicator_label")
            expected_final = row.get("adjudicator_label") if disagreement else row.get("reviewer_1_label")
            if row.get("ground_truth_label") != expected_final:
                errors.append(f"{prefix}: ground_truth_label must equal consensus or the third-adjudicator label")

    for field, description in (
        ("execution_group_id", "execution group"),
        ("case_id", "case"),
        ("source_sha256", "source content"),
        ("execution_manifest_sha256", "execution manifest"),
    ):
        values = [row.get(field, "") for row in rows]
        duplicates = sorted(value for value, count in Counter(values).items() if value and count > 1)
        if duplicates:
            errors.append(f"duplicate {description} identifiers/hashes: {', '.join(duplicates)}")

    if errors:
        raise ValueError("; ".join(errors))

    label_counts = Counter(row.get("ground_truth_label", "") for row in rows)
    split_counts = Counter(row.get("split", "") for row in rows)
    return {
        "protocol_sha256": protocol_digest,
        "rows": len(rows),
        "distinct_execution_groups": len({row["execution_group_id"] for row in rows}),
        "label_counts": dict(sorted(label_counts.items())),
        "split_counts": dict(sorted(split_counts.items())),
        "intake_status": "EMPTY_NO_ADJUDICATIONS" if not rows else "METADATA_VALID_PENDING_INDEPENDENT_CUSTODIAN_REVIEW",
        "admission_decision": "NOT_ADMITTED",
        "limitations": [
            "metadata validation does not authenticate reviewer identities or qualifications",
            "metadata validation does not verify source licences or fetch and hash referenced evidence bytes",
            "metadata validation cannot prove that labels were assigned independently of verifier evidence",
            "an independent custodian must inspect source/evidence, attest blinding and approve corpus admission",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default="docs/research/R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv")
    parser.add_argument("--protocol", default="docs/research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md")
    parser.add_argument("--output", default="artifacts/research/r2-intake-validation.json")
    args = parser.parse_args()
    report = validate_intake(Path(args.csv), Path(args.protocol))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
