"""Pinned, metadata-only Datadog malicious package manifest integration.

Only npm/PyPI JSON manifests are downloaded. Package archives are never fetched,
extracted, installed, imported, or executed. A missing manifest entry is
inconclusive and must never be treated as a verified-benign package.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Sequence
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DATASET_REPOSITORY = "DataDog/malicious-software-packages-dataset"
DATASET_COMMIT = "26c672619cdf8c05eb945b133278825a98bd2166"
DATASET_BASE_URL = (
    "https://raw.githubusercontent.com/"
    f"{DATASET_REPOSITORY}/{DATASET_COMMIT}"
)
MANIFEST_PATHS = {
    "npm": "samples/npm/manifest.json",
    "PyPI": "samples/pypi/manifest.json",
}
MAX_MANIFEST_BYTES = 2_500_000
MAX_MANIFEST_ENTRIES = 100_000
MAX_VERSIONS_PER_PACKAGE = 1_024
MAX_PACKAGE_NAME_LENGTH = 214
MAX_VERSION_LENGTH = 256


class MaliciousPackageFeedError(ValueError):
    """An upstream manifest is malformed, oversized, or unsafe to import."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise MaliciousPackageFeedError(
                f"manifest contains duplicate JSON key: {key[:80]}"
            )
        result[key] = value
    return result


def _normalize_package_name(name: Any, ecosystem: str) -> tuple[str, str]:
    if not isinstance(name, str):
        raise MaliciousPackageFeedError("package names must be text")
    value = name.strip()
    if (
        not value
        or len(value) > MAX_PACKAGE_NAME_LENGTH
        or any(ord(char) < 33 or ord(char) == 127 for char in value)
    ):
        raise MaliciousPackageFeedError("package name is empty, too long, or contains whitespace/control characters")

    if ecosystem == "PyPI":
        if "/" in value or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
            raise MaliciousPackageFeedError(f"invalid PyPI package name: {value[:80]}")
        normalized = re.sub(r"[-_.]+", "-", value).casefold()
    elif ecosystem == "npm":
        lowered = value.casefold()
        if "/" in lowered:
            if not lowered.startswith("@") or lowered.count("/") != 1:
                raise MaliciousPackageFeedError(f"invalid scoped npm package name: {value[:80]}")
            scope, package = lowered[1:].split("/", 1)
            if not scope or not package:
                raise MaliciousPackageFeedError(f"invalid scoped npm package name: {value[:80]}")
            parts = (scope, package)
        else:
            parts = (lowered,)
        if any(not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", part) for part in parts):
            raise MaliciousPackageFeedError(f"invalid npm package name: {value[:80]}")
        normalized = lowered
    else:
        raise MaliciousPackageFeedError("supported ecosystems are npm and PyPI")
    return value, normalized


def parse_datadog_manifest(
    raw: bytes,
    ecosystem: str,
    *,
    source_url: str,
) -> dict[str, Any]:
    """Validate one upstream package-name/version manifest without reading archives."""
    if ecosystem not in MANIFEST_PATHS:
        raise MaliciousPackageFeedError("supported ecosystems are npm and PyPI")
    if not isinstance(raw, bytes) or not raw:
        raise MaliciousPackageFeedError("manifest is empty or not bytes")
    if len(raw) > MAX_MANIFEST_BYTES:
        raise MaliciousPackageFeedError("manifest exceeds the 2.5 MB safety limit")
    try:
        document = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda value: (_ for _ in ()).throw(
                MaliciousPackageFeedError(f"invalid JSON constant: {value}")
            ),
        )
    except MaliciousPackageFeedError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise MaliciousPackageFeedError("manifest must be valid UTF-8 JSON") from exc
    if not isinstance(document, dict) or not document:
        raise MaliciousPackageFeedError("manifest root must be a non-empty JSON object")
    if len(document) > MAX_MANIFEST_ENTRIES:
        raise MaliciousPackageFeedError("manifest contains too many package entries")

    entries: dict[str, dict[str, Any]] = {}
    normalized_duplicates = 0
    for name, raw_versions in document.items():
        package_name, normalized_name = _normalize_package_name(name, ecosystem)
        if raw_versions is None:
            all_versions = True
            versions: list[str] = []
        elif isinstance(raw_versions, list):
            if not raw_versions or len(raw_versions) > MAX_VERSIONS_PER_PACKAGE:
                raise MaliciousPackageFeedError(
                    f"{package_name}: affected-version list is empty or exceeds the safety limit"
                )
            versions = []
            for version in raw_versions:
                if (
                    not isinstance(version, str)
                    or not version.strip()
                    or len(version) > MAX_VERSION_LENGTH
                    or any(ord(char) < 33 or ord(char) == 127 for char in version)
                ):
                    raise MaliciousPackageFeedError(
                        f"{package_name}: invalid affected-version value"
                    )
                versions.append(version)
            if len(set(versions)) != len(versions):
                raise MaliciousPackageFeedError(
                    f"{package_name}: duplicate affected versions"
                )
            versions.sort()
            all_versions = False
        else:
            raise MaliciousPackageFeedError(
                f"{package_name}: entry must be null or an array of exact versions"
            )

        entry = {
            "ecosystem": ecosystem,
            "package_name": package_name,
            "normalized_name": normalized_name,
            "all_versions": all_versions,
            "versions": versions,
        }
        previous = entries.get(normalized_name)
        if previous is not None:
            # PyPI normalization can collapse punctuation/case aliases. Deduplicate
            # only when their upstream label semantics are identical.
            if (
                previous["all_versions"] != all_versions
                or previous["versions"] != versions
            ):
                raise MaliciousPackageFeedError(
                    f"conflicting upstream labels after package-name normalization: {package_name}"
                )
            normalized_duplicates += 1
            continue
        entries[normalized_name] = entry

    return {
        "ecosystem": ecosystem,
        "source_url": source_url,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "source_entry_count": len(document),
        "normalized_entry_count": len(entries),
        "normalized_duplicate_count": normalized_duplicates,
        "entries": list(entries.values()),
    }


