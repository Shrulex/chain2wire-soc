"""Build a local, group-disjoint graph dataset from SmartBugs Curated.

The importer never downloads or executes sources. Labels map the upstream
vulnerable line annotations to the most specific overlapping Tree-sitter
syntax nodes. Unannotated nodes are weak localization negatives, not audited
secure examples. Original contract licenses remain applicable per file.
"""
from __future__ import annotations
import argparse, hashlib, json, random, re
from collections import Counter
from pathlib import Path
from typing import Any

SMARTBUGS_REPOSITORY = "https://github.com/smartbugs/smartbugs-curated"
SMARTBUGS_COMMIT = "230e649123477eff332742a59a1c7cc6dc286cab"
DATASET_ID = "smartbugs-curated-line-localization"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


SPDX_LICENSE_RE = re.compile(
    r"SPDX-License-Identifier\\s*:\\s*([^\\r\\n*]+)",
    re.IGNORECASE,
)


def _spdx_license_metadata(source_text: str) -> tuple[list[str], str, int]:
    """Record SPDX declarations without treating them as legal approval."""
    matches = [
        match.strip().removesuffix("*/").strip()
        for match in SPDX_LICENSE_RE.findall(source_text)
        if match.strip().removesuffix("*/").strip()
    ]
    expressions = sorted(set(matches))
    if not expressions:
        status = "not_declared"
    elif len(expressions) == 1:
        status = "single_expression"
    else:
        status = "multiple_expressions_review_required"
    return expressions, status, len(matches)


def _safe_source_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"source path escapes dataset root: {relative}") from exc
    return candidate


def _split_contracts(rows: list[dict[str, Any]], seed: int) -> dict[str, str]:
    group_ids = sorted({row["group_id"] for row in rows})
    if len(group_ids) < 10:
        raise ValueError("at least 10 unique contract groups are required for a stable split")
    random.Random(seed).shuffle(group_ids)
    total = len(group_ids)
    train_end = max(1, int(total * 0.70))
    validation_end = min(max(train_end + 1, int(total * 0.85)), total - 1)
    assignment = {}
    for group_id in group_ids[:train_end]: assignment[group_id] = "train"
    for group_id in group_ids[train_end:validation_end]: assignment[group_id] = "validation"
    for group_id in group_ids[validation_end:]: assignment[group_id] = "test"
    return assignment


def _node_labels(graph: Any, vulnerable_lines: set[int]) -> tuple[dict[str, int], list[int]]:
    syntax_nodes = [node for node in graph.nodes if node.node_type == "syntax"]
    statement_suffixes = ("_statement", "_declaration", "_definition")
    statement_types = {
        "function_definition", "function_declaration", "class_definition",
        "class_declaration", "variable_declaration", "lexical_declaration",
        "import_statement", "return_statement", "if_statement",
        "for_statement", "while_statement", "expression_statement",
    }
    selected, unmapped = set(), []
    for line in sorted(vulnerable_lines):
        candidates = [node for node in syntax_nodes if node.line_start <= line <= node.line_end]
        if not candidates:
            unmapped.append(line)
            continue
        # Prefer the narrowest statement/declaration containing the annotated
        # line; only fall back to arbitrary syntax nodes if the grammar has no
        # statement node for that line.
        statement_candidates = [
            node for node in candidates
            if node.kind in statement_types or node.kind.endswith(statement_suffixes)
        ]
        pool = statement_candidates or candidates
        shortest_span = min(node.line_end - node.line_start for node in pool)
        narrowest = [node for node in pool if node.line_end - node.line_start == shortest_span]
        max_depth = max(int(node.attributes.get("depth", 0)) for node in narrowest)
        selected.update(
            node.node_id for node in narrowest
            if int(node.attributes.get("depth", 0)) == max_depth
        )
    return {node.node_id: int(node.node_id in selected) for node in syntax_nodes}, unmapped


