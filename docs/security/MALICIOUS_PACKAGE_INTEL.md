# Malicious package manifest intelligence

## Purpose and scope

Chain2Wire-SOC can cross-check exact npm and PyPI package identities in a CycloneDX or SPDX SBOM against a pinned public malicious-package manifest maintained by Datadog Security Labs.

This is **local threat-intelligence context**, not a new model, detector benchmark, or proof that a deployed asset is compromised. A positive result identifies an upstream source-listed package or affected package version. The SBOM route does not create incidents, change Investigator/Challenger/Judge decisions, trigger response, or persist the uploaded SBOM.

## Upstream source and reproducibility

- Repository: [DataDog/malicious-software-packages-dataset](https://github.com/DataDog/malicious-software-packages-dataset)
- Pinned commit: `26c672619cdf8c05eb945b133278825a98bd2166`
- Source manifests: `samples/npm/manifest.json` and `samples/pypi/manifest.json`
- Retrieval: immutable commit URLs on `raw.githubusercontent.com`; only the two JSON manifests are fetched.
- Integrity: SHA-256 is computed over each exact response body and stored with the local snapshot, alongside the source repository, pinned commit, entry counts, and fetch time.
- Snapshot update: the pinned commit changes only through a reviewed source update. No background sync or silent upstream tracking occurs.

At the pinned source revision, the npm manifest contains 50,348 package-name entries and the PyPI manifest contains 1,836 raw entries. PyPI's normalized-name rules collapse one same-label alias pair to 1,835 lookup keys. These figures describe manifest identities, not the number of downloadable malware samples or independent campaigns.

The upstream README states that package manifests include identities beyond those for which a sample archive is present. Therefore manifest entry counts must not be interpreted as archive counts.

## Upstream label semantics

The implementation preserves the source's documented meaning:

| Upstream entry | Local result | Meaning |
|---|---|---|
| `null` | `malicious_intent_all_versions` | The source says the package was published with malicious intent; every version is treated as source-listed. |
| Array of versions | `compromised_version` for an exact listed version | The source identifies only the named versions as compromised. |
| Array, but installed version not present | `version_not_listed` | The package identity appears in the source, but this exact version is not listed. It is **not** a clean bill of health. |
| Package absent | `not_listed_in_source` | Inconclusive. Absence is never a benign label. |
| Feed not imported | `not_imported` | No local source snapshot is available. |
| Unsupported ecosystem | `unsupported_ecosystem` | This feed does not cover the package ecosystem. |

Package-name normalization follows npm case-insensitive lookup and PyPI normalization (lowercase with runs of hyphens, underscores and periods collapsed to one hyphen). Version comparisons are exact string matches; this code does not invent semver ranges or infer affected versions.

## Acquisition and safety boundary

- The importer retrieves the two small JSON manifests only.
- It does **not** retrieve encrypted ZIPs, package source archives, package registries, install scripts, dependencies, or any other executable package content.
- It never extracts, installs, imports, builds, or executes package material.
- Manifest reads are bounded to 2.5 MB per file, require UTF-8 JSON, reject duplicate JSON keys, validate entry shapes and impose package/version limits.
- An imported snapshot replaces the previous npm and PyPI manifests together in a single SQLite transaction. A failed import leaves the last-known-good snapshot intact.
- The store uses the existing local SQLite/SQLCipher configuration. For sensitive inventories, keep the database on encrypted local storage and use the separate out-of-band database key.
- No API key, paid service, model endpoint, paid compute, or laptop-scale malware archive acquisition is required.

The upstream repository has an Apache-2.0 license for its dataset repository, but its README warns that included package files may retain their original package licenses. This integration intentionally does not copy or redistribute package files. Confirm source terms again before any future artifact acquisition or redistribution.

## Bias, limitations, and research admissibility

The upstream README says its package samples were manually triaged, and also warns that most malicious packages were identified by GuardDog. This creates selection bias and may encode the detection tool's coverage. The manifest is positive-only / partial-coverage threat intelligence: it does not supply a representative benign population, a sampling frame for negatives, time-consistent labels for all package versions, or an independent evaluation split.

Consequently:

- Do not treat packages absent from the manifest as benign.
- Do not report precision, recall, false-positive rate, PR-AUC, or model generalization using this feed alone.
- Do not describe this feed as an approved primary training or evaluation dataset.
- Do not claim the local lookup establishes that a package is present on an endpoint, was installed, executed, or caused compromise.
- A source-listed match is analyst context that should be corroborated with package provenance, lockfiles, artifact hashes, advisories, build records, and runtime evidence.
- No actual malware packages were downloaded or examined as part of this integration.

A future balanced research benchmark still requires independently adjudicated benign/malicious samples, version/time provenance, package/repository group isolation, exact licenses, immutable artifacts and split-manifest hashes.

## Operator commands

Check the pinned upstream manifests without touching a database:

```bash
python -m services.soc.malicious_package_feed --check-only
```

Import the validated metadata into a persistent local SOC database after configuring `SOC_DATABASE_PATH`, `SOC_DATABASE_ENCRYPTION_REQUIRED=true`, and `SOC_DATABASE_ENCRYPTION_KEY` through a protected OS secret store or runtime environment:

```bash
python -m services.soc.malicious_package_feed
```

The key must be generated and stored separately from the database, not committed to the repository, shell history, CI output, or project configuration. Do not place the key literal in a command or documentation. The command refuses to import into an in-memory database. The imported snapshot is used by local SBOM analysis; no public API is exposed to replace it remotely.

The live compatibility workflow runs the parser tests and checks two pinned upstream examples: one npm package marked as malicious intent for all versions and one PyPI package with two exact affected versions. Passing this workflow verifies source-format compatibility and label semantics only; it is not a security-performance benchmark.

## References

- Datadog Security Labs, *Malicious Software Packages Dataset*, pinned source repository and README: [GitHub](https://github.com/DataDog/malicious-software-packages-dataset/tree/26c672619cdf8c05eb945b133278825a98bd2166).
- Dataset license and attribution notice: [LICENSE](https://github.com/DataDog/malicious-software-packages-dataset/blob/26c672619cdf8c05eb945b133278825a98bd2166/LICENSE) and [NOTICE](https://github.com/DataDog/malicious-software-packages-dataset/blob/26c672619cdf8c05eb945b133278825a98bd2166/NOTICE).
