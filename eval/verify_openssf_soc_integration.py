"""Exercise the SOC SBOM route against the real pinned OpenSSF corpus."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from fastapi.testclient import TestClient

from services.soc.main import create_app
from services.soc.openssf_package_feed import sync_openssf_dataset
from services.soc.store import SQLiteSocStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-jsonl", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--source-hashes", required=True)
    args = parser.parse_args()

    store = SQLiteSocStore(":memory:")
    try:
        imported = sync_openssf_dataset(
            store,
            Path(args.dataset_jsonl),
            Path(args.manifest),
            Path(args.source_hashes),
        )
        if imported["report_count"] < 3 or imported["package_version_count"] < 3:
            raise AssertionError("pinned OpenSSF corpus was unexpectedly small")

        bom = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.6",
            "components": [{
                "type": "library",
                "name": "pecko",
                "version": "1.0.1",
                "purl": "pkg:npm/pecko@1.0.1",
                "bom-ref": "openssf-real-package-smoke",
            }],
        }
        app = create_app(store=store, read_only=False, seed_demo=False)
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/sbom/analyze",
                content=json.dumps(bom, separators=(",", ":")).encode("utf-8"),
                headers={
                    "X-SBOM-Format": "auto",
                    "X-Allow-External-OSV": "false",
                },
            )
        if response.status_code != 200:
            raise AssertionError(
                f"SOC SBOM route failed ({response.status_code}): {response.text[:300]}"
            )
        report = response.json()
        if report["external_lookup"] != "not_requested":
            raise AssertionError("local OpenSSF lookup unexpectedly contacted an external service")
        if report["openssf_malicious_package_catalog_checked"] is not True:
            raise AssertionError("SOC SBOM route did not use the imported OpenSSF corpus")
        if report["openssf_malicious_package_match_count"] != 1:
            raise AssertionError("known upstream pecko version did not produce exactly one candidate")
        if report["malicious_package_match_count"] != 0:
            raise AssertionError("Datadog source count should remain separate from OpenSSF source count")
        intel = report["packages"][0]["openssf_malicious_package_intel"]
        if (
            intel.get("matched") is not True
            or intel.get("status") != "source_listed_exact_version"
            or intel.get("reports", [{}])[0].get("report_id") != "MAL-2024-88"
            or intel.get("registry_provenance") != "unknown_not_proven_by_sbom"
            or intel.get("analyst_review_required") is not True
        ):
            raise AssertionError("real upstream report did not retain its context-only semantics")
        if store.list_incidents():
            raise AssertionError("OpenSSF candidate context must not create an incident")

        print(json.dumps({
            "status": "passed",
            "dataset_id": imported["dataset_id"],
            "source_commit": imported["source_commit"],
            "report_count": imported["report_count"],
            "package_version_count": imported["package_version_count"],
            "sbom_package": "npm:pecko@1.0.1",
            "upstream_report": "MAL-2024-88",
            "registry_provenance": intel["registry_provenance"],
            "context_only": True,
            "incident_created": False,
            "external_lookup": "not_requested",
        }, sort_keys=True))
        return 0
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
