"""Provenance-aware inventory and group split for versioned Solidity corpora.

This utility does not download source files, approve licenses, or certify labels.
It inventories local sources, extracts declared SPDX expressions, hashes exact
bytes, links compiler-version variants, and writes deterministic group splits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

VERSION_DIR_RE = re.compile(r"^\d+(?:_\d+)+$")
LABEL_SUFFIX_RE = re.compile(r"_(ree|safe)\d+\.sol$", re.IGNORECASE)
SPDX_RE = re.compile(r"SPDX-License-Identifier\s*:\s*([^\r\n*]+)", re.IGNORECASE)
SPLITS = ("train", "validation", "test")


class _UnionFind:
    def __init__(self, size: int) -> None:
        self.parent = list(range(size))
        self.rank = [0] * size

    def find(self, item: int) -> int:
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, left: int, right: int) -> None:
        root_left = self.find(left)
        root_right = self.find(right)
        if root_left == root_right:
            return
        if self.rank[root_left] < self.rank[root_right]:
            root_left, root_right = root_right, root_left
        self.parent[root_right] = root_left
        if self.rank[root_left] == self.rank[root_right]:
            self.rank[root_left] += 1


def _normalise_version(value: str) -> str:
    return value.strip().replace(".", "_")


def _strip_solidity_comments(source: str) -> str:
    """Remove comments while preserving quoted strings and line boundaries."""
    output: list[str] = []
    index = 0
    quote: str | None = None
    while index < len(source):
        char = source[index]
        next_char = source[index + 1] if index + 1 < len(source) else ""

        if quote:
            output.append(char)
            if char == "\\" and index + 1 < len(source):
                index += 1
                output.append(source[index])
            elif char == quote:
                quote = None
        elif char in {"'", '"'}:
            quote = char
            output.append(char)
        elif char == "/" and next_char == "/":
            output.extend((" ", " "))
            index += 1
            while index + 1 < len(source) and source[index + 1] != "\n":
                index += 1
                output.append(" ")
        elif char == "/" and next_char == "*":
            output.extend((" ", " "))
            index += 1
            while index + 1 < len(source):
                index += 1
                if source[index] == "*" and source[index + 1] == "/":
                    output.extend((" ", " "))
                    index += 1
                    break
                output.append("\n" if source[index] == "\n" else " ")
        else:
            output.append(char)
        index += 1
    return "".join(output)


def _extract_import_specifiers(source: str) -> list[str]:
    """Find import statements while skipping comments and unrelated string literals."""
    cleaned = _strip_solidity_comments(source)
    specifiers: set[str] = set()
    index = 0
    while index < len(cleaned):
        char = cleaned[index]
        if char in {"'", '"'}:
            quote = char
            index += 1
            while index < len(cleaned):
                if cleaned[index] == "\\":
                    index += 2
                    continue
                if cleaned[index] == quote:
                    index += 1
                    break
                index += 1
            continue

        token = "import"
        before_is_identifier = (
            index > 0 and (cleaned[index - 1].isalnum() or cleaned[index - 1] in "_$")
        )
        after_index = index + len(token)
        after_is_identifier = (
            after_index < len(cleaned)
            and (cleaned[after_index].isalnum() or cleaned[after_index] in "_$")
        )
        if (
            cleaned.startswith(token, index)
            and not before_is_identifier
            and not after_is_identifier
        ):
            statement_end = cleaned.find(";", after_index)
            if statement_end < 0:
                break
            statement = cleaned[after_index:statement_end]
            path_match = re.search(r"""["']([^"']+)["']""", statement)
            if path_match:
                specifiers.add(path_match.group(1).strip())
            index = statement_end + 1
            continue
        index += 1
    return sorted(specifiers)


def _read_source(path: Path) -> tuple[str, str, list[str], int, list[str]]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Solidity source is not valid UTF-8: {path}") from exc
    digest = hashlib.sha256(raw).hexdigest()
    declarations = sorted({match.strip() for match in SPDX_RE.findall(text) if match.strip()})
    import_specifiers = _extract_import_specifiers(text)
    return text, digest, declarations, len(raw), import_specifiers


def _license_declaration_status(declarations: list[str]) -> str:
    if not declarations:
        return "UNDECLARED"
    if len(declarations) > 1:
        return "MULTIPLE_DISTINCT_DECLARATIONS_REVIEW_REQUIRED"
    return "DECLARED_REVIEW_REQUIRED"


def _resolve_import_references(
    path: Path,
    version_root: Path,
    dataset_root: Path,
    source_data: dict[Path, dict[str, Any]],
    import_specifiers: list[str],
) -> list[dict[str, Any]]:
    references: list[dict[str, Any]] = []
    version_root_resolved = version_root.resolve()
    for specifier in import_specifiers:
        if not specifier.startswith("."):
            references.append({
                "specifier": specifier,
                "kind": "external_or_base_path",
                "resolution_status": "NOT_FETCHED",
                "resolved_source_file": None,
                "resolved_source_sha256": None,
                "resolved_source_size_bytes": None,
                "resolved_spdx_declarations": [],
                "resolved_target_labelled": None,
            })
            continue

        target_path = (path.parent / specifier).resolve()
        try:
            target_path.relative_to(version_root_resolved)
        except ValueError:
            references.append({
                "specifier": specifier,
                "kind": "relative",
                "resolution_status": "BLOCKED_OUTSIDE_COMPILER_ROOT",
                "resolved_source_file": None,
                "resolved_source_sha256": None,
                "resolved_source_size_bytes": None,
                "resolved_spdx_declarations": [],
                "resolved_target_labelled": None,
            })
            continue

        target_data = source_data.get(target_path)
        if target_data is None:
            references.append({
                "specifier": specifier,
                "kind": "relative",
                "resolution_status": "MISSING_RELATIVE_IMPORT",
                "resolved_source_file": None,
                "resolved_source_sha256": None,
                "resolved_source_size_bytes": None,
                "resolved_spdx_declarations": [],
                "resolved_target_labelled": None,
            })
            continue

        target_relative = target_path.relative_to(dataset_root.resolve()).as_posix()
        references.append({
            "specifier": specifier,
            "kind": "relative",
            "resolution_status": "RESOLVED_LOCAL_SOURCE",
            "resolved_source_file": target_relative,
            "resolved_source_sha256": target_data["source_sha256"],
            "resolved_source_size_bytes": target_data["source_size_bytes"],
            "resolved_spdx_declarations": target_data["spdx_declarations"],
            "resolved_target_labelled": bool(target_data["labelled"]),
        })
    return references


def _discover_sources(
    dataset_root: Path, compiler_version: str | None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not dataset_root.exists() or not dataset_root.is_dir():
        raise ValueError(f"dataset root is not a directory: {dataset_root}")

    requested_version = _normalise_version(compiler_version) if compiler_version else None
    version_roots = sorted(
        path for path in dataset_root.iterdir()
        if path.is_dir() and VERSION_DIR_RE.fullmatch(path.name)
    )
    if requested_version:
        version_roots = [path for path in version_roots if path.name == requested_version]
        if not version_roots:
            raise ValueError(f"compiler version folder not found: {requested_version}")
    if not version_roots:
        raise ValueError("dataset root must contain version folders such as 0_8")

    records: list[dict[str, Any]] = []
    auxiliary_sources: list[dict[str, Any]] = []
    for version_root in version_roots:
        source_paths = sorted(
            path.resolve() for path in version_root.rglob("*")
            if path.is_file() and path.suffix.lower() == ".sol"
        )
        source_data: dict[Path, dict[str, Any]] = {}
        for source_path in source_paths:
            _, digest, declarations, source_size_bytes, imports = _read_source(source_path)
            source_data[source_path] = {
                "source_sha256": digest,
                "source_size_bytes": source_size_bytes,
                "spdx_declarations": declarations,
                "import_specifiers": imports,
                "labelled": bool(LABEL_SUFFIX_RE.search(source_path.name)),
            }

        for path in source_paths:
            relative_to_version = path.relative_to(version_root.resolve()).as_posix()
            match = LABEL_SUFFIX_RE.search(path.name)
            _, digest, spdx_declarations, source_size_bytes, import_specifiers = _read_source(path)
            import_references = _resolve_import_references(
                path,
                version_root,
                dataset_root,
                source_data,
                import_specifiers,
            )
            if not match:
                auxiliary_sources.append({
                    "source_file": path.relative_to(dataset_root.resolve()).as_posix(),
                    "compiler_version_folder": version_root.name,
                    "source_sha256": digest,
                    "source_size_bytes": source_size_bytes,
                    "spdx_declarations": spdx_declarations,
                    "spdx_license": spdx_declarations[0] if len(spdx_declarations) == 1 else None,
                    "license_declaration_status": _license_declaration_status(spdx_declarations),
                    "license_review_status": "REVIEW_REQUIRED",
                    "import_specifiers": import_specifiers,
                    "import_references": import_references,
                    "record_role": "unlabelled_auxiliary_source",
                })
                continue

            label_name = match.group(1).lower()
            label = 1 if label_name == "ree" else 0
            category = relative_to_version.split("/", 1)[0]
            records.append({
                "sample_id": path.relative_to(dataset_root.resolve()).as_posix(),
                "source_file": path.relative_to(dataset_root.resolve()).as_posix(),
                "scenario_key": relative_to_version,
                "compiler_version_folder": version_root.name,
                "compiler_version": version_root.name.replace("_", "."),
                "category": category,
                "label": label,
                "label_name": "reentrant" if label == 1 else "safe_under_reentrancy_policy",
                "label_source": "filename_suffix",
                "source_sha256": digest,
                "source_size_bytes": source_size_bytes,
                "spdx_declarations": spdx_declarations,
                "spdx_license": spdx_declarations[0] if len(spdx_declarations) == 1 else None,
                "license_declaration_status": _license_declaration_status(spdx_declarations),
                "license_review_status": "REVIEW_REQUIRED",
                "label_review_status": "UNVERIFIED",
                "import_scan_method": "comment_aware_lexical_scanner",
                "import_specifiers": import_specifiers,
                "import_references": import_references,
            })

    if not records:
        raise ValueError("no labelled Solidity source files were found in the selected version folders")
    return records, auxiliary_sources


def _assign_groups(records: list[dict[str, Any]]) -> dict[str, list[int]]:
    """Link version variants by relative scenario path and exact clones by SHA-256."""
    union_find = _UnionFind(len(records))
    by_scenario: dict[str, int] = {}
    by_digest: dict[str, int] = {}

    for index, record in enumerate(records):
        scenario_key = record["scenario_key"]
        digest = record["source_sha256"]
        if scenario_key in by_scenario:
            union_find.union(index, by_scenario[scenario_key])
        else:
            by_scenario[scenario_key] = index
        if digest in by_digest:
            union_find.union(index, by_digest[digest])
        else:
            by_digest[digest] = index

    components: dict[int, list[int]] = defaultdict(list)
    for index in range(len(records)):
        components[union_find.find(index)].append(index)

    group_indices: dict[str, list[int]] = {}
    for indices in components.values():
        scenario_keys = sorted({records[index]["scenario_key"] for index in indices})
        group_identity = "\n".join(scenario_keys)
        group_id = "scenario:" + hashlib.sha256(group_identity.encode("utf-8")).hexdigest()[:20]
        labels = {records[index]["label"] for index in indices}
        if len(labels) != 1:
            sources = [records[index]["source_file"] for index in indices]
            raise ValueError(
                "one duplicate/variant group has conflicting filename labels: "
                + ", ".join(sources[:8])
            )
        group_indices[group_id] = indices
        for index in indices:
            records[index]["group_id"] = group_id
    return group_indices


def _group_split(
    records: list[dict[str, Any]],
    group_indices: dict[str, list[int]],
    *,
    seed: int,
    validation_ratio: float,
    test_ratio: float,
    minimum_groups_per_class_per_split: int,
) -> dict[str, str]:
    if not 0 < validation_ratio < 1 or not 0 < test_ratio < 1:
        raise ValueError("validation_ratio and test_ratio must each be between 0 and 1")
    if validation_ratio + test_ratio >= 1:
        raise ValueError("validation_ratio + test_ratio must be less than 1")
    if minimum_groups_per_class_per_split < 1:
        raise ValueError("minimum_groups_per_class_per_split must be positive")

    groups_by_label: dict[int, list[str]] = {0: [], 1: []}
    for group_id, indices in group_indices.items():
        labels = {records[index]["label"] for index in indices}
        if len(labels) != 1:
            raise ValueError(f"group {group_id} contains conflicting labels")
        groups_by_label[next(iter(labels))].append(group_id)

    minimum_total = minimum_groups_per_class_per_split * len(SPLITS)
    for label, group_ids in groups_by_label.items():
        if len(group_ids) < minimum_total:
            raise ValueError(
                f"class {label} has {len(group_ids)} independent groups; "
                f"at least {minimum_total} are required to populate all splits"
            )

    assignments: dict[str, str] = {}
    for label, group_ids in groups_by_label.items():
        ordered = sorted(
            group_ids,
            key=lambda group_id: hashlib.sha256(
                f"{seed}\0{label}\0{group_id}".encode("utf-8")
            ).hexdigest(),
        )
        validation_count = max(
            minimum_groups_per_class_per_split,
            int(round(len(ordered) * validation_ratio)),
        )
        test_count = max(
            minimum_groups_per_class_per_split,
            int(round(len(ordered) * test_ratio)),
        )
        while len(ordered) - validation_count - test_count < minimum_groups_per_class_per_split:
            if validation_count > minimum_groups_per_class_per_split and validation_count >= test_count:
                validation_count -= 1
            elif test_count > minimum_groups_per_class_per_split:
                test_count -= 1
            else:
                raise ValueError(f"class {label} cannot satisfy minimum group counts")

        train_end = len(ordered) - validation_count - test_count
        validation_end = len(ordered) - test_count
        for group_id in ordered[:train_end]:
            assignments[group_id] = "train"
        for group_id in ordered[train_end:validation_end]:
            assignments[group_id] = "validation"
        for group_id in ordered[validation_end:]:
            assignments[group_id] = "test"

    for record in records:
        record["split"] = assignments[record["group_id"]]
    _validate_split_integrity(
        records,
        assignments,
        minimum_groups_per_class_per_split=minimum_groups_per_class_per_split,
    )
    return assignments


def _validate_split_integrity(
    records: list[dict[str, Any]],
    assignments: dict[str, str],
    *,
    minimum_groups_per_class_per_split: int,
) -> None:
    groups_per_split: dict[str, dict[int, set[str]]] = {
        split: {0: set(), 1: set()} for split in SPLITS
    }
    for record in records:
        split = record["split"]
        if assignments.get(record["group_id"]) != split:
            raise ValueError("group split assignment is inconsistent")
        groups_per_split[split][record["label"]].add(record["group_id"])

    for split in SPLITS:
        for label in (0, 1):
            count = len(groups_per_split[split][label])
            if count < minimum_groups_per_class_per_split:
                raise ValueError(
                    f"{split} split has only {count} independent groups for class {label}"
                )


def build_inventory(
    dataset_root: str | Path,
    *,
    dataset_id: str,
    compiler_version: str | None = None,
    seed: int = 42,
    validation_ratio: float = 0.15,
    test_ratio: float = 0.15,
    minimum_groups_per_class_per_split: int = 2,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, str]]:
    root = Path(dataset_root)
    if not isinstance(dataset_id, str) or not dataset_id.strip():
        raise ValueError("dataset_id must be a non-empty string")

    records, auxiliary_sources = _discover_sources(root, compiler_version)
    group_indices = _assign_groups(records)
    assignments = _group_split(
        records,
        group_indices,
        seed=seed,
        validation_ratio=validation_ratio,
        test_ratio=test_ratio,
        minimum_groups_per_class_per_split=minimum_groups_per_class_per_split,
    )

    for record in records:
        record["dataset_id"] = dataset_id.strip()

    by_version: dict[str, dict[str, int]] = {}
    by_category: dict[str, dict[str, int]] = {}
    license_counts: Counter[str] = Counter()
    license_status_counts: Counter[str] = Counter()
    auxiliary_license_counts: Counter[str] = Counter()
    import_counts: Counter[str] = Counter()
    split_samples: Counter[str] = Counter()
    split_groups: dict[str, dict[str, set[str]]] = {
        split: {"0": set(), "1": set()} for split in SPLITS
    }
    for record in records:
        version = record["compiler_version_folder"]
        by_version.setdefault(version, {"samples": 0, "reentrant": 0, "safe": 0})
        by_version[version]["samples"] += 1
        by_version[version]["reentrant" if record["label"] == 1 else "safe"] += 1
        by_category.setdefault(record["category"], {"samples": 0, "reentrant": 0, "safe": 0})
        by_category[record["category"]]["samples"] += 1
        by_category[record["category"]]["reentrant" if record["label"] == 1 else "safe"] += 1
        license_counts[record["spdx_license"] or "UNDECLARED_OR_AMBIGUOUS"] += 1
        license_status_counts[record["license_declaration_status"]] += 1
        for reference in record["import_references"]:
            import_counts[reference["resolution_status"]] += 1
        split_samples[record["split"]] += 1

    for record in auxiliary_sources:
        auxiliary_license_counts[record["spdx_license"] or "UNDECLARED_OR_AMBIGUOUS"] += 1
        for reference in record["import_references"]:
            import_counts[reference["resolution_status"]] += 1

    scenarios_by_group = {
        group_id: sorted({records[index]["scenario_key"] for index in indices})
        for group_id, indices in group_indices.items()
    }
    multi_version_groups = sum(
        1 for indices in group_indices.values()
        if len({records[index]["compiler_version_folder"] for index in indices}) > 1
    )
    exact_hash_counts = Counter(record["source_sha256"] for record in records)
    summary = {
        "dataset_id": dataset_id.strip(),
        "admission_status": "CANDIDATE_ONLY",
        "license_verified": False,
        "labels_verified": False,
        "source_count": len(records),
        "source_bytes_total": sum(record["source_size_bytes"] for record in records),
        "auxiliary_source_count": len(auxiliary_sources),
        "auxiliary_source_bytes_total": sum(record["source_size_bytes"] for record in auxiliary_sources),
        "discovered_solidity_file_count": len(records) + len(auxiliary_sources),
        "group_count": len(group_indices),
        "multi_version_group_count": multi_version_groups,
        "exact_content_duplicate_hash_groups": sum(1 for count in exact_hash_counts.values() if count > 1),
        "compiler_versions": by_version,
        "categories": by_category,
        "spdx_declaration_counts": dict(sorted(license_counts.items())),
        "license_declaration_status_counts": dict(sorted(license_status_counts.items())),
        "auxiliary_spdx_declaration_counts": dict(sorted(auxiliary_license_counts.items())),
        "import_resolution_counts": dict(sorted(import_counts.items())),
        "samples_by_split": {split: split_samples[split] for split in SPLITS},
        "independent_groups_by_split_and_label": {
            split: {label: len(split_groups[split][label]) for label in ("0", "1")}
            for split in SPLITS
        },
        "split_policy": {
            "unit": "group_id",
            "grouping": "same relative scenario path across compiler versions OR exact source SHA-256; local imports are recorded for dependency review",
            "seed": seed,
            "validation_ratio_target": validation_ratio,
            "test_ratio_target": test_ratio,
            "minimum_groups_per_class_per_split": minimum_groups_per_class_per_split,
        },
        "warnings": [
            "SPDX declarations are recorded, not legally approved; review every sample and auxiliary source plus imported dependency before reuse.",
            "Import scanning is comment-aware lexical analysis, not a full Solidity compiler or AST resolution; external/base-path imports are never fetched and shared local dependencies are not automatically merged into split groups.",
            "Unlabelled Solidity files are recorded as auxiliary sources and are never assigned synthetic binary labels.",
            "Binary labels are inferred from filename suffixes and remain unverified until independently audited.",
            "Compiler-version variants are grouped and must never cross train/validation/test splits.",
            "This inventory is not a graph dataset and does not authorize model training.",
        ],
    }
    summary["auxiliary_sources"] = auxiliary_sources
    return records, summary, assignments


def write_inventory(
    records: list[dict[str, Any]],
    summary: dict[str, Any],
    assignments: dict[str, str],
    output_dir: str | Path,
) -> dict[str, str]:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    inventory_path = destination / "source_inventory.jsonl"
    inventory_bytes = "".join(
        json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
        for record in sorted(records, key=lambda item: item["sample_id"])
    ).encode("utf-8")
    inventory_path.write_bytes(inventory_bytes)

    auxiliary_records = summary.get("auxiliary_sources", [])
    auxiliary_path = destination / "auxiliary_source_inventory.jsonl"
    auxiliary_bytes = "".join(
        json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
        for record in sorted(auxiliary_records, key=lambda item: item["source_file"])
    ).encode("utf-8")
    auxiliary_path.write_bytes(auxiliary_bytes)

    split_manifest = {
        "dataset_id": summary["dataset_id"],
        "status": "CANDIDATE_ONLY",
        "seed": summary["split_policy"]["seed"],
        "group_to_split": dict(sorted(assignments.items())),
        "license_verified": False,
        "labels_verified": False,
    }
    split_path = destination / "group_split_manifest.json"
    split_bytes = (
        json.dumps(split_manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    split_path.write_bytes(split_bytes)

    summary = dict(summary)
    summary.pop("auxiliary_sources", None)
    summary["source_inventory_sha256"] = hashlib.sha256(inventory_bytes).hexdigest()
    summary["auxiliary_source_inventory_sha256"] = hashlib.sha256(auxiliary_bytes).hexdigest()
    summary["group_split_manifest_sha256"] = hashlib.sha256(split_bytes).hexdigest()
    summary_path = destination / "audit_summary.json"
    summary_bytes = (
        json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    summary_path.write_bytes(summary_bytes)
    return {
        "inventory": str(inventory_path),
        "auxiliary_inventory": str(auxiliary_path),
        "split_manifest": str(split_path),
        "summary": str(summary_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inventory a local versioned Solidity corpus without approving its labels or licenses."
    )
    parser.add_argument("--dataset-root", required=True, help="Directory containing version folders such as 0_8/")
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument("--compiler-version", help="Optional version folder, e.g. 0_8 or 0.8")
    parser.add_argument("--output-dir", default="artifacts/dataset-audit")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--validation-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--minimum-groups-per-class-per-split", type=int, default=2)
    args = parser.parse_args()

    records, summary, assignments = build_inventory(
        args.dataset_root,
        dataset_id=args.dataset_id,
        compiler_version=args.compiler_version,
        seed=args.seed,
        validation_ratio=args.validation_ratio,
        test_ratio=args.test_ratio,
        minimum_groups_per_class_per_split=args.minimum_groups_per_class_per_split,
    )
    outputs = write_inventory(records, summary, assignments, args.output_dir)
    print(json.dumps({"summary": summary, "outputs": outputs}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