def build_dataset(source_root: str | Path, output_path: str | Path, *,
                  seed: int = 42, max_contracts: int | None = None) -> dict[str, Any]:
    root = Path(source_root).resolve()
    metadata_path = root / "vulnerabilities.json"
    if not metadata_path.is_file():
        raise FileNotFoundError(f"vulnerabilities.json not found under {root}")
    metadata_raw = metadata_path.read_bytes()
    entries = json.loads(metadata_raw)
    if not isinstance(entries, list):
        raise ValueError("vulnerabilities.json must contain a JSON array")
    try:
        from services.graph_ml.extractor import extract_code_graph
    except ImportError as exc:
        raise RuntimeError("install Tree-sitter graph extra before importing") from exc

    prepared, skipped = [], []
    for item in entries:
        if max_contracts is not None and len(prepared) >= max_contracts:
            break
        relative = item.get("path")
        if not isinstance(relative, str) or not relative.startswith("dataset/"):
            skipped.append({"path": str(relative), "reason": "invalid dataset-relative path"})
            continue
        source_path = _safe_source_path(root, relative)
        if not source_path.is_file():
            skipped.append({"path": relative, "reason": "source file missing"})
            continue
        vulnerabilities = item.get("vulnerabilities")
        if not isinstance(vulnerabilities, list) or not vulnerabilities:
            skipped.append({"path": relative, "reason": "no vulnerability line annotations"})
            continue
        vulnerable_lines, categories = set(), set()
        for vulnerability in vulnerabilities:
            if not isinstance(vulnerability, dict): continue
            category = vulnerability.get("category")
            if isinstance(category, str) and category.strip(): categories.add(category.strip().lower())
            lines = vulnerability.get("lines", [])
            if isinstance(lines, list):
                vulnerable_lines.update(line for line in lines if type(line) is int and line >= 1)
        if not vulnerable_lines:
            skipped.append({"path": relative, "reason": "no valid positive source-line labels"})
            continue

        source_bytes = source_path.read_bytes()
        source_hash = hashlib.sha256(source_bytes).hexdigest()
        source_text = source_bytes.decode("utf-8", errors="replace")
        spdx_expressions, spdx_status, spdx_declaration_count = (
            _spdx_license_metadata(source_text)
        )
        graph = extract_code_graph(source_text, relative, language="solidity")
        labels, unmapped = _node_labels(graph, vulnerable_lines)
        positive_nodes = sum(labels.values())
        if not positive_nodes:
            skipped.append({"path": relative, "reason": "no annotated lines mapped to syntax nodes"})
            continue
        prepared.append({
            "group_id": "contract-" + source_hash,
            "dataset_id": DATASET_ID,
            "source_path": relative,
            "source_sha256": source_hash,
            "source_size_bytes": len(source_bytes),
            "spdx_license_expressions": spdx_expressions,
            "spdx_declaration_status": spdx_status,
            "spdx_declaration_count": spdx_declaration_count,
            "license_review_status": "UNREVIEWED",
            "license_verified": False,
            "vulnerable_lines": sorted(vulnerable_lines),
            "unmapped_vulnerable_lines": unmapped,
            "categories": sorted(categories),
            "graph": graph.to_dict(),
            "labels": labels,
            "syntax_node_count": len(labels),
            "positive_node_count": positive_nodes,
        })

    split_by_group = _split_contracts(prepared, seed)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    category_counts, split_counts, node_counts = Counter(), Counter(), Counter()
    spdx_status_counts, spdx_expression_counts = Counter(), Counter()
    missing_spdx_paths, multiple_spdx_paths = [], []
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        for row in sorted(prepared, key=lambda item: item["source_path"]):
            split = split_by_group[row["group_id"]]
            for category in row["categories"]: category_counts[category] += 1
            split_counts[split] += 1
            spdx_status_counts[row["spdx_declaration_status"]] += 1
            for expression in row["spdx_license_expressions"]:
                spdx_expression_counts[expression] += 1
            if row["spdx_declaration_status"] == "not_declared":
                missing_spdx_paths.append(row["source_path"])
            if row["spdx_declaration_status"] == "multiple_expressions_review_required":
                multiple_spdx_paths.append(row["source_path"])
            node_counts[f"{split}_positive_nodes"] += row["positive_node_count"]
            node_counts[f"{split}_all_nodes"] += row["syntax_node_count"]
            record = {
                "group_id": row["group_id"], "split": split, "dataset_id": DATASET_ID,
                "graph": row["graph"], "labels": row["labels"],
                "label_semantics": "weakly_supervised_annotated_vulnerable_source_line_localization",
                "source_metadata": {
                    "path": row["source_path"], "sha256": row["source_sha256"],
                    "size_bytes": row["source_size_bytes"],
                    "spdx_license_expressions": row["spdx_license_expressions"],
                    "spdx_declaration_status": row["spdx_declaration_status"],
                    "spdx_declaration_count": row["spdx_declaration_count"],
                    "license_review_status": row["license_review_status"],
                    "license_verified": row["license_verified"],
                    "vulnerable_lines": row["vulnerable_lines"],
                    "unmapped_vulnerable_lines": row["unmapped_vulnerable_lines"],
                    "categories": row["categories"], "upstream_repository": SMARTBUGS_REPOSITORY,
                    "upstream_commit": SMARTBUGS_COMMIT,
                    "per_file_license": "must be audited from source attribution before redistribution",
                },
            }
            handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")

    report = {
        "dataset_id": DATASET_ID, "upstream_repository": SMARTBUGS_REPOSITORY,
        "upstream_commit": SMARTBUGS_COMMIT,
        "upstream_metadata_sha256": hashlib.sha256(metadata_raw).hexdigest(),
        "output_sha256": sha256_file(output), "seed": seed,
        "contracts_in_manifest": len(entries), "contracts_imported": len(prepared),
        "contracts_skipped": len(skipped),
        "split_contract_counts": dict(sorted(split_counts.items())),
        "vulnerability_category_counts": dict(sorted(category_counts.items())),
        "node_label_counts": dict(sorted(node_counts.items())),
        "source_license_review": {
            "status": "UNREVIEWED",
            "license_verified": False,
            "per_file_spdx_declaration_status_counts": dict(sorted(spdx_status_counts.items())),
            "per_file_spdx_expression_counts": dict(sorted(spdx_expression_counts.items())),
            "files_without_spdx_declaration": sorted(missing_spdx_paths),
            "files_with_multiple_spdx_expressions": sorted(multiple_spdx_paths),
            "note": "SPDX headers are recorded as source metadata only; they do not establish ownership, compatibility, or permission to redistribute. Human per-file review remains required.",
        },
        "skipped": skipped,
        "label_limitations": [
            "SmartBugs Curated is a collection of vulnerable contracts, not a balanced secure/vulnerable contract classification corpus.",
            "Positive labels map upstream vulnerable source lines to the narrowest Tree-sitter syntax nodes.",
            "Unannotated syntax nodes are weak negatives for localization only; they are not independently audited secure code.",
            "A source-line annotation may not identify every root cause or complete vulnerability span.",
            "Original contract licenses differ; do not redistribute contract source or derived code excerpts without per-file license review.",
        ],
    }
    report_path = output.with_suffix(".manifest.json")
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Import a local SmartBugs Curated clone into graph JSONL.")
    parser.add_argument("--source-root", required=True)
    parser.add_argument("--output", default="artifacts/datasets/smartbugs-curated-line-localization.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-contracts", type=int)
    args = parser.parse_args()
    result = build_dataset(args.source_root, args.output, seed=args.seed, max_contracts=args.max_contracts)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
