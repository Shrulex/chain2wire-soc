"""Inspect the related SynthChain Zenodo record's latest-version metadata only.

This does not download, extract or execute dataset contents. It prevents silently
assuming that the separately published v3 record is the latest immutable version.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

RECORD_API = "https://zenodo.org/api/records/22133645"


def main() -> int:
    request = urllib.request.Request(
        RECORD_API,
        headers={"User-Agent": "Chain2Wire-SOC-research-audit/1.0"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        metadata: dict[str, Any] = json.loads(response.read(2_000_001))
    files_section = metadata.get("files", {})
    entries = files_section.get("entries", []) if isinstance(files_section, dict) else files_section
    latest_url = (metadata.get("links") or {}).get("latest")
    latest_metadata: dict[str, Any] | None = None
    latest_resolution_error: str | None = None
    if latest_url:
        latest_request = urllib.request.Request(
            latest_url,
            headers={"User-Agent": "Chain2Wire-SOC-research-audit/1.0"},
        )
        try:
            with urllib.request.urlopen(latest_request, timeout=90) as response:
                latest_metadata = json.loads(response.read(2_000_001))
        except (TimeoutError, urllib.error.URLError, OSError) as exc:
            # The metadata record itself is still useful; do not fail the
            # archive audit solely because Zenodo's version alias is slow.
            latest_resolution_error = f"{type(exc).__name__}: {exc}"
    latest_files_section = (latest_metadata or {}).get("files", {})
    latest_entries = (
        latest_files_section.get("entries", [])
        if isinstance(latest_files_section, dict) else latest_files_section
    )
    report = {
        "record_id": metadata.get("id"),
        "doi": metadata.get("doi"),
        "conceptdoi": metadata.get("conceptdoi"),
        "is_latest": metadata.get("is_latest"),
        "version": (metadata.get("metadata") or {}).get("version"),
        "publication_date": (metadata.get("metadata") or {}).get("publication_date"),
        "title": (metadata.get("metadata") or {}).get("title"),
        "license": (metadata.get("metadata") or {}).get("license"),
        "links": {
            key: value for key, value in (metadata.get("links") or {}).items()
            if key in {"self", "latest", "latest_html", "versions", "parent"}
        },
        "latest_resolution_error": latest_resolution_error,
        "files": [
            {
                "key": item.get("key"),
                "size": item.get("size"),
                "checksum": item.get("checksum"),
                "type": item.get("type"),
            }
            for item in entries if isinstance(item, dict)
        ],
        "latest_release": None if latest_metadata is None else {
            "record_id": latest_metadata.get("id"),
            "doi": latest_metadata.get("doi"),
            "conceptdoi": latest_metadata.get("conceptdoi"),
            "version": (latest_metadata.get("metadata") or {}).get("version"),
            "publication_date": (latest_metadata.get("metadata") or {}).get("publication_date"),
            "title": (latest_metadata.get("metadata") or {}).get("title"),
            "license": (latest_metadata.get("metadata") or {}).get("license"),
            "files": [
                {
                    "key": item.get("key"),
                    "size": item.get("size"),
                    "checksum": item.get("checksum"),
                }
                for item in latest_entries if isinstance(item, dict)
            ],
        },
        "decision": "METADATA_ONLY_NOT_ACQUIRED",
        "note": "A newer-version URL or non-latest flag requires following the publisher's latest immutable record before selecting a dataset release.",
    }
    with open("synthchain-related-record-metadata.json", "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
