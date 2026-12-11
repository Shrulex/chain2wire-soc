# ADR-014: Datadog package manifest scope — threat intelligence only

- **Date:** 2026-12-11
- **Status:** Accepted
- **Decision owners:** Chain2Wire-SOC research process
- **Scope:** npm/PyPI package identity cross-checking in local SBOM assessment

## Context

The Datadog Security Labs `malicious-software-packages-dataset` repository publishes JSON manifests for npm and PyPI. At pinned commit `26c672619cdf8c05eb945b133278825a98bd2166`, the npm manifest has 50,348 raw package-name entries and the PyPI manifest has 1,836 raw entries. The source README describes a `null` value as a package published with malicious intent (all versions), and an array as the exact compromised versions.

The source README says samples are manually triaged but warns that most malicious packages were identified with GuardDog. The manifests contain positive threat-intelligence identities, not a representative benign population. A package absent from the manifest cannot be labelled benign. Manifest identity counts are not unique incidents, campaigns or necessarily archive counts. The repository's Apache-2.0 licence does not automatically relicense the original package source files; upstream warns that samples can retain their original licenses.

## Decision

1. Use only the pinned npm and PyPI JSON manifest metadata as a local positive threat-intelligence cross-check in SBOM assessment.
2. Do not download encrypted ZIP archives or package source files. Never extract, install, import, build or execute malware sample content.
3. Store the two validated normalized manifests together in the existing local SQLite/SQLCipher evidence store, with source repository, immutable commit, per-manifest SHA-256, entry counts and fetch timestamp.
4. Attach exact package-name/version matches as analyst context only. A `null` entry is recorded as malicious intent across versions; a version-array entry matches only exact listed versions.
5. Represent source-absent packages as inconclusive, and packages with unlisted versions as not source-listed for that exact version. Neither state is a benign verdict.
6. Do not create incidents, change triage verdicts, trigger response or persist the uploaded SBOM from this enrichment.
7. Do not use the manifests as primary training data, validation/test labels, calibration data, or the basis for precision/recall/FPR/PR-AUC claims.
8. Keep the full model dataset admission gate open: independent benign and malicious samples, per-sample rights, version/time provenance, duplicate grouping, independently audited labels and group/time-separated splits are still required.

## Implementation boundary

The importer fetches only the exact JSON files from immutable commit URLs and applies strict size, UTF-8, duplicate-key, field-shape, name and version validation. It computes SHA-256 over the downloaded bytes. Both manifests are committed as one database transaction; failed validation or import must preserve the last-known-good catalog. No API key, paid source, paid compute or background task is required.

The SBOM route checks the already imported local snapshot in the same way regardless of whether the operator also enables public OSV lookup. Package identities are not sent to Datadog. Public OSV remains a separate explicit user opt-in.

## Consequences and limitations

- This improves local supply-chain visibility when an exact npm/PyPI package and version is present in the source manifest.
- GuardDog-driven discovery introduces tool-selection bias. The feed will have false negatives by construction and may omit entire ecosystems or categories.
- A source-list match does not establish that the package is present in a deployed system, has been installed or executed, is reachable/exploitable, or caused compromise.
- A non-match is not evidence of benignness.
- The integration is not a balanced research benchmark and does not resolve the project's primary public training/evaluation dataset blocker.
- Original package contents remain out of scope until their per-package license, redistribution and safe-handling obligations are separately reviewed.

## Verification record

- Parser and storage regression tests cover all-version and exact-version semantics, name normalization, duplicate/conflicting normalized aliases, malformed manifests, absent/unimported/unsupported states, and local SBOM enrichment without external lookup or incident creation.
- The live compatibility smoke fetches only the pinned npm/PyPI JSON manifests and checks one all-version npm entry and one exact-version PyPI entry.
- A green compatibility workflow demonstrates source-format/label-semantics compatibility only; it does not demonstrate detection efficacy or benchmark quality.

## References

- Datadog Security Labs, [malicious software package dataset at the pinned commit](https://github.com/DataDog/malicious-software-packages-dataset/tree/26c672619cdf8c05eb945b133278825a98bd2166).
- [Pinned npm manifest](https://github.com/DataDog/malicious-software-packages-dataset/blob/26c672619cdf8c05eb945b133278825a98bd2166/samples/npm/manifest.json).
- [Pinned PyPI manifest](https://github.com/DataDog/malicious-software-packages-dataset/blob/26c672619cdf8c05eb945b133278825a98bd2166/samples/pypi/manifest.json).
- [Repository license](https://github.com/DataDog/malicious-software-packages-dataset/blob/26c672619cdf8c05eb945b133278825a98bd2166/LICENSE) and upstream original-package license notice in the README.
