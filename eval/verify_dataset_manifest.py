"""Validate dataset manifest structure and evidence admission metadata."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SHA256_RE = re.compile(r"(?i)(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
BLOCKED_LICENSE_MARKERS = ("unresolved", "unknown", "tbd", "not reviewed")


def _dataset_rows(text: str) -> list[list[str]]:
    lines = text.splitlines()
    rows: list[list[str]] = []
    in_dataset_table = False
    for line in lines:
        if line.startswith("| Dataset |"):
            in_dataset_table = True
            continue
        if not in_dataset_table:
            continue
        if not line.startswith("|"):
            in_dataset_table = False
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        if len(cells) == 9:
            rows.append(cells)
    return rows


def audit_manifest_text(text: str) -> dict[str, Any]:
    rows = _dataset_rows(text)
    if not rows:
        raise ValueError("no nine-column Dataset manifest table found")
    admitted: list[dict[str, str]] = []
    issues: list[str] = []
    for row in rows:
        name, _role, _version, license_text, hash_text, _labels, _split, status = row[:8]
        # The ninth field may be present in older 8-column tables; use status as the final cell.
        if len(row) == 9:
            status = row[-1]
        lowered = status.lower()
        is_admitted = "admitted" in lowered and "not admitted" not in lowered and "not eligible" not in lowered
        if not is_admitted:
            continue
        if any(marker in license_text.lower() for marker in BLOCKED_LICENSE_MARKERS):
            issues.append(f"{name}: admitted row has unresolved/unknown licence")
        if not SHA256_RE.search(hash_text):
            issues.append(f"{name}: admitted row has no 64-character SHA-256 in the hash column")
        admitted.append({"dataset": name, "license": license_text, "sha256_present": bool(SHA256_RE.search(hash_text))})
    for required in (
        "R1_GNN_CESNET_TEMPORAL_CALIBRATION_RESULTS_2026-12-24.md",
        "R2_GROUND_TRUTH_ADMISSION_GATE.md",
        "R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md",
        "R4_CAUSAL_TTA_AND_POISONING_RESULTS_2026-12-24.md",
    ):
        if required not in text:
            issues.append(f"missing R1-R4 evidence reference: {required}")
    if "central cross-layer provenance" not in text.lower():
        issues.append("manifest must state the central cross-layer provenance claim boundary")
    if issues:
        raise ValueError("; ".join(issues))
    return {
        "dataset_table_rows": len(rows),
        "admitted_rows_audited": len(admitted),
        "admitted_rows": admitted,
        "r1_r4_evidence_references": 4,
        "limitations": "manifest structure and declared metadata only; this script does not download datasets or independently re-hash external archives",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="docs/research/DATASET_MANIFEST.md")
    parser.add_argument("--output", default="artifacts/research/dataset-manifest-audit.json")
    args = parser.parse_args()
    report = audit_manifest_text(Path(args.manifest).read_text(encoding="utf-8"))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
