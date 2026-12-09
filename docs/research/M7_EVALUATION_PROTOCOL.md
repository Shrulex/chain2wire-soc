# M7 Research Evaluation Protocol

**Status:** generic benchmark evaluator and manifest checks are merged. The dataset-agnostic graph-level HeteroGNN head, group-isolated graph dataset loader, and manifest-gated trainer are also merged. No public dataset is currently approved for the primary binary classifier; no public dataset model has been trained.

## Universal prediction contract

One JSONL row represents one held-out item and contains:
- `sample_id`: unique item ID;
- `group_id`: leakage-control unit (contract source fingerprint, package/repository, or original traffic session/capture);
- `dataset_id`: identifier from a reviewed dataset manifest;
- `dataset_sha256`: exact SHA-256 of the graph/feature dataset JSONL used for training and scoring;
- `split`: train, validation, or test;
- `label`: audited integer 0 or 1;
- `score`: finite probability in [0, 1];
- `model_id`: stable model/checkpoint identifier.

The manifest must include dataset_id, release, source_url, license, feature_version, label_policy, dataset_sha256, license_verified=true, and labels_verified=true. Each prediction row must carry the same dataset_sha256. The evaluator rejects unverified manifests, invalid labels/scores, duplicate sample IDs, model mixing, incomplete splits, group leakage, and dataset hash mismatch.

The decision threshold is selected on validation only: choose the highest score threshold achieving the pre-registered target recall (default 0.90). Apply that frozen threshold to the held-out test split once. Report confusion counts, precision, recall, F1, specificity, FPR, balanced accuracy, average precision, ROC-AUC, and 95% percentile confidence intervals from group-level bootstrap. Bootstrap by group, not overlapping packet windows or graph fragments.

The generic evaluator is `eval/benchmark.py`. It calculates test metrics only from external prediction rows and does not train, select a model, or tune a threshold on test.

## M7-E1: Graph-level contract/property classification (dataset not selected)

The model includes:
- a contract-level loader with unique sample IDs, one dataset ID, binary graph labels, and train/validation/test group isolation;
- a mean-pooled syntax-node graph head alongside the existing syntax-node localization head;
- a graph-level trainer with train-only optimization, validation average-precision checkpoint selection, exact dataset-hash binding, and prediction export;
- no test metrics in the trainer; held-out test metrics remain the evaluator's responsibility.

Training is deliberately fail-closed: the trainer requires both the graph JSONL and a separate reviewed manifest. The manifest must set `license_verified=true` and `labels_verified=true`, identify the same `dataset_id`, and contain the SHA-256 of the exact graph JSONL. The trainer rejects a missing, unreviewed, mismatched, or stale manifest before importing PyTorch or starting training. For a future admitted dataset, the command shape is:

```bash
python -m services.graph_ml.train_contract_gnn \
  --dataset data/reviewed/contracts.graphs.jsonl \
  --manifest data/reviewed/manifest.json \
  --source-commit <chain2wire-commit-sha> \
  --output artifacts/graph-ml/contract-classifier.pt
```

The placeholder command is not runnable until a public dataset has passed source-license and label review. In particular, the quarantined CGT eThor/SWC-107 subset must not be marked verified.

### Graph-data integrity invariants

The graph-level loader now requires:
- `sample_id`, `group_id`, `dataset_id`, and `split` to be non-empty strings (no coercion of nulls or numeric IDs);
- every sample with the same `group_id` to remain in one split, while allowing legitimate mixed labels inside a leakage group (for example, vulnerable and patched versions from the same repository);
- each binary class to be represented by at least two distinct leakage groups in train, validation, and test, so duplicated samples inside a single group cannot manufacture class coverage;
- each graph to contain at least one syntax node, because the graph-level readout pools syntax-node embeddings.

The model also fails with a clear error rather than producing a NaN graph embedding when an empty syntax graph is passed directly. These are input-integrity checks, not evidence that labels are correct or that the dataset has been admitted.

**The manually verified Reentrancy Detection benchmark is a secondary candidate, not an admitted corpus.** It has strong task-specific label-review claims, but the README's advertised counts do not match the current checked-in source files, its RSD counts conflict internally, and the repository has no top-level license declaration. Exact source counts, lineage, and per-file reuse rights must be reconciled before use. See [manual reentrancy benchmark audit](REENTRANCY_BENCHMARK_AUDIT.md).

**DIVE is a candidate, not an admitted corpus.** A paper-level audit found an openly licensed (CC BY 4.0) Solidity contract dataset with source artifacts and eight DASP labels. Its labels remain tool-voted/post-processed, and the paper reports substantial duplicate opcode families, so no training is approved until the exact record files/checksums, source-license metadata, label semantics, and group-disjoint split are reviewed. See [DIVE dataset audit](DIVE_DATASET_AUDIT.md).

**No primary corpus is admitted yet.** The initially inspected CGT eThor/reentrancy/SWC-107 subset had 702 source assessment rows and 596 normalized source groups (172 positive/424 negative) in its CSV. However, CGT's own paper reports 166 problematic/incorrect eThor classifications for the relevant weakness category. The subset is quarantined for label-noise analysis and must not be trained or evaluated as primary ground truth without a complete, versioned correction. See [CGT eThor label audit](CGT_EVALUATION_PROTOCOL.md).

A separate ReentrancyStudy-Data repository is a candidate, but its exact label semantics, negative-class meaning, source mapping, per-contract license, and feasible small-sample acquisition path are not yet approved. Do not use its name or advertised row counts as validation of labels.

### Dataset candidates for the graph-level Reentrancy subtask

