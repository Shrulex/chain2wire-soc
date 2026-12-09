# CVE Smart Contracts — release and admission audit

**Decision: not admitted as the primary Reentrancy graph benchmark.** It may be considered as a supplementary, multi-taxonomy contract/function-localization source only after per-file source-rights review and claim-level adjudication. No archive or source files have been acquired by Chain2Wire.

## Pinned release and provenance

| Item | Audited value |
|---|---|
| Upstream repository | [smartbugs/CVE-Smart-Contracts](https://github.com/smartbugs/CVE-Smart-Contracts) |
| Repository commit | `ed62986909d00f7260e38178fe9a6cd5064c9ef6` |
| Dataset version | `2026-08-14` |
| Zenodo release | [10.5281/zenodo.22172881](https://zenodo.org/records/22172881) |
| Release archive | `CVE-Smart-Contracts-2026-08-14.zip` |
| Release archive size | 408.2 MB |
| Publisher-provided MD5 | `df23415fcbe89cb2cc23406fe01c4f59` |
| CVE input snapshot | CVE Record Format 5; CVEProject/cvelistV5 commit `9fdf581dbf8be77b6942da71b599d68003a669b8`, dated 2026-07-24 |
| Dataset metadata | `metadata.json` at the pinned repository commit |

The Zenodo release record identifies the archive and its stated MD5. The archive was **not downloaded**, so Chain2Wire has not independently recomputed that checksum or generated a local SHA-256. The repository commit pins the code and metadata used for this audit; it is not a substitute for the release archive checksum.

## Published coverage and selection

The pinned `metadata.json`, README, `data/index.csv`, and `cve.json` distinguish the complete index from the selected catalogue.

| Population | Count | Meaning |
|---|---:|---|
| Index records | 568 | All CVE-index rows |
| Contract records | 542 | Deployed-contract correspondence claims |
| Library/project records | 26 | Source-level project claims without a specific deployment |
| Refuted records | 8 | Claims with evidence that the reported issue is a false positive or otherwise refuted |
| Validation matches | 497 | Evidence supports correspondence between the indexed CVE claim and retained artifact/deployment |
| Validation non-matches | 45 | The indexed correspondence was rejected |
| Selected catalogue records | 491 | Non-refuted contract records with a correspondence match, labels, and reviewed function localization |
| Function localizations | 491 | Reviewed function-level locations in the selected catalogue |

A validation `match` is **not** a finding that the code is exploitable or that the CVE claim is independently true. The upstream validation README defines it as evidence supporting the mapping between the CVE claim, source artifact, and, where supplied, deployment. A `non_match` rejects that indexed correspondence, not necessarily the CVE claim itself. The upstream README explicitly says the dataset does not independently verify the vulnerability claims. The eight refuted records are excluded from `cve.json`.

The selected catalogue therefore represents CVE-linked claims with matching artifacts and reviewed locations, not an independently executed set of exploit-confirmed vulnerable contracts and not an audited secure-negative cohort.

## Reentrancy suitability

A direct count of primary and secondary taxonomy assignments in the pinned 491-record `cve.json` gives:

| Taxonomy assignment | Selected-catalogue records |
|---|---:|
| SWC-101 — Integer Overflow and Underflow | 437 |
| SWC-107 — Reentrancy | **1** |
| SWC-120 — Weak Sources of Randomness from Chain Attributes | 10 |
| SWC-118 — Incorrect Constructor Name | 8 |
| CWE-190 — Integer Overflow or Wraparound | 433 |
| Iuliano 6A1 — Integer overflow | 433 |
| Iuliano 1A1 — Reentrancy | **1** |

The sole reentrancy-labelled entry is **CVE-2023-47033**, localized to `executeTransaction(uint256)` on or through `MultiSigWallet`. It carries both SWC-107 and Iuliano 1A1. These are two taxonomy labels for one CVE-linked case, not two independent positive examples.

**This is insufficient for a primary Reentrancy classifier.** One positive record cannot support contract-level train/validation/test splits, independent-group bootstrap intervals, or meaningful held-out reentrancy recall/FPR. The general CVE collection's much larger integer-overflow population must not be mistaken for Reentrancy coverage. Combining the different taxonomies into a broad binary label would change the research question and would still inherit the CVE-claim verification limitation.

Potentially useful secondary tasks are descriptive taxonomy prediction or function-localization audits across the broader set of vulnerability categories. Those tasks would require a separate label policy, adjudication of claim semantics, and per-source permissions before any graph extraction or evaluation.

## Licensing and source reuse

The pinned repository separates three rights layers:

1. **Original dataset/research contributions:** `LICENSE-DATA.md` grants CC BY 4.0 to repository-authored dataset and research content, selection/coordination/arrangement to the extent the authors hold the relevant rights.
2. **Original repository software:** `LICENSE-CODE` grants MIT rights to repository-authored software.
3. **Third-party material:** `LICENSE.md` and `THIRD_PARTY_NOTICES.md` explicitly exclude third-party source code, CVE records, explorer responses, runtime bytecode, archived documents and evidence from the repository-wide grants. Those materials retain their original terms.

In particular, `data/contract_sources/` and `data/library_sources/` are third-party sources. The upstream notice says the corpus includes MIT, Apache-2.0, GPL-3.0, GPL-3.0-or-later, AGPL-3.0, AGPL-3.0-or-later, `UNLICENSED`, and files for which no affirmative redistribution licence has been identified. Some explorer `LicenseType` fields may be empty. Neither the repository's CC BY 4.0 data licence nor its MIT code licence grants blanket rights over the Solidity source files.

Any future use must produce a per-file ledger containing the original path, source URL/address, file SHA-256, copyright/SPDX/explorer licence notices, source-specific terms, and a reviewer decision. Exclude files marked `UNLICENSED`, files without an affirmative reusable licence, and files with unclear or incompatible terms unless a separate permission or legal basis is documented. Do not redistribute source excerpts, graphs containing retained source text, or derived source artifacts before this review.

## Label and localization limitations

- CWE, SWC, and Iuliano/Di Nucci labels are taxonomy assignments generated from evidence tiers and explicit rules, with manual decisions where needed. The upstream labeling documentation calls automatic outputs suggestions; ambiguity or insufficient evidence can lead to `not_classifiable`.
- The dataset's validation stage checks CVE-to-artifact/deployment correspondence; it does not demonstrate exploitability or independent reproduction of the vulnerability.
- Function-level localization records where retained evidence places the claim. The upstream localization README expressly says locations do not independently prove the weakness or exploitability.
- The same project/library or deployed source may be referenced by multiple CVEs. A random CVE-row split would risk the same source, project, deployment, or near-duplicate implementation appearing in more than one split.

If used for an exploratory task, construct leakage groups from exact source hashes plus reviewed normalized-source/opcode fingerprints, deployment and verified-source addresses, project/repository family, and known source relationships. Keep all related CVE rows and versions in one group. Freeze a group-disjoint split before looking at held-out performance. Report taxonomy-specific class counts and independent-group counts, not just CVE row counts.

## Reproducibility and feasibility

The upstream `REPRODUCIBILITY.md` pins the CVE snapshot and documents the reference environment as Python 3.14.3 on macOS Darwin 25.5.0 arm64. Its full rebuild requires Solidity 0.3.6 for one retained source; the documented Linux compiler inventory starts at 0.4.0, and older compiler binaries on Apple Silicon require Rosetta. The normal pipeline consumes retained evidence, while refreshing CVE/explorer/blockchain/reference evidence is a separate acquisition operation.

A future bounded graph extraction would still need to check the exact release archive, integrity, per-source rights, local compiler availability, graph sizes, label policy, and lineage before materializing a subset. None of those source files or compiler dependencies has been added to Chain2Wire, and no build or training was attempted.

## Admission decision

| Gate | Status |
|---|---|
| Pinned release and upstream commit identified | <badge color="success">Documented</badge> |
| Release archive SHA-256 independently computed by Chain2Wire | <badge color="warning">Not done — archive not acquired</badge> |
| Repository-authored dataset content licence identified | <badge color="success">CC BY 4.0, with stated exclusions</badge> |
| Per-file third-party contract-source rights reviewed | <badge color="danger">Not reviewed</badge> |
| CVE/artifact correspondence labels independently establish vulnerability truth | <badge color="danger">No</badge> |
| Sufficient independent Reentrancy positive groups | <badge color="danger">No — one SWC-107 / Iuliano 1A1 case</badge> |
| Leakage-safe, frozen graph split generated | <badge color="warning">Not generated</badge> |
| Suitable as primary Reentrancy benchmark | <badge color="danger">Not admitted</badge> |
| Suitable as supplementary exploratory source | <badge color="warning">Candidate only, after rights and label review</badge> |

Do not set `license_verified=true` or `labels_verified=true`, do not create an admitted graph dataset manifest, and do not invoke the manifest-gated GNN trainer for this release. The existing fail-closed training gate must remain in force.
