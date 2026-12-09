# ReentrancyStudy-Data — Label, Leakage and Source-Rights Audit

**Decision: not admitted as the primary Reentrancy benchmark.** The repository's label claims require reconciliation, and most Solidity files do not have an affirmative Etherscan licence value. No source archive or contract code has been copied into Chain2Wire-SOC.

## Pinned repository and data inventory

- Repository: https://github.com/InPlusLab/ReentrancyStudy-Data
- Inspected `main` commit: `e3e089c4d119ac4de1398345c525f06dc4f2ef96`.
- Repository-level licence metadata: Apache-2.0. This is not assumed to grant rights to the third-party Solidity contracts downloaded from Etherscan.
- `reentrancy_information.csv`: blob SHA `a6d0726bdccad803d88e4a688269a07e55891092`, 8,878,049 bytes, 139,424 rows.
- `contract_information_etherscan.csv`: blob SHA `88f9e1457c69754462b41761036190413095c433`, 40,129,988 bytes, 139,424 rows.
- `hash_to_address.json`: blob SHA `c9dae2b4947c36ff8344af4877f28ec98f6f4dfe`, 15,903,320 bytes.
- The recursive GitHub tree is truncated at 53,608 entries; its visible count of Solidity files is **not** a verified complete source-file count. The repo is about 632,652 KiB. Do not use a truncated tree count as a dataset inventory.
- The hash-to-address map has 139,424 keys covering 230,548 addresses. 4,527 keys map to multiple addresses; the largest key maps to 18,820 addresses. The CSV rows map one-to-one to hash keys, so the hash key—not the raw address—is the minimum leakage-group unit.

## Exact current checked-in label counts

| `true_positive` | Rows | Meaning in README |
|---|---:|---|
| 1 | 46 | Manually verified true reentrancy contract |
| 0 | 123,169 | Manually verified false reentrancy contract |
| N/A | 16,209 | Not successfully analysed by any tool |

Of the 123,169 rows labelled 0, 21,166 nevertheless have at least one positive result from the six listed static-analysis tools. The other 102,003 rows have no tool-positive result; all 16,209 N/A rows have all six tool columns N/A. This makes the 0 label's derivation important to verify: “no tool reported reentrancy” and “manually verified non-reentrant” are not interchangeable.

The positive class contains only 46 hash groups before further source/function deduplication. It is not enough to rely on the large address count or on 139,424 rows as independent samples.

## Independent evidence of label leakage and possible false negatives

The later SCRUBD study independently re-examined the ReentrancyStudy material. It reports that the original authors reviewed exact copies of functions found in contracts marked non-vulnerable, confirmed the issue, and updated the source repository. The follow-up reports 46 vulnerable functions after this correction, only 20 unique functions after function-level deduplication, and 14 unique functions after semantic matching. It also identifies **71 functions in the nominally non-vulnerable part that match vulnerable functions**, indicating potential false negatives and severe source/function leakage.

The ReentrancyStudy paper versions also differ: earlier conference/preprint descriptions report 34 positive contracts, a publisher PDF search record reports 31, while the current checked-in CSV contains 46 positive rows. The SCRUBD follow-up's description of five duplicate-function additions helps explain why the current count differs, but the published counts should not be silently combined. A future use must cite the exact current CSV blob SHA and reconcile sample unit (address, hash group, contract, function and semantic function) explicitly.

## Per-contract source-license inventory

The 139,424-row Etherscan metadata file has the following `LicenseType` values:

| Etherscan LicenseType | Rows |
|---|---:|
| blank | 76,357 |
| None | 21,112 |
| Unknown | 1,302 |
| MIT | 30,260 |
| GNU GPLv3 | 3,903 |
| Unlicense | 2,264 |
| Apache-2.0 | 1,544 |
| GNU GPLv2 | 927 |
| GNU LGPLv3 | 783 |
| BSD-3-Clause | 523 |
| MPL-2.0 | 166 |
| OSL-3.0 | 162 |
| GNU LGPLv2.1 | 73 |
| BSD-2-Clause | 48 |

Thus 98,771 rows (blank/None/Unknown) do not contain an affirmative reuse licence. Among the 46 positive rows, 28 have a blank licence, 15 say None, 2 say GNU LGPLv3, and only 1 says MIT. Root Apache-2.0 covers repository-authored code/metadata, not automatically the third-party verified Solidity source.

Any future candidate subset needs a per-source ledger with address, source path, Etherscan `LicenseType`, SPDX header, copyright, upstream source URL, exact source SHA-256, licence review and decision. Files with blank/None/Unknown or conflicting notices remain excluded until permission or a documented legal basis is obtained. The full source set must not be downloaded just to create this ledger.

## Admission decision

| Gate | Current status |
|---|---|
| Current CSV and metadata blobs pinned | Documented |
| Hash-to-address mapping inventoried | Documented |
| Source tree completely inventoried | No; GitHub tree response was truncated |
| Label-method and negative-class semantics reconciled | No |
| Duplicate/source/function leakage resolved | No; 71 potential false-negative matches reported independently |
| Sufficient independent Reentrancy positives | Unclear after semantic deduplication; only 14 semantic positives reported by follow-up |
| Per-contract source licence reviewed | No; 98,771 rows blank/None/Unknown |
| Approved as primary Reentrancy benchmark | No |

Do not pass this dataset to the graph trainer, do not mark `labels_verified=true` or `license_verified=true`, and do not report its 46 positive rows as 46 independent semantic vulnerabilities. It may be revisited only after original authors' corrections, independent label adjudication, semantic duplicate grouping, per-source rights review and a frozen group-disjoint split are available.
