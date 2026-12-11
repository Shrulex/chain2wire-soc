"""Synchronize the public CISA KEV catalog into the local SOC evidence store."""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Sequence

from services.soc.kev_feed import fetch_kev_catalog, sync_kev_catalog
from services.soc.store import SQLiteSocStore


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Fetch and validate the live CISA Known Exploited Vulnerabilities catalog. "
            "This is context data only; it never generates incidents."
        )
    )
    parser.add_argument(
        "--database",
        default=os.getenv("SOC_DATABASE_PATH"),
        help="SOC SQLite/SQLCipher database path (defaults to SOC_DATABASE_PATH; a persistent path is required)",
    )
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="fetch and validate the live feed without changing a database",
    )
    args = parser.parse_args(argv)

    try:
        if not args.check_only and (not args.database or args.database == ":memory:"):
            raise ValueError(
                "set SOC_DATABASE_PATH or pass a persistent --database path; "
                "use --check-only to validate without importing"
            )
        catalog = fetch_kev_catalog(timeout=args.timeout)
        if args.check_only:
            result = {
                "status": "validated_not_imported",
                "catalog_version": catalog["catalog_version"],
                "date_released": catalog["date_released"],
                "entry_count": catalog["count"],
                "sha256": catalog["sha256"],
                "source_url": catalog["source_url"],
                "fetched_at": catalog["fetched_at"],
            }
        else:
            store = SQLiteSocStore(args.database)
            try:
                result = sync_kev_catalog(store, catalog)
            finally:
                store.close()
            result = {"status": "imported", **result}
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as exc:
        # Do not print remote payloads, keys or response bodies in operational errors.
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
