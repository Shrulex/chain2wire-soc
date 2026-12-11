"""Live compatibility smoke for the public OSV API and a known vulnerable PyPI version."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from services.soc.sbom import SbomPackage, query_osv


def main() -> int:
    # This package/version is used in the official OSV querybatch documentation example.
    package = SbomPackage(
        name="jinja2",
        version="2.4.1",
        ecosystem="PyPI",
        purl="pkg:pypi/jinja2@2.4.1",
        source_ref="live-osv-documentation-example",
    )
    result = query_osv([package], timeout=15.0)
    vulnerabilities = result["packages"][0]["vulnerabilities"]
    if not vulnerabilities:
        raise SystemExit("live OSV lookup returned no vulnerabilities for the pinned package version")
    output = {
        "status": "passed",
        "source": result["source"],
        "package": {"ecosystem": package.ecosystem, "name": package.name, "version": package.version},
        "vulnerability_count": len(vulnerabilities),
        "vulnerability_ids": [item["id"] for item in vulnerabilities],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "scope": "live OSV package-version compatibility only; not a detection benchmark",
    }
    print(json.dumps(output, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
