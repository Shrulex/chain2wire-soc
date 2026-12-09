# Dataset Manifest

**Manifest version:** 0.4.0  
**Status:** no public dataset has been acquired or approved for model training. Source metadata and importer tooling have been inspected; archive checksums, per-file license decisions, label audit and split manifests remain outstanding.

| Dataset | Intended role | Version / release | License | SHA-256 | Labels verified? | Split manifest | Status / limitations |
|---|---|---|---|---|---|---|---|
| Datadog malicious packages | npm/PyPI malicious examples | TBD | TBD | TBD | No | TBD | Candidate only; verify source and terms. |
| Backstabber's Knife Collection | Malicious package examples | TBD | TBD | TBD | No | TBD | Candidate only; safe static handling first. |
| Benign npm/PyPI package sample | Benign comparison | Acquisition snapshot TBD | TBD | TBD | No | TBD | Define sampling frame and time to avoid selection bias. |
| CGT eThor Reentrancy / SWC-107 | Label-noise audit only; not admitted for primary model training | pinned commit f8cd72cf7fbbfebc809c454667eee271706a4b2b | MIT applies to repository Python/SQL; contract files retain original per-file licenses | Not acquired | CGT paper reports 166 problematic/incorrect eThor classifications for this weakness category | fp_sol2 grouped source inventory only | Rejected as primary ground truth unless the affected labels are corrected and independently re-audited. CSV counts (702 rows / 596 groups) are not verified labels. |
| DIVE | Primary Reentrancy graph-classification candidate (not admitted) | Scientific Data 2026, DOI 10.1038/s41597-026-07025-5; dataset DOI 10.5281/zenodo.18519253 | Paper states CC BY 4.0 for dataset; individual Etherscan source `LicenseType` still requires review; DIVE framework is separate CC BY-NC 4.0 | Not acquired; Zenodo version/file sizes/checksums not captured | 22,330 contracts; multi-label Reentrancy positive 11,400 (51.1%); separate Safe label 2,686; remaining Reentrancy-negative means not labelled RE, not necessarily safe | Exact-source plus normalized-opcode family and verified project lineage connected-component split; paper reports 3,455 opcode-family duplicates, largest 241 | Preferred candidate for bounded graph pilot, but tool-voted/post-hoc labels, third-party source terms, archive checksums and leakage groups remain to audit. See DIVE_DATASET_AUDIT.md. |
| ReentrancyStudy-Data | Historical Reentrancy study candidate; not admitted | InPlusLab/ReentrancyStudy-Data, commit `e3e089c4d119ac4de1398345c525f06dc4f2ef96` | Repository Apache-2.0 does not blanket-license Etherscan source; 98,771/139,424 Etherscan LicenseType rows are blank/None/Unknown | Metadata/label CSVs inspected read-only; Solidity tree listing truncated; no source acquired | 46 positive, 123,169 negative, 16,209 N/A; external SCRUBD study found 71 vulnerable-function matches in nominal negatives and only 14 semantic positive functions | Hash-to-address keys are minimum group; exact/semantic function and address lineage must be resolved | Rejected as primary benchmark pending label correction/adjudication and per-source rights; source tree inventory incomplete. See REENTRANCYSTUDY_DATASET_AUDIT.md. |
| SCRUBD v6.0 | Independent function-level validation candidate only; not admitted | `sujeetc/SCRUBD`, V6.0 tag (2026-03-05) | No root LICENSE or recognized repository licence; per-source permissions unresolved | Metadata/labels read-only; no source files acquired | CD: 746 function records (227 RE+,519 RE−) over 469 files; SD: 242 synthesized cases (151/91) over 16 files | Group by contract/source hash, project/proxy/library and semantic duplicates; CD and SD kept separate | Tool-filtered CD set; independent function-level holdout candidate, not a representative contract population. No training/evaluation until source reuse terms are clarified. See SCRUBD_DATASET_AUDIT.md. |


