"""Compare two independently returned R2 blinded reviewer files.

The report measures agreement and lists disagreements. It does not merge labels,
authenticate reviewers, verify source evidence, or admit a dataset.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

COMMON = (
    "protocol_id", "protocol_sha256", "execution_group_id", "case_id",
    "source_uri", "source_license", "source_sha256",
    "execution_manifest_sha256", "adjudication_basis", "label_evidence_uri",
    "label_evidence_sha256", "reviewers_blinded_to_verifier",
    "verifier_outputs_withheld_from_labelers", "split",
)
LABELS = {"malicious", "benign", "unknown"}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path, reviewer: int) -> dict[str, dict[str, str]]:
    reviewer_id, label = f"reviewer_{reviewer}_id", f"reviewer_{reviewer}_label"
    expected = (*COMMON, reviewer_id, label)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != expected:
            raise ValueError(f"{path}: columns do not match frozen reviewer {reviewer} template")
        rows: dict[str, dict[str, str]] = {}
        for line, raw in enumerate(reader, start=2):
            row = {key: (value or "").strip() for key, value in raw.items() if key}
            group = row.get("execution_group_id", "")
            if not group or group in rows:
                raise ValueError(f"{path}: missing or duplicate execution_group_id at line {line}")
            if row.get(label) not in LABELS:
                raise ValueError(f"{path}: invalid/missing reviewer label at line {line}")
            if not row.get(reviewer_id):
                raise ValueError(f"{path}: missing reviewer identity at line {line}")
            rows[group] = row
    return rows


def compare_reviews(reviewer_1_path: Path, reviewer_2_path: Path) -> dict[str, Any]:
    one, two = _load(reviewer_1_path, 1), _load(reviewer_2_path, 2)
    if set(one) != set(two):
        raise ValueError("reviewers must assess exactly the same execution_group_id set")
    ids = sorted(one)
    for group in ids:
        for field in COMMON:
            if one[group].get(field, "") != two[group].get(field, ""):
                raise ValueError(f"reviewer metadata mismatch for {group}: {field}")
    ids_1 = {one[group]["reviewer_1_id"] for group in ids}
    ids_2 = {two[group]["reviewer_2_id"] for group in ids}
    if len(ids_1) != 1 or len(ids_2) != 1 or ids_1 == ids_2:
        raise ValueError("each file must identify one distinct reviewer")
    a = [one[group]["reviewer_1_label"] for group in ids]
    b = [two[group]["reviewer_2_label"] for group in ids]
    disagreements = [
        {"execution_group_id": group, "reviewer_1_label": one[group]["reviewer_1_label"],
         "reviewer_2_label": two[group]["reviewer_2_label"]}
        for group in ids if one[group]["reviewer_1_label"] != two[group]["reviewer_2_label"]
    ]
    raw = sum(x == y for x, y in zip(a, b)) / len(ids) if ids else None
    categories = sorted(LABELS)
    if ids:
        p1 = {v: a.count(v) / len(a) for v in categories}
        p2 = {v: b.count(v) / len(b) for v in categories}
        expected = sum(p1[v] * p2[v] for v in categories)
        kappa = (raw - expected) / (1 - expected) if expected < 1 else (1.0 if raw == 1 else 0.0)
    else:
        kappa = None
    return {
        "reviewer_1_id": next(iter(ids_1)) if ids_1 else None,
        "reviewer_2_id": next(iter(ids_2)) if ids_2 else None,
        "reviewer_1_sha256": _sha(reviewer_1_path),
        "reviewer_2_sha256": _sha(reviewer_2_path),
        "common_execution_groups": len(ids),
        "raw_percent_agreement": raw,
        "cohen_kappa": kappa,
        "reviewer_1_label_counts": dict(sorted(Counter(a).items())),
        "reviewer_2_label_counts": dict(sorted(Counter(b).items())),
        "disagreement_count": len(disagreements),
        "disagreements": disagreements,
        "admission_decision": "NOT_ADMITTED_PENDING_THIRD_PARTY_ADJUDICATION_AND_CUSTODIAN_ATTESTATION",
        "limitations": [
            "agreement does not authenticate reviewer identity, qualifications or independence",
            "agreement does not verify source bytes, source rights or label evidence",
            "a distinct third adjudicator must resolve disagreements with a recorded rationale",
            "unknown labels remain unknown and are not converted to benign",
            "independent custodian approval and the frozen test-class minimum remain required",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer-1", type=Path, required=True)
    parser.add_argument("--reviewer-2", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/research/r2-review-agreement.json"))
    args = parser.parse_args()
    report = compare_reviews(args.reviewer_1, args.reviewer_2)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
