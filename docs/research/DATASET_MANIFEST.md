# Dataset Manifest

**Manifest version:** 0.5.0  
**Status:** no balanced, independently label-audited public dataset has been approved for model training or performance evaluation. Two positive-only software-package metadata feeds (Datadog and OpenSSF) are admitted solely for local SBOM analyst context. No model has been trained and no benchmark result is claimed.

| Dataset | Intended role | Version / release | License | SHA-256 | Labels verified? | Split manifest | Status / limitations |
|---|---|---|---|---|---|---|---|
| Datadog malicious-package manifests | Local npm/PyPI threat-intelligence context only; not training/evaluation | pinned commit `26c672619cdf8c05eb945b133278825a98bd2166` | Apache-2.0 for repository manifest metadata; original sample package files retain source licenses and are not acquired | Per-manifest SHA-256 computed at import and stored in local SOC DB; no archive acquired | Upstream states manually triaged; most were identified by GuardDog; `null` = malicious intent all versions, arrays = exact compromised versions | N/A — not a benchmark | Accepted for positive-only local analyst context (PR #81 merged; pinned upstream compatibility smoke passed). Absence is inconclusive; selection bias means no training/evaluation metrics. See `docs/security/MALICIOUS_PACKAGE_INTEL.md` and ADR-014. |
| OpenSSF Malicious Packages OSV reports | Local exact-version npm/PyPI and supported ecosystem SBOM threat-intelligence context only; not training/evaluation | pinned repository commit `b7738a9544e02a354cbd39309daf27e27903f38c`; dataset ID `openssf-malicious-packages-pinned-2026-12` | Apache-2.0 for pinned upstream repository metadata; package code/archives are not downloaded or executed | Curated JSONL SHA-256 `192ce6509f18611a34c5c8b9b7453ed91cc22f181be559a64e9847bbd2088916`; source-report hashes in generated sidecar manifest | Upstream MAL reports are not independently re-adjudicated; 36,452 reports admitted across 36,451 packages and 77,857 exact package-version observations; 362 withdrawn reports excluded; positive-only | N/A — not a benchmark | Admitted for local analyst context only (PR #83 merged; real pinned corpus, known report identities, withdrawn exclusion and local SOC SBOM API smoke passed). No validated benign examples; no classifier performance metrics. Registry provenance is not established by SBOM. See `docs/research/OPENSSF_MALICIOUS_PACKAGES_DATASET.md`. |
| DARPA OpTC | Candidate cross-layer endpoint/network attack-trace study; not yet admitted | Public DARPA OpTC data release; exact selected files/version not pinned | DARPA states the release is public domain; source packages/third-party artefacts are not involved | No selected file/archive SHA-256 yet | Red-team ground-truth PDF is published; event-level mapping and label semantics still require audit | Must group host/session/attack scenario and preserve the ground-truth mapping | Candidate only. Release describes roughly 1 TB compressed across a two-week instrumented exercise; five hundred of one thousand hosts were actually collected. Data is hosted externally, not suitable for CI or laptop download. Start with a separately approved bounded slice only after file inventory and checksums. [Source](https://github.com/FiveDirections/OpTC-data). |
| LANL Unified Host-and-Network 2017 | Candidate for real background ingestion and cross-layer identity-join coverage; not attack detection | Approx. 90 days collected in 2017; exact selected daily files not pinned | LANL states copyright/related rights waived to the extent possible under law; official download form requests intended-use information | Not acquired; no file SHA-256 | Host and network data are unlabelled; independent dataset catalogue records no known attacks | Preserve matched de-identified host identifiers; group by day/host; no train/test detection split until a valid target exists | Candidate only for parser, association coverage and normal-background stress testing. Not benign ground truth and cannot estimate attack-detection recall/FPR. Official host events are JSONL; NetFlow is CSV. [LANL source](https://csr.lanl.gov/data/2017/) · [independent catalogue](https://fkie-cad.github.io/COMIDDS/content/datasets/unified_host_and_network_dataset/). |
| ASE 2026 NPM malware benchmark | Candidate for package-level static analysis; not yet admitted to Chain2Wire training/evaluation | Guo et al., ASE '26; arXiv:2603.27549; Figshare DOI `10.6084/m9.figshare.31869370`; related replication GitHub repo reviewed 2026-12-12 | Article says benchmark is public; the replication source claims the Figshare archive is CC BY 4.0, but the Figshare file-level licence and package-level source rights have not been independently checked | No archive acquired; replication code records Figshare file ID `66774704` and MD5 `29fb1e5a43890c2ac05af1f6971af474`; SHA-256 absent | Paper: 6,420 malicious versions / 4,286 unique packages after 3-expert 2-of-3 adjudication; 7,288 latest-version popular packages cross-checked against OSV/Snyk are presumed rather than proven benign. Replication README reports 6,546 malware tarballs and 7,132 benign names — counts do not match the paper. Audited replication `ase.py` extracts every `zip_malware/*.tgz` entry and labels every resulting entry MALICIOUS; it copies `behavior_labels.csv` but does not apply that file as a filter when constructing malicious samples. The extra 126 tarballs are therefore not demonstrably covered by the paper's final expert adjudication | Group by package/family and near-duplicate code; chronological holdout; retain exact versions and original label provenance | Promising candidate, not admitted. Replication archive is reported as 4.8 GB; do not download full archive to laptop. Need reconcile release-vs-paper counts, file licence, tarball-to-version lineage and per-package third-party rights. Never install or execute samples. [Paper](https://arxiv.org/abs/2603.27549) · [Figshare](https://doi.org/10.6084/m9.figshare.31869370) · [Replication code/results](https://github.com/smhassanraza1/npm-malware-detection). |
| MalwareBench | Candidate package-malware classification/lineage study; no source archive admitted | Public README reports 20,792 packages incl. 6,659 malicious; exact release/commit not pinned | Full dataset is request-gated for ethical reasons; public sample metadata does not grant rights to underlying package contents | No full corpus or source-file hashes | README defines Neutral as “no discovered malware”; this is not proof of benignness and requires adjudication | Package/version/family/maintainer groups and chronological holdout required | Candidate only. The full dataset is available on reasonable request; no archive/source code was acquired. Confirm source- and file-level rights and obtain access approval before use. [Project](https://github.com/MalwareBench) · [Zenodo sample record](https://zenodo.org/records/10573494). |
| Malicious NPM Package Detection Dataset (Mendeley V2) | Candidate static JavaScript source analysis only; not yet admitted | Version 2, DOI `10.17632/6tc8wrp62g.2`, published 2026-09-06; listed ZIP 20.5 MB | Dataset record lists CC BY 4.0; per-package source-code rights/third-party notices still need examination | Not acquired; archive and extracted file SHA-256 absent | Landing-page description says labelled malicious and benign folders; NLM catalogue reports no associated publication; collection/adjudication and negative-label semantics not documented in record | Must identify npm package/version, repository/source lineage, duplicates and family before splitting | Candidate only. Small and apparently downloadable, but provenance, label production, class counts and source-level licensing must be audited from the archive before admission. Do not treat the CC BY dataset record as automatically relicensing every included source file. [Mendeley V2](https://data.mendeley.com/datasets/6tc8wrp62g/2) · [NLM catalogue](https://datasetcatalog.nlm.nih.gov/dataset?q=0003280518). |
| Backstabber's Knife Collection | Malicious package examples | TBD | TBD | TBD | No | TBD | Candidate only; safe static handling first. |
| Benign npm/PyPI package sample | Benign comparison | Acquisition snapshot TBD | TBD | TBD | No | TBD | Define sampling frame and time to avoid selection bias. |
| CGT eThor Reentrancy / SWC-107 | Label-noise audit only; not admitted for primary model training | pinned commit f8cd72cf7fbbfebc809c454667eee271706a4b2b | MIT applies to repository Python/SQL; contract files retain original per-file licenses | Not acquired | CGT paper reports 166 problematic/incorrect eThor classifications for this weakness category | fp_sol2 grouped source inventory only | Rejected as primary ground truth unless the affected labels are corrected and independently re-audited. CSV counts (702 rows / 596 groups) are not verified labels. |
| ReentrancyStudy-Data | Candidate for contract-level reentrancy classification | repository main; exact commit to pin after audit | Per-file source licensing not yet established | Not acquired | Repository advertises true_positive labels and manual review; exact negative semantics and source-to-label mapping unverified | Source fingerprint/address group split to be designed | Large corpus; do not download full source set to laptop. Not approved for training pending schema, label and license audit. |
| Ca' Foscari Handcrafted Reentrancy Corpus | Controlled mechanism/parser smoke tests only | upstream commit `9225b59c7c11b9a6c9b7743a3e921048bb2eb129`, `dataset/0_8` tree `d4a60e5df246cffcf1da02b1e56c1ca00d475939` | Mixed: 15 MIT / 110 GPL-3.0 in 125 Solidity 0.8 files; no source copied | Git blob IDs recorded in `HANDCRAFTED_REENTRANCY_CORPUS_AUDIT.md`; no SHA-256 archive acquired | No; filename-only 58/67 labels; MIT subset 8/7 | No | Candidate only; MIT subset too small and labels/independent scenario groups not verified. Full 0.8 header scan completed 2026-12-10; do not treat repo-root MIT as blanket source licence. See `HANDCRAFTED_REENTRANCY_CORPUS_AUDIT.md`. |
| SmartBugs Curated | Weakly supervised Solidity source-line localization | upstream commit 230e649123477eff332742a59a1c7cc6dc286cab (2024-06-16) | Apache-2.0 for repository metadata/scripts; contract files retain original per-file licenses | Not acquired | Upstream vulnerable-line annotations inspected; statement mapping has unit tests, full corpus not imported | Planned contract-source-hash group split | 143 vulnerable contracts; not balanced secure/vulnerable classification data; non-annotated nodes are weak negatives only. |
| SmartBugs Wild | Solidity corpus | TBD | TBD | TBD | No | TBD | Do not assume all entries are malicious or labelled. |
| DAppSCAN / Code4rena | Solidity benchmark | TBD | TBD | TBD | No | TBD | Verify redistribution and use permissions. |
| CIRA-CIC-DoHBrw-2020 | DoH traffic | 2020 release | TBD | TBD | No | TBD | Preserve original labels and capture semantics. |
| CESNET-QUIC22 | Payload-free QUIC flow-distribution observation only; not an attack corpus | CESNET DataZoo metadata points to Zenodo record 7963302 / article DOI 10.1016/j.dib.2023.108888; DataZoo XS is 10M flows; the related v3 record 10728760 describes 153M flows across four weeks | **Unresolved**: retrieved Zenodo 7963302 page shows a Rights/License heading but no populated value. DataZoo software BSD-3-Clause is separate and does not establish dataset rights. | Not acquired; no cache staged | APP service/application/background classes only; no maliciousness ground truth | Four explicit week periods; seeded 5,000-flow sample per week; chronological stream order checked | Full archive is 21 GB compressed / ~89 GB expanded and must not be downloaded to the laptop. `eval/run_cesnet_quic22_drift.py` requires a pre-existing XS cache, no-download preflight, and explicit rights-review acknowledgement; not executed in CI. |
| CVE Smart Contracts | Supplementary multi-taxonomy CVE-to-artifact/function-location exploration; not a primary Reentrancy corpus | Zenodo 10.5281/zenodo.22172881, release 2026-08-14; upstream repo commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6`; CVE snapshot 2026-07-24 | Repository-authored data CC BY 4.0; original software MIT; third-party source/CVE/explorer/bytecode/evidence excluded from these blanket grants and governed by source-specific terms | Not acquired; release archive 408.2 MB, publisher MD5 recorded in CVE_SMART_CONTRACTS_DATASET_AUDIT.md; no local SHA-256 | 491 selected catalogue records; one SWC-107 and one Iuliano 1A1 Reentrancy case; upstream states CVE claims are not independently verified | Must group shared source hashes, deployment/verified-source identities, projects and versions; group split not generated | Not admitted as primary Reentrancy. Per-file source rights remain unreviewed; one positive Reentrancy case cannot support independent train/validation/test or group-bootstrap evaluation. See CVE_SMART_CONTRACTS_DATASET_AUDIT.md. |
| Chain2Wire-Synthetic-Flow-Drift | Controlled distribution-shift mechanism smoke test only; not an attack corpus | Generator in eval/run_traffic_drift_experiment.py; seeded per run | Project-defined | SHA-256 recorded per result | Baseline/shift phase metadata only; no attack labels | Deterministic chronological order | Synthetic only; validates KSWIN wiring and reporting, not real-network detection rates or malicious-activity classification. |
| Chain2Wire-Bench | Controlled cross-layer scenarios | Internal version TBD | Project-defined | Per-artifact | Generated labels | Scenario-grouped | Synthetic fixtures; publish generator and scenario manifest. |

## Positive-only package threat-intelligence sources (not model datasets)

**Datadog Security Labs npm/PyPI manifests:** pinned at `26c672619cdf8c05eb945b133278825a98bd2166` and reviewed for local analyst context. The source defines `null` as malicious intent across versions and an array as exact compromised versions. The README says findings are manually triaged but most were identified by GuardDog; absence from the feed is inconclusive. Only JSON metadata is fetched; no encrypted ZIP, package source or install script is acquired or executed. The repository Apache-2.0 grant is not assumed to relicense original package contents. See ADR-014 and `docs/security/MALICIOUS_PACKAGE_INTEL.md`.

**OpenSSF Malicious Packages OSV reports:** pinned at `b7738a9544e02a354cbd39309daf27e27903f38c` and admitted through a reproducible parser that hashes active and withdrawn source reports, rejects duplicate-key/malformed/ambiguous reports, excludes withdrawn and range-only reports, and keeps only explicit affected versions. The latest verified corpus has 36,452 admitted reports, 36,451 packages and 77,857 package-version observations; 362 withdrawn reports were excluded. Labels preserve the meaning `reported_malicious_by_openssf`: an upstream report, not independently re-adjudicated ground truth. Matching is exact ecosystem/name/version and analyst-review only. A typical SBOM does not prove whether a package came from a public or private registry. No package archives, source code, install hooks or malware are downloaded or executed. See `docs/research/OPENSSF_MALICIOUS_PACKAGES_DATASET.md`.

Both sources are positive-only reference feeds. Neither contains a project-validated benign comparison class; they are not suitable as standalone training or evaluation sets and cannot establish precision, recall, F1, false-positive rate or ROC-AUC. Their absence is not proof of benignness.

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


## Parser integration sample: official Zeek trace-derived connection record

- Role: parser/normalization integration only; not a detection dataset or ML benchmark.
- Source: Zeek documentation logs/conn.rst, lines 204–205, sample output generated by processing the documentation's tmi1.pcap trace: https://github.com/zeek/zeek-docs/blob/master/logs/conn.rst#L204-L205
- Record used: timestamp 1591367999.430166; source 192.168.4.76:46378; destination 31.3.245.133:80; protocol tcp; service http; duration 0.25411510467529297; 77 origin bytes; 295 response bytes; connection state SF.
- Acquisition: only this small documentation record is transcribed in tests/test_real_telemetry_ingestion.py; no PCAP, source archive or dataset corpus was downloaded or included.
- Labels: none. It is not labelled benign/malicious for Chain2Wire and cannot support detection metrics.
- Rights: underlying trace redistribution rights have not been separately established. Keep the exact upstream attribution and do not redistribute the original PCAP or expand this sample into a dataset.
- Status: parser contract verification only; not admitted for model training, calibration, benchmark reporting or research performance claims.


## OCSF parser contract sample (not a detection dataset)

- Purpose: verify normalization of an OCSF Base Event envelope; not training or evaluation.
- Specification: current OCSF base_event.json requires base classification fields (class_uid, category_uid, activity_id), severity_id, time and metadata. The schema defines time as UTC epoch milliseconds. See https://github.com/ocsf/ocsf-schema/blob/main/events/base_event.json and https://github.com/ocsf/ocsf-docs/blob/main/overview/understanding-ocsf.md.
- Test: tests/test_real_telemetry_ingestion.py::test_ocsf_json_maps_common_security_event_fields exercises OCSF Authentication fields and nested actor/device/endpoints; test_explicit_ocsf_rejects_missing_required_base_attributes_per_row checks per-record rejection.
- Privacy: OCSF raw_data is explicitly excluded from attributes, including when nested under metadata; only normalized metadata and a source-record hash are retained.
- Labels: no benign/malicious labels are supplied by this mapping test; it is not a benchmark dataset.

## 12 December 2026 — cross-layer and package dataset candidate screen

The candidate screen is recorded in `research/datasets/CANDIDATE_DATASET_SCREEN_2026-12-12.md`. The following do not change the admission status above: no new data files were downloaded, no package code was run, no sample labels were promoted to ground truth, and no model was trained.

Key interpretation rules:
- OpTC has a published red-team ground-truth artefact, but its approximately terabyte-scale release must be sliced by immutable source file and hash; a sample is not admitted merely because the release is public domain.
- LANL Unified Host-and-Network provides de-identified matching host/network identities, but no known attacks and no labels. It may support parser, normal-background and join-coverage work only.
- MalwareBench's “neutral” means no malware was discovered, not independently proven safe. Full access is request-gated; source-level redistribution rights must be checked.
- Mendeley NPM V2 has a CC BY 4.0 dataset record, but the source files' licences, package lineage, class counts and label adjudication are still unknown. The dataset page alone does not clear it for classifier evaluation.

**Admission outcome:** none of these four candidates is admitted for M7/M2 training or detection-performance evaluation.
