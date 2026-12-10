# Dataset Manifest

**Manifest version:** 0.4.0  
**Status:** no external dataset has been acquired or admitted. Candidate prioritization and admission gates are recorded in `research/DATASET_ADMISSION_REGISTER.md`; archive checksums, per-file rights decisions, label adjudication and leakage-group split manifests remain outstanding.

| Dataset | Intended role | Version / release | License | SHA-256 | Labels verified? | Split manifest | Status / limitations |
|---|---|---|---|---|---|---|---|
| Datadog malicious packages | npm/PyPI/IDE/AI Skills malicious examples (positive-oriented candidate) | commit `47c157f75cbfbf048ba309700196b6c7520fcba0` (2026-12-10); README-reported 29,847 packages across ecosystems | Apache-2.0 for dataset repository; included package/source files may retain original licences | Not acquired | Repository states every included package was manually triaged; most were identified by GuardDog, so selection bias remains | Package/version/repository/source-lineage groups not generated | Candidate only; README count is not independently re-counted; no benign population paired; samples are actively malicious; static-only handling and per-package rights review required. |
| Backstabber's Knife Collection | Malicious package examples | TBD | TBD | TBD | No | TBD | Candidate only; safe static handling first. |
| Benign npm/PyPI package sample | Benign comparison | Acquisition snapshot TBD | TBD | TBD | No | TBD | Define sampling frame and time to avoid selection bias. |
| CGT eThor Reentrancy / SWC-107 | Label-noise audit only; not admitted for primary model training | pinned commit f8cd72cf7fbbfebc809c454667eee271706a4b2b | MIT applies to repository Python/SQL; contract files retain original per-file licenses | Not acquired | CGT paper reports 166 problematic/incorrect eThor classifications for this weakness category | fp_sol2 grouped source inventory only | Rejected as primary ground truth unless the affected labels are corrected and independently re-audited. CSV counts (702 rows / 596 groups) are not verified labels. |
| DIVE multi-label smart-contract dataset | Lead candidate for bounded Solidity graph pilot; not admitted | Zenodo DOI `10.5281/zenodo.18519253`; exact immutable version/file inventory pending | Paper states dataset CC BY 4.0; preserve and review per-contract original source licences; separate DIVE framework is CC BY-NC 4.0 | Not acquired; publisher checksums not captured | 22,330 contracts and eight DASP labels; six-tool Power-based voting plus post-hoc filtering, not independent manual ground truth | Exact-source + normalized opcode-family + project/lineage groups required; no split generated | Candidate only; 3,455/22,330 (15.47%) share opcode skeletons, largest family 241. File checksums, source rights and label audits remain gates. See `DIVE_DATASET_AUDIT.md`. |
| SCRUBD v6.0 | Secondary function-level Reentrancy validation candidate | V6.0 release dated 2026-03-05; exact commit to pin | No repository root licence; per-source permissions unresolved | Not acquired | Audit records 746 crowdsourced functions (227 vulnerable/519 non-vulnerable) and 242 synthesized functions (151/91); tool-filtered and annotation strata must be separated | All functions grouped by source contract/file and duplicate lineage; no split generated | Candidate only; keep real-world and synthesized subsets separate; obtain written permission/per-file rights review before use. See `SCRUBD_DATASET_AUDIT.md`. |
| ReentrancyStudy-Data | Excluded from primary Reentrancy training/evaluation; possible later label-forensics study only | inspected commit `e3e089c4d119ac4de1398345c525f06dc4f2ef96` | Repository Apache-2.0 does not grant blanket rights to third-party Etherscan sources; most positive rows have blank/None Etherscan licence | Not acquired | Audit records 46 positive hash groups, 123,169 zeros and 16,209 N/A; 21,166 zero-labelled rows have a positive tool vote; follow-up reports 71 vulnerable-function matches in nominal negatives | Hash/source/function connected-component grouping not resolved | Not admitted: positive scarcity, possible label noise/leakage and per-source rights gaps. See `REENTRANCYSTUDY_DATASET_AUDIT.md`. |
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
| ReentrancyStudy-Data | InPlusLab/ReentrancyStudy-Data, e3e089c4d119ac4de1398345c525f06dc4f2ef96 | Root repository has Apache-2.0. README defines true_positive=1 as manually verified true reentrancy, 0 as manually verified false reentrancy, and N/A as not successfully analysed by a tool. An inspected Solidity source sample has Etherscan verification metadata but no SPDX license header. | Potential primary candidate because label semantics are documented, but **not approved**: repository-level Apache-2.0 is not assumed to grant rights to every third-party contract; per-contract source licensing and sample provenance need review. |
| SCRUBD v6 | sujeetc/SCRUBD, V6.0 (2026-03-05) | README describes function-level labels and reports 746 crowdsourced RE function records (227 vulnerable, 519 non-vulnerable) plus a 242-sample synthesized RE set (151 vulnerable, 91 non-vulnerable). The repository root has no LICENSE file in the inspected tree. | Useful function-level robustness candidate, but **not approved** until redistribution/training terms and label-adjudication scope are clarified. Do not treat blank/unknown function labels as safe. |

### Audit conclusion

- The best label-quality lead is the 2026 DSN manually verified benchmark, but its repository has no license grant and its README/file-tree counts conflict with the published abstract. Do not import it yet.
- ReentrancyStudy-Data provides explicit manual-label semantics and a root Apache-2.0 license, but the sampled contract source has no SPDX declaration. The top-level license is not enough to approve third-party contract files.
- The MIT-licensed handcrafted repository can be assessed as a separate stress suite, but inspected Solidity files declare GPL-3.0. Keep its files and derivatives out of this repository until source-license obligations are reviewed.
- No candidate passed the full manifest gate. Keep license_verified=false and labels_verified=false until exact source artifacts and labels are individually audited.
