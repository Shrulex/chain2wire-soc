"""Local, integrity-checked importer for the pinned OpenSSF malicious-package corpus.

Only OSV metadata is imported. Package archives, source trees, dependencies and
install scripts are never downloaded, installed, extracted or executed.
Upstream labels remain analyst-review context, not independently adjudicated
ground truth. A missing match is inconclusive, never a benign verdict.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Sequence

from eval.openssf_malicious_dataset import (
    DATASET_ID,
    SOURCE_COMMIT,
    SOURCE_LICENSE,
    SOURCE_REPOSITORY,
    SUPPORTED_ECOSYSTEMS,
)
from services.soc.store import SQLiteSocStore

MAX_DATASET_BYTES = 256 * 1024 * 1024
MAX_SOURCE_HASHES_BYTES = 256 * 1024 * 1024
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_REPORTS = 100_000
MAX_VERSION_OBSERVATIONS = 300_000
MAX_REFERENCES = 50
MAX_SUMMARY_CHARS = 512
MAX_DETAILS_CHARS = 4_000
REPORT_ID_RE = re.compile(r"MAL-[A-Za-z0-9.-]{1,64}")
SHA256_RE = re.compile(r"[0-9a-f]{64}")


class OpenSSFFeedError(ValueError):
    """The pinned corpus files are incomplete, invalid or unsafe to import."""


def _pairs_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise OpenSSFFeedError(f"duplicate JSON key: {key[:80]}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise OpenSSFFeedError(f"invalid JSON constant: {value}")


def _read_bounded(path: Path, limit: int, label: str) -> bytes:
    try:
        with path.open("rb") as handle:
            raw = handle.read(limit + 1)
    except OSError as exc:
        raise OpenSSFFeedError(f"could not read {label} ({type(exc).__name__})") from None
    if len(raw) > limit:
        raise OpenSSFFeedError(f"{label} exceeds the {limit}-byte safety limit")
    return raw


def _read_json(raw: bytes, label: str) -> Any:
    try:
        return json.loads(
            raw.decode("utf-8-sig", errors="strict"),
            object_pairs_hook=_pairs_no_duplicates,
            parse_constant=_reject_constant,
        )
    except OpenSSFFeedError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise OpenSSFFeedError(f"{label} is not valid UTF-8 JSON ({type(exc).__name__})") from None


def _safe_source_path(value: Any) -> str:
    if not isinstance(value, str) or not value or len(value) > 1024:
        raise OpenSSFFeedError("source report path is missing or too long")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise OpenSSFFeedError("source report path must be a safe relative POSIX path")
    return path.as_posix()


def _bounded_text(value: Any, field: str, maximum: int, *, allow_empty: bool = True) -> str:
    if not isinstance(value, str) or len(value) > maximum:
        raise OpenSSFFeedError(f"{field} must be text no longer than {maximum} characters")
    cleaned = value.strip()
    if not allow_empty and not cleaned:
        raise OpenSSFFeedError(f"{field} must not be empty")
    if any(ord(char) < 32 and char not in "\n\r\t" for char in cleaned):
        raise OpenSSFFeedError(f"{field} contains disallowed control characters")
    return cleaned


def load_verified_openssf_corpus(
    dataset_jsonl: str | Path,
    manifest_json: str | Path,
    source_hashes_json: str | Path,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load only the exact source- and content-hash-verified corpus."""
    dataset_path = Path(dataset_jsonl)
    manifest_path = Path(manifest_json)
    source_hashes_path = Path(source_hashes_json)
    dataset_raw = _read_bounded(dataset_path, MAX_DATASET_BYTES, "curated package JSONL")
    manifest_raw = _read_bounded(manifest_path, MAX_MANIFEST_BYTES, "dataset manifest")
    source_hashes_raw = _read_bounded(
        source_hashes_path, MAX_SOURCE_HASHES_BYTES, "source hash manifest"
    )

    manifest = _read_json(manifest_raw, "dataset manifest")
    source_hashes = _read_json(source_hashes_raw, "source hash manifest")
    if not isinstance(manifest, dict) or not isinstance(source_hashes, dict):
        raise OpenSSFFeedError("dataset manifest and source hash manifest must be JSON objects")

    if manifest.get("dataset_id") != DATASET_ID:
        raise OpenSSFFeedError("dataset ID does not match the pinned OpenSSF corpus")
    if manifest.get("source_repository") != SOURCE_REPOSITORY:
        raise OpenSSFFeedError("source repository does not match the pinned OpenSSF corpus")
    if manifest.get("source_commit") != SOURCE_COMMIT:
        raise OpenSSFFeedError("source commit does not match the pinned OpenSSF corpus")
    if manifest.get("source_license") != SOURCE_LICENSE:
        raise OpenSSFFeedError("source license does not match the admitted Apache-2.0 source")
    if not SHA256_RE.fullmatch(str(manifest.get("curated_records_sha256", ""))):
        raise OpenSSFFeedError("dataset manifest is missing a valid curated JSONL SHA-256")
    if hashlib.sha256(dataset_raw).hexdigest() != manifest["curated_records_sha256"]:
        raise OpenSSFFeedError("curated JSONL digest does not match the dataset manifest")
    if not SHA256_RE.fullmatch(str(manifest.get("source_hash_manifest_sha256", ""))):
        raise OpenSSFFeedError("dataset manifest is missing a valid source-manifest SHA-256")
    if hashlib.sha256(source_hashes_raw).hexdigest() != manifest["source_hash_manifest_sha256"]:
        raise OpenSSFFeedError("source hash manifest digest does not match the dataset manifest")

    active_items = source_hashes.get("active_report_files")
    if not isinstance(active_items, list) or len(active_items) > 250_000:
        raise OpenSSFFeedError("source hash manifest has an invalid active report list")
    active_by_path: dict[str, dict[str, Any]] = {}
    for item in active_items:
        if not isinstance(item, dict):
            raise OpenSSFFeedError("source hash manifest contains a malformed active record")
        path = _safe_source_path(item.get("source_path"))
        if path in active_by_path:
            raise OpenSSFFeedError("source hash manifest contains duplicate active report paths")
        active_by_path[path] = item

    rows: list[dict[str, Any]] = []
    seen_report_ids: set[str] = set()
    version_observations = 0
    for line_number, line in enumerate(dataset_raw.splitlines(), start=1):
        if not line.strip():
            continue
        row = _read_json(line, f"dataset JSONL line {line_number}")
        if not isinstance(row, dict):
            raise OpenSSFFeedError(f"dataset JSONL line {line_number} is not an object")
        if row.get("dataset_id") != DATASET_ID:
            raise OpenSSFFeedError(f"dataset JSONL line {line_number} has a mismatched dataset ID")
        if row.get("label") != "reported_malicious_by_openssf":
            raise OpenSSFFeedError(f"dataset JSONL line {line_number} has an unexpected label")
        if row.get("label_semantics") != "upstream report; analyst interpretation required":
            raise OpenSSFFeedError(f"dataset JSONL line {line_number} has unexpected label semantics")

        report_id = row.get("report_id")
        if not isinstance(report_id, str) or not REPORT_ID_RE.fullmatch(report_id):
            raise OpenSSFFeedError(f"dataset JSONL line {line_number} has an invalid report ID")
        if report_id in seen_report_ids:
            raise OpenSSFFeedError(f"duplicate report ID in curated corpus: {report_id}")
        seen_report_ids.add(report_id)

        package = row.get("package")
        if not isinstance(package, dict):
            raise OpenSSFFeedError(f"dataset JSONL line {line_number} has no package identity")
        ecosystem = _bounded_text(package.get("ecosystem"), "package ecosystem", 64, allow_empty=False)
        package_name = _bounded_text(package.get("name"), "package name", 512, allow_empty=False)
        if ecosystem not in SUPPORTED_ECOSYSTEMS:
            raise OpenSSFFeedError(f"unsupported package ecosystem in admitted corpus: {ecosystem}")

        versions = row.get("affected_versions")
        if not isinstance(versions, list) or not versions or len(versions) > 10_000:
            raise OpenSSFFeedError(f"report {report_id} must contain explicit affected versions")
        clean_versions: list[str] = []
        for version in versions:
            clean = _bounded_text(version, "affected version", 256, allow_empty=False)
            if clean in clean_versions:
                raise OpenSSFFeedError(f"report {report_id} contains duplicate affected versions")
            clean_versions.append(clean)
        version_observations += len(clean_versions)
        if version_observations > MAX_VERSION_OBSERVATIONS:
            raise OpenSSFFeedError("curated package-version observations exceed the safety limit")

        source_path = _safe_source_path(row.get("source_path"))
        source_sha256 = row.get("source_sha256")
        if not isinstance(source_sha256, str) or not SHA256_RE.fullmatch(source_sha256):
            raise OpenSSFFeedError(f"report {report_id} has an invalid source SHA-256")
        source_item = active_by_path.get(source_path)
        if (
            not isinstance(source_item, dict)
            or source_item.get("status") != "admitted"
            or source_item.get("source_sha256") != source_sha256
            or source_item.get("report_id") != report_id
        ):
            raise OpenSSFFeedError(f"report {report_id} is not linked to its admitted source hash")

        references = row.get("references", [])
        if not isinstance(references, list) or len(references) > MAX_REFERENCES:
            raise OpenSSFFeedError(f"report {report_id} has an invalid references list")
        clean_references = []
        for reference in references:
            url = _bounded_text(reference, "reference URL", 1024, allow_empty=False)
            if not url.startswith("https://"):
                raise OpenSSFFeedError(f"report {report_id} contains a non-HTTPS reference")
            clean_references.append(url)

        clean_row = {
            "report_id": report_id,
            "ecosystem": ecosystem,
            "package_name": package_name,
            "affected_versions": sorted(clean_versions),
            "summary": _bounded_text(row.get("summary", ""), "summary", MAX_SUMMARY_CHARS),
            "details": _bounded_text(row.get("details", ""), "details", MAX_DETAILS_CHARS),
            "references": sorted(set(clean_references)),
            "source_path": source_path,
            "source_sha256": source_sha256,
        }
        rows.append(clean_row)
        if len(rows) > MAX_REPORTS:
            raise OpenSSFFeedError("curated report count exceeds the safety limit")

    counts = manifest.get("counts")
    if not isinstance(counts, dict):
        raise OpenSSFFeedError("dataset manifest is missing its count summary")
    if counts.get("reports_admitted") != len(rows):
        raise OpenSSFFeedError("curated record count does not match the dataset manifest")
    if counts.get("package_version_positive_observations") != version_observations:
        raise OpenSSFFeedError("package-version observation count does not match the manifest")
    if len(rows) != len(seen_report_ids):
        raise OpenSSFFeedError("curated dataset contains duplicate report IDs")

    metadata = {
        "dataset_id": DATASET_ID,
        "source_repo": SOURCE_REPOSITORY,
        "source_commit": SOURCE_COMMIT,
        "source_license": SOURCE_LICENSE,
        "curated_records_sha256": manifest["curated_records_sha256"],
        "source_hash_manifest_sha256": manifest["source_hash_manifest_sha256"],
        "report_count": len(rows),
        "package_version_count": version_observations,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
    return rows, metadata


def sync_openssf_dataset(
    store: SQLiteSocStore,
    dataset_jsonl: str | Path,
    manifest_json: str | Path,
    source_hashes_json: str | Path,
) -> dict[str, Any]:
    """Verify the complete corpus before atomically replacing its local snapshot."""
    records, metadata = load_verified_openssf_corpus(
        dataset_jsonl, manifest_json, source_hashes_json
    )
    return store.replace_openssf_malicious_package_catalog(records, **metadata)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verify and optionally import the pinned OpenSSF malicious-package metadata. "
            "No package archives or executable contents are fetched."
        )
    )
    parser.add_argument("--dataset-jsonl", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--source-hashes", required=True)
    parser.add_argument("--database", default=os.getenv("SOC_DATABASE_PATH"))
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="verify the source and content hashes without changing a database",
    )
    args = parser.parse_args(argv)

    try:
        records, metadata = load_verified_openssf_corpus(
            args.dataset_jsonl, args.manifest, args.source_hashes
        )
        if args.check_only:
            result = {"status": "verified_not_imported", **metadata}
        else:
            if not args.database or args.database == ":memory:":
                raise OpenSSFFeedError(
                    "set SOC_DATABASE_PATH or pass a persistent --database path; "
                    "use --check-only to verify without importing"
                )
            store = SQLiteSocStore(args.database)
            try:
                result = {
                    "status": "imported",
                    **store.replace_openssf_malicious_package_catalog(records, **metadata),
                }
            finally:
                store.close()
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as exc:
        print(
            json.dumps({
                "status": "error",
                "error_type": type(exc).__name__,
                "detail": str(exc)[:512],
            }),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
