# Experiment Log

No experiments have been executed yet. Add one section per run; never insert estimated or illustrative metrics as results.

## Required run template

### EXP-YYYYMMDD-NNN — short title

- Hypothesis:
- Ablation family: A1 / A2 / A3 / exploratory
- Git commit SHA:
- Dataset manifest version:
- Dataset and split hashes:
- Scenario IDs:
- Model / baseline:
- Configuration hash:
- Seed:
- Environment (OS, CPU, GPU, RAM, runtime, library versions):
- Start/end time:
- Command:
- Raw artifact paths:
- Metrics:
- Confidence intervals / repeated seeds:
- Errors, exclusions, and deviations:
- Interpretation:
- Follow-up:
- Status: planned / running / completed / failed / invalidated


## M2 planned runs (not yet executed)

### Planned GNN run — R-GCN + relation-specific GATv2
- Hypothesis: typed AST/CFG/DFG/hook/SSA edges and attention-guided slices improve sink localization over isolated lexical rules.
- Split unit: package/repository or contract identity; no shared group ID across train/validation/test.
- Primary metric: PR-AUC on a held-out group-disjoint test set; secondary: per-class precision/recall, top-k sink recall, calibration, parsing latency.
- Training code: `services/graph_ml/train_gnn.py`.
- Dataset format: JSONL rows with `group_id`, `split`, `dataset_id`, serialized `graph`, and binary syntax-node `labels`.
- Current status: **planned**. No dataset has been admitted and no model has been trained.

### Planned QLoRA run — Qwen2.5-Coder-7B-Instruct
- Hypothesis: supplying attention-guided code slices instead of full source reduces prompt tokens while retaining evidence-grounded JSON findings.
- Split unit: package/repository or contract identity; no group leakage.
- Output schema: hypothesis, severity, confidence, evidence ranges, optional Foundry PoC template, limitations.
- Training code: `services/graph_ml/train_qlora.py`; inference: `services/graph_ml/audit.py`.
- Current status: **planned**. No base model has been downloaded, no adapter trained, and no token-reduction result measured.


### GNN scoring alignment check (implementation test, not a trained model result)
- Training labels are syntax-node labels. Serving maps a heuristic call-site candidate to its containing syntax node through the contains_call edge, then reads the trained syntax-head probability.
- Regression test: tests/test_graph_scoring.py.
- CI run: 47475127948, 65 passed / 1 skipped. The optional PyG model test remains skipped because Torch is not installed in CPU CI.
- This verifies deterministic ID alignment logic only; it does not demonstrate the model's numerical forward pass or any predictive performance.


## M3 planned experiments (not executed)

### Wire model — causal TCN + GraphSAGE
- Hypothesis: combining directional packet sequences with host interaction topology improves encrypted-flow anomaly detection over flow-summary-only baselines.
- Input: fixed-size masked windows with signed log packet size, log IAT, direction; GraphSAGE host topology.
- Split: capture/session/flow group-disjoint, with a separate chronological holdout.
- Primary metric: average precision / PR-AUC; secondary: AUROC, per-family recall, false-positive rate, latency, and calibration.
- Current status: planned. No dataset or model trained.

### Drift monitor — River KSWIN
- Features: mean packet size, p95 inter-arrival time, source/destination byte ratio, packets per second.
- Report p-values, warm-up, false alarm rate on stationary benign segments, detection delay on controlled drift.
- Current status: code path implemented; no River run or drift metric recorded.

### Guarded TTA — BatchNorm-only TENT and feature calibration
- Compare frozen model, feature-stat calibration, and BatchNorm-only TENT.
- Adaptation permitted only when drift is detected, the independent anomaly score is below threshold, and analyst-confirmed benign feedback is present.
- Report adaptation count, rollback count, benign false-positive change, attack recall after drift, and performance on unreviewed attacks.
- Current status: code path implemented; no adaptation experiment performed.

## M5 evaluation registrations — not yet executed

| Experiment | Planned comparison | Primary measures | Status |
|---|---|---|---|
| M5-E1 provenance correlation | explicit PR/commit/build/container/evidence keys vs scenario-only grouping baseline | edge precision, edge recall, false causal links | Planned; no dataset/results |
| M5-E2 dialectical triage | Investigator only vs Investigator+Challenger vs full triad | decision accuracy, false escalation, false dismissal, human-review rate, evidence completeness, latency | Planned; no dataset/results |
| M5-E3 verification gate | triage with vs without deterministic verdicts across all five verdict states | decision accuracy, false dismissal, unresolved cases | Planned; no dataset/results |
| M5-E4 orchestration parity | direct deterministic node calls vs LangGraph using identical functions | output parity, orchestration latency | Planned; no results |

These entries register future experiments only. No metrics, performance improvements, or benchmark conclusions have been observed.

## M6 ablation registrations — pending CI execution

