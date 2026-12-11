# Threat-intelligence sources and handling

## CISA Known Exploited Vulnerabilities (KEV)

Chain2Wire-SOC can import the public CISA Known Exploited Vulnerabilities (KEV) catalog as reference data. The primary source is the [CISA KEV Catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog). The no-key HTTPS JSON feed is:

- Canonical CISA feed: https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json
- CISA-maintained public mirror: https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json
- Public schema: https://github.com/cisagov/kev-data/blob/develop/known_exploited_vulnerabilities_schema.json

The cisagov/kev-data repository README describes itself as a mirror of the CISA catalog and says it is updated shortly after CISA updates the canonical source. The catalog data is distributed under [CC0 1.0 Universal](https://github.com/cisagov/kev-data/blob/develop/LICENSE). The license notice also makes clear that third-party links included in catalog entries remain subject to the policies and licenses of those sites. Chain2Wire-SOC does not reproduce CISA/DHS branding and does not imply CISA endorsement.

## Import and verification

The live sync is explicit; it does not execute automatically at API startup.

Within the local encrypted Docker Compose lab:

~~~bash
docker compose --profile full-lab exec soc-api python -m services.soc.sync_kev
~~~

This fetches the canonical CISA feed first and falls back to the CISA-maintained GitHub mirror if the canonical endpoint is unavailable. The response is bounded to 5 MiB, parsed as strict UTF-8 JSON (duplicate object keys rejected), and validated before the local snapshot is replaced. Validation checks the catalog count, version, timezone-aware release timestamp, unique CVE identifiers, required fields, ISO calendar dates, allowed ransomware/forensic flags, and CWE syntax. A failed fetch or invalid catalog leaves the previously imported snapshot unchanged.

To validate without writing to a database:

~~~bash
python -m services.soc.sync_kev --check-only
~~~

The successful import stores catalog version, CISA release time, fetch time, source URL and SHA-256 digest alongside the entries in the SOC database. When local SQLCipher-required mode is enabled, KEV records are encrypted at rest with the SOC database key. The UI and API use this imported snapshot; they do not fetch remote data during each search.

## What a KEV match means

KEV is a catalog of vulnerabilities that CISA identifies as known to have been exploited. It is **not**:
- an indicator-of-compromise feed;
- evidence that a particular host or product version is installed;
- proof that a given system is vulnerable, reachable or compromised;
- an attack-traffic dataset or labeled ground truth for Chain2Wire detector evaluation;
- permission to automatically block a host, disable a service or declare an incident.

The current Chain2Wire integration provides bounded lookup/search and exposes the catalog's vendor, product, dates, required action, ransomware-use field, forensic-triage field and CWE metadata. It does not infer asset applicability from product-name similarity and does not automatically create incidents or triage decisions. Asset matching requires a trusted software inventory/SBOM and explicit version/range comparison; that integration is not yet implemented.

## Refresh cadence and operational responsibility

The sync is manual and intentionally operator-controlled. Schedule it using the local operating system or a reviewed free CI runner only after deciding how often the research environment should refresh. There is no background sync service, webhook, API key, paid feed or guaranteed availability. Record the fetched catalog version and digest with experiment results so a search or analyst decision can be reproduced against the same snapshot.

CISA's catalog may change during the project. The stored catalog is a point-in-time reference and must not be described as current unless its fetched_at and date_released values are checked. Third-party advisory URLs in the notes field should be opened and assessed under their own terms before use.