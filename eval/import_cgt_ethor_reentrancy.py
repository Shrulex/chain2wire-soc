"""Import the CGT eThor Reentrancy/SWC-107 subset as graph-level JSONL.

The CSV contains per-dataset weakness assessments. This importer deliberately
selects one dataset/property pair so that semantics are not silently mixed
across source corpora. Source groups use fp_sol2, which normalizes whitespace,
comments, and Solidity pragma statements. Source code and graph excerpts must
remain local until every underlying source license has been reviewed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

CGT_REPOSITORY = "https://github.com/gsalzer/cgt"
CGT_COMMIT = "f8cd72cf7fbbfebc809c454667eee271706a4b2b"
CGT_CONSOLIDATED_GIT_BLOB_SHA = "3447d7f4182b54754901c3dd7f42ee0c069abe10"
DATASET_ID = "cgt-ethor-reentrancy-swc107-v1"
FP_RE = re.compile(r"^[0-9a-fA-F]{32}$")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"source path escapes CGT root: {relative}") from exc
    return candidate


def _stratified_group_split(labels_by_group: dict[str, int], seed: int) -> dict[str, str]:
    assignment: dict[str, str] = {}
    rng = random.Random(seed)
    for label in (0, 1):
        groups = sorted(group for group, value in labels_by_group.items() if value == label)
        if len(groups) < 10:
            raise ValueError(f"need at least 10 independent groups for label {label}")
        rng.shuffle(groups)
        train_end = max(1, int(len(groups) * 0.70))
        validation_end = min(max(train_end + 1, int(len(groups) * 0.85)), len(groups) - 1)
        for group in groups[:train_end]:
            assignment[group] = "train"
        for group in groups[train_end:validation_end]:
            assignment[group] = "validation"
        for group in groups[validation_end:]:
            assignment[group] = "test"
    return assignment


def build_dataset(
    source_root: str | Path,
    output_path: str | Path,
    *,
    seed: int = 42,
    max_groups: int | None = None,
) -> dict[str, Any]:
    root = Path(source_root).resolve()
    csv_path = root / "consolidated.csv"
    source_dir = root / "source"
    if not csv_path.is_file():
        raise FileNotFoundError(f"consolidated.csv not found under {root}")
    if not source_dir.is_dir():
        raise FileNotFoundError(f"source directory not found under {root}")
    csv_bytes = csv_path.read_bytes()
    rows: list[dict[str, str]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        required = {
            "dataset", "property", "property_holds", "fp_sol", "fp_sol2", "swc"
        }
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("CGT consolidated.csv is missing required columns")
        for row in reader:
            if (
                row.get("dataset") == "eThor"
                and row.get("property") == "reentrancy"
                and row.get("swc") == "107"
            ):
                rows.append(row)

    if not rows:
        raise ValueError("no eThor/reentrancy/SWC-107 records found in consolidated.csv")

    by_fingerprint: dict[str, list[dict[str, str]]] = defaultdict(list)
    skipped: list[dict[str, str]] = []
    for row in rows:
        fp_sol2 = (row.get("fp_sol2") or "").strip().lower()
        fp_sol = (row.get("fp_sol") or "").strip().lower()
        label_value = (row.get("property_holds") or "").strip().lower()
        if label_value not in {"t", "f"}:
            skipped.append({"id": row.get("id", ""), "reason": "invalid property_holds value"})
            continue
        if not fp_sol2 or not fp_sol:
            skipped.append({"id": row.get("id", ""), "reason": "missing source fingerprint"})
            continue
        if not FP_RE.fullmatch(fp_sol2) or not FP_RE.fullmatch(fp_sol):
            skipped.append({"id": row.get("id", ""), "reason": "invalid source fingerprint format"})
            continue
        by_fingerprint[fp_sol2].append(row)

    candidates: list[dict[str, Any]] = []
    conflicts = 0
    source_missing = 0
    parse_errors = 0
    try:
        from services.graph_ml.extractor import extract_code_graph
    except ImportError as exc:
        raise RuntimeError("install the Tree-sitter graph dependencies before importing") from exc

    for fp_sol2, group_rows in sorted(by_fingerprint.items()):
        labels = {
            1 if (item.get("property_holds") or "").strip().lower() == "t" else 0
            for item in group_rows
        }
        if len(labels) != 1:
            conflicts += 1
            skipped.append({"id": fp_sol2, "reason": "conflicting labels within normalized-source group"})
            continue
        label = next(iter(labels))
        # The upstream subset has one exact source variant per normalized
        # fingerprint. Keep this check strict to avoid an arbitrary code pick.
        source_ids = sorted({
            (item.get("fp_sol") or "").strip().lower()
            for item in group_rows
        })
        if len(source_ids) != 1:
            skipped.append({"id": fp_sol2, "reason": "multiple exact source variants for one normalized group"})
            continue
        relative = f"source/{source_ids[0]}.sol"
        source_path = _safe_path(root, relative)
        if not source_path.is_file():
            source_missing += 1
            skipped.append({"id": fp_sol2, "reason": "source file missing"})
            continue
        source_bytes = source_path.read_bytes()
        source_hash = sha256_bytes(source_bytes)
        source_text = source_bytes.decode("utf-8", errors="replace")
        graph = extract_code_graph(source_text, relative, language="solidity")
        if graph.syntax_has_errors:
            parse_errors += 1
            skipped.append({"id": fp_sol2, "reason": "Tree-sitter reported syntax errors"})
            continue
        candidates.append({
            "sample_id": f"cgt-ethor-swc107-{fp_sol2}",
            "group_id": f"cgt-fp-sol2-{fp_sol2}",
            "dataset_id": DATASET_ID,
            "label": label,
            "fp_sol": source_ids[0],
            "fp_sol2": fp_sol2,
            "source_path": relative,
            "source_sha256": source_hash,
            "graph": graph.to_dict(),
        })
        if max_groups is not None and len(candidates) >= max_groups:
            break

    labels_by_group = {item["group_id"]: item["label"] for item in candidates}
    splits = _stratified_group_split(labels_by_group, seed)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    source_bundle = hashlib.sha256()
    split_manifest = []
    split_counts: dict[str, Counter[str]] = {
        name: Counter() for name in ("train", "validation", "test")
    }
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        for item in sorted(candidates, key=lambda value: value["sample_id"]):
            split = splits[item["group_id"]]
            split_counts[split]["samples"] += 1
            split_counts[split]["positive" if item["label"] == 1 else "negative"] += 1
            source_bundle.update(item["fp_sol2"].encode("ascii"))
            source_bundle.update(b"\0")
            source_bundle.update(item["source_sha256"].encode("ascii"))
            source_bundle.update(b"\n")
            split_manifest.append({
                "sample_id": item["sample_id"],
                "group_id": item["group_id"],
                "split": split,
                "label": item["label"],
            })
            record = {
                "sample_id": item["sample_id"],
                "group_id": item["group_id"],
                "split": split,
                "dataset_id": DATASET_ID,
                "graph_label": item["label"],
                "graph": item["graph"],
                "label_semantics": (
                    "CGT eThor dataset property=reentrancy, SWC-107; "
                    "property_holds=t is positive, f is negative"
                ),
                "source_metadata": {
                    "path": item["source_path"],
                    "fp_sol": item["fp_sol"],
                    "fp_sol2": item["fp_sol2"],
                    "sha256": item["source_sha256"],
                    "upstream_repository": CGT_REPOSITORY,
                    "upstream_commit": CGT_COMMIT,
                    "source_license": "retains original upstream/source license; audit required",
                },
            }
            handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")

    dataset_sha256 = sha256_bytes(output.read_bytes())
    split_bytes = json.dumps(
        split_manifest, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    split_sha256 = sha256_bytes(split_bytes)
    source_bundle_sha256 = source_bundle.hexdigest()
    result = {
        "dataset_id": DATASET_ID,
        "upstream_repository": CGT_REPOSITORY,
        "upstream_commit": CGT_COMMIT,
        "consolidated_csv_git_blob_sha": CGT_CONSOLIDATED_GIT_BLOB_SHA,
        "consolidated_csv_sha256": sha256_bytes(csv_bytes),
        "dataset_sha256": dataset_sha256,
        "source_bundle_sha256": source_bundle_sha256,
        "split_manifest_sha256": split_sha256,
        "seed": seed,
        "task": "binary contract-level eThor reentrancy / SWC-107 classification",
        "assessments_selected": len(rows),
        "normalized_source_groups_in_csv": len(by_fingerprint),
        "samples_imported": len(candidates),
        "conflicting_groups": conflicts,
        "missing_source_files": source_missing,
        "parse_error_sources": parse_errors,
        "skipped_count": len(skipped),
        "split_counts": {
            name: dict(sorted(counts.items()))
            for name, counts in split_counts.items()
        },
        "license_verified": False,
        "labels_verified": False,
        "license_status": (
            "CGT MIT license applies to Python/SQL code; source contracts retain "
            "their original per-source licenses. Per-file audit is required."
        ),
        "label_status": (
            "CGT describes manually verified weakness assessments. This selected "
            "eThor/reentrancy mapping still requires independent task-specific review."
        ),
        "skipped": skipped,
        "limitations": [
            "This is one dataset/property subset, not a universal Solidity security label.",
            "The selected eThor property has manual source-corpus labels; its meaning and source mapping must be reviewed before publication.",
            "Group splitting uses fp_sol2, which normalizes whitespace, comments, and pragma lines. It does not detect all semantically similar forks.",
            "Source contracts retain original licenses; do not redistribute code or derived graph excerpts until per-file terms are reviewed.",
            "The importer skips rows with missing source fingerprints, source files, or parser errors; actual imported counts are recorded above.",
        ],
    }
    report_path = output.with_suffix(".manifest.json")
    report_path.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import CGT eThor reentrancy/SWC-107 data as contract graph samples."
    )
    parser.add_argument("--source-root", required=True, help="Local clone of gsalzer/cgt")
    parser.add_argument(
        "--output", default="artifacts/datasets/cgt-ethor-reentrancy-swc107.jsonl"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-groups", type=int)
    args = parser.parse_args()
    result = build_dataset(
        args.source_root, args.output, seed=args.seed, max_groups=args.max_groups
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
