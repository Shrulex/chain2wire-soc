# OpenSSF Malicious Packages dataset admission

## Source and license

- Source: https://github.com/ossf/malicious-packages
- Pinned source commit: b7738a9544e02a354cbd39309daf27e27903f38c
- Repository license: Apache-2.0 (verified against the pinned checkout's LICENSE file)
- Active report root: osv/malicious/
- Withdrawn report root: osv/withdrawn/ (excluded from positive observations)

The dataset is a derived metadata snapshot of OSV reports. It does not download or execute malicious package code, package tarballs or install scripts. Each source report is SHA-256 hashed. The generated manifest records the upstream commit, license-file SHA-256, active/withdrawn report hashes, admission counts, exclusions, curated JSONL digest and scope limitations.

## Admission rules

The admission script requires the exact pinned Git commit and an Apache License 2.0 LICENSE file. It accepts only active OSV JSON reports with a MAL- identifier, exactly one affected package, a supported ecosystem and an explicit non-empty list of affected versions. It rejects malformed/duplicate-key JSON, records with a withdrawn field, unsupported ecosystems, range-only entries and ambiguous multi-package reports. Withdrawn directory files are individually hashed but never added to the positive dataset.

The resulting record retains report ID, package ecosystem/name, exact affected versions, short report details, references/credits, source relative path and SHA-256. No source package code is included.

## Label semantics

The label is reported_malicious_by_openssf. It means the package/version appears in the active upstream Malicious Packages database; it is not independently re-adjudicated ground truth by Chain2Wire-SOC. The upstream README explicitly says false positives may be present, permits some borderline spam/typosquatting reports, and documents withdrawal of fully false-positive reports or version-level correction of partially false-positive reports. A public issue documents a report whose broad OSV SEMVER range included later clean releases even though the explicit `versions` list ended earlier. Therefore this importer admits only explicit `affected[].versions` and ignores `affected[].ranges`; it never expands a version list using a range. This reduces one known over-inclusion mode, but does not independently prove every upstream label. Exact-version matches remain analyst-review candidates, not ground truth.

The corpus is positive-only and has no validated benign negatives. It cannot by itself estimate classifier precision, recall, F1, false-positive rate or ROC-AUC.

## SBOM matching and private registry safety

The matcher requires exact ecosystem, package name and version equality. It does not use name-only matching, wildcard versions or semantic guesses. A match is only an analyst-review candidate because upstream reports concern public registries, while an SBOM generally does not prove which registry supplied a package. The output records unknown_not_proven_by_sbom unless an operator separately asserts public registry origin. Even that assertion is marked as not independently verified. No incident is created, and no automated remediation follows.

Before treating a match as applicable, an analyst must inspect lockfile resolved URLs, integrity hashes, package manager configuration, registry scope and build provenance. Private/internal registries may contain a package with the same name/version; that is not enough to conclude malicious public package installation.

## Reproduction

The GitHub workflow checks out the exact pinned upstream commit (sparse paths: LICENSE, osv/malicious, osv/withdrawn), admits metadata, writes packages.jsonl, manifest.json and source-hashes.json artifacts, and runs exact-version matcher tests. Artifacts are retained for 30 days on GitHub Actions and are not committed into the service database.

Locally:

    python -m eval.openssf_malicious_dataset \
      --source-root /path/to/malicious-packages/osv/malicious \
      --withdrawn-root /path/to/malicious-packages/osv/withdrawn \
      --license /path/to/malicious-packages/LICENSE \
      --commit b7738a9544e02a354cbd39309daf27e27903f38c \
      --output-dir build/openssf-malicious-packages

To compare a local CycloneDX/SPDX SBOM with the admitted dataset:

    python -m eval.match_sbom_openssf \
      --sbom inventory.cdx.json \
      --dataset-jsonl build/openssf-malicious-packages/packages.jsonl \
      --manifest build/openssf-malicious-packages/manifest.json \
      --output build/sbom-malware-candidates.json

External package code is never installed or executed. The dataset is a package-version reference corpus; it is not an attack-traffic corpus or a claim of field detection performance.

## References

- OpenSSF Malicious Packages: https://github.com/ossf/malicious-packages
- OpenSSF contributing guidance: https://github.com/ossf/malicious-packages/blob/main/CONTRIBUTING.md
- OpenSSF dependency confusion policy: https://github.com/ossf/malicious-packages/blob/main/docs/dependency_confusion.md
- OSV schema: https://ossf.github.io/osv-schema/

## Local SOC snapshot import and SBOM use

The admission workflow uploads three files as the openssf-malicious-packages-admitted GitHub Actions artifact: packages.jsonl, manifest.json and source-hashes.json. The artifact is retained for 30 days. Download those files from a successful run, or reproduce them from the exact pinned source checkout using the admission command above.

Before changing a database, verify the downloaded files:

    python -m services.soc.openssf_package_feed --dataset-jsonl build/openssf-malicious-packages/packages.jsonl --manifest build/openssf-malicious-packages/manifest.json --source-hashes build/openssf-malicious-packages/source-hashes.json --check-only

To import the verified snapshot into a persistent local SOC database, configure a database path and the existing SQLCipher requirement/key policy through a protected runtime secret provider. Do not put a database key in a shell command, repository file, CI output, or the same directory as the database. The SQLCipher key must be retained out of band; loss of the key makes the database unrecoverable.

PowerShell example (the encryption key is intentionally not set inline):

    $env:SOC_DATABASE_PATH = "data\soc.sqlite3"
    $env:SOC_DATABASE_ENCRYPTION_REQUIRED = "true"
    # Supply SOC_DATABASE_ENCRYPTION_KEY from a protected local secret provider.
    python -m services.soc.openssf_package_feed --dataset-jsonl build/openssf-malicious-packages/packages.jsonl --manifest build/openssf-malicious-packages/manifest.json --source-hashes build/openssf-malicious-packages/source-hashes.json

The importer verifies the dataset ID, pinned source commit, Apache-2.0 license identifier, curated JSONL digest, complete source-hash-manifest digest, every admitted report's source-file SHA-256, report IDs, package identities and explicit versions before a single SQLite transaction replaces the prior snapshot. A failed verification or failed transaction leaves the last-known-good snapshot intact. It refuses an in-memory database for import.

Once imported, the existing SOC SBOM analysis route automatically cross-checks every version-pinned CycloneDX/SPDX component against the local OpenSSF snapshot. No external request is made for this check. The independent OSV lookup remains disabled unless the operator separately opts in using X-Allow-External-OSV: true. The report records the source commit, report ID, source-file hash and references. A match is an analyst-review candidate only; an SBOM cannot establish whether a package was obtained from a public registry or a same-name private registry. No incident or automated response is created.

The importer is local-only. The hosted Render demo remains read-only, uses ephemeral storage and is not an appropriate place to import real evidence or this corpus. No package archives, install scripts or executable content are fetched, installed, built or executed by this feature.
