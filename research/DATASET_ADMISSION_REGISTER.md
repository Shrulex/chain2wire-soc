# Dataset Admission Register and Evaluation Sourcing Plan

**Review date:** 2026-12-10  
**Decision:** no external dataset is admitted. No public dataset archive, contract source corpus, package sample, traffic capture, or external model checkpoint has been acquired for this study. This is a sourcing and admission record, not approval to train.

## 1. Separate the evaluation tasks

| Task | Evidence required | What a valid result can support |
|---|---|---|
| Cross-layer provenance correlation | Oracle-labelled links from source/PR/commit through build/container/runtime/flow/alert/verifier | Link precision/recall, false causal links and path coverage. Single-layer public datasets cannot prove build-to-runtime causality. |
| Package/code graph detection | Package source, version identity, auditable labels and a defined benign sampling frame | Package-family-disjoint detector performance only. It does not establish end-to-end SOC improvement. |
| Solidity vulnerability detection | Source, contract identity, reviewed labels, compiler metadata and leakage groups | Contract/function graph performance for a specified vulnerability family. |
| Encrypted-flow monitoring | Rights-cleared flow/capture data, session grouping, time order and defensible labels | Application classification or distribution drift. Maliciousness metrics require independent attack labels. |
| Deterministic verification and SOC policy | Reproducible positive/negative controls, linked verifier artifacts and expected evidence lineage | Verifier correctness and policy ablations. Synthetic oracle fixtures are suitable for mechanism tests. |

**Scope decision:** no public dataset reviewed so far contains the complete Chain2Wire chain from PR/commit/build/container through encrypted-flow evidence to an independently measured verifier outcome. The central end-to-end hypothesis therefore remains a controlled, oracle-labelled scenario experiment until an appropriate multi-source corpus exists. Public data may validate individual subsystems, not the whole system.

## 2. Candidate decisions

### DIVE — lead Solidity candidate, not admitted

