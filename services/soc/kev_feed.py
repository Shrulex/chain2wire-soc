"""Validate and fetch the public CISA Known Exploited Vulnerabilities catalog.

This is vulnerability-context data, not an IOC feed, exploit feed, or proof that
an observed asset is affected. The complete feed is validated before it may
replace the last-known-good local snapshot.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen
from urllib.parse import urlparse


CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
CISA_MIRROR_URL = "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json"
CISA_CATALOG_URL = "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"
MAX_KEV_BYTES = 5 * 1024 * 1024
CVE_PATTERN = re.compile(r"^CVE-[0-9]{4}-[0-9]{4,19}$")
CWE_PATTERN = re.compile(r"^CWE-[0-9]+$")
REQUIRED_ENTRY_FIELDS = (
    "cveID", "vendorProject", "product", "vulnerabilityName",
    "dateAdded", "shortDescription", "requiredAction", "dueDate",
)
TEXT_LIMITS = {
    "vendorProject": 512,
    "product": 512,
    "vulnerabilityName": 1024,
    "shortDescription": 8192,
    "requiredAction": 8192,
    "notes": 8192,
}


class KevFeedError(ValueError):
    """The remote KEV catalog could not be fetched or safely validated."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise KevFeedError(f"duplicate JSON property: {key}")
        result[key] = value
    return result


def _required_text(item: dict[str, Any], field: str, *, maximum: int) -> str:
    value = item.get(field)
    if not isinstance(value, str) or not value.strip():
        raise KevFeedError(f"vulnerability field {field!r} must be non-empty text")
    value = value.strip()
    if len(value) > maximum:
        raise KevFeedError(f"vulnerability field {field!r} exceeds {maximum} characters")
    return value


def _iso_date(value: str, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise KevFeedError(f"{field} must use YYYY-MM-DD format")
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise KevFeedError(f"{field} must be an ISO-8601 calendar date") from exc
    return parsed.isoformat()


def _iso_datetime(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise KevFeedError("dateReleased must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise KevFeedError("dateReleased must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise KevFeedError("dateReleased must include a timezone")
    return parsed.isoformat()


def parse_kev_catalog(
    raw: bytes,
    *,
    source_url: str,
    fetched_at: str | None = None,
) -> dict[str, Any]:
    """Parse and validate a complete CISA KEV feed before any store mutation."""
    if not isinstance(raw, bytes) or not raw:
        raise KevFeedError("KEV response is empty")
    if len(raw) > MAX_KEV_BYTES:
        raise KevFeedError("KEV response exceeds the 5 MiB download limit")
    try:
        text = raw.decode("utf-8-sig", errors="strict")
        document = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except KevFeedError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise KevFeedError("KEV response is not valid UTF-8 JSON") from exc

    if not isinstance(document, dict):
        raise KevFeedError("KEV document root must be a JSON object")
    version = _required_text(document, "catalogVersion", maximum=100)
    release = _iso_datetime(document.get("dateReleased"))
    count = document.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > 100_000:
        raise KevFeedError("catalog count must be an integer between 1 and 100000")
    vulnerabilities = document.get("vulnerabilities")
    if not isinstance(vulnerabilities, list) or not vulnerabilities:
        raise KevFeedError("vulnerabilities must be a non-empty array")
    if count != len(vulnerabilities):
        raise KevFeedError(
            f"catalog count mismatch: declared {count}, received {len(vulnerabilities)}"
        )

    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, raw_entry in enumerate(vulnerabilities):
        if not isinstance(raw_entry, dict):
            raise KevFeedError(f"vulnerabilities[{index}] must be an object")
        missing = [field for field in REQUIRED_ENTRY_FIELDS if field not in raw_entry]
        if missing:
            raise KevFeedError(
                f"vulnerabilities[{index}] is missing required fields: {', '.join(missing)}"
            )
        cve_id = _required_text(raw_entry, "cveID", maximum=32).upper()
        if not CVE_PATTERN.fullmatch(cve_id):
            raise KevFeedError(f"vulnerabilities[{index}].cveID is not a valid CVE identifier")
        if cve_id in seen:
            raise KevFeedError(f"duplicate CVE identifier in catalog: {cve_id}")
        seen.add(cve_id)

        entry = {
            "cve_id": cve_id,
            "vendor_project": _required_text(raw_entry, "vendorProject", maximum=TEXT_LIMITS["vendorProject"]),
            "product": _required_text(raw_entry, "product", maximum=TEXT_LIMITS["product"]),
            "vulnerability_name": _required_text(raw_entry, "vulnerabilityName", maximum=TEXT_LIMITS["vulnerabilityName"]),
            "date_added": _iso_date(raw_entry.get("dateAdded"), "dateAdded"),
            "short_description": _required_text(raw_entry, "shortDescription", maximum=TEXT_LIMITS["shortDescription"]),
            "required_action": _required_text(raw_entry, "requiredAction", maximum=TEXT_LIMITS["requiredAction"]),
            "due_date": _iso_date(raw_entry.get("dueDate"), "dueDate"),
            "ransomware_campaign": "Unknown",
            "forensic_triage": None,
            "notes": "",
            "cwes": [],
        }

        ransomware = raw_entry.get("knownRansomwareCampaignUse")
        if ransomware is not None:
            if not isinstance(ransomware, str) or ransomware not in {"Known", "Unknown"}:
                raise KevFeedError(
                    f"{cve_id}.knownRansomwareCampaignUse must be 'Known' or 'Unknown'"
                )
            entry["ransomware_campaign"] = ransomware

        forensic = raw_entry.get("forensicTriage")
        if forensic is not None:
            if not isinstance(forensic, str) or forensic not in {"Yes", "No"}:
                raise KevFeedError(f"{cve_id}.forensicTriage must be 'Yes' or 'No'")
            entry["forensic_triage"] = forensic

        notes = raw_entry.get("notes", "")
        if not isinstance(notes, str) or len(notes) > TEXT_LIMITS["notes"]:
            raise KevFeedError(f"{cve_id}.notes must be text of at most 8192 characters")
        entry["notes"] = notes

        cwes = raw_entry.get("cwes", [])
        if not isinstance(cwes, list) or len(cwes) > 50:
            raise KevFeedError(f"{cve_id}.cwes must be an array of at most 50 values")
        normalized_cwes: list[str] = []
        for cwe in cwes:
            if not isinstance(cwe, str) or not CWE_PATTERN.fullmatch(cwe):
                raise KevFeedError(f"{cve_id} contains an invalid CWE identifier")
            if cwe not in normalized_cwes:
                normalized_cwes.append(cwe)
        entry["cwes"] = normalized_cwes
        entries.append(entry)

    return {
        "catalog_version": version,
        "date_released": release,
        "count": count,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "source_url": source_url,
        "catalog_url": CISA_CATALOG_URL,
        "fetched_at": fetched_at or datetime.now().astimezone().isoformat(),
        "entries": entries,
    }


def fetch_kev_catalog(*, timeout: float = 15.0) -> dict[str, Any]:
    """Fetch live CISA KEV JSON; fall back to CISA's CC0 GitHub mirror."""
    if timeout <= 0 or timeout > 60:
        raise KevFeedError("timeout must be greater than 0 and no more than 60 seconds")
    errors: list[str] = []
    for url in (CISA_KEV_URL, CISA_MIRROR_URL):
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "Chain2Wire-SOC-Research/0.1 (CISA KEV sync)",
            },
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                final_url = response.geturl()
                parsed_url = urlparse(final_url)
                if parsed_url.scheme != "https" or parsed_url.hostname not in {
                    "www.cisa.gov", "cisa.gov", "raw.githubusercontent.com"
                }:
                    raise KevFeedError("KEV source redirected to an untrusted scheme or host")
                raw = response.read(MAX_KEV_BYTES + 1)
            return parse_kev_catalog(raw, source_url=final_url)
        except KevFeedError as exc:
            errors.append(f"{url}: {str(exc)}")
            continue
        except (URLError, TimeoutError, OSError) as exc:
            errors.append(f"{url}: {type(exc).__name__}")
        except Exception as exc:
            errors.append(f"{url}: {type(exc).__name__}")
    raise KevFeedError(
        "could not retrieve the live CISA KEV catalog from either official source: "
        + "; ".join(errors)
    )


def sync_kev_catalog(store: Any, catalog: dict[str, Any]) -> dict[str, Any]:
    """Atomically replace the last-known-good snapshot after validating the structure."""
    entries = catalog.get("entries")
    if not isinstance(entries, list) or not entries:
        raise KevFeedError("validated catalog entries are missing")
    result = store.replace_kev_catalog(
        entries,
        catalog_version=catalog["catalog_version"],
        date_released=catalog["date_released"],
        sha256=catalog["sha256"],
        source_url=catalog["source_url"],
        catalog_url=catalog["catalog_url"],
        fetched_at=catalog["fetched_at"],
    )
    return result