**Published DSN 2026 benchmark:** the final IEEE paper reports 432 real-world contracts and 143 handcrafted RSD examples. These counts match the pinned companion-tree file structure; the companion README's 436/154/150 figures are stale. The repository has no top-level licence, and its README restricts source inclusion to what original licences permit. It remains unapproved until a per-file source/provenance licence ledger is complete. See [DSN 2026 benchmark audit](REENTRANCY_BENCHMARK_AUDIT.md).

**Ca' Foscari handcrafted mechanism corpus:** the pinned dataset tree has 365 source files across compiler folders, of which only 125 are in the 0.8 folder. The 0.4/0.5 trees are script-generated syntax rewrites from 0.8 and are not independent samples; path-matched variants must share a split. A sampled source declares GPL-3.0 despite the repository root MIT file. Filename suffixes provide the candidate binary labels, but the labels and supplied runtime harness have not been fully reconciled. Use only as a controlled mechanism/stress-test candidate, not as the real-world primary benchmark. See [handcrafted corpus audit](HANDCRAFTED_REENTRANCY_CORPUS_AUDIT.md).

The inventory utility `python -m eval.audit_solidity_corpus` records exact SHA-256 hashes, filename labels, SPDX declarations, and deterministic group-level splits. It never marks licences or labels verified and does not create graph records or start training. It emits a labelled-sample inventory and a separate auxiliary-source inventory. Each sample records its SPDX declaration status, exact source hash and byte size, plus import references. Relative imports inside the selected compiler tree are resolved to local file hashes, sizes, and SPDX declarations; unlabelled helper files remain auxiliary and are never assigned binary labels. External/base-path imports are listed as `NOT_FETCHED`; missing or outside-root relative imports are explicit. The import scanner is comment-aware lexical analysis, not compiler/AST resolution. Shared local dependencies are surfaced for review. The optional reviewed lineage manifest now lets an investigator join all labelled consumers of a shared dependency or common source lineage into a single transitive leakage group before splitting. Mixed-label groups are supported, while exact clones/compiler variants with contradictory filename labels still fail. The manifest hash is bound to the split output. See [reviewed lineage manifest schema](LINEAGE_GROUP_MANIFEST_SCHEMA.md) and [template](LINEAGE_MANIFEST_TEMPLATE.json). A candidate-only inventory can be generated using the command in the audit note; the 0.8-only subset is the preferred initial parser smoke-test. Do not commit third-party source files to this repository before licence review.

## M7-E2: Source-line localization (exploratory weak supervision)

SmartBugs Curated lists 143 vulnerable Solidity contracts with source-line annotations. The local importer maps annotated lines to the narrowest/deepest Tree-sitter statement/declaration node it can find. Non-annotated nodes are weak negatives only; they are not audited secure examples. This collection is not a balanced secure/vulnerable contract dataset and cannot estimate contract-level false-positive rates. Contract source files retain their original licenses.

This task may be used for exploratory node localization and parser-alignment analysis, not as the primary binary classification benchmark.

The node-level JSONL loader also fails closed on malformed metadata: `group_id`, `dataset_id`, and `split` must be non-empty strings; one file must contain exactly one `dataset_id`; labels must be actual integer 0/1 values (booleans are rejected); each graph must be an object with at least one syntax node; and every labeled node ID must resolve to a syntax node in that graph. Group-disjoint split validation remains mandatory. These checks protect the dataset contract but do not upgrade weak negatives into verified secure labels.

## M7-E3: Encrypted traffic and temporal drift

**Synthetic mechanism harness implemented; public-traffic evaluation remains blocked on source/licence/label review.**

The existing payload-free feature extractor produces the summary fields `mean_packet_bytes`, `p95_iat_ms`, `source_destination_byte_ratio`, and `packets_per_second`. `services.wire_ml.drift.EncryptedFlowDriftMonitor` now runs one River KSWIN monitor per selected feature and applies a Bonferroni family-wise alpha correction. Each monitor warms up before emitting a drift signal. The detector emits evidence only: it does not classify a flow as malicious and does not adapt the downstream model.

`eval.run_traffic_drift_experiment` generates a seeded synthetic baseline followed by a known abrupt distribution shift. It records the synthetic stream SHA-256, change-point location, per-feature first detection, false alarms before the shift, detection delay, and alpha settings. It has no attack labels and uses no packet payload bytes. CI installs the existing optional `drift` extra, tests the adapter, runs a short synthetic experiment, and uploads the JSON result as a workflow artifact.

The harness validates the monitor wiring and measurement/reporting path only. Synthetic thresholds are not real-world FPR/FNR estimates, and a detected distribution shift is not proof of malicious activity.

CESNET-QUIC22 v3 (Zenodo DOI 10.5281/zenodo.10728760, 2024-02-29) describes four weeks of QUIC traffic, 153 million flows, packet-size/direction/inter-arrival sequences, and service/SNI labels. The complete archive is 21 GB and the expanded corpus is approximately 89 GB; it is not to be downloaded to the current laptop. Service/background labels are not malicious-exfiltration labels. The archive remains unacquired and its reuse terms have not been approved.

Next public-data gate:
1. verify a small DataZoo subset's source terms, archive integrity, per-file metadata and label semantics before any acquisition;
2. preserve the original chronological ordering and group all windows from the same capture/session/source before creating a time-respecting split;
3. evaluate benign application/service drift only with service labels;
4. pair with separately labelled controlled DoH/C2 fixtures or another independently labelled attack corpus before making any attack-detection claim;
5. never relabel ordinary QUIC or background traffic as malicious.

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

Synthetic M6 mechanism experiments remain separate from public-dataset model results. Never report fixture pass rates as detection accuracy, and never insert estimates or illustrative values in the results registry.
