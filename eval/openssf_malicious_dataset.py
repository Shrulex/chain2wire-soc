"""Admission of real OpenSSF Malicious Packages OSV reports.

The source repository is pinned by Git commit. Only active reports under
osv/malicious are admitted; withdrawn/tombstoned reports are excluded. This
creates a positive-only package/version reference corpus, not a benign/malicious
balanced dataset or a performance benchmark.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SOURCE_REPOSITORY = "https://github.com/ossf/malicious-packages"
SOURCE_COMMIT = "b7738a9544e02a354cbd39309daf27e27903f38c"
SOURCE_LICENSE = "Apache-2.0"
DATASET_ID = "openssf-malicious-packages-pinned-2026-12"
MALICIOUS_ROOT = "osv/malicious"
SUPPORTED_ECOSYSTEMS = {
    "npm", "PyPI", "Go", "Maven", "NuGet", "RubyGems",
    "crates.io", "Packagist", "Hex", "Pub", "SwiftURL",
    "Debian", "Alpine", "Linux",
}
MAX_REPORT_BYTES = 2 * 1024 * 1024
MAX_TOTAL_REPORTS = 250_000
MAX_DETAILS_CHARS = 4000


class DatasetAdmissionError(ValueError):
    """The pinned OpenSSF report corpus failed admission validation."""


def _pairs_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    output: dict[str, Any] = {}
    for key, value in pairs:
        if key in output:
            raise DatasetAdmissionError(f"duplicate JSON key: {key}")
        output[key] = value
    return output


def _clean_text(value: Any, field: str, max_length: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        raise DatasetAdmissionError(f"{field} must be non-empty text (max {max_length})")
    text = value.strip()
    if any(ord(ch) < 32 and ch not in "\n\r\t" for ch in text):
        raise DatasetAdmissionError(f"{field} contains disallowed control characters")
    return text


def _normalise_ecosystem(value: str) -> str:
    mapping = {
        "pypi": "PyPI",
        "npm": "npm",
        "golang": "Go",
        "go": "Go",
        "maven": "Maven",
        "nuget": "NuGet",
        "rubygems": "RubyGems",
        "crates.io": "crates.io",
        "cargo": "crates.io",
        "packagist": "Packagist",
        "hex": "Hex",
        "pub": "Pub",
        "swifturl": "SwiftURL",
        "debian": "Debian",
        "alpine": "Alpine",
        "linux": "Linux",
    }
    return mapping.get(value.strip().casefold(), value.strip())


def _read_report(path: Path, base: Path) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    relative = path.relative_to(base).as_posix()
    raw = path.read_bytes()
    report_hash = hashlib.sha256(raw).hexdigest()
    source_meta = {
        "source_path": relative,
        "source_sha256": report_hash,
        "source_bytes": len(raw),
    }
    if len(raw) > MAX_REPORT_BYTES:
        return None, {**source_meta, "status": "excluded", "reason": "report exceeds 2 MiB"}
    try:
        document = json.loads(
            raw.decode("utf-8-sig", errors="strict"),
            object_pairs_hook=_pairs_no_duplicates,
            parse_constant=lambda item: (_ for _ in ()).throw(
                DatasetAdmissionError(f"invalid JSON constant {item}")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, DatasetAdmissionError, RecursionError) as exc:
        return None, {**source_meta, "status": "excluded", "reason": str(exc)[:256]}
    if not isinstance(document, dict):
        return None, {**source_meta, "status": "excluded", "reason": "OSV report root is not an object"}

    report_id = document.get("id")
    if not isinstance(report_id, str) or not report_id.startswith("MAL-"):
        return None, {**source_meta, "status": "excluded", "reason": "report ID is not an OpenSSF MAL identifier"}
    if document.get("withdrawn"):
        return None, {**source_meta, "status": "excluded", "reason": "withdrawn OSV report"}
    affected = document.get("affected")
    if not isinstance(affected, list) or len(affected) != 1 or not isinstance(affected[0], dict):
        return None, {**source_meta, "status": "excluded", "reason": "requires exactly one affected package"}
    affected_item = affected[0]
    package = affected_item.get("package")
    if not isinstance(package, dict):
        return None, {**source_meta, "status": "excluded", "reason": "affected package identity missing"}
    try:
        ecosystem = _normalise_ecosystem(_clean_text(package.get("ecosystem"), "ecosystem", 64))
        name = _clean_text(package.get("name"), "package name", 512)
    except DatasetAdmissionError as exc:
        return None, {**source_meta, "status": "excluded", "reason": str(exc)[:256]}
    if ecosystem not in SUPPORTED_ECOSYSTEMS:
        return None, {**source_meta, "status": "excluded", "reason": f"unsupported ecosystem: {ecosystem}"}

    versions = affected_item.get("versions")
    if not isinstance(versions, list) or not versions:
        return None, {**source_meta, "status": "excluded", "reason": "no explicit affected versions; range-only report excluded"}
    clean_versions: list[str] = []
    for version in versions:
        try:
            normalized = _clean_text(version, "affected version", 256)
        except DatasetAdmissionError as exc:
            return None, {**source_meta, "status": "excluded", "reason": str(exc)[:256]}
        if normalized not in clean_versions:
            clean_versions.append(normalized)
    if len(clean_versions) > 10_000:
        return None, {**source_meta, "status": "excluded", "reason": "affected version list exceeds 10000"}
    details = document.get("details", "")
    details = details.strip() if isinstance(details, str) else ""
    summary = document.get("summary", "")
    summary = summary.strip() if isinstance(summary, str) else ""
    references = document.get("references", [])
    reference_urls = []
    if isinstance(references, list):
        for item in references[:50]:
            if isinstance(item, dict) and isinstance(item.get("url"), str) and item["url"].startswith("https://"):
                reference_urls.append(item["url"][:1024])
    credits = document.get("credits", [])
    credit_names = []
    if isinstance(credits, list):
        for item in credits[:20]:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                credit_names.append(item["name"][:256])

    record = {
        "dataset_id": DATASET_ID,
        "label": "reported_malicious_by_openssf",
        "label_semantics": "upstream report; analyst interpretation required",
        "report_id": report_id,
        "package": {"ecosystem": ecosystem, "name": name},
        "affected_versions": sorted(clean_versions),
        "published": document.get("published") if isinstance(document.get("published"), str) else None,
        "modified": document.get("modified") if isinstance(document.get("modified"), str) else None,
        "summary": summary[:512],
        "details": details[:MAX_DETAILS_CHARS],
        "details_truncated": len(details) > MAX_DETAILS_CHARS,
        "references": sorted(set(reference_urls)),
        "credits": sorted(set(credit_names)),
        **source_meta,
    }
    return record, {**source_meta, "status": "admitted", "report_id": report_id, "version_count": len(clean_versions)}


def admit_dataset(
    source_root: str | Path,
    *,
    repository_commit: str,
    license_path: str | Path,
    withdrawn_root: str | Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if repository_commit != SOURCE_COMMIT:
        raise DatasetAdmissionError(
            f"source commit mismatch: expected {SOURCE_COMMIT}, got {repository_commit}"
        )
    base = Path(source_root)
    if not base.is_dir():
        raise DatasetAdmissionError("source root does not exist")
    license_file = Path(license_path)
    if not license_file.is_file():
        raise DatasetAdmissionError("source LICENSE file is missing")
    license_text = license_file.read_text(encoding="utf-8", errors="strict")
    if "Apache License" not in license_text or "Version 2.0" not in license_text:
        raise DatasetAdmissionError("source LICENSE file does not identify Apache License 2.0")
    reports = sorted(path for path in base.rglob("*.json") if path.is_file())
    if len(reports) > MAX_TOTAL_REPORTS:
        raise DatasetAdmissionError(f"report count exceeds {MAX_TOTAL_REPORTS}")
    admitted: list[dict[str, Any]] = []
    file_manifest: list[dict[str, Any]] = []
    excluded: Counter[str] = Counter()
    duplicate_ids: set[str] = set()
    for path in reports:
        record, status = _read_report(path, base)
        file_manifest.append(status)
        if status["status"] != "admitted":
            excluded[status["reason"]] += 1
            continue
        assert record is not None
        if record["report_id"] in duplicate_ids:
            excluded["duplicate report ID"] += 1
            file_manifest[-1]["status"] = "excluded"
            file_manifest[-1]["reason"] = "duplicate report ID"
            continue
        duplicate_ids.add(record["report_id"])
        admitted.append(record)

    withdrawn_manifest: list[dict[str, Any]] = []
    if withdrawn_root is not None:
        withdrawn_base = Path(withdrawn_root)
        if not withdrawn_base.is_dir():
            raise DatasetAdmissionError("withdrawn report directory does not exist")
        for path in sorted(path for path in withdrawn_base.rglob("*.json") if path.is_file()):
            raw = path.read_bytes()
            withdrawn_manifest.append({
                "source_path": path.relative_to(withdrawn_base).as_posix(),
                "source_sha256": hashlib.sha256(raw).hexdigest(),
                "source_bytes": len(raw),
                "status": "excluded",
                "reason": "source is under upstream osv/withdrawn directory",
            })
    admitted.sort(key=lambda item: (item["package"]["ecosystem"].casefold(), item["package"]["name"].casefold(), item["report_id"]))
    positives = sum(len(item["affected_versions"]) for item in admitted)
    package_ids = {
        (item["package"]["ecosystem"].casefold(), item["package"]["name"].casefold())
        for item in admitted
    }
    manifest = {
        "dataset_id": DATASET_ID,
        "source_repository": SOURCE_REPOSITORY,
        "source_commit": SOURCE_COMMIT,
        "source_license": SOURCE_LICENSE,
        "license_file_sha256": hashlib.sha256(license_file.read_bytes()).hexdigest(),
        "source_root": MALICIOUS_ROOT,
        "snapshot_type": "version-pinned repository checkout",
        "admission_policy": {
            "only_active_reports_under_osv_malicious": True,
            "withdrawn_reports_excluded": True,
            "exact_versions_required": True,
            "range_only_reports_excluded": True,
            "exactly_one_affected_package_required": True,
            "duplicate_json_keys_rejected": True,
            "unsupported_ecosystems_excluded": True,
            "private_registry_scope_inferred": False,
        },
        "counts": {
            "source_reports_seen": len(reports),
            "reports_admitted": len(admitted),
            "reports_excluded": sum(excluded.values()),
            "withdrawn_reports_excluded": len(withdrawn_manifest),
            "distinct_packages": len(package_ids),
            "package_version_positive_observations": positives,
        },
        "excluded_reasons": dict(sorted(excluded.items())),
        "file_manifest": file_manifest,
        "withdrawn_file_manifest": withdrawn_manifest,
        "limitations": [
            "Positive-only corpus; it contains no validated benign examples.",
            "An OpenSSF report is an upstream label, not an independently re-adjudicated ground truth for this project.",
            "The upstream project allows some borderline spam and typosquatting reports.",
            "Withdrawn reports are excluded from positive labels but retained in the upstream source history.",
            "Private/internal registry provenance is not inferable from package name/version and must be verified by the operator.",
            "No classifier precision, recall, F1, false-positive rate, or ROC-AUC can be estimated from this corpus alone.",
        ],
    }
    return admitted, manifest


def write_dataset(
    records: list[dict[str, Any]],
    manifest: dict[str, Any],
    output_dir: str | Path,
) -> dict[str, Any]:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    records_path = destination / "packages.jsonl"
    manifest_path = destination / "manifest.json"
    files_path = destination / "source-hashes.json"
    records_bytes = b"".join(
        json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
        for item in records
    )
    manifest_without_hash = dict(manifest)
    records_path.write_bytes(records_bytes)
    manifest_without_hash["curated_records_sha256"] = hashlib.sha256(records_bytes).hexdigest()
    manifest_without_hash["manifest_file"] = "source-hashes.json"
    active_file_manifest = manifest_without_hash.pop("file_manifest", [])
    withdrawn_file_manifest = manifest_without_hash.pop("withdrawn_file_manifest", [])
    with files_path.open("w", encoding="utf-8") as handle:
        json.dump(
            {
                "active_report_files": active_file_manifest,
                "withdrawn_report_files": withdrawn_file_manifest,
            },
            handle,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        handle.write("\n")
    manifest_without_hash["source_hash_manifest_sha256"] = hashlib.sha256(files_path.read_bytes()).hexdigest()
    manifest_path.write_text(
        json.dumps(manifest_without_hash, sort_keys=True, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "records_path": str(records_path),
        "manifest_path": str(manifest_path),
        "source_hashes_path": str(files_path),
        "manifest": manifest_without_hash,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, help="Path to the pinned checkout's osv/malicious directory")
    parser.add_argument("--license", required=True, help="Path to the pinned checkout's LICENSE file")
    parser.add_argument("--withdrawn-root", help="Optional path to the pinned checkout's osv/withdrawn directory")
    parser.add_argument("--commit", required=True, help="Exact upstream git commit")
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    records, manifest = admit_dataset(
        args.source_root,
        repository_commit=args.commit,
        license_path=args.license,
        withdrawn_root=args.withdrawn_root,
    )
    result = write_dataset(records, manifest, args.output_dir)
    print(json.dumps({
        "status": "admitted",
        "dataset_id": DATASET_ID,
        "counts": result["manifest"]["counts"],
        "curated_records_sha256": result["manifest"]["curated_records_sha256"],
        "manifest_path": result["manifest_path"],
        "records_path": result["records_path"],
        "limitations": result["manifest"]["limitations"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