| SmartBugs Curated | Weakly supervised Solidity source-line localization | upstream commit 230e649123477eff332742a59a1c7cc6dc286cab (2024-06-16) | Apache-2.0 for repository metadata/scripts; contract files retain original per-file licenses | Not acquired | Upstream vulnerable-line annotations inspected; statement mapping has unit tests, full corpus not imported | Planned contract-source-hash group split | 143 vulnerable contracts; not balanced secure/vulnerable classification data; non-annotated nodes are weak negatives only. |
| SmartBugs Wild | Solidity corpus | TBD | TBD | TBD | No | TBD | Do not assume all entries are malicious or labelled. |
| DAppSCAN / Code4rena | Solidity benchmark | TBD | TBD | TBD | No | TBD | Verify redistribution and use permissions. |
| CIRA-CIC-DoHBrw-2020 | DoH traffic | 2020 release | TBD | TBD | No | TBD | Preserve original labels and capture semantics. |
| CESNET-QUIC22 | Payload-free QUIC flow-distribution observation only; not an attack corpus | CESNET DataZoo metadata points to Zenodo record 7963302 / article DOI 10.1016/j.dib.2023.108888; DataZoo XS is 10M flows; the related v3 record 10728760 describes 153M flows across four weeks | **Unresolved**: retrieved Zenodo 7963302 page shows a Rights/License heading but no populated value. DataZoo software BSD-3-Clause is separate and does not establish dataset rights. | Not acquired; no cache staged | APP service/application/background classes only; no maliciousness ground truth | Four explicit week periods; seeded 5,000-flow sample per week; chronological stream order checked | Full archive is 21 GB compressed / ~89 GB expanded and must not be downloaded to the laptop. `eval/run_cesnet_quic22_drift.py` requires a pre-existing XS cache, no-download preflight, and explicit rights-review acknowledgement; not executed in CI. |
| CVE Smart Contracts | Supplementary multi-taxonomy CVE-to-artifact/function-location exploration; not a primary Reentrancy corpus | Zenodo 10.5281/zenodo.22172881, release 2026-08-14; upstream repo commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6`; CVE snapshot 2026-07-24 | Repository-authored data CC BY 4.0; original software MIT; third-party source/CVE/explorer/bytecode/evidence excluded from these blanket grants and governed by source-specific terms | Not acquired; release archive 408.2 MB, publisher MD5 recorded in CVE_SMART_CONTRACTS_DATASET_AUDIT.md; no local SHA-256 | 491 selected catalogue records; one SWC-107 and one Iuliano 1A1 Reentrancy case; upstream states CVE claims are not independently verified | Must group shared source hashes, deployment/verified-source identities, projects and versions; group split not generated | Not admitted as primary Reentrancy. Per-file source rights remain unreviewed; one positive Reentrancy case cannot support independent train/validation/test or group-bootstrap evaluation. See CVE_SMART_CONTRACTS_DATASET_AUDIT.md. |
| Chain2Wire-Synthetic-Flow-Drift | Controlled distribution-shift mechanism smoke test only; not an attack corpus | Generator in eval/run_traffic_drift_experiment.py; seeded per run | Project-defined | SHA-256 recorded per result | Baseline/shift phase metadata only; no attack labels | Deterministic chronological order | Synthetic only; validates KSWIN wiring and reporting, not real-network detection rates or malicious-activity classification. |
| Chain2Wire-Bench | Controlled cross-layer scenarios | Internal version TBD | Project-defined | Per-artifact | Generated labels | Scenario-grouped | Synthetic fixtures; publish generator and scenario manifest. |

## M7 source review notes

- **CGT eThor/SWC-107:** the pinned `consolidated.csv` inventory contains 702 matching assessments. Grouping by `fp_sol2` yields 596 unique groups with 172 positive and 424 negative labels and no conflicts for this selected dataset/property pair. These are metadata counts only. The labels were rejected for primary training after the upstream paper reported 166 problematic/incorrect classifications. No eThor importer is retained in the merged implementation, and no graph dataset was downloaded or generated. A corrected, independently audited label set and per-source license review would be required before reconsideration.
- **SmartBugs Curated:** upstream README documents annotated vulnerable lines and says contracts retain their original licenses. The catalogue lists 143 contracts. Use only for weakly supervised source-line localization; non-annotated syntax nodes are not verified secure negatives.

- **CVE Smart Contracts:** pinned release 2026-08-14 at Zenodo DOI `10.5281/zenodo.22172881` and repository commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6`. Joining the 542 contract index rows to validation gives 491 non-refuted matches, 43 non-refuted non-matches, six refuted matches, and two refuted non-matches; the 491 non-refuted matches are the selected catalogue. Only one selected record has SWC-107 / Iuliano 1A1 Reentrancy. The upstream project explicitly states CVE claims are not independently verified. Its CC BY 4.0 licence applies to repository-authored dataset content, not third-party contract sources. Do not use as the primary Reentrancy benchmark; per-file rights review is required. See `CVE_SMART_CONTRACTS_DATASET_AUDIT.md`.
- **CESNET-QUIC22:** CESNET DataZoo's current metadata links the dataset to Zenodo record 7963302 and article DOI 10.1016/j.dib.2023.108888. The retrieved Zenodo record page's Rights/License field is not populated, so the dataset licence remains unresolved; the DataZoo software itself is BSD-3-Clause, which is not the dataset licence. The related v3 record 10728760 documents 153 million flows across four weeks and a 21 GB compressed / ~89 GB expanded archive. DataZoo offers an XS database capped at 10 million flows; the Chain2Wire reader would take at most 5,000 seeded samples per week. Its no-download preflight requires an already-present `XS/CESNET-QUIC22-XS.h5` and `XS/servicemap.csv`, and a separate rights-review acknowledgement. No cache has been acquired and the adapter has not been run against real traffic. APP classes are service/application labels, not maliciousness ground truth.
- **M7 tools:** `eval/benchmark.py` now binds each prediction to the SHA-256 of the exact imported graph JSONL. The SmartBugs and CGT importers both emit local-only artifacts and per-source limitations.

