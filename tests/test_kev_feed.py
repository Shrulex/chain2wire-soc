from __future__ import annotations

import json

import pytest

from services.soc.kev_feed import (
    MAX_KEV_BYTES,
    KevFeedError,
    parse_kev_catalog,
    sync_kev_catalog,
)
from services.soc.store import SQLiteSocStore
from services.soc import sync_kev


def sample_document(**overrides):
    vulnerability = {
        "cveID": "CVE-2026-12345",
        "vendorProject": "Example Vendor",
        "product": "Example Product",
        "vulnerabilityName": "Example authorization bypass",
        "dateAdded": "2026-12-01",
        "shortDescription": "An authorization bypass affects the example product.",
        "requiredAction": "Apply the vendor security update.",
        "dueDate": "2026-12-15",
        "knownRansomwareCampaignUse": "Unknown",
        "forensicTriage": "No",
        "notes": "https://vendor.example/security/advisory",
        "cwes": ["CWE-287"],
    }
    vulnerability.update(overrides.pop("entry", {}))
    document = {
        "title": "CISA Catalog of Known Exploited Vulnerabilities",
        "catalogVersion": "2026.12.01",
        "dateReleased": "2026-12-01T12:00:00.000Z",
        "count": 1,
        "vulnerabilities": [vulnerability],
    }
    document.update(overrides)
    return document


def parsed(document=None):
    return parse_kev_catalog(
        json.dumps(document or sample_document()).encode(),
        source_url="https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
        fetched_at="2026-12-11T12:00:00+00:00",
    )


def test_parses_valid_catalog_and_normalizes_cve_cwe_and_dates():
    result = parsed()
    assert result["catalog_version"] == "2026.12.01"
    assert result["count"] == 1
    assert result["entries"][0]["cve_id"] == "CVE-2026-12345"
    assert result["entries"][0]["cwes"] == ["CWE-287"]
    assert result["entries"][0]["ransomware_campaign"] == "Unknown"
    assert len(result["sha256"]) == 64


def test_rejects_count_mismatch_without_any_store_write():
    store = SQLiteSocStore()
    with pytest.raises(KevFeedError, match="count mismatch"):
        bad = sample_document(count=2)
        catalog = parsed(bad)
        sync_kev_catalog(store, catalog)
    assert store.kev_feed_status()["imported"] is False
    assert store.search_kev() == []


def test_rejects_duplicate_cve_ids_and_duplicate_json_object_keys():
    duplicate = sample_document()
    duplicate["vulnerabilities"].append(dict(duplicate["vulnerabilities"][0]))
    duplicate["count"] = 2
    with pytest.raises(KevFeedError, match="duplicate CVE"):
        parsed(duplicate)

    duplicate_property = b'{"catalogVersion":"one","catalogVersion":"two"}'
    with pytest.raises(KevFeedError, match="duplicate JSON property"):
        parse_kev_catalog(duplicate_property, source_url="test")


@pytest.mark.parametrize(
    ("entry_update", "message"),
    [
        ({"cveID": "not-a-cve"}, "valid CVE"),
        ({"dateAdded": "2026-99-99"}, "ISO-8601 calendar date"),
        ({"dueDate": "next week"}, "YYYY-MM-DD"),
        ({"knownRansomwareCampaignUse": "Maybe"}, "Known.*Unknown"),
        ({"forensicTriage": "Sometimes"}, "Yes.*No"),
        ({"cwes": ["CWE-bad"]}, "invalid CWE"),
        ({"product": ""}, "non-empty text"),
    ],
)
def test_rejects_invalid_entry_fields(entry_update, message):
    with pytest.raises(KevFeedError, match=message):
        parsed(sample_document(entry=entry_update))


def test_rejects_non_utf8_invalid_json_and_oversized_response():
    with pytest.raises(KevFeedError, match="UTF-8 JSON"):
        parse_kev_catalog(b"\xff", source_url="test")
    with pytest.raises(KevFeedError, match="UTF-8 JSON"):
        parse_kev_catalog(b"{not-json}", source_url="test")
    with pytest.raises(KevFeedError, match="5 MiB"):
        parse_kev_catalog(b" " * (MAX_KEV_BYTES + 1), source_url="test")


def test_catalog_replace_is_atomic_and_searchable():
    store = SQLiteSocStore()
    first = parsed()
    status = sync_kev_catalog(store, first)
    assert status["imported"] is True
    assert status["entry_count"] == 1
    assert store.search_kev(cve_id="cve-2026-12345")[0]["product"] == "Example Product"

    second_doc = sample_document(
        catalogVersion="2026.12.02",
        dateReleased="2026-12-02T12:00:00.000Z",
        vulnerabilities=[
            {
                **sample_document()["vulnerabilities"][0],
                "cveID": "CVE-2026-54321",
                "vendorProject": "Another Vendor",
                "knownRansomwareCampaignUse": "Known",
            }
        ],
    )
    second = parsed(second_doc)
    second_status = sync_kev_catalog(store, second)
    assert second_status["catalog_version"] == "2026.12.02"
    assert store.search_kev(cve_id="CVE-2026-12345") == []
    assert store.search_kev(query="Another Vendor")[0]["cve_id"] == "CVE-2026-54321"
    assert store.search_kev(ransomware_campaign="Known")[0]["cve_id"] == "CVE-2026-54321"

    bad_doc = sample_document(count=3)
    with pytest.raises(KevFeedError):
        sync_kev_catalog(store, parsed(bad_doc))
    assert store.kev_feed_status()["catalog_version"] == "2026.12.02"


def test_store_rejects_empty_catalog_and_invalid_search_bounds():
    store = SQLiteSocStore()
    with pytest.raises(ValueError, match="empty snapshot"):
        store.replace_kev_catalog(
            [], catalog_version="x", date_released="x", sha256="x",
            source_url="x", catalog_url="x", fetched_at="x",
        )
    with pytest.raises(ValueError, match="between 1 and 100"):
        store.search_kev(limit=0)
    with pytest.raises(ValueError, match="128 characters"):
        store.search_kev(query="x" * 129)


def test_sync_cli_requires_persistent_database_without_fetching(monkeypatch, capsys):
    def unexpected_fetch(**kwargs):
        raise AssertionError("CLI must validate the target before any network request")

    monkeypatch.setattr(sync_kev, "fetch_kev_catalog", unexpected_fetch)
    assert sync_kev.main([]) == 2
    captured = capsys.readouterr()
    assert '"status": "error"' in captured.err
    assert "persistent --database path" in captured.err