- Paper: Alsunaidi, Aljamaan and Hammoudeh, *Scientific Data* 13, Article 664 (published 2026-03-12), [DOI 10.1038/s41597-026-07025-5](https://doi.org/10.1038/s41597-026-07025-5). Dataset record: [Zenodo DOI 10.5281/zenodo.18519253](https://doi.org/10.5281/zenodo.18519253).
- The paper describes 22,330 Ethereum contracts from 2016–2024 and eight DASP-aligned labels. The paper states the dataset is CC BY 4.0; the separately released DIVE framework is CC BY-NC 4.0 and is not required for this audit.
- Labels are derived from six static/symbolic tools, a Power-based vote and category-specific post-hoc filtering. Preserve individual tool results. These are tool-derived labels, not independent manual ground truth. A Reentrancy-negative label means only that this dataset did not label the contract Reentrant; it does not mean the contract is secure.
- The paper reports 3,455 of 22,330 contracts share a normalized opcode skeleton with another contract (15.47%); the largest family contains 241 contracts. Exact-source, normalized-opcode, project and repository lineage must be grouped before splitting.
- The immutable Zenodo version, exact file inventory, byte sizes and publisher checksums have not yet been independently captured. No archive has been acquired.
- **Next gate:** inspect Zenodo metadata only; record the immutable version, files, byte sizes, checksums and rights; examine per-contract source-rights fields; audit tool votes and labels; compute leakage groups and independent class counts. Only then consider a small, rights-cleared pilot in an already available free environment. Do not download the full archive to the laptop.

### Datadog malicious software packages — package candidate, not admitted

- Source: [DataDog/malicious-software-packages-dataset](https://github.com/DataDog/malicious-software-packages-dataset), pinned at commit `47c157f75cbfbf048ba309700196b6c7520fcba0` (2026-12-10 09:22:06 UTC). Its current README reports 29,847 malicious software packages across npm, PyPI, IDE extensions and AI Skills; this is a repository-reported count, not an independently re-counted or deduplicated sample total. The repository states Apache-2.0 for its dataset project and says every included package was manually triaged; most examples were identified by GuardDog. It warns about selection bias and notes original package licences can still apply to third-party code.
- It is a positive-oriented collection, not a balanced benchmark. A separately sampled benign package population with an explicit ecosystem/time sampling frame is required.
- The repository warns that samples are actively malicious and must not be run on a normal machine. No sample archive is downloaded or extracted.
- **Decision:** metadata-only candidate. Any later use must be hash-first, static-only, bounded and rights-reviewed. Repository Apache-2.0 does not supersede each included package's original terms.

### SCRUBD v6.0 — function-level external-validation candidate, not admitted

- Source: [sujeetc/SCRUBD](https://github.com/sujeetc/SCRUBD), V6.0 release dated 2026-03-05.
- The source audit records 746 crowdsourced real-world Reentrancy functions (227 vulnerable, 519 non-vulnerable) and a separate synthesized set of 242 functions (151 vulnerable, 91 non-vulnerable). The crowdsourced subset is tool-filtered and function-level; the synthesized set is a controlled stress set, not a real-world sample.
- The inspected repository tree has no root dataset licence. Samples cluster within source contracts/files; all functions from one source and duplicate lineage must remain in one split.
- **Decision:** promising secondary validation only after written dataset/source permission or per-file rights review. Keep real-world and synthesized subsets separate and report annotation-source strata separately.

### ReentrancyStudy-Data — not suitable as primary Reentrancy benchmark

- Source: [InPlusLab/ReentrancyStudy-Data](https://github.com/InPlusLab/ReentrancyStudy-Data), inspected commit `e3e089c4d119ac4de1398345c525f06dc4f2ef96`.
- The detailed project audit records 139,424 metadata rows: 46 positive, 123,169 zero and 16,209 N/A. Of the zero-labelled rows, 21,166 have at least one positive vote from the listed static tools. A later study reports 71 vulnerable-function matches in the nominally non-vulnerable portion. These findings require label and lineage reconciliation.
- Only 46 positive hash groups are present before further semantic deduplication. The positive rows' Etherscan licence fields are mostly blank/None; the repository-level Apache-2.0 grant is not treated as a licence for third-party Solidity sources.
- **Decision:** exclude from primary training/evaluation. Reconsider only after author corrections, independent label adjudication, semantic duplicate grouping, source-level rights review and a frozen group-disjoint split.

### SmartBugs Curated and SmartBugs Wild

- SmartBugs Curated is a weakly supervised source-line localization candidate. Its non-annotated syntax nodes are not confirmed secure negatives; contracts retain original per-file licences.
- SmartBugs Wild is not a collection of verified malicious contracts. Do not turn unlabelled examples into positive labels.
- **Decision:** consider Curated for localization only after rights review; keep Wild unlabelled unless independently adjudicated.

### CESNET-QUIC22 and CIRA-CIC-DoHBrw-2020

- CESNET-QUIC22 may provide benign application/service distribution context and chronological drift observations. The Zenodo Rights/License field checked in the project audit was unpopulated; DataZoo's BSD-3-Clause software licence does not establish dataset rights. APP labels are not maliciousness labels.
- **Decision for CESNET-QUIC22:** blocked until explicit dataset rights are established. Keep the adapter no-download and use only a pre-existing cache after review; do not download the full archive to the laptop.
- CIRA-CIC-DoHBrw-2020 remains a candidate only. Its exact release, licence/terms, label definitions and capture/session grouping must be checked before use. Do not infer maliciousness from DoH, encryption or port number.

### Chain2Wire synthetic fixtures

- Synthetic, oracle-labelled fixtures can validate parser contracts, explicit-linkage logic, deterministic verifier states and SOC-policy ablations when generator version, scenario groups, expected lineage and artifact hashes are recorded.
- They do not estimate real-world prevalence, generalisation, detector FPR/FNR or production SOC performance. Keep synthetic mechanism results in separate tables from public-dataset metrics.

## 3. Mandatory admission gates

1. **Immutable identity:** canonical source URL, publisher, exact release/commit/version, access date and immutable identifier.
2. **Artifact integrity:** file name, byte size, publisher checksum, locally computed SHA-256 after acquisition and extraction procedure. Before acquisition, hashes remain NOT_ACQUIRED.
3. **Rights:** dataset licence and terms captured; each source/package retains its own licence, notices and attribution. Ambiguous or incompatible files are excluded or covered by written permission. A repository-root licence is not a blanket licence for third-party code.
4. **Label semantics:** exact original labels and positive/negative/unknown definitions, annotator/tool provenance, disagreements, adjudication evidence, exclusions and class counts. N/A/unknown is never silently mapped to negative.
5. **Lineage and leakage:** exact/normalized source hashes, opcode/package/function fingerprints, repository/project/version/address/session groups, and transitive group closure for shared source.
6. **Split integrity:** predeclared group-disjoint train/validation/test splits; chronological holdout when relevant; at least two independent groups per class per split where required by the evaluator; final test locked before threshold tuning.
7. **Safe processing:** metadata-only preflight first; no package execution; no arbitrary third-party contract execution; bounded storage/CPU; never use the constrained laptop as a dataset staging area.
8. **Reproducibility:** exact Chain2Wire commit, parser/feature version, source and split manifest hashes, dataset JSONL hash, environment, seed, configuration, exclusions and output hashes.
9. **Independent review:** licensing, labels, split groups and proposed claims reviewed before setting `license_verified=true` or `labels_verified=true`.

Any unmet gate means **NOT ADMITTED**. A DOI, download button, sample count or successful training run does not override these requirements.

## 4. Next bounded sequence

1. Complete a metadata-only DIVE Zenodo preflight: immutable version, file inventory, byte sizes, publisher checksums and rights metadata. Do not download raw source archives yet.
2. Audit the DIVE Reentrancy label/tool-vote distribution and compute exact-source/opcode/project grouping feasibility without training.
3. Consider a small DIVE source/label sample only after file-level rights and a pre-existing free storage path are confirmed.
4. Keep Datadog as a separate package task; construct a sample metadata ledger and benign sampling frame before any archive handling.
5. Continue Stage 1/Stage 2 provenance and SOC-policy oracle experiments on synthetic data, reporting only mechanism evidence.
6. Revisit CESNET-QUIC22 only after explicit dataset rights are resolved.

## 5. Evidence status

- External datasets acquired: **none**.
- External dataset approved: **none**.
- External archive SHA-256 recorded: **none**.
- External-data model training: **not performed**.
- Public benchmark performance claim: **none**.
- Synthetic mechanism evidence: see `REPRODUCIBILITY_LOG.md`; it is not dataset evidence.
- Paid compute/API/billing: **not used and not authorized**. Maintain the existing free-only configuration; do not add a payment method.

## 6. Sources and project audits

- [DIVE paper](https://doi.org/10.1038/s41597-026-07025-5) and [DIVE dataset record](https://doi.org/10.5281/zenodo.18519253).
- [Datadog malicious package dataset](https://github.com/DataDog/malicious-software-packages-dataset).
- [ReentrancyStudy-Data](https://github.com/InPlusLab/ReentrancyStudy-Data) and [SCRUBD](https://github.com/sujeetc/SCRUBD).
- Project-level audits: `docs/research/DATASET_MANIFEST.md`, `DIVE_DATASET_AUDIT.md`, `REENTRANCYSTUDY_DATASET_AUDIT.md`, `SCRUBD_DATASET_AUDIT.md`, `CGT_EVALUATION_PROTOCOL.md` and `CVE_SMART_CONTRACTS_DATASET_AUDIT.md`.