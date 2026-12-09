# DIVE Smart-Contract Dataset Audit

**Status: candidate only — not admitted for training or evaluation.**

Audit date: 2026-12-09

## 1. Source identity and access

- Dataset: DIVE — A Multi-Label Smart Contract Vulnerability Dataset.
- Research paper: Alsunaidi, Aljamaan, and Hammoudeh, *Scientific Data* 13, Article 664 (published 2026-03-12), DOI: https://doi.org/10.1038/s41597-026-07025-5.
- Dataset DOI: https://doi.org/10.5281/zenodo.18519253.
- Dataset license stated by the paper: Creative Commons Attribution 4.0 International (CC BY 4.0).
- The separately released DIVE framework is CC BY-NC 4.0. Chain2Wire does not need to import or execute that framework to audit the dataset; avoid copying framework code into this repository.
- The Zenodo record's exact file inventory, file sizes, checksums, and immutable version identifier have **not** yet been independently captured. Pin those before any download or experiment. Third-party indexing describes the cited record as Version 3, but this audit does not treat that as a substitute for the Zenodo record's own version metadata.

The paper describes three primary archives:
- `DIVE_Raw_Data.zip`: raw pre-deployment and post-deployment source records.
- `DIVE_Preprocessed_Data.zip`: `PRE_ProcessedData.csv` and `POST_ProcessedData.csv`.
- `DIVE_Labels.zip`: individual tool results and aggregated `DIVE_Labels.csv`.

The paper states that raw artifacts include source code, bytecode, opcodes, and deployment transaction attributes. The dataset contains 22,330 verified Ethereum contracts from 2016–2024, with eight DASP-aligned vulnerability labels. It describes 221 pre-deployment and 176 post-deployment features.

## 2. Relevance to Chain2Wire-SOC

**Potential fit:** the raw Solidity source plus contract-level labels could support the M7 source-code graph classifier. This is substantially more useful for the graph pipeline than treating tabular code metrics as graph nodes. A controlled Reentrancy one-vs-rest task is a plausible first experiment because it maps to a specific vulnerability class and the current graph-level trainer accepts a binary target.

**Not a complete Chain2Wire dataset:** DIVE is Ethereum/Etherscan-focused and does not provide detailed transaction histories or contract-interaction graphs in the described framework. It can inform the smart-contract classification subtask, but it cannot by itself validate cross-layer package/build/flow provenance, SOC incident triage, or end-to-end attack-chain correlation.

## 3. Label quality and semantics

DIVE's final labels are not fully manual ground truth. The paper describes a Power-based voting method over six static/symbolic analysis tools, followed by rule-based post-hoc filtering. The paper reports corrections to some false-positive findings, including 14.3% for DoS and 24.9% for Time Manipulation.

Required handling:
- Preserve both the final aggregate labels and the individual tool outputs.
- Record exact vulnerability definitions, label columns, tool versions, and filtering rules in the manifest.
- Audit a stratified sample of positives and negatives against source and available audit evidence before setting `labels_verified=true`.
- Treat the post-hoc labels as tool-derived annotations until the manual audit is complete.
- For a Reentrancy one-vs-rest experiment, label 1 means DIVE's reviewed Reentrancy label is positive. Label 0 means “not labeled Reentrancy by this dataset”; it does **not** mean the contract is secure or free from other vulnerability classes.
- Do not collapse the eight labels into a generic “safe/vulnerable” label without a separate, explicit policy and review.

## 4. Leakage and split design

The paper reports that 18,875 of 22,330 contracts have unique normalized opcode sequences (84.53%), while 3,455 (15.47%) share an opcode skeleton with at least one other contract. The largest reported duplicate family contains 241 contracts. The paper explicitly warns that opcode-template overlap can inflate held-out performance.

Before splitting:
1. Normalize Solidity source in a documented, deterministic way and compute a source-content SHA-256.
2. Normalize opcode skeletons according to the paper's stated method, including removal of PUSH immediate operands, and compute an opcode-family SHA-256.
3. Build leakage groups as connected components over exact-source duplicates and shared normalized opcode families; incorporate known same-project/repository lineage where metadata supports it.
4. Assign each entire connected component to exactly one split. Never split variants from one leakage group between train, validation, and test.
5. Count independent groups per class in each split. The current loader requires at least two distinct groups representing each binary class in train, validation, and test; if the candidate subset cannot meet that requirement, do not weaken the check just to make training run.
6. Freeze the split manifest before model training and record class counts at both sample and independent-group level.

