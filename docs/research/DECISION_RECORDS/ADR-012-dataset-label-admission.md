# ADR-012: Dataset label admission for the Solidity graph benchmark

- **Date:** 2026-12-09
- **Status:** Accepted
- **Decision owners:** Chain2Wire-SOC research process
- **Scope:** Public benchmark selection for contract-level graph classification

## Context

The CGT consolidated CSV contained 702 eThor/reentrancy/SWC-107 assessment rows. Grouping by the upstream normalized source fingerprint produced 596 source groups (172 positive, 424 negative). These counts initially appeared suitable for a binary task.

A later review of the CGT paper found 166 problematic/incorrect classifications in this eThor weakness category. Therefore the row/group distribution does not establish trustworthy ground truth.

## Decision

1. Do not use raw eThor/reentrancy/SWC-107 labels for primary training, validation, or test.
2. Preserve the CSV inventory only as a label-noise audit record.
3. Keep graph-level HeteroGNN support dataset-agnostic; do not couple its trainer or model ID to the rejected eThor subset.
4. Require a per-dataset label definition, source-to-label trace, group-disjoint split, license review, exact dataset SHA-256, and independent manual review before admitting another public corpus.
5. Treat ReentrancyStudy-Data, CVE Smart Contracts, SmartBugs Curated, and mutation datasets as candidates with different label semantics, not interchangeable ground truth.

## Consequences

- No public contract-classification dataset is currently approved.
- No model performance claim can be made from the eThor counts.
- The graph-level loader/head/trainer can be reused after a valid contract-level dataset is admitted.
- SmartBugs Curated remains weakly supervised source-line localization only.
- Controlled Chain2Wire scenarios with explicit harness oracles remain the reliable integration-level ground truth until an independently reviewed public set is available.
