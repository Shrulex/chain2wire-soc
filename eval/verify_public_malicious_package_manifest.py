"""Live compatibility smoke for the pinned Datadog malicious-package manifests.

This fetches only two small JSON manifests. It never downloads package archives
or executes/installs source packages.
"""
from __future__ import annotations

import json

from services.soc.malicious_package_feed import (
    DATASET_COMMIT,
    DATASET_REPOSITORY,
    fetch_datadog_manifests,
)


def main() -> int:
    catalog = fetch_datadog_manifests(timeout=20.0)
    manifests = catalog["manifests"]
    npm = manifests["npm"]
    pypi = manifests["PyPI"]

    assert catalog["source_commit"] == DATASET_COMMIT
    assert npm["source_entry_count"] >= 45_000
    assert pypi["source_entry_count"] >= 1_700

    npm_by_name = {entry["normalized_name"]: entry for entry in npm["entries"]}
    pypi_by_name = {entry["normalized_name"]: entry for entry in pypi["entries"]}
    assert npm_by_name["enclawed-crowdcode"]["all_versions"] is True
    assert pypi_by_name["zotero-mcp-server"]["versions"] == ["0.18.1", "0.18.2"]

    print(json.dumps({
        "status": "passed",
        "source_repository": DATASET_REPOSITORY,
        "source_commit": DATASET_COMMIT,
        "metadata_only": True,
        "package_archives_downloaded": False,
        "npm": {
            "source_entries": npm["source_entry_count"],
            "normalized_entries": npm["normalized_entry_count"],
            "normalized_duplicates": npm["normalized_duplicate_count"],
            "sha256": npm["sha256"],
        },
        "pypi": {
            "source_entries": pypi["source_entry_count"],
            "normalized_entries": pypi["normalized_entry_count"],
            "normalized_duplicates": pypi["normalized_duplicate_count"],
            "sha256": pypi["sha256"],
        },
        "semantic_checks": [
            "npm all-version malicious-intent entry",
            "PyPI exact affected-version entry",
        ],
        "fetched_at": catalog["fetched_at"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
