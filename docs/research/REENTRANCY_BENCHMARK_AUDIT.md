# Manually Verified Reentrancy Benchmark Audit

**Status: secondary candidate only — not admitted for training or evaluation.**

Audit date: 2026-12-09

## 1. Source and intended task

Repository: https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms

The repository README accompanies the DSN 2026 submission *Reentrancy Detection Tools in the Age of LLMs*. It describes a manually verified reentrancy benchmark based on a defined reentrancy systematization:
- Aggregated Benchmark: README claim of 436 unique contracts (122 reentrant, 314 safe), aggregated from CGT, HuangGai, and Reentrancy Study, then manually reviewed/relabelled.
- Reentrancy Scenarios Dataset (RSD): described as handcrafted/selected and manually verified.

This is a potentially better semantic match than broad multi-vulnerability corpora for a narrowly scoped Reentrancy one-vs-rest evaluation. It does not cover all eight DASP labels and cannot validate Chain2Wire's encrypted-flow or cross-layer provenance hypothesis by itself.

## 2. Counts that must be reconciled

A direct listing of the repository's current source directories does not match its README summary:
- `benchmarks/aggregated-benchmark/src/reentrant`: 120 Solidity files.
- `benchmarks/aggregated-benchmark/src/safe`: 312 Solidity files.
- Observed source-file total: 432, compared with the README's 436 unique contracts (122 reentrant + 314 safe).

The RSD count is also inconsistent within the README:
- The summary describes 154 unique contracts.
- A later detailed section describes 150 handcrafted/selected contracts.
- `benchmarks/RSD/src` currently contains 143 Solidity files.

These discrepancies may reflect source files that were intentionally not redistributed, repository-version drift, or documentation drift. Do not silently replace the paper/README sample counts with directory counts or assume the missing files have a particular label. Reconcile against the exact paper version, benchmark manifests, source tree commit, and upstream study references.

## 3. Label and provenance strengths / limitations

Strengths claimed by the README:
- Positive and negative samples were manually inspected and relabelled using a stated reentrancy systematization.
- The aggregated benchmark reports 122 reentrant and 314 safe labels.
- The RSD collection is designed to cover varied and subtle reentrancy scenarios.

Cautions:
- “Safe” is scoped to the documented reentrancy systematization, not a claim that a contract has no other security weakness.
- The repository aggregates CGT, HuangGai, and Reentrancy Study sources; preserve original source IDs and lineage to identify duplicates and shared provenance.
- The README says source data are included only where permissible under their original licenses. The GitHub repository metadata currently reports no recognized repository license, and there is no top-level `LICENSE` file. This is not proof that every file is unlicensed, but it means reuse rights cannot be assumed.
- Every Solidity file must be tied to its origin and checked against its original license or permission before it is copied, transformed, or redistributed. Unclear files must be excluded from any derived corpus.

## 4. Acquisition and leakage plan

No benchmark sources have been downloaded into Chain2Wire. Before using any file:
1. Pin the exact repository commit SHA and the exact paper/preprint version.
2. Reconcile README counts with the source tree and any published manifest.
3. Build a file inventory containing path, origin dataset, source ID/address, label, size, SHA-256, and license evidence.
4. Verify exact-source hashes and semantic/bytecode clone families across CGT, HuangGai, and Reentrancy Study origins.
5. Put every connected duplicate/provenance group into exactly one split. Never allow source variants from one original contract/project to cross train, validation, and test.
6. Require each class to be represented by at least two independent leakage groups in each split. If the small data cannot support this, keep the set as exploratory case studies rather than force an invalid benchmark.
7. Freeze the split manifest and preserve the manual label-systematization text before training.

Because the repository is small (the repository metadata reports approximately 14.8 MB), a bounded source subset may be practical in a free environment once licenses and counts are resolved. Do not infer the size of the complete staged data from the repository metadata alone, and do not use the laptop as a staging area.

## 5. Admission decision

This benchmark is a **strong label-quality candidate for a Reentrancy-only pilot**, but it is not currently approved because:
- advertised and checked-in source counts do not match;
- the RSD counts are internally inconsistent;
- a top-level repository license is absent and individual source-file rights are unresolved;
- independent leakage groups and class coverage after licensing exclusions have not been measured.

Admission requires reconciled counts, a per-file license ledger, exact commit/version pins, duplicate/provenance grouping, and valid split-level group counts. Until then, do not set `license_verified=true` or `labels_verified=true`, do not build a training manifest, and do not train on these files.

## References

1. Repository README and dataset files: https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms
2. Aggregated benchmark source: https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms/tree/main/benchmarks/aggregated-benchmark/src
3. RSD source: https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms/tree/main/benchmarks/RSD/src
