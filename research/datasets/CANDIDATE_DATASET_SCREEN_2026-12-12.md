# Dataset candidate screen — 12 December 2026

**Purpose:** determine whether currently discoverable public data can support a real-data Chain2Wire research track without weakening the rights, label, safety, or zero-purchase gates.

**Result:** SmartBugs Curated was checked out transiently on an ephemeral GitHub-hosted runner at a pinned commit for a parser/localization preflight; source and derived graph working files were deleted at job end and only aggregate counts were retained. No dataset archive is retained in the repository or on the researcher's laptop. No public dataset is admitted for training or detection-performance evaluation, no package was installed or executed, and no labels were promoted to verified ground truth. PR #119/#121 provide bounded local npm static candidate analysis and an in-memory archive reader; these remain non-executing candidate generators.

## 1. DARPA Operationally Transparent Cyber (OpTC)

**Source:** [FiveDirections/OpTC-data](https://github.com/FiveDirections/OpTC-data). The public release README says DARPA released the files into the public domain, describes approximately one terabyte of compressed JSON-compatible telemetry from a two-week instrumented evaluation, and notes that data were collected from 500 rather than the 1,000 planned hosts. The environment ran benign traffic continuously while a red team injected malware. It includes endpoint eCAR records, Bro network sensor data, and an OpTC red-team ground-truth PDF; the `ecar-bro` folder supports pivots between endpoint and network records.

**Potential value:** the strongest current candidate for a bounded end-to-end cross-layer experiment. It offers both red-team ground truth and endpoint/network sources, which is much closer to the CrossHound research question than isolated package or flow corpora.

**Risks / unresolved gates:**
- The full source is approximately 1 TB compressed and hosted outside the repository. It is not suitable for CI, laptop download, or automatic bulk ingestion.
- The release describes research-prototype data and explicitly disclaims correctness/usefulness warranties; the separate `errata.md` must be audited.
- The ground-truth PDF must be mapped to stable event, endpoint, flow, time and scenario identities. A red-team narrative is not automatically row-level labels.
- Pin the exact release inventory and each selected file's size/SHA-256; record time-zone/clock semantics, missingness, duplicates and host coverage.
- Do not cherry-pick only easy attack events after seeing model outcomes. Define sampling and split policy before scoring.
- Public-domain status applies to the DARPA release; separately inspect notices and terms for any embedded third-party artefacts or tools.

**Decision:** high-priority candidate, not admitted. First acquire only a deliberately bounded, checksummed, ground-truth-linked slice after a full inventory confirms the slice is manageable and legally clear. If only the incomplete `short` partition is small, do not substitute it for the complete evaluation partition without documenting missing-data bias.

## 1A. Corrected version of DARPA OpTC (preferred source; not admitted)

**Source:** [Recherche Data Gouv Version 1.0, DOI 10.57745/UXCWOC](https://doi.org/10.57745/UXCWOC), published 28 January 2026; [official project page](https://correctedoptc.inria.fr/); associated ACSAC Workshops paper [10.1109/ACSACW69556.2025.00064](https://doi.org/10.1109/ACSACW69556.2025.00064).

The INRIA/DGA/AMIAD authors describe correcting identifier mismatches and providing network- and host-level labels. The Data Gouv record lists ten daily TAR archives plus a README; the smallest listed archive is 12.5 GB and some days exceed 100 GB. Its dataset rights field is **Custom Dataset Terms**, not a generic CC licence. File access being publicly listed does not replace review of those terms. No archive was acquired and no terms were accepted.

**Label lineage / limitations:** the authors' presentation describes network labels built from C2/compromised-client context, Zeek filtering and manual verification; it also labels some undocumented clients based on similar C2 patterns despite missing eCAR records. Host labels are built from malware-agent PIDs and process-tree propagation, where descendant activity inherits the malicious label. These are traceable research labels, but not independent per-event human adjudication. Their future-work slide recommends at least three classes (malicious, related-to-malicious, benign), so Chain2Wire must preserve unknown and related-to-malicious states rather than forcing a binary label.

The presentation reports three correction passes; the erroneous-event share fell from 4.22% to 1.60%, while 28.24% of processes still had errors after the third pass. These are author-reported figures, not Chain2Wire results or proof the release is error-free. It also compares three IDS on three critical clients under different label sets, showing sensitivity to label choice; that selected experiment is not a general-purpose detector benchmark.

**Decision:** preferred over the original DARPA archive for a new OpTC pilot, but not admitted. The precise file/member inventory, correction-script provenance, Custom Dataset Terms, host-count/time-window discrepancies and independently reviewable label mapping remain unresolved. The current Chain2Wire profiler accepts JSONL/NDJSON, not TAR; no corrected-release profiling is claimed. See [the detailed admission gate](../../docs/research/CORRECTED_OPTC_DATASET_GATE_2026-12-14.md).

## 2. LANL Unified Host-and-Network Dataset (2017)

**Source:** [official LANL dataset page](https://csr.lanl.gov/data/2017/) and [COMIDDS dataset catalogue](https://fkie-cad.github.io/COMIDDS/content/datasets/unified_host_and_network_dataset/).

**Verified description:** approximately 90 days of LANL production-network data. Host events are Windows event JSONL, including authentication and process activity; network events are NetFlow CSV. De-identified device identities match across host and network data. LANL states that it waived copyright and related rights to the extent possible under law. The download page asks users to provide an email address and intended-use description. The independent catalogue describes both host and network datasets as unlabelled, no attack categories, and no known attacks in the period.

**Potential value:** test real-world schema handling, host identity joins, network/host temporal coverage, parser failures and orphan-event rates. Exact device identity matching is stronger than endpoint names inferred from unstructured text, but the dataset does not provide a ground-truth causal edge for every host-flow pair.

**Risks / unresolved gates:**
- No malicious events or incident labels are present; absence of known attacks does not certify every event as benign.
- Matching device IDs do not prove that an individual process caused a particular network flow.
- The official access form requires an intended-use statement; no form was submitted on the researcher's behalf.
- Download links can be unavailable. Verify exact selected daily file inventory and checksums before any acquisition.
- Preserve de-identification; do not attempt re-identification or enrich user/device identities externally.

**Decision:** candidate for ingestion and unlabelled correlation-coverage analysis only. It cannot validate attack recall, detection precision, false-positive rate or attack-path truth. No data acquired.

## 3. MalwareBench — package malware benchmark

**Source:** [MalwareBench project](https://github.com/MalwareBench); [Zenodo sample record](https://zenodo.org/records/10573494).

**Verified description:** the public project README describes 20,792 npm/PyPI packages, including 6,659 labelled malware. It defines the other label as “Neutral” packages with no discovered malware. It says full data access is provided on reasonable request because real-world malware may contain sensitive content. A small metadata sample is published on Zenodo.

**Potential value:** a potentially useful package-level corpus with both labelled groups and family/version metadata.

**Risks / unresolved gates:**
- “No discovered malware” is not equivalent to independently proven benign; false-negative contamination is possible.
- The full dataset is access-gated. The public Zenodo sample is metadata, not a licence for all package source/archive contents.
- Source code and packages have third-party licensing and safety risks; static inspection only unless an independently approved sandbox boundary is built.
- Confirm the exact upstream version/commit, label adjudication, ecosystem breakdown, family/maintainer grouping and acquisition/redistribution terms.

**Decision:** candidate only. Request/obtain author-approved access and exact terms before considering import. Do not bypass the request gate, scrape mirrors, or execute packages.

## 4. Malicious NPM Package Detection Dataset — Mendeley V2

**Source:** [Mendeley Data V2, DOI 10.17632/6tc8wrp62g.2](https://data.mendeley.com/datasets/6tc8wrp62g/2); [NLM Dataset Catalog record](https://datasetcatalog.nlm.nih.gov/dataset?q=0003280518).

**Verified description:** Version 2 was published 6 September 2026; the record lists a 20.5 MB `MaliciousNPM.zip`, describes extracted JavaScript source files in malicious/benign labelled folders, and records CC BY 4.0. The NLM catalogue reports no associated publication.

**Potential value:** small enough for a bounded static-source experiment in an isolated research runner, after content-level audit.

**Risks / unresolved gates:**
- The metadata page does not identify the package names/versions, source URLs, collection snapshot, labeler/adjudication rules, class counts or duplicate/family construction.
- “Benign” semantics are not documented at the record level; do not assume absence of an advisory proves safety.
- The dataset-level CC BY 4.0 record does not automatically relicense third-party JavaScript source files contained in the archive. Inspect per-file notices and package source licences.
- Acquire the exact V2 archive only after a full file inventory can be recorded; compute archive and extracted-file SHA-256, then reconcile every label to a package/version/source identity.
- The description mentions phishing URL identification; ensure there is no out-of-scope sensitive data, URL credentials or unsafe payload. Treat source as untrusted text and never run install scripts.

**Decision:** promising small candidate, not admitted. It becomes eligible only after content-level label, identity, rights and duplicate audits. No archive was acquired and no hash is available yet.

## 5. DIVE multi-label smart-contract vulnerability dataset

**Primary source:** [Alsunaidi et al., *DIVE: A Multi-Label Smart Contract Vulnerability Dataset*, Scientific Data 13, Article 664 (12 March 2026)](https://doi.org/10.1038/s41597-026-07025-5); [Zenodo dataset DOI 10.5281/zenodo.18519253](https://doi.org/10.5281/zenodo.18519253).

**Paper-reported scope:** 32,766 SC addresses were initially queried; 23,228 had complete returns from all three Etherscan APIs; 22,330 were analysed by at least one security tool and included in the final dataset. These verified Ethereum contracts span 2016–2024 and Solidity compiler v0.4.x–v0.8.x. The article describes 221 pre-deployment and 176 post-deployment features, plus raw source/bytecode/opcode and deployment/on-chain representations. The eight DASP-aligned multi-label classes are exactly Reentrancy, Access control, Arithmetic issues, Unchecked low-level calls, DoS, Bad randomness, Front running and Time manipulation. The two DASP categories Short address attack and Unknown unknowns are excluded. There is no separate Safe label or audited-benign class in the published eight-label schema; a zero means no tool finding, not proof of safety.

**Label construction:** six tools (MAIAN, Mythril, Semgrep, Slither, Solhint and VeriSmart) are combined using Power-based voting, followed by source-evidence post-hoc filtering. The article says individual tool outputs each have eight binary columns (1=flagged, 0=no finding), and the final labels are the aggregated/filtered eight-category output. It reports post-hoc corrections of false positives in some categories (0.7% for Access control and Arithmetic, 14.3% for DoS, 24.9% for Time manipulation). The paper explicitly says no large-scale manual audit or external ground-truth validation was conducted and provides no formal empirical precision/recall estimates. Treat these as systematic, high-confidence tool-derived annotations—not human-adjudicated ground truth. Do not use absent positives as a verified-safe label.



**Zenodo record metadata verified — workflow run `49001244338` (record ID 18519253):** the public API returned DOI `10.5281/zenodo.18519253`, title `DIVE: A Multi-Label Smart Contract Vulnerability Dataset`, record publication date `2026-02-07`, no explicit `version` or `conceptdoi` field, and dataset-level licence identifier `cc-by-4.0`. The record exposes five files, total `1,157,339,921` bytes:

| Record file | Publisher size (bytes) | Publisher MD5 |
|---|---:|---|
| `DIVE_Labels.zip` | 253,939 | `ace7aaebd19e040ca78f578fb5ecc6cf` |
| `DIVE_Preprocessed_Data.zip` | 16,330,057 | `03af6da3e7427ca2f780f6e9b4d10c0e` |
| `DIVE_Raw_Data.zip` | 546,748,517 | `23b9557e9de3fb6ce3e636a097c64bfd` |
| `EDA_and_Profiling_Reports.zip` | 593,961,997 | `de4e30d8f219599a8030c558afa9dc2b` |
| `Feature list.xlsx` | 45,411 | `7938743c46ef4301d3f6cb38cfd21b37` |

The record-level CC BY 4.0 metadata is verified, not a blanket grant over third-party contract source files or the separate CC BY-NC 4.0 DIVE framework. Publisher checksums are MD5; the two selected archives have since been checked against those values and independently SHA-256 hashed. The two candidate feature/label archives total **16,583,996 bytes** (~15.81 MiB); the raw source and profiling archives (over 1.1 GB combined) remain deliberately excluded.

**Observed bounded archive/schema preflight — main run `49002085450`, artifact `16628214304` (3,443 bytes; 14-day retention):** only the preprocessed and label archives were downloaded to runner memory, verified against publisher MD5 and independently SHA-256 hashed. The raw (546.7 MB) and profiling (594.0 MB) archives were not downloaded. No archive rows or raw contract IDs were retained in the artifact.

| Selected archive | Verified SHA-256 | Observed contents |
|---|---|---|
| `DIVE_Labels.zip` | `fba327761d8aec2b75c19acf97211f85a83e48fa900304ca942a8a7ed863baaf` | Consensus-label CSV: 22,330 rows, 22,330 unique IDs, 9 columns. Analyzer-output CSV: 26,071 rows, 22,330 unique IDs, 3,741 repeated-ID rows, 49 columns. |
| `DIVE_Preprocessed_Data.zip` | `2b8891c25d79f2a6b92a8cc458637302e2936f7534bc130524672dca91720df8` | Two nested feature CSVs: 22,330 rows and 22,330 unique IDs each, with 177 and 222 columns respectively. |

Consensus-label positive counts (denominator 22,330 contracts): Access Control 16,723 (74.89%); Arithmetic 9,542 (42.73%); Bad Randomness 634 (2.84%); DoS 3,781 (16.93%); Front Running 606 (2.71%); Reentrancy 11,400 (51.05%); Time manipulation 6,322 (28.31%); Unchecked Return Values 5,911 (26.47%). These are counts of dataset positive annotations, not validated vulnerability incidence.

**Join and leakage status:** each table's identifier column is present with no blank identifiers. Equal 22,330 unique-ID counts do not prove the sets are identical. The follow-up hashed set-intersection check is PR #133 and remains pending; until it passes, do not join feature and label rows. Even with exact ID joins, the paper's 3,455 repeated normalized opcode skeletons (15.47%) require group-disjoint evaluation. Exact feature-vector groups are a useful diagnostic, but do not claim they fully resolve source, proxy, clone or opcode-family leakage.

**Verified feature-to-label join — main run `49002597741` on commit `2ebe85af82d6b481c48fccb9adfd86b3dd476c1e`:** the preflight computed SHA-256 digests of contract identifiers in memory and compared the sets. The 9-column consensus-label CSV (table 2, 22,330 IDs) has an exact set match with both feature CSVs (table 3, 177 columns; table 4, 222 columns): **22,330 shared IDs for each pair, 100% label and feature coverage, Jaccard 1.0, `identifier_sets_equal=true`**. This verifies the join keys for the supplied feature/label tables. The raw IDs and their SHA-256 digests were not retained; report artifact is aggregate only. The separate tool-level analyzer table remains 26,071 rows with 3,741 duplicate-ID rows and must be aggregated/deduplicated by contract before any model use.

**Remaining admissibility gates:** DIVE's paper reports 3,455/22,330 contracts (15.47%) with repeated normalized opcode skeletons, largest duplicate family 241. The current preflight has not yet computed exact feature-vector duplicate groups or verified source/proxy/clone/repository lineage. It also has not established temporal split semantics for the exposed `timeStamp` field. The labels remain tool-consensus labels; zeros mean no positive label under this six-tool/post-filter process, not verified safe. A one-to-one feature-label join is necessary, not sufficient, for an unbiased experiment.

**Interpretation:** these runs establish archive integrity, file schema and aggregate label distributions. They do not establish human-adjudicated ground truth, safe negatives, independent source rights, a valid train/test split, trained models or detection performance. Dataset-level CC BY 4.0 metadata does not relicense the separate CC BY-NC 4.0 DIVE framework or automatically resolve third-party source licences.

**Leakage and sampling hazards:** 3,455 of 22,330 contracts (15.47%) share a normalized opcode skeleton with at least one other contract; the largest duplicate family has 241 contracts. The article warns that opcode-only models can overfit these repeated templates. Access-control and reentrancy labels are more prevalent than bad-randomness and front-running labels; categories also co-occur. A random row split is unacceptable. Group exact and normalized source hashes, opcode-skeleton families, address/proxy/clone lineages, and duplicate source templates before any split. Use deployment-time holdout and report per-class and macro/micro metrics with confidence intervals and explicit unknown/missing-label handling.

**Project fit:** DIVE is the strongest identified candidate for a focused Solidity/static-code benchmark because its representations include source, bytecode and opcode features, and the current Tree-sitter extractor advertises Solidity support. However, the newly merged `POST /analyze/package` route and draft npm-archive route are JS/TS-specific; no DIVE ingestion/label adapter currently exists. DIVE cannot evaluate Chain2Wire's end-to-end host/network provenance, runtime detection or Investigator/Challenger/Judge claims.

**Outstanding admission gates:**
- Retrieve the Zenodo record's exact metadata, file inventory, sizes and checksums; the record could not be independently read from this execution environment, and no archive bytes were acquired.
- Verify the dataset CC BY 4.0 declaration at record/file level and inspect source provenance/license metadata for the included contracts before any redistribution or code mirroring.
- Map each contract address, source artifact, bytecode/opcode, analyzer-version outputs and final post-hoc labels; preserve six tool-specific outputs separately from the aggregated DIVE labels.
- Recompute exact source and normalized opcode duplicate groups; audit proxy/clone relationships and any repeated contracts across versions.
- Pre-register group-disjoint and chronological splits, including compiler-version shifts. Prevent contract-family and near-duplicate leakage.
- Document label imbalance and multi-label co-occurrence. Do not convert “no tool finding” into proof of safety.

**Decision:** high-priority candidate for the smart-contract code track, not admitted. No archive, source files or labels were acquired; no Chain2Wire DIVE metrics exist. [Dataset article](https://doi.org/10.1038/s41597-026-07025-5) · [Zenodo record](https://doi.org/10.5281/zenodo.18519253).

## 6. ASE 2026 NPM malware benchmark

**Primary source:** [Guo et al., *How Effective Are NPM Malicious Package Detectors? A Large-Scale Empirical Study* (ASE 2026)](https://arxiv.org/abs/2603.27549), [Figshare dataset DOI 10.6084/m9.figshare.31869370](https://doi.org/10.6084/m9.figshare.31869370). The related [open replication](https://github.com/smhassanraza1/npm-malware-detection) was inspected for reproducibility and its ingestion code.

**Paper-reported construction:** the authors combine five source datasets (BKC, DONAPI, DataDog, MalOSS and Maltracker) with versions recovered from OSV/Snyk advisory names. They deduplicate 9,551 candidate malicious versions, remove duplicates and placeholder releases, and have three security PhDs independently review 7,787 remaining candidates at sensitive code locations; a malicious label requires at least two experts to agree. They report 97.4% three-way consensus, average pairwise Cohen's κ of 0.78, and a final 6,420 malicious versions across 4,286 packages. Their benign comparison comprises 7,288 latest versions of popular registry packages, checked against OSV and Snyk for known malicious reports. This is a carefully audited benchmark, but "no known advisory" still does not prove benignness.

**Replication evidence and a blocking discrepancy:** its README describes a 4.8 GB archive containing 6,546 readable malicious tarballs and 7,132 benign package names, not the paper's 6,420 malicious versions and 7,288 benign packages. Its ingestion code points to Figshare file ID `66774704` and records an MD5 for the archive; the README/code comment claims CC BY 4.0 for the replication dataset, but the current review did not independently verify the Figshare file-level rights or source-code rights of every included package. Do not treat the replication archive counts as interchangeable with the paper's adjudicated labels. The exact reason for the differing counts, version coverage, and negative-set construction must be established from the release manifests before any sample is used as ground truth.

**Independent warning about benchmark shortcuts:** the replication project reports that a conventional LightGBM run achieved PR-AUC 0.999 on its random benchmark split, yet flagged 16.6% of 5,000 fresh uploads at a threshold tuned for 1% false alarms on benchmark validation. It traces this to README presence being an unintended shortcut: 99.8% of its benign benchmark samples had a README compared with 85% of the fresh uploads. Those are the replication authors' reported measurements, not Chain2Wire results. They motivate ablations that remove package metadata, grouped/family splits and tests on fresh presumed-benign uploads.

**Potential value:** this is currently the strongest public candidate for a package-level static experiment that could connect to Chain2Wire's new multi-file parser route. Its expert-reviewed malicious labels and source localization are useful, and the related replication provides practical archive-reading and split methodology.

**Outstanding admission gates:**
- Obtain the Figshare article/file metadata and verify actual archive/file licence, access terms and exact archive bytes; don't infer source-code reuse rights from the research article or repository licence.
- Reconcile 6,420 vs 6,546 malware counts and 7,288 vs 7,132 benign counts; preserve paper-adjudicated labels separately from any additional tarballs.
- Map every archive member to a package name/version, original source dataset/advisory, publication date, SHA-256 and final adjudication status; reject unmatched or label-ambiguous tarballs.
- Distinguish popular "no known OSV/Snyk report" negatives from verified benign. The package-level source files retain their own licences.
- Use package-family/near-duplicate groups and chronological holdouts. Avoid random package-version splits that leak attack campaigns.
- Keep all archives as untrusted data: no npm install, no scripts, no runtime, and no dynamic execution.

**Decision:** high-priority candidate, not admitted. The current 4.8 GB release is too large for a direct laptop workflow. Start with a rights-verified, file-inventory/manifest-only preflight and a bounded subset selected before evaluating any model. No archive was downloaded and no Chain2Wire performance metric exists.

## 7. Evaluation design lessons from 2026 literature

- [Metadata Compressibility and Evaluation Bias in Malicious Package Detection for NPM and PyPI](https://www.mdpi.com/2624-800X/6/5/160) distinguishes presumed-benign samples from verified benign packages and uses package/maintainer/name-similarity grouping plus temporal evaluation.
- [Version context and control construction in machine learning detection of malicious package updates across npm and PyPI](https://www.nature.com/articles/s41598-026-71750-5) illustrates pairing a reported-malicious package version with its immediate predecessor as a candidate control and using package-grouped and temporal splits.

These are design references, not a substitute for source-data audit. A previous version can still be compromised or suspicious, and no-advisory is still not synonymous with verified benign.

## 8. Recommended next data sequence

1. **DIVE smart-contract dataset:** verify Zenodo file inventory, data license, source-level rights and labels; precompute opcode/source/proxy family groups, then run a bounded Solidity-only preflight. Keep it scoped to the smart-contract code sub-track.
2. **ASE 2026 NPM benchmark:** resolve release-vs-paper count differences and rights first; perform an inventory-only preflight, then acquire only a bounded, checksummed sample. Keep the paper-adjudicated labels distinct from additional archive entries.
3. **OpTC:** inspect the exact manifest and errata; identify a modest set of full-fidelity attack and benign files with event/flow ground-truth mapping; hash before parser ingestion. Do not mirror the 1 TB release.
4. **LANL:** only request access if normal background and identity-join coverage will materially improve the experiment. Use it for parser/coverage stress, not attack evaluation.
5. **MalwareBench:** author-approved access could provide a stronger package candidate. Record the neutral label as “no malware discovered” and conduct independent negative review.
6. **Mendeley V2:** if it remains directly accessible, audit the archive and package/version lineage before use; reject labels that cannot be traced to the source artefact.

## 9. Acceptance checklist (all mandatory)

- [ ] exact source URI, release/version/commit and acquisition time
- [ ] declared licence and per-source/per-file rights; redistribution separately recorded
- [ ] archive and selected-file byte sizes plus SHA-256
- [ ] original label vocabulary, annotator/source, adjudication and unknown semantics
- [ ] package/host/session/incident identity and duplicate/family groups
- [ ] pre-registered train/validation/test and chronological holdout manifest
- [ ] parser/extractor version, exclusions, malformed records, missingness and resource ceiling
- [ ] privacy/sensitive data screen; no secrets, PII or re-identification
- [ ] static-only package handling; no install, execution or network callbacks
- [ ] evidence artifact and raw held-out predictions linked to a pinned project commit
- [ ] no fees, paid compute, billing enablement or laptop data dump

Until each applicable item is complete, keep the source as an unevaluated candidate.

## 10. SmartBugs Curated — source-line localization only

**Primary source:** [SmartBugs Curated repository](https://github.com/smartbugs/smartbugs-curated) and its [README](https://github.com/smartbugs/smartbugs-curated/blob/main/README.md). The SmartBugs project describes SB Curated as 143 vulnerable Solidity contracts; the pinned importer source is commit `230e649123477eff332742a59a1c7cc6dc286cab`. Its `vulnerabilities.json` provides per-contract vulnerability categories and annotated source-line locations. The upstream README says the contracts were collected from public websites/Etherscan and retain their original licences; the repository-level licence applies to the accompanying non-contract files, not automatically to the contract sources.

**Existing Chain2Wire path:** `eval/import_smartbugs_curated.py` parses local Solidity source with the existing Tree-sitter graph extractor, maps annotated vulnerable lines to the narrowest syntax statement/declaration node, emits graph JSONL and a manifest, hashes exact source bytes and records SPDX declarations. It deliberately leaves every per-file licence status `UNREVIEWED` and `license_verified=false`.

**Label semantics and limitations:**
- Positive node labels mean the upstream annotation points to that source line. They are weak localization targets, not complete vulnerability spans or independent exploitability proof.
- Unannotated syntax nodes are weak localization negatives only. They are not independently reviewed safe code.
- The upstream corpus contains vulnerable examples rather than a balanced secure/vulnerable contract population. It cannot support contract-level safe/malicious classification, false-positive-rate estimates over benign contracts, or generic vulnerability-detection performance.
- The importer currently groups byte-identical source files by exact SHA-256. That protects against exact duplicate leakage, but it does not establish source-family, template, clone, proxy, or repository lineage separation. Do not treat its deterministic 70/15/15 split as a fully leakage-safe research split.
- Per-file SPDX declarations are evidence to review, not legal approval; absence of SPDX is not permission to reuse. Do not redistribute source, source-derived excerpts or graph artifacts without reviewing each source's original licence and attribution.

**Observed preflight:** GitHub Actions runs `49000179509` (main `f447dff`) and `49000432978` (main `b4e5036`) both completed successfully and reproduced identical aggregate results against exact upstream commit `230e649123477eff332742a59a1c7cc6dc286cab`. It imported all 143 manifest contracts, skipped 0, and built 100/21/22 train/validation/test contract groups. It counted 72,028 syntax nodes (train 43,287; validation 15,030; test 13,711) and 212 annotated positive nodes (140/37/35 by split). All 143 source files had no SPDX declaration; `source_license_review.status=UNREVIEWED` and `license_verified=false`. Category counts: access_control 18; arithmetic 15; bad_randomness 8; denial_of_service 6; front_running 4; other 3; reentrancy 31; short_addresses 1; time_manipulation 5; unchecked_low_level_calls 52. Upstream metadata SHA-256: `2a7c119406b1c56df6087fbfb041f5d3aacbb07a82ee350e2220b51f429646bc`. Aggregate-only artifacts: ID `16627307651` (1,218 bytes; ZIP SHA-256 `6b7c7b4577993596e6794420cf49738af7a3e057c245ea318721c6a3a76a8f5b`) and ID `16626924776` (1,218 bytes; ZIP SHA-256 `fdb8e3d522e48f8725abf4e7bde0bcfa2fac1c0897c7d85fd01948667b4daea9`); each retained for 14 days.

**Decision:** retain as parser-coverage and weak vulnerable-line-localization input only. This run is not model training, held-out detection evaluation, safe-negative evidence, or proof that labels are complete. The split groups only exact source SHA; it does not prevent clone/template/proxy/repository-family leakage. All 143 source files lacked SPDX declarations and their original licences remain unreviewed; the upstream repository licence does not grant rights to these contract files. No source archive or graph JSONL was retained; the artifact contains aggregate counts only. No SmartBugs-trained model or detection metric is claimed.

**References:** [SmartBugs curated dataset documentation](https://github.com/smartbugs/smartbugs/blob/master/doc/datasets.md) · [SB Curated README and source-licence notice](https://github.com/smartbugs/smartbugs-curated/blob/main/README.md) · [annotated vulnerabilities manifest](https://github.com/smartbugs/smartbugs-curated/blob/main/vulnerabilities.json).

## DIVE opcode-family and chronological split audit — 12 December 2026

**Pinned inputs:** Zenodo record `18519253`, DOI `10.5281/zenodo.18519253`, dataset-level CC BY 4.0. Only `DIVE_Preprocessed_Data.zip` (SHA-256 `2b8891c25d79f2a6b92a8cc458637302e2936f7534bc130524672dca91720df8`) and `DIVE_Labels.zip` (SHA-256 `fba327761d8aec2b75c19acf97211f85a83e48fa900304ca942a8a7ed863baaf`) were downloaded to ephemeral runner memory. Publisher MD5 values and ZIP CRC checks passed. Raw source and the 594 MB EDA/profiling archive were not downloaded. No rows, IDs, vectors, source or model artefacts were retained.

**Audit execution:** main workflow run `49003497954` on commit `b6e13a189e86c69130174b57ca13508102df080a`. It revalidated the exact 22,330-ID join across the consensus labels and both lifecycle tables; all selected opcode metric cells were nonblank/finite under the audit checks; all 22,330 `timeStamp` values parsed to deployment years 2016–2024 with zero timestamp parse errors.

**Opcode-metric family proxy:**

| View | Opcode-derived metrics | Distinct exact feature vectors | Repeated-vector groups | Contracts in repeated groups | Largest vector group |
|---|---:|---:|---:|---:|---:|
| Pre-deployment | 168 | 22,328 | 2 | 4 | 2 |
| Post-deployment | 158 | 19,516 | 725 | 3,539 | 241 |
| Union across both views | — | 19,516 families | 725 multi-contract families | 3,539 | 241 |

A total of 208 union families span more than one deployment year. The grouping key is SHA-256 of a canonicalized full opcode-derived feature vector; connected components are merged across the pre- and post-deployment views. Identical vectors are kept in one family, and every family is assigned to the split containing its **latest** deployment year. This is deliberately conservative: different opcode sequences can share the same count/distribution vector and be over-merged. Conversely, the metric proxy does not discover source-code clones, proxies, repository lineage or visually similar source. The paper's independent normalized-opcode-skeleton result is 3,455/22,330 contracts (15.47%), largest family 241; our 3,539 repeated-vector contracts are similar in scale but are not a reproduction of that exact sequence-level analysis.

**Deployment year distribution from the pre-deployment `timeStamp` column:**

| Year | Contracts |
|---:|---:|
| 2016 | 16 |
| 2017 | 1,094 |
| 2018 | 5,909 |
| 2019 | 1,817 |
| 2020 | 11 |
| 2021 | 1,103 |
| 2022 | 1,014 |
| 2023 | 7,166 |
| 2024 | 4,200 |
| **Total** | **22,330** |

**Split freeze before modelling:** assign each entire family using its latest deployment year; train through 2020, validate 2021–2023, and keep 2024 as the untouched test period.

| Split | Deployment cutoff | Contracts after family assignment | Independent opcode families |
|---|---|---:|---:|
| Train | Latest family year ≤ 2020 | 8,480 | 6,200 |
| Validation | 2021–2023 | 9,634 | 9,120 |
| Test | 2024 only | 4,216 | 4,196 |

Positive-family support by DIVE consensus label (same order as the label table):

| Label | Train | Validation | Test |
|---|---:|---:|---:|
| Reentrancy | 3,089 | 5,201 | 1,904 |
| Access Control | 5,085 | 6,734 | 2,842 |
| Arithmetic | 2,021 | 5,294 | 1,681 |
| Unchecked Return Values | 983 | 3,526 | 937 |
| DoS | 1,773 | 1,261 | 268 |
| Bad Randomness | 349 | 143 | 111 |
| Front Running | 498 | 9 | 11 |
| Time manipulation | 2,012 | 2,383 | 1,705 |

Every label has at least two positive families in each split, but Front Running has only 9 validation and 11 test positive families, so its uncertainty will be high and should be reported separately. The split is a reproducible weak-label study design, not a safe/unsafe-ground-truth split.

**Status and claim boundary:** schema, ID joins and a conservative metric-family/time split are now verified. This permits an exploratory tabular baseline whose target is agreement with DIVE's six-tool/filtered labels. It does **not** admit claims of true vulnerability-detection accuracy, because labels are not human-adjudicated and zero labels are not verified-safe. Do not describe this tabular study as evaluation of Chain2Wire's host/network correlation hypothesis or as validation of the graph neural network. No model has yet been trained and no predictive metric exists.

### Split interpretation clarification

The split assigns each **entire family** according to its latest member deployment year: train if latest year ≤2020, validation if latest year is 2021–2023, and test if latest year ≥2024. Therefore, an earlier-deployed member of a family containing a later deployment is moved with that family into validation/test. This is a family-disjoint temporal grouping, not a strict row-wise holdout where every test member itself must have a 2024 timestamp. The baseline report records the actual member-year histogram for each assigned split; include it in result tables and avoid describing the test rows as exclusively deployed in 2024.


## Current code baseline reconciliation — 14 December 2026

The candidate and admission decisions above remain unchanged after application main advanced to a6cdf5621ab0c26fd0e0b7c781a6dd96d28b2e78. PRs #146, #155, #158 and #159 improve runtime isolation, database access boundaries, DEMO reset controls and in-cluster recovery; they do not supply independent dataset labels or benchmark predictions. No public corpus was added to Git, no arbitrary package was installed/executed and no public-data model was trained as part of these merges. Dataset admission still requires exact file hashes, rights, label lineage, leakage-safe groups, frozen split manifests and reproducible held-out predictions.


## DIVE label and licensing clarification — 14 December 2026

The 2026 Scientific Data paper says DIVE labels are aggregated with a Power-based voting method followed by post-hoc validation; it also provides labels from individual tools. This is stronger provenance than an unreviewed single-tool flag, but it remains tool-derived labeling rather than independent exploit-confirmed ground truth. The dataset paper recommends label validation when applying alternative aggregation strategies. Preserve the original per-tool outputs, aggregated labels and post-hoc changes separately. A model evaluated on these labels measures agreement with the DIVE labeling procedure, not verified vulnerability detection.

Keep licence scopes separate: the **dataset** is released under CC BY 4.0; the **DIVE framework code** is CC BY-NC 4.0; the **Scientific Data article** has its own CC BY-NC-ND 4.0 publication licence. Do not infer the framework or article licence from the dataset licence. Sources: [DIVE data paper](https://www.nature.com/articles/s41597-026-07025-5) and [DIVE framework repository](https://github.com/DIVE4Data/DIVE).

## OpTC release metadata and errata screen

The official OpTC metadata screen and pilot gate are now documented in [OPTC_FEASIBILITY_GATE_2026-12-14.md](../../docs/research/OPTC_FEASIBILITY_GATE_2026-12-14.md). The key candidate bridge is `ecar-bro.bro-id`; `short` folders are incomplete; official errata flag duplicate process objects, missing module-load hashes, FLOW-OPEN acuity values outside the expected range, and inconsistent file-path forms. Its ground-truth PDF has not yet been mapped to event IDs, so no OpTC labels or metrics are admitted.



## DIVE label and licence provenance clarification — 14 December 2026

The DIVE paper describes labels aggregated using a Power-based multi-tool voting procedure followed by post-hoc validation, while retaining individual tool labels. This is traceable weak supervision, not independently adjudicated exploit ground truth. Preserve the per-tool matrix, aggregate label and post-hoc correction state separately. A model trained and tested on these labels measures agreement with the published label-generation process; it must not be reported as verified vulnerability-detection accuracy.

Licence scopes are distinct: the **dataset** is CC BY 4.0; the **DIVE framework code** is CC BY-NC 4.0; the **Scientific Data article** has a separate CC BY-NC-ND 4.0 licence. Do not infer software or article redistribution rights from the dataset licence. See the [DIVE paper](https://www.nature.com/articles/s41597-026-07025-5) and [framework repository](https://github.com/DIVE4Data/DIVE).


## Corrected OpTC source correction and label-sensitivity decision — 14 December 2026

The corrected Version 1.0 release is the preferred candidate, but its custom terms, archive scale and researcher-derived label lineage keep it outside the admitted benchmark list. Preserve the original DARPA archive only as upstream lineage and a correction-comparison reference. See [corrected OpTC gate](../../docs/research/CORRECTED_OPTC_DATASET_GATE_2026-12-14.md) and the [associated workshop publication](https://doi.org/10.1109/ACSACW69556.2025.00064).