## Acquisition record template

For each acquired artifact record: dataset name, exact source URL, access date/time, release or commit, license text/reference, filename, byte size, SHA-256, archive extraction procedure, original labels, class counts, preprocessing version, duplicate report, split manifest hash, and limitations.

## Split rules

- Never split packet windows from the same session across train and test.
- Group package versions/forks and contract duplicates.
- Use chronological holdouts for drift experiments.
- Keep scenario IDs disjoint across final train/validation/test partitions where testing generalization.
- Do not tune thresholds on the final test set.


## M2 code dataset admission (no acquisitions yet)

The following roles must be documented separately before any training data is admitted:

| Dataset / source family | Intended use | Required additional record | Current status |
|---|---|---|---|
| SmartBugs Curated | Solidity syntax/sink labels | Exact release/archive hash, license, compiler version, detector label mapping, duplicate contract groups, source-line alignment | Candidate only; not acquired |
| SmartBugs Wild | Additional Solidity code only where source labels are independently verified | Per-contract provenance and label audit; unlabeled files cannot be treated as malicious positives | Candidate only; not acquired |
| npm/PyPI advisory-linked packages | Package source, install-hook, and sink labels | Advisory identifier, affected version range, source commit, first-seen date, package identity group, benign sampling frame, license | Candidate only; not acquired |
| Synthetic code fixtures | Parser and integration tests | Generator version, scenario ID, exact expected nodes/edges, and fixture hash | Small unit fixtures are generated in tests only; not a model dataset |

## M2 graph-label record requirements

- Save the full serialized `CodeGraph` and SHA-256 of the exact source file.
- Labels apply only to syntax node IDs and must cite a verified vulnerable sink or reviewed negative evidence.
- A static rule match is not a positive label by itself.
- Record the human/automated label source, evidence reference, labeler, date, adjudication, and uncertainty.
- Group related package versions, repository forks, contracts, and duplicate source files before splitting.
- Require disjoint group IDs across train, validation, and test. Keep the final test split locked.
- Retain source licenses and redistribution restrictions; do not put restricted source code in the public repository.


## M3 encrypted-flow dataset requirements (no data acquired)

Candidate data roles and restrictions:
- **CESNET-QUIC22:** candidate for observational flow-distribution drift only after data-use rights review. It is not a malicious exfiltration dataset. Any later run must bind the exact pre-existing XS HDF5 and service-map SHA-256, record the DataZoo package version, preserve date order, and aggregate APP labels only as service context. No attack performance metrics are permitted without a separately labelled attack corpus.
- **DoH traffic datasets:** candidates for DoH/app classification and browser-vs-normal-DNS characterization. Preserve original labels and avoid remapping all encrypted DNS into malicious.
- **Controlled synthetic PCAPs:** parser/feature and end-to-end integration tests only. The tiny M1 DNS PCAP is benign and not a model training dataset.

Each admitted source must record:
- exact release/source URL and access date;
- license/terms and allowed transformations/redistribution;
- original archive and extracted data SHA-256;
- capture/session/host grouping and duplicate policy;
- original label names and documented binary mapping (if any);
- packet parser version, transport/app annotation provenance, feature version, window size/stride;
- chronological and unseen-family split identity;
- limitations, class distribution, missing metadata, and exclusions.

Never label QUIC or DoH as malicious merely because of protocol, destination port, encryption, or drift.


## Additional M7 public-candidate audit (read-only; accessed 2026-12-09)

No candidate below is admitted for training. This review inspected public repository metadata, README/license files, filename-level label conventions, and selected source headers only. No dataset archive or source corpus was downloaded.

