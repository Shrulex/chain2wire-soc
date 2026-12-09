# ADR-013: Admission review of additional reentrancy datasets

**Status:** Candidate review only; no dataset admitted  
**Date:** 2026-12-09

## Context

M7 now has a dataset-agnostic graph-level contract classifier and a fail-closed training interface. A reviewed manifest must identify the dataset, assert license and label review, and match the exact SHA-256 of the graph JSONL. The eThor/SWC-107 candidate was rejected as primary ground truth after published label-quality concerns. A further read-only review was performed to identify alternatives without acquiring large corpora.

## Candidates reviewed

1. **Reentrancy Detection Tools in the Age of LLMs (DSN 2026).** The IEEE abstract reports 432 real-world contracts and 143 handcrafted scenarios (https://ieeexplore.ieee.org/abstract/document/11593389). The companion repository's pinned file tree contains 432 Solidity files under benchmarks/aggregated-benchmark/ and 143 under benchmarks/RSD/src/, but its README opening section reports 436/154 and later states 150 for the scenario set (https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms/tree/d7c9496121931cff7c55b2047d18fb048fefe2cb). No LICENSE file was present at that commit; the README says source materials are included only where original licenses permit. This is a high-value manual-label lead, but it is not cleared for use until count discrepancies and each source license are resolved.

2. **Ca' Foscari Handcrafted Reentrancy Dataset.** The pinned tree contains 491 Solidity files (223 _reeN names, 249 _safeN names, 19 other names) and the root has an MIT license (https://github.com/ca-foscari-reentrancy-research-group/handcrafted-dataset/tree/9225b59c7c11b9a6c9b7743a3e921048bb2eb129). Inspected Solidity examples declare SPDX-License-Identifier: GPL-3.0. The root MIT license therefore does not eliminate per-file GPL obligations. This is a handcrafted scenario/stress candidate, not a representative real-world primary corpus.

3. **ReentrancyStudy-Data.** The root repository is Apache-2.0 and its README says true_positive=1 means manually verified reentrant, 0 means manually verified false reentrant, and N/A means the item was not successfully analysed by a tool (https://github.com/InPlusLab/ReentrancyStudy-Data/tree/e3e089c4d119ac4de1398345c525f06dc4f2ef96). A sampled contract source had Etherscan verification metadata but no SPDX header. The repository-level license is not treated as proof that all third-party contract files are licensed for redistribution or training.

4. **SCRUBD v6.** The repository reports 746 crowdsourced reentrancy function labels (227 vulnerable, 519 non-vulnerable) and a 242-sample synthesized set (151 vulnerable, 91 non-vulnerable) in its 2026-03-05 release notes (https://github.com/sujeetc/SCRUBD). The inspected root had no LICENSE file. It also uses function-level labels, which are not equivalent to the contract-level graph labels used by the M7 trainer.

## Decision

None of these candidates is approved for model training today. Keep the corresponding manifest flags false. Do not download the full corpora, infer a license from a repository badge or parent project, or convert missing/unknown labels into safe negatives.

The DSN benchmark remains the highest-priority label-quality candidate for further permission and source-version review. ReentrancyStudy-Data is a possible secondary lead only after per-contract license provenance is established. The MIT/GPL handcrafted corpus may be considered separately as a controlled scenario stress suite, with strict attribution and source-license handling. SCRUBD is deferred pending a clear license and function-label audit.

## Consequences

- No purchase, API token, laptop installation, or large data download is required for this review.
- No training run, model checkpoint, performance claim, or dataset approval follows from this ADR.
- Future dataset admission requires a pinned release, source and label provenance, license decisions, archive/source SHA-256 values, de-duplication results, group-disjoint split manifest, and explicit limitations.