Opcode-family grouping is deliberately conservative, even for a source-graph-only model. Report its effect on effective sample size and class balance; do not silently count all contracts as independent.

## 5. Size, acquisition, and zero-purchase constraints

No DIVE archive has been downloaded and no source files have been added to Chain2Wire. The exact Zenodo file sizes are not yet verified, so a full download is not approved.

The next acquisition gate is to inspect the current Zenodo record metadata and file checksums, then select the smallest archive/file combination that contains the labels and source files required for a bounded pilot. Prefer a small, deterministic stratified sample rather than mirroring the full archive. Record the download URL, release/version, byte size, checksum, and license in the dataset manifest before parsing.

Do not use the user's laptop as a dataset staging area. Keep acquisition and parsing in an already available free execution environment only when its storage and compute allowance are confirmed. Do not create a paid cloud resource, activate a paid trial, or add a billing method.

## 6. Admission decision

DIVE is a **promising candidate for a bounded, source-code graph Reentrancy pilot**, not yet an approved primary corpus.

Admission requires all of the following:
- exact Zenodo version, file inventory, archive sizes, and checksums recorded;
- the relevant source files and the dataset's CC BY 4.0 grant checked, with per-contract source license metadata preserved and incompatible/unclear cases excluded;
- label column semantics and tool-voting provenance audited;
- exact-source and normalized-opcode duplicate families computed and group-disjoint splits frozen;
- class representation across at least two independent groups per class in every split;
- a small pilot sample can be acquired and processed without exceeding free storage/compute limits;
- dataset manifest and dataset JSONL SHA-256 generated and reviewed.

Until those gates pass, keep `license_verified=false` and `labels_verified=false` in any draft manifest and do not invoke the manifest-gated trainer. No model result or detection-performance claim may be derived from DIVE at this stage.

## References

1. Alsunaidi, S. J., Aljamaan, H., & Hammoudeh, M. (2026). DIVE: A Multi-Label Smart Contract Vulnerability Dataset. *Scientific Data*, 13, 664. https://doi.org/10.1038/s41597-026-07025-5
2. DIVE dataset record. Zenodo. https://doi.org/10.5281/zenodo.18519253

## 7. Dataset-label distribution and framework licence separation (follow-up audit)

The paper's multi-label distribution figure reports **11,400 Reentrancy-positive contracts (51.1%)** and **2,686 contracts in the separate Safe category**, within the 22,330-contract population. Other vulnerability labels overlap with Reentrancy because the task is multi-label. For a Reentrancy one-vs-rest experiment, the mathematical complement is 10,930 records, but those must be described as **not labelled Reentrancy**, not “safe”; the separate Safe label is not interchangeable with Reentrancy-negative. Preserve the eight output labels and all per-tool votes.

The GitHub framework repository is independently pinned at `DIVE4Data/DIVE` main commit `e83cd39633f6c34340c10a5c00371243d34110fe`. Its own `LICENSE.md` states CC BY-NC 4.0 and reserves patent rights. That is the **framework repository's** licence, not the dataset's licence. The dataset article states CC BY 4.0 for the dataset (DOI `10.5281/zenodo.18519253`); this still does not resolve rights in every third-party Etherscan source artifact. The framework GitHub tree contains no dataset labels or Solidity corpus, only placeholders; the released Zenodo archives are the required source of data.

The dataset's raw/preprocessed feature design includes Etherscan `LicenseType` metadata. A future bounded extraction must retain this field and produce a per-contract licence ledger before graph generation. Blank, None, Unknown, non-commercial, reciprocal, or conflicting terms must be excluded or separately cleared. Do not infer a source-code redistribution grant solely from the dataset's CC BY 4.0 research-data licence.

No archive version, file checksum, file size or source contract has been independently captured or acquired by Chain2Wire. The DIVE sample remains a candidate only; these counts and clarifications do not change the admission decision.
