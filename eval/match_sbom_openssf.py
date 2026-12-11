"""Exact SBOM-to-OpenSSF malicious-package reference matching.

OpenSSF reports concern packages on public registries, but the SBOM does not
prove where a package was resolved from. Matches are analyst-review candidates.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from typing import Any
from services.soc.sbom import parse_sbom
from eval.openssf_malicious_dataset import DATASET_ID, SOURCE_COMMIT

def load_verified_records(dataset_path: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Load only the exact JSONL artifact whose digest is recorded in the manifest."""
    expected = manifest.get("curated_records_sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError("dataset manifest is missing a valid curated-records SHA-256")
    raw = dataset_path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError("dataset JSONL digest does not match the pinned manifest")
    try:
        rows = [
            json.loads(line)
            for line in raw.decode("utf-8", errors="strict").splitlines()
            if line.strip()
        ]
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("dataset JSONL is not valid UTF-8 JSON Lines") from exc
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("dataset JSONL contains a non-object record")
    return rows


def match_packages(parsed_sbom: dict[str, Any], dataset_records: list[dict[str, Any]], *, operator_confirms_public_registry: bool) -> dict[str, Any]:
    index: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for record in dataset_records:
        package = record.get("package", {})
        ecosystem, name, versions = package.get("ecosystem"), package.get("name"), record.get("affected_versions", [])
        if not isinstance(ecosystem, str) or not isinstance(name, str) or not isinstance(versions, list):
            continue
        for version in versions:
            if isinstance(version, str):
                # Ecosystem labels are case-insensitive, but package names are
                # compared exactly to avoid false positives for case-sensitive
                # ecosystems such as Maven and Go module paths.
                index.setdefault((ecosystem.casefold(), name, version), []).append(record)
    matches = []
    for package in parsed_sbom["packages"]:
        identity = (package.ecosystem.casefold(), package.name, package.version)
        for record in index.get(identity, []):
            matches.append({
                "package": package.to_dict(),
                "upstream_report_id": record["report_id"],
                "upstream_label": record["label"],
                "upstream_label_semantics": record["label_semantics"],
                "upstream_summary": record.get("summary", ""),
                "upstream_details": record.get("details", ""),
                "upstream_references": record.get("references", []),
                "source_commit": SOURCE_COMMIT,
                "source_path": record["source_path"],
                "source_sha256": record["source_sha256"],
                "public_registry_provenance": (
                    "operator_asserted_not_independently_verified"
                    if operator_confirms_public_registry else "unknown_not_proven_by_sbom"
                ),
                "analyst_review_required": True,
                "incident_created": False,
            })
    return {
        "dataset_id": DATASET_ID,
        "dataset_source_commit": SOURCE_COMMIT,
        "sbom_sha256": parsed_sbom["document_sha256"],
        "format": parsed_sbom["format"],
        "package_count": parsed_sbom["package_count"],
        "candidate_match_count": len(matches),
        "matches": matches,
        "registry_boundary": (
            "Exact ecosystem/name/version matches are candidates only. OpenSSF reports concern public registries; "
            "the SBOM does not prove the resolved registry. Verify lockfile resolved URL, integrity and build "
            "provenance before treating a match as applicable."
        ),
        "context_only": True,
        "incident_created": False,
        "source_positive_only": True,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sbom", required=True)
    parser.add_argument("--dataset-jsonl", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--format", default="auto", choices=["auto", "cyclonedx", "spdx"])
    parser.add_argument("--operator-confirms-public-registry", action="store_true",
                        help="Record an operator assertion based on external lockfile/registry evidence; not independently verified.")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    if manifest.get("dataset_id") != DATASET_ID or manifest.get("source_commit") != SOURCE_COMMIT:
        raise SystemExit("dataset manifest does not match the pinned OpenSSF source")
    parsed = parse_sbom(Path(args.sbom).read_bytes(), source_format=args.format)
    try:
        records = load_verified_records(Path(args.dataset_jsonl), manifest)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    result = match_packages(parsed, records, operator_confirms_public_registry=args.operator_confirms_public_registry)
    Path(args.output).write_text(json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "completed",
        "candidate_match_count": result["candidate_match_count"],
        "registry_provenance": "operator_asserted" if args.operator_confirms_public_registry else "unknown",
        "context_only": True,
        "output": args.output,
    }, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
