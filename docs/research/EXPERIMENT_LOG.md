# Experiment Log

No admitted public-data detection experiment has been executed. Synthetic/regression experiment evidence is recorded below; add one section per run and never insert estimated or illustrative metrics as results.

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


## EXP-20270101-M6-SYNTHETIC — deterministic SOC ablation reproducibility

- Hypothesis: the fixed repository-owned scenario fixture deterministically exercises explicit-identifier provenance, Investigator/Challenger/Judge triage and gated-TTA policy branches.
- Ablation family: synthetic mechanism/regression only; not a public-data detector benchmark.
- Git commit SHA: PR #383 head `d126a6ff129f3ce1b7a3741cecf04f7609dd2b9a` (the workflow was repeated after documentation-only edits).
- Dataset: `eval/fixtures/m6_soc_scenarios.json`, fixture version `m6-soc-synthetic-v2`, 16 scenarios.
- Fixture SHA-256: `a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e`.
- Workflow: [#53173337699](https://github.com/Shrulex/chain2wire-soc/actions/runs/53173337699), PR-head run passed; artifact [#18415377153](https://github.com/Shrulex/chain2wire-soc/actions/runs/53173337699/artifacts/18415377153), ZIP SHA-256 `85fe5c87b13c00189028a222d407f335fa04c42836a0ad0f139408a319a571ea`.
- Runner: `m6-synthetic-ablation-runner-0.2.0`, seed 42.
- Results: explicit identifier precision/recall/F1 1.000/1.000/1.000; scenario-only 0.875/1.000/0.933; score-only triage accuracy 0.500; cross-layer/no-verifier 0.625; full triad 1.000 with 50% human-review rate; synthetic TTA frozen/adapted benign FPR 1.000/0.000 and recall 1.000/1.000.
- Interpretation: repository-authored fixture labels and 16 rows are not independent groups. These are code-path/regression outputs, not accuracy, FPR reduction, analyst utility or central-hypothesis evidence.
- Status: **executed; synthetic-only; not research-admitted**.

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

## M5 independent research evaluations — not yet executed

| Experiment | Planned comparison | Primary measures | Status |
|---|---|---|---|
| M5-E1 provenance correlation | explicit PR/commit/build/container/evidence keys vs scenario-only grouping baseline | edge precision, edge recall, false causal links | Planned; no dataset/results |
| M5-E2 dialectical triage | Investigator only vs Investigator+Challenger vs full triad | decision accuracy, false escalation, false dismissal, human-review rate, evidence completeness, latency | Planned; no dataset/results |
| M5-E3 verification gate | triage with vs without deterministic verdicts across all five verdict states | decision accuracy, false dismissal, unresolved cases | Planned; no dataset/results |
| M5-E4 orchestration parity | direct deterministic node calls vs LangGraph using identical functions | output parity, orchestration latency | Planned; no results |

These entries register future experiments only. No metrics, performance improvements, or benchmark conclusions have been observed.

## M6 synthetic mechanism ablations — executed on exact main; independent research pending

| Experiment | Comparison | Primary measures | Status |
|---|---|---|---|
| M6-E1 provenance | explicit identifier matching vs scenario-only grouping; isolated score-OR comparator on labeled rows | edge precision/recall/F1, false links, binary precision/recall | Executed on v2 synthetic fixture; not research-admitted |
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

## 2026-12-11 — Operational integration verification (not ML experiments)

These records test data handling, transport, persistence and recovery. They must not be reported as model/detector performance results.

| Area | Verified behavior | Evidence | Claim boundary |
|---|---|---|---|
| M4 fixed-fixture verification | Docker/strace worker: 20 tests; Foundry local-EVM verifier: 10 tests; five typed package fixtures and vulnerable/patched vault pair | docs/sandbox/M4_INTEGRATION_RESULTS.md; workflow runs 48554421499 and 48554343795 | Fixed repository-owned fixtures only; not arbitrary-malware safety or real-world detection |
| OpenSSF package intelligence | Pinned report admission, per-file hashes, local import and exact-version SBOM API candidate | PR #83/#84; merged commits ab5ddca / 1d57be8; real admission and real-artifact-to-SOC check passed | Positive-only upstream reports; no benign negatives; analyst review only; no model training |
| Redpanda transport | mTLS broker listeners, distinct service principals, topic/group ACLs, real typed relay and quarantine | PR #85; merged 71b47fdb; live Redpanda runtime passed | Single-node disposable broker; not production PKI or multi-broker HA |
| SQLite idempotency | Four concurrent duplicate/conflict race cases using 12 independent store instances | PR #86; merged c61b8c88; full CPU suite passed | Same-host multi-connection correctness only |
| Sigma ATT&CK context | Rule-authored tactic/technique tags retained through match API and dashboard | PR #87; merged 25be0241; full CI/public Sigma smoke passed | Rule metadata, not event-inferred technique detection |
| API read/write controls | Separate read/write tokens and bounded in-process write token bucket | PR #89; merged d992e711; security tests passed | Not distributed throttling, WAF or RBAC |
| SOC API failure recovery | Stop API; retry exact message without advancing offset; restart and persist once | PR #90; merged e35049d2; live run reported offset 2 → 2 → 3 | One single-node API outage; no HA/production SLA |
| Ingestion backup/restore | Encrypted/plaintext online snapshot, integrity checks, restore to new path | PR #92; merged acaa820c; full test run 468 passed / 11 skipped | Manual local backups only; no off-site or scheduled retention |

No result in this table changes the M6 synthetic metrics or constitutes a public-data model benchmark. The M7 public training/evaluation gate remains closed until a license-reviewed, label-adjudicated, group-disjoint dataset is imported and predictions are evaluated.


## Planned OpTC corrected-release feasibility and label-sensitivity study — not executed

### EXP-20261214-OPTC-CORRECTED-GATE — corrected OpTC source and label audit

- Hypothesis: using the corrected OpTC release and explicit source-native host/network label provenance enables a more reproducible H1 feasibility assessment than using the original archive and its coarse red-team narrative alone.
- Ablation family: exploratory data/label provenance audit; not a detector benchmark.
- Dataset: corrected OpTC Version 1.0, DOI `10.57745/UXCWOC`; original Five Directions OpTC retained only as upstream comparison.
- Rights: Custom Dataset Terms must be reviewed before acquisition; no terms accepted and no data downloaded.
- Required evidence: exact Data Gouv file IDs, archive/member inventory, byte sizes, source checksums, correction-script version/hash, original-to-corrected lineage, label construction method, host/network scope, disputed and unknown records.
- Primary outputs: label coverage; network-only and host-only counts; missing/duplicate identifier rates; correction effects; exact-ID join coverage; source-native label agreement; label sensitivity and leakage inventory.
- Split: host/scenario/process-lineage disjoint with a chronological holdout; never split original/corrected derivatives across train and test.
- Command / metrics: not available until a legal, complete and bounded sample is approved and staged. The current profiler does not accept TAR directly.
- Status: **planned / not run**. No Chain2Wire detection metric, no OpTC admission and no model training.
- Gate: if a complete labelled attack/background slice cannot be staged with current free resources and lawful terms, record a negative feasibility result and keep H1 open.

## EXP-20270102-M6-SYNTHETIC-MAIN — exact-main reproducibility

- Git commit SHA: `f6291ba61df6ed425c2aadc775af8619a3ddc73f`.
- Workflow: [#53186899696](https://github.com/Shrulex/chain2wire-soc/actions/runs/53186899696), passed.
- Artifact: [#18420296895](https://github.com/Shrulex/chain2wire-soc/actions/runs/53186899696/artifacts/18420296895), ZIP digest `sha256:4309a39824b37c3d291a9d994a8a5230842ef17a86081c720800aef90ef61400`.
- Fixture: `m6-soc-synthetic-v2`, 16 repository-authored scenarios, SHA-256 `a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e`.
- Explicit identifier link precision/recall/F1: 1.000/1.000/1.000 (14 TP, 0 FP, 0 FN, 2 TN); scenario-only grouping F1 0.933 (2 false links).
- Triage accuracy: score-only 0.500; cross-layer without verifier 0.625; full deterministic triad 1.000, with 50% routed to human review.
- Synthetic gated-TTA: benign FPR 1.000 frozen vs 0.000 adapted; attack recall 1.000 in both. Drift was injected, not detected by KSWIN.
- Interpretation: deterministic fixture regression only; no independent labels, no independent groups, no public-data efficacy, no real SOC FPR reduction and no analyst-utility evidence.


## EXP-20270102-TQHC2-NODE-FEATURE-ABLATION — exact-main primary stage

- Main SHA: `baf1fa26040ddc7b8b854052aaaeb495173c4db2`.
- Workflow: [#53189280254](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254); the primary TQH-C2 training/ablation stage completed and emitted a report, but the workflow failed in the downstream CESNET benign consumer due to a changed checkpoint filename.
- Artifact: [#18421361733](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254/artifacts/18421361733), ZIP SHA-256 `0624ee4235a7584ef99c7844891b1026ee2f6444c760151f70e2a301ccfd4e88`.
- Dataset: TQH-C2 v1.2.5, CC BY 4.0; capture-disjoint train/validation/test split; 12 Testbed D capture groups; 9,227 target test flows. Reconnaissance rows excluded because the binary published label encodes C2 only.
- Arms: full GraphSAGE and four pre-registered node-feature-family removals (flow volume, byte volume, endpoint diversity, duration/rate), each retrained for seeds 42/43/44; matched-feature logistic and histogram-gradient-boosting baselines.
- Full GraphSAGE F1 by seed: 0.9652, 0.9640, 0.9882 (mean 0.9725). Matched logistic F1 0.9761; matched HGB F1 0.9554.
- Paired group bootstrap (20,000 resamples, 12 capture groups): GraphSAGE-minus-logistic intervals are seed-sensitive; seed 42 and 43 means negative, seed 44 positive. GraphSAGE-minus-HGB intervals cross zero for all seeds.
- Node-family removals show inconsistent effects across seeds; flow-volume removal causes a severe seed-43 drop (F1 delta -0.8022) but is slightly positive in seed 44. Do not infer a stable feature ranking from these test results.
- Interpretation: flow-interaction graph sensitivity study only; it is not cross-layer PR/build/container provenance and does not support a stable graph advantage over matched tabular baselines.
- Status: **primary experiment stage completed; end-to-end workflow failed downstream on checkpoint filename compatibility; rerun pending PR #386**.


## EXP-20270102-M6-SYNTHETIC-MAIN-REPEAT — post-PR-#386 exact-main reproduction

- Git main SHA: `b5b215f02df3486af704369d40ba4e5261da12ab`.
- Workflow: [#53190235218](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218), passed.
- Artifact: [#18421891267](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218/artifacts/18421891267), ZIP SHA-256 `06852fcaad5a161bf9ca1c16b282fb622891beb8e4d7ecb74932bf373d402a07`.
- Fixture hash, result-content hash and summary-content hash exactly match the earlier exact-main run #53186899696. This independently confirms deterministic artifact content across the two commits; the ZIP digest differs because archive timestamps differ.
- Interpretation: synthetic-only mechanism/regression evidence; no independent labels or external accuracy claim.


## EXP-20270102-EC02 — exact-main artifact and CI audit snapshot

- **Main SHA:** `ec02b28eb751a10737966e71e48b36063e408dd2`.
- **CI scope:** 17 push-triggered workflows returned at observation; all had exact head SHA `ec02b28eb751a10737966e71e48b36063e408dd2`; 16 success, 1 in progress (Bastet/ICJ #53199098722), 0 pending, 0 failed. GraphSAGE #53199098856 and Dual-runtime Compose #53199098857 subsequently passed. The run table is maintained in README and the execution ledger.
- **R4:** workflow #53199098633 passed; artifact ZIP SHA-256 `61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae`; held-out recall 2.2912%, FPR 1.3384%, precision 26.0116%, F1 0.0421. No detection lift; TTA disabled.
- **M6:** workflow #53199098719 passed; artifact ZIP SHA-256 `3034bc57485fb2e97bcab0e0a620f724cd26ae205062dbe7dba0b6b3b05b9337`; fixture/results/summary hashes are recorded in the manifest and M5 status report. Synthetic-only mechanism evidence.
- **GraphSAGE and ICJ:** new exact-main workflows were still in progress; no result is inferred or scored from incomplete runs.
- **Interpretation:** current evidence confirms a partial green exact-main matrix, not complete release readiness or production acceptance.


## EXP-20270102-GRAPHSAGE-EXACT-MAIN — matched-feature and node-family ablations

- Git main SHA: `ec02b28eb751a10737966e71e48b36063e408dd2`.
- PR lineage: #384 node-feature-family ablations merged as `baf1fa26040ddc7b8b854052aaaeb495173c4db2`; #386 checkpoint compatibility fix merged as `b5b215f02df3486af704369d40ba4e5261da12ab`.
- Workflow: [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856), success.
- Artifact: [#18426325640](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856/artifacts/18426325640), ZIP SHA-256 `2db60b5c4fb316769faebe2de2b79ec19a6e615479bcff35e301aeeae30bf136`.
- Report JSON SHA-256 `2b46dca05eeabfac47a047a9c92bd8349edbffbb595a871c70227e9156f072a1`; matched baseline JSON `f465976ee4d725bf2ddf6000a9a44123158e1cb624648bc3e4014f1b169e6fea`; predictions CSV `75ab7831a3625a92c2e14e57413e5fb97f301944ee2bf2a8524d072200c0a477`.
- Checkpoint integrity: three full checkpoints plus twelve ablation checkpoints; all 15 file digests match the report manifest.
- Dataset: TQH-C2 1.2.5 CC BY 4.0; 33 train, 3 validation and 12 held-out capture groups; 9,227 Testbed D target flows; 29 matched features; validation-only thresholds; 20,000-resample paired bootstrap over 12 capture groups.
- Full GraphSAGE F1 by seed: 0.96524, 0.96399, 0.98816. Matched logistic F1 0.97606; matched HGB F1 0.95543. Versus logistic: seed42 delta -0.00685 (95% -0.02690,+0.03595); seed43 -0.01590 (-0.05309,-0.00239); seed44 +0.01583 (+0.00247,+0.05277). Versus HGB, all three intervals cross zero.
- Feature-family ablation effects vary by seed; e.g. removing flow-volume features yields F1 deltas -0.0276, -0.8022, +0.0150 across seeds 42/43/44. No stable feature-family importance claim.
- CESNET: known-service benign only, 80,013 flows, no attack labels; GraphSAGE frozen FPR 78.8984%, calibrated 4.8193% vs edge-logistic 4.8143%; attack recall not estimable.
- Interpretation: checkpoint compatibility fixed and exact-main run passed, but graph advantage remains seed-sensitive/inconclusive; Testbed D shares the Merlin C2 family with train Testbed B and does not test the central cross-layer provenance graph.


## EXP-20270102-EC02-CI-POLL — completed exact-main follow-up

At a later poll, GraphSAGE #53199098856 and Dual-runtime Compose #53199098857 completed successfully on exact main `ec02b28eb751a10737966e71e48b36063e408dd2`. The matrix advanced to 16/17 success; only Bastet/ICJ #53199098722 remained in progress. Release-gate run [#53200926984](https://github.com/Shrulex/chain2wire-soc/actions/runs/53200926984) explicitly recorded WAITING for that run and skipped publication. This is not a failed run, but it also does not count as release success.


## EXP-20270102-R3-BASTET-EXACT-MAIN

The exact-main Bastet/ICJ run [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) completed successfully on `ec02b28eb751a10737966e71e48b36063e408dd2`. Artifact [#18426638122](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722/artifacts/18426638122) has SHA-256 `8fc273fb64069bd62ad224ff0e45148cead46532b5111da38459f4fd8b61227a`. The available CC BY-NC 4.0 Bastet export has 572 tagged rows versus 849 annotations described in the paper; the evaluated set is 166 single-tag examples across 42 repository groups. A predeclared order-stability/selective-precision gate failed in all four folds and abstained on all 166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000). TF-IDF Macro-F1 was 0.28155 (group-bootstrap CI 0.22906–0.33929); text-only Qwen 0.08953 (0.04841–0.12998). In 20,000 paired repository-group bootstrap resamples, ICJ-minus-TF-IDF Δ was −0.27973 (95% CI −0.33875 to −0.23132); ICJ-minus-Qwen Δ was −0.09078 (−0.13710 to −0.04983). This is a negative vulnerability-taxonomy result, not SOC incident-triage ground truth.


## 2 January 2027 — exact-main closeout audit

- Main `ec02b28eb751a10737966e71e48b36063e408dd2`: all 17 push-triggered workflows completed successfully on the exact SHA (15 mandatory gates plus two additional workflows).
- Release gate [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490): WAITING solely because PR #388 remained open after all mandatory and push workflows passed; publication skipped, RC.8 absent.
- Bastet/ICJ [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722): complete success with calibrated ICJ abstaining on all 166 held-out findings; Macro-F1 0.000, coverage 0%, human review 100%; TF-IDF Macro-F1 0.28155, text-only Qwen 0.08953. Retain as a negative result, not a SOC detection claim.
- The TTA [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633), GraphSAGE [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856), dual-runtime [#53199098857](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098857), clean-clone [#53199098970](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098970), DB backup [#53199098684](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098684), broker HA [#53199098697](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098697), OIDC/RBAC [#53199098810](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098810), TLS [#53199099013](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199099013), Kubernetes [#53199098669](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098669), security [#53199098731](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098731), CISA KEV [#53199098911](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098911), GNN tests [#53199098715](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098715), provenance [#53199098671](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098671), synthetic ablation [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719), and evidence integrity [#53199098680](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098680) also passed on the same SHA.
