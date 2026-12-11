"""Live smoke check against the current public CISA KEV feed; no fixture is used."""
from __future__ import annotations

import json

from services.soc.kev_feed import fetch_kev_catalog, sync_kev_catalog
from services.soc.store import SQLiteSocStore


def main() -> int:
    catalog = fetch_kev_catalog(timeout=20.0)
    store = SQLiteSocStore(":memory:")
    try:
        status = sync_kev_catalog(store, catalog)
        if status["entry_count"] != catalog["count"]:
            raise RuntimeError("stored KEV count does not match the validated live source")
        if status["sha256"] != catalog["sha256"]:
            raise RuntimeError("stored KEV digest does not match the downloaded bytes")
        first = catalog["entries"][0]
        exact = store.search_kev(cve_id=first["cve_id"], limit=1)
        if not exact or exact[0]["cve_id"] != first["cve_id"]:
            raise RuntimeError("a live-feed CVE cannot be retrieved from the imported store")
        if store.list_incidents(limit=1):
            raise RuntimeError("KEV import unexpectedly created an incident")
        print(json.dumps({
            "status": "passed",
            "catalog_version": status["catalog_version"],
            "date_released": status["date_released"],
            "entry_count": status["entry_count"],
            "sha256": status["sha256"],
            "source_url": status["source_url"],
            "sample_cve_verified": first["cve_id"],
            "incident_count_after_sync": 0,
            "context_only": True,
        }, sort_keys=True))
        return 0
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