| Candidate | Pinned repository state | What was verified | Admission decision |
|---|---|---|---|
| Reentrancy Detection Tools in the Age of LLMs | ca-foscari-reentrancy-research-group/reentrancy-detection-llms, d7c9496121931cff7c55b2047d18fb048fefe2cb | Final IEEE DSN 2026 paper reports 432 real-world contracts and 143 RSD examples, matching the pinned source-tree structure. README's older 436/154/150 values are stale. No top-level LICENSE; README limits source inclusion to original-source permissions. | Strong real-world reentrancy candidate, **not approved** until the per-file source licence/provenance ledger is completed. See REENTRANCY_BENCHMARK_AUDIT.md. |
| Ca' Foscari Handcrafted Reentrancy Dataset | ca-foscari-reentrancy-research-group/handcrafted-dataset, 9225b59c7c11b9a6c9b7743a3e921048bb2eb129 | The dataset/ subtree has 365 Solidity files: 119 (0.4), 121 (0.5), 125 (0.8); 167 filenames carry _reeN and 198 _safeN suffixes. The 0.4/0.5 variants are script-generated from 0.8; 127 version-independent path families were observed, 121 spanning multiple versions. Sampled source headers declare GPL-3.0 despite root MIT. | Controlled stress-test candidate only, **not** a real-world primary corpus. Labels remain filename-derived/unverified; scan per-file licences and execute/reconcile the full safe-control harness before admission. See HANDCRAFTED_REENTRANCY_CORPUS_AUDIT.md. |
| DIVE | DIVE4Data/DIVE dataset DOI 10.5281/zenodo.18519253; paper DOI 10.1038/s41597-026-07025-5 | Paper reports 22,330 contracts; 11,400 Reentrancy-positive (51.1%) and 2,686 separate Safe-label contracts. Multi-label tool-voted/post-hoc dataset; 3,455 contracts share opcode families; largest family 241. Dataset paper states CC BY 4.0; source-level `LicenseType` still requires review. | Preferred primary graph-task candidate, **not admitted** until exact Zenodo archive/checksums, per-source rights, label audit, and group-disjoint split are complete. See DIVE_DATASET_AUDIT.md. |
| ReentrancyStudy-Data | InPlusLab/ReentrancyStudy-Data, `e3e089c4d119ac4de1398345c525f06dc4f2ef96` | 139,424 rows: 46 positive, 123,169 zero, 16,209 N/A. 98,771 Etherscan LicenseType entries are blank/None/Unknown. A later SCRUBD study reports 71 exact vulnerable-function matches in the nominal negatives and only 14 semantic positives after deduplication. | **Not admitted**: possible hard-negative contamination, tiny semantic positive diversity, incomplete source-tree inventory, and per-contract licence restrictions. See REENTRANCYSTUDY_DATASET_AUDIT.md. |
| SCRUBD v6.0 | `sujeetc/SCRUBD`, tag V6.0 (2026-03-05) | Complete Git tree: 469 CD Solidity files / 746 function records (227 RE-positive, 519 RE-negative); 16 SD files / 242 synthesized function cases (151/91). CD: 63 students plus experienced reviewer; 566 student-assisted, 180 expert-only. | No root licence or recognized repository-level grant; per-source rights need permission/review. | No Solidity downloaded; metadata/labels inspected read-only. | Explicit RE labels with rationale comments; CD selected through prior-tool flags, not population random. | Strong independent function-level validation candidate, not representative contract benchmark. **Not approved** until source rights are clarified. Keep CD and SD separate and group all functions by contract/source/project. See SCRUBD_DATASET_AUDIT.md. |

### Audit conclusion

- The Ca' Foscari 2026 DSN benchmark is a manually reviewed real-world candidate, but its repository has no blanket source-code licence. Keep it separate until per-file provenance and source permissions are resolved.
- **DIVE** is the preferred primary graph-task candidate by scale and task relevance, but its labels are tool-voted/post-processed, opcode duplicates create substantial leakage risk, and the exact Zenodo files/checksums and source-level licences remain unreviewed.
- **SCRUBD v6.0** is the strongest independent function-level validation candidate discovered. It has reviewer-rationale labels but no root licence; do not copy or process source until reuse terms are clarified.
- **ReentrancyStudy-Data** is not admitted: 46 checked-in positives collapse to 14 semantically unique positive functions in a later external review, with 71 exact vulnerable-function matches in nominal negatives; 98,771 Etherscan licence fields are blank/None/Unknown.
- The MIT-licensed handcrafted repository can be assessed as a separate stress suite, but inspected Solidity files declare GPL-3.0. Keep its files and derivatives out of this repository until source-license obligations are reviewed.
- No candidate passed the full manifest gate. Keep license_verified=false and labels_verified=false until exact source artifacts and labels are individually audited.