| Experiment | Comparison | Primary measures | Status |
|---|---|---|---|
| M6-E1 provenance | explicit identifier matching vs scenario-only grouping; isolated score-OR comparator on labeled rows | edge precision/recall/F1, false links, binary precision/recall | Implemented; awaiting CI run |
| M6-E2 triage | score-only vs cross-layer without verifier vs full Investigator/Challenger/Judge | accuracy, false escalation/dismissal, human-review rate, confusion matrix | Implemented; awaiting CI run |
| M6-E3 gated TTA | frozen normalization vs analyst-confirmed benign feature adaptation | benign FPR, attack recall, accepted/rejected updates | Implemented; awaiting CI run |

Fixture: `eval/fixtures/m6_soc_scenarios.json`; runner: `eval/run_ablations.py`. These are synthetic mechanism tests only. No result is recorded until the CI runner has executed on a known commit and the result artifact has been inspected.



## M6 synthetic fixture execution — 2026-12-05

Run #69 / ID `47489680610`, source SHA `bb77d1cd464841fe29c287897fe17d6628a6c0c3`, seed 42, fixture SHA-256 `bb156146a07d443cb68ceaf2c299750c9a14582d5d1cf746242031c4b078c8de`.

- **E1 provenance:** explicit matching on 16 scenarios: precision 1.000, recall 1.000, F1 1.000 (14 TP, 0 FP, 0 FN, 2 TN). Scenario-only grouping: precision 0.875, recall 1.000, F1 0.933 (14 TP, 2 FP, 0 FN, 0 TN).
- **E2 triage:** score-only accuracy 0.500 (4 false escalations, 4 false dismissals); cross-layer without verifier accuracy 0.625 (3 false escalations, 3 false dismissals); full M5 triad accuracy 1.000 (zero false escalations/dismissals, 50% human review across eight intentionally ambiguous cases).
- **E3 gated TTA:** controlled synthetic drift test, frozen benign FPR 1.000 versus adapted FPR 0.000; attack recall 1.000 before and after; 40 trusted benign updates accepted and 10 untrusted attack updates rejected. Drift signal is injected; this is not a KSWIN detection test.
- Full metrics and limitations: `docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md`. Raw JSON and summary were uploaded as GitHub artifact `m6-synthetic-ablation-results` (ID `15920370335`, 14-day retention).
- **Interpretation:** synthetic mechanism/policy validation only. No public-data or production SOC performance result is claimed.

## M7 public-data runs — pending

### M7-E1 — CGT eThor / reentrancy / SWC-107 (rejected before training; not executed)
- Hypothesis: heterogeneous graph representations can distinguish manually labelled eThor reentrancy-positive and negative contracts under normalized-source-fingerprint group-disjoint splits.
- Data: pinned gsalzer/cgt commit f8cd72cf7fbbfebc809c454667eee271706a4b2b; select dataset=eThor, property=reentrancy, swc=107.
- Source inventory: 702 assessment rows, 596 fp_sol2 groups, 172 positive and 424 negative before source and parser exclusions.
- Split: class-stratified 70/15/15 by fp_sol2, seed 42.
- Model: heterogeneous R-GCN + relation-specific GATv2 with mean-pooled syntax-node graph head.
- Primary metric: average precision. Secondary: ROC-AUC, F1, recall/FPR at validation-selected 0.90 recall, group-bootstrap 95% CI.
- Admission failure: CGT's own paper reports 166 problematic/incorrect eThor classifications in this weakness category. The raw labels are quarantined and are not to be used as primary ground truth. The source row/group counts above are not verified label counts.
- Decision: remove the eThor-specific importer; retain the generic graph-level loader/head/trainer for another reviewed dataset. No data imported, training run, checkpoint, or metric exists.

### M7-E2 — SmartBugs Curated line localization (exploratory; not executed)
- Data: pinned SmartBugs Curated commit 230e649123477eff332742a59a1c7cc6dc286cab.
- Task: weakly supervised syntax-node localization from upstream vulnerable-line annotations. Non-annotated nodes are weak negatives only.
- Split: exact source SHA group-disjoint 70/15/15; manual near-duplicate review required.
- Status: importer and tests merged; no full import, training, or public result.

### M7-E3 — QUIC application-classification / drift study (planned; not executed)
- Candidate: CESNET-QUIC22 v3, Zenodo DOI 10.5281/zenodo.10728760. Use only a small licensed DataZoo subset; preserve service labels and chronology.
- Task: benign service classification and temporal drift analysis, not malicious exfiltration detection.
- Pair attack labels only from separately labelled controlled DoH/C2 scenarios or an independently audited attack corpus.
- Status: no data acquired or model trained. Full 21 GB archive is excluded from the laptop/zero-purchase plan.


### M7-E1 admission failure record
The CGT eThor reentrancy/SWC-107 source was rejected after the paper's manual audit reported 166 problematic/incorrect classifications. No model training or metric calculation is permitted on the uncorrected source labels. This failure occurred before any training and is recorded as a dataset-admission failure, not an experimental result.
