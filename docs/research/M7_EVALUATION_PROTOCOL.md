# M7 Research Evaluation Protocol

**Status:** generic benchmark tooling has merged. The CGT contract-classification importer and graph-level model head are under development on feature branch `feat/m7-cgt-benchmark`. No public dataset has yet been imported, no public model trained, and no public performance result is available.

## Universal prediction contract

One JSONL row represents one held-out item and contains:
- `sample_id`: unique item ID;
- `group_id`: leakage-control unit (contract source fingerprint, package/repository, or original traffic session/capture);
- `dataset_id`: identifier from the reviewed dataset manifest;
- `dataset_sha256`: exact SHA-256 of the graph/feature dataset JSONL used for training and scoring;
- `split`: train, validation, or test;
- `label`: audited integer 0 or 1;
- `score`: finite probability in [0, 1];
- `model_id`: stable model/checkpoint identifier.

The manifest must include dataset_id, release, source_url, license, feature_version, label_policy, dataset_sha256, license_verified=true, and labels_verified=true. Each prediction row must carry the same dataset_sha256. The evaluator rejects unverified manifests, invalid labels/scores, duplicate sample IDs, model mixing, incomplete splits, group leakage, and dataset hash mismatch.

The decision threshold is selected on validation only: choose the highest score threshold achieving the pre-registered target recall (default 0.90). Apply that frozen threshold to the held-out test split once. Report confusion counts, precision, recall, F1, specificity, FPR, balanced accuracy, average precision, ROC-AUC, and 95% percentile confidence intervals from group-level bootstrap. Bootstrap by group, not overlapping packet windows or graph fragments.

The generic evaluator is `eval/benchmark.py`. It calculates test metrics only from the externally supplied prediction rows and does not train, select a model, or tune a threshold on test.

## M7-E1: Contract/property classification (preferred public-data task)

Use the single-source, single-property CGT task documented in [CGT Evaluation Protocol](CGT_EVALUATION_PROTOCOL.md):
- source dataset = eThor;
- property = reentrancy;
- taxonomy = SWC-107;
- positive = property_holds=t; negative = property_holds=f;
- grouping = fp_sol2 normalized Solidity source fingerprint;
- splits = label-stratified group-disjoint 70/15/15.

The graph-level HeteroGNN head mean-pools syntax-node representations. Training optimizes only the train split and chooses the checkpoint using validation average precision. It exports prediction rows without computing test metrics. The benchmark evaluator then applies the validation-selected threshold to test once.

The current CSV source inventory has 702 assessment rows and 596 unique fp_sol2 groups (172 positive, 424 negative) before missing-source or parse exclusions. These are source counts, not imported samples or model results. The CGT repository says its labels were manually classified in the original datasets, but different datasets can use similarly named properties for different semantics. We therefore do not combine eThor, Zeus, CodeSmells, or other source datasets under one label.

CGT source files retain their original per-file licenses. The importer outputs graph snippets locally and marks license and task-specific label review as pending. The benchmark gate must not be bypassed by manually changing flags without completing those reviews.

## M7-E2: Source-line localization (exploratory weak supervision)

SmartBugs Curated lists 143 vulnerable Solidity contracts with source-line annotations. The local importer maps annotated lines to the narrowest/deepest Tree-sitter statement/declaration node it can find. Non-annotated nodes are weak negatives only; they are not audited secure examples. This collection is not a balanced secure/vulnerable contract dataset and cannot estimate contract-level false-positive rates. Contract source files retain their original licenses.

This task may be used for exploratory node-localization and parser-alignment analysis, not as the primary binary classification benchmark.

## M7-E3: Encrypted traffic and temporal drift (planned)

CESNET-QUIC22 v3 (Zenodo DOI 10.5281/zenodo.10728760, 2024-02-29) describes four weeks of QUIC traffic, 153 million flows, packet size/direction/inter-arrival sequences, and service/SNI labels. The complete archive is 21 GB and the expanded corpus is approximately 89 GB. This does not fit the current laptop storage constraint. More importantly, service/background labels are not malicious-exfiltration labels.

A small, source-reviewed DataZoo subset may be considered for benign application-classification and temporal-drift analysis. Pair it with separately labelled controlled DoH/C2 fixtures or another independently labelled attack corpus. Never relabel ordinary QUIC or background traffic as malicious.

## Experiment reporting requirements

For every run record:
- exact Chain2Wire commit SHA;
- pinned dataset release/commit and dataset JSONL SHA-256;
- source and split manifest hashes;
- model/checkpoint hash and model version;
- training configuration hash, seed, runtime/library versions, CPU/GPU details;
- number of samples and independent groups in every split;
- class distribution, exclusions, parser errors, duplicates/conflicts;
- validation threshold-selection procedure;
- test metrics and group-bootstrap interval;
- raw prediction hash, failure modes, and deviations.

Synthetic M6 mechanism experiments must remain separate from public-dataset model results. Never report fixture pass rates as detection accuracy, and never insert estimates or illustrative values in the results registry.
