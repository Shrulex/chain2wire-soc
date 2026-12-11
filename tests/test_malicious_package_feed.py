from __future__ import annotations

import json

import pytest

from services.soc.malicious_package_feed import (
    DATASET_COMMIT,
    MaliciousPackageFeedError,
    parse_datadog_manifest,
    sync_datadog_manifests,
)
from services.soc.store import SQLiteSocStore


def manifest(ecosystem: str, entries: dict) -> dict:
    raw = json.dumps(entries, sort_keys=True).encode()
    path = "npm" if ecosystem == "npm" else "pypi"
    return parse_datadog_manifest(
        raw,
        ecosystem,
        source_url=f"https://raw.githubusercontent.com/example/{path}.json",
    )


def catalog(npm: dict | None = None, pypi: dict | None = None) -> dict:
    return {
        "source_repo": "DataDog/malicious-software-packages-dataset",
        "source_commit": DATASET_COMMIT,
        "fetched_at": "2026-12-11T00:00:00+00:00",
        "manifests": {
            "npm": npm or manifest("npm", {"dangerous-lib": None}),
            "PyPI": pypi or manifest("PyPI", {"requests_bad": ["1.0.0", "1.0.1"]}),
        },
    }


def test_parser_preserves_upstream_all_versions_and_exact_version_semantics():
    npm = manifest("npm", {"@acme/hostile": None})
    pypi = manifest("PyPI", {"Bad_Package": ["1.0.0", "2.0.0"]})

    npm_entry = npm["entries"][0]
    pypi_entry = pypi["entries"][0]
    assert npm_entry["normalized_name"] == "@acme/hostile"
    assert npm_entry["all_versions"] is True
    assert npm_entry["versions"] == []
    assert pypi_entry["normalized_name"] == "bad-package"
    assert pypi_entry["all_versions"] is False
    assert pypi_entry["versions"] == ["1.0.0", "2.0.0"]
    assert len(npm["sha256"]) == 64


def test_parser_deduplicates_identical_pypi_normalized_names_but_rejects_conflicts():
    identical = manifest("PyPI", {"Roblox.-com": None, "roblox-com": None})
    assert identical["source_entry_count"] == 2
    assert identical["normalized_entry_count"] == 1
    assert identical["normalized_duplicate_count"] == 1

    with pytest.raises(MaliciousPackageFeedError, match="conflicting upstream labels"):
        manifest("PyPI", {"Acme_Pkg": None, "acme-pkg": ["1.0.0"]})


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"{",
        b'{"bad":null,"bad":null}',
        b'{"bad":true}',
        b'{"bad":[""]}',
    ],
)
def test_parser_rejects_malformed_or_ambiguous_manifest_entries(raw):
    with pytest.raises(MaliciousPackageFeedError):
        parse_datadog_manifest(
            raw,
            "npm",
            source_url="https://raw.githubusercontent.com/example/npm.json",
        )


def test_store_lookup_distinguishes_malicious_versions_from_unknown_and_absent():
    store = SQLiteSocStore()
    try:
        status = store.malicious_package_feed_status()
        assert status["imported"] is False
        assert store.lookup_malicious_package(
            ecosystem="npm", name="dangerous-lib", version="1.0.0"
        )["status"] == "not_imported"

        imported = sync_datadog_manifests(store, catalog())
        assert imported["imported"] is True
        assert imported["source_commit"] == DATASET_COMMIT

        all_versions = store.lookup_malicious_package(
            ecosystem="npm", name="dangerous-lib", version="99.0.0"
        )
        assert all_versions["matched"] is True
        assert all_versions["status"] == "malicious_intent_all_versions"

        exact = store.lookup_malicious_package(
            ecosystem="PyPI", name="requests-bad", version="1.0.1"
        )
        assert exact["matched"] is True
        assert exact["status"] == "compromised_version"

        unlisted_version = store.lookup_malicious_package(
            ecosystem="PyPI", name="requests.bad", version="3.0.0"
        )
        assert unlisted_version["matched"] is False
        assert unlisted_version["status"] == "version_not_listed"
        assert "not a clean bill" in unlisted_version["note"]

        absent = store.lookup_malicious_package(
            ecosystem="PyPI", name="ordinary-unknown", version="1.0.0"
        )
        assert absent["matched"] is False
        assert absent["status"] == "not_listed_in_source"
        assert "inconclusive" in absent["note"]

        unsupported = store.lookup_malicious_package(
            ecosystem="Maven", name="group:artifact", version="1.0.0"
        )
        assert unsupported["status"] == "unsupported_ecosystem"
    finally:
        store.close()


def test_failed_catalog_replacement_preserves_last_known_good_snapshot():
    store = SQLiteSocStore()
    try:
        sync_datadog_manifests(store, catalog())
        before = store.lookup_malicious_package(
            ecosystem="npm", name="dangerous-lib", version="1.0.0"
        )
        invalid = catalog()
        invalid["manifests"]["PyPI"] = {
            "entries": [],
            "sha256": "a" * 64,
        }
        with pytest.raises(MaliciousPackageFeedError):
            # Validation rejects the incomplete catalog before the store transaction.
            from services.soc.malicious_package_feed import sync_datadog_manifests
            sync_datadog_manifests(store, invalid)
        after = store.lookup_malicious_package(
            ecosystem="npm", name="dangerous-lib", version="1.0.0"
        )
        assert after == before
    finally:
        store.close()