def _fetch_manifest(url: str, *, timeout: float) -> bytes:
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "Chain2Wire-SOC-Research/0.1 (metadata-only package feed)",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            final_url = response.geturl()
            parsed = urlparse(final_url)
            if parsed.scheme != "https" or parsed.hostname != "raw.githubusercontent.com":
                raise MaliciousPackageFeedError(
                    "manifest request redirected to an untrusted scheme or host"
                )
            raw = response.read(MAX_MANIFEST_BYTES + 1)
    except MaliciousPackageFeedError:
        raise
    except Exception as exc:
        raise MaliciousPackageFeedError(
            f"could not retrieve the pinned public manifest ({type(exc).__name__})"
        ) from exc
    if len(raw) > MAX_MANIFEST_BYTES:
        raise MaliciousPackageFeedError("manifest exceeds the 2.5 MB safety limit")
    return raw


def fetch_datadog_manifests(*, timeout: float = 20.0) -> dict[str, Any]:
    """Fetch only pinned npm/PyPI JSON manifests from the public upstream repository."""
    if timeout <= 0 or timeout > 60:
        raise MaliciousPackageFeedError("timeout must be greater than 0 and no more than 60 seconds")
    manifests: dict[str, dict[str, Any]] = {}
    for ecosystem, path in MANIFEST_PATHS.items():
        url = f"{DATASET_BASE_URL}/{path}"
        raw = _fetch_manifest(url, timeout=timeout)
        manifests[ecosystem] = parse_datadog_manifest(
            raw,
            ecosystem,
            source_url=url,
        )
    return {
        "source_repo": DATASET_REPOSITORY,
        "source_commit": DATASET_COMMIT,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "manifests": manifests,
    }


def sync_datadog_manifests(store: Any, catalog: dict[str, Any]) -> dict[str, Any]:
    """Atomically import the already validated metadata-only snapshot into the SOC store."""
    manifests = catalog.get("manifests")
    if not isinstance(manifests, dict) or set(manifests) != set(MANIFEST_PATHS):
        raise MaliciousPackageFeedError("both npm and PyPI manifests are required")
    for ecosystem in MANIFEST_PATHS:
        manifest = manifests[ecosystem]
        if not isinstance(manifest, dict) or not manifest.get("entries"):
            raise MaliciousPackageFeedError(f"{ecosystem} manifest is missing validated entries")
        if len(str(manifest.get("sha256", ""))) != 64:
            raise MaliciousPackageFeedError(f"{ecosystem} manifest SHA-256 is missing")
    return store.replace_datadog_malicious_package_catalog(
        manifests,
        source_repo=catalog["source_repo"],
        source_commit=catalog["source_commit"],
        fetched_at=catalog["fetched_at"],
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Fetch and validate Datadog's pinned npm/PyPI malicious-package manifests. "
            "Only JSON metadata is fetched; malware archives are never downloaded or executed."
        )
    )
    parser.add_argument(
        "--database",
        default=os.getenv("SOC_DATABASE_PATH"),
        help="SOC SQLite/SQLCipher database path (defaults to SOC_DATABASE_PATH)",
    )
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="fetch and validate manifests without changing a database",
    )
    args = parser.parse_args(argv)

    try:
        if not args.check_only and (not args.database or args.database == ":memory:"):
            raise ValueError(
                "set SOC_DATABASE_PATH or pass a persistent --database path; "
                "use --check-only to validate without importing"
            )
        catalog = fetch_datadog_manifests(timeout=args.timeout)
        if args.check_only:
            result = {
                "status": "validated_not_imported",
                "source_repo": catalog["source_repo"],
                "source_commit": catalog["source_commit"],
                "manifests": {
                    ecosystem: {
                        "source_entry_count": value["source_entry_count"],
                        "normalized_entry_count": value["normalized_entry_count"],
                        "normalized_duplicate_count": value["normalized_duplicate_count"],
                        "sha256": value["sha256"],
                    }
                    for ecosystem, value in catalog["manifests"].items()
                },
                "fetched_at": catalog["fetched_at"],
            }
        else:
            from services.soc.store import SQLiteSocStore

            store = SQLiteSocStore(args.database)
            try:
                result = sync_datadog_manifests(store, catalog)
            finally:
                store.close()
            result = {"status": "imported", **result}
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as exc:
        print(
            json.dumps({
                "status": "error",
                "error_type": type(exc).__name__,
                "detail": str(exc),
            }),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
