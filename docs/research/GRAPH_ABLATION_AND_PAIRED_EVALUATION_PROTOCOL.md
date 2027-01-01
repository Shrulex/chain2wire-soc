# Graph topology and provenance ablation protocol

**Status:** protocol frozen for future admitted datasets; current public-data runs do not establish the central cross-layer thesis.

## Scope separation

Three distinct evaluations must not be conflated:

1. TQH-C2 GraphSAGE: flow-interaction graph over an encrypted-flow cohort. Useful for graph transfer/drift and baseline comparisons; not PR/build/container provenance.
2. SynthChain v4 R1: multi-source runtime telemetry with partial source-line candidate linkage. Not admitted for supervised event-level metrics until independent lineage review and publisher/custodian semantics confirmation.
3. Chain2Wire cross-layer thesis: explicit PR/commit/build/container/runtime/verification provenance. No independently labelled, group-disjoint public cohort currently establishes this end-to-end.

## Completed topology/message-passing comparison — 1 January 2027

The current-main TQH-C2 run [#53172457252](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457252), artifact [#18415316552](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457252/artifacts/18415316552), executed a matched-feature no-message-passing comparison. GraphSAGE uses the capture-local warmup adjacency; the matched logistic and histogram-gradient-boosting baselines receive the same 29 edge/source/destination/delta features without adjacency or message passing. This is the available topology/message-passing ablation for the TQH-C2 homogeneous flow graph.

The paired 12-capture-group, 20,000-resample results are seed-sensitive:
- GraphSAGE seed 42 minus matched logistic F1: -0.00685, paired 95% interval -0.02690 to +0.03595.
- Seed 43 minus matched logistic: -0.01590, interval -0.05309 to -0.00239.
- Seed 44 minus matched logistic: +0.02272, interval +0.00458 to +0.07283.
- Against matched histogram gradient boosting, all three paired intervals cross zero.

The result is inconclusive, not a stable graph advantage. The exact-main CESNET known-service benign transfer test also gives near-identical temporal-calibrated FPR: GraphSAGE 4.8193% vs edge-only logistic 4.8143%; no attack labels are available.

The current graph is a single homogeneous endpoint-interaction relation. Therefore a process/file/build/container edge-type ablation is not defined for this dataset. Adding typed edge ablations to this flow graph would invent semantics. The node-feature-family ablation was merged in PR #384 and executed on exact main `baf1fa26040ddc7b8b854052aaaeb495173c4db2`. The primary GraphSAGE/ablation stage produced a complete report and artifact; the overall workflow subsequently failed in the downstream CESNET benign transfer step because the full-model checkpoint filename had changed. PR #386 restores the downstream filename contract. The public-data feature-family results below are valid outputs of the primary stage; the full workflow must be rerun after the fix. These feature-family tests cannot establish the cross-layer thesis. The cross-layer PR/build/container edge-family ablation remains blocked by lack of an admitted dataset with those edges and independent labels.

## Paired arms

Use identical source records, input fields, labels, group splits and frozen test cases:

- B0: strongest matched tabular baseline, including all permissible node/edge-derived features as tabular columns.
- G0: graph model with the same features and only pre-registered explicit edges.
- G1: G0 minus process-parent edges.
- G2: G0 minus stable flow/connection identity edges.
- G3: G0 minus file/hash/source-reference edges.
- G4: G0 minus PR/commit/build/container edges, when present in an admitted dataset.
- G5: G0 minus verifier-binding edges.
- G6: node-feature ablation, removing one pre-registered feature family at a time.
- G7: edge-type-only models, one relation family at a time, to identify dependence on any single relation.

All arms must use the same training/validation/test groups and model-selection budget. Do not tune on test data. Report hyperparameters, seeds, data hashes, model hashes, training code commit and failed runs.

## Leakage and grouping controls

- Split by the highest shared source group (scenario, repository, case, execution group, package family or host), not by event rows.
- Keep all derived copies and duplicate archives in one group.
- Freeze the split manifest before fitting.
- Freeze test predictions before labels are unblinded.
- Use paired group bootstrap/permutation tests with identical group resamples for every arm.
- Do not treat millions of events as independent samples.
- If fewer than 10 independent groups exist in either class, do not report inferential metrics; target 20+ per class with prospective power analysis.
- Unknown and ambiguous labels remain unknown and are excluded from binary scoring, with counts reported.

## Metrics

Where labels are admitted: macro-F1, precision, recall, FPR, calibration, coverage, abstention/human-review rate, per-group and per-source metrics, plus paired difference intervals. Report operational latency separately from statistical performance.

Where only positive IOC references exist: positive-only recall/coverage and source-line linkage completeness; no FPR, specificity or false-positive reduction.

## Pre-registered interpretation

- Graph value is supported only if G0 outperforms B0 on the same held-out groups with a paired interval that excludes zero for the predeclared primary metric, and does not breach the predeclared FPR/coverage constraints.
- If graph and tabular are indistinguishable, report no demonstrated graph advantage.
- If graph underperforms, retain the negative result and investigate edge/feature leakage without changing the held-out set.
- Edge ablations are explanatory; do not select the best edge family on test and then report it as confirmatory.
- A positive TQH-C2 flow-graph result cannot be extrapolated to contract/build/container provenance.

## Execution gate

The current-main GraphSAGE workflow is allowed to report flow-graph transfer results on its frozen benign/drift cohort. It cannot complete R1 or the cross-layer thesis. Do not run a supervised cross-layer graph benchmark until R1/R2 admission requirements are met.


## Exact-main node-feature-family ablations — 2 January 2027

- Main SHA: `baf1fa26040ddc7b8b854052aaaeb495173c4db2`.
- Workflow: [#53189280254](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254), overall **failure after primary experiment stage** because the downstream CESNET evaluator could not find the legacy full-model checkpoint filename.
- Primary experiment artifact: [#18421361733](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254/artifacts/18421361733), ZIP SHA-256 `0624ee4235a7584ef99c7844891b1026ee2f6444c760151f70e2a301ccfd4e88`.
- Dataset: TQH-C2 v1.2.5, CC BY 4.0; 33 training captures, 3 validation captures, 12 held-out Testbed D captures; 9,227 target test flows and 2,301 warmup context flows. First 20% chronological flows per capture form endpoint context; target/future flows are excluded from message-passing adjacency. Reconnaissance rows are excluded because the published binary label encodes C2 only.
- The v1.2.5 feature archive was retrieved from immutable v1.2.2 record 22732327 only where the exact publisher MD5 matched; the Testbed D feature archive came from v1.2.5 record 23905375. Both archive MD5 values matched the v1.2.5 manifest.

### Full model versus matched tabular baselines

| Model / seed | Test F1 | Test AP | Test FPR | Test recall |
|---|---:|---:|---:|---:|
| GraphSAGE seed 42 | 0.9652 | 0.9559 | 1.029% | 98.42% |
| GraphSAGE seed 43 | 0.9640 | 1.0000 | 0.000% | 93.05% |
| GraphSAGE seed 44 | 0.9882 | 1.0000 | 0.000% | 97.66% |
| Matched-feature logistic | 0.9761 | 0.9998 | 0.013% | 95.39% |
| Matched-feature histogram gradient boosting | 0.9554 | 1.0000 | 0.000% | 91.47% |

The GraphSAGE mean F1 across three seeds is 0.9725, slightly below matched logistic (0.9761) and above matched histogram gradient boosting (0.9554). Seed-matched paired 20,000-resample capture-group bootstrap deltas (GraphSAGE minus baseline) remain inconsistent: versus logistic, seed 42 -0.00685 (95% -0.02690 to +0.03595), seed 43 -0.01590 (-0.05309 to -0.00239), seed 44 +0.01583 (+0.00247 to +0.05277). Versus histogram gradient boosting, all three intervals cross zero. This does not establish a stable graph advantage.

### Node-feature-family ablation: paired F1 delta (ablation minus full GraphSAGE)

| Excluded family | Seed 42 | Seed 43 | Seed 44 |
|---|---:|---:|---:|
| Byte volume | -0.02467 [-0.06183, -0.00738] | +0.04307 [+0.00749, +0.14203] | -0.03021 [-0.10344, -0.00342] |
| Duration/rate | -0.00111 [-0.00807, +0.00938] | +0.00025 [-0.00235, +0.00543] | -0.03488 [-0.10743, -0.00852] |
| Endpoint diversity | +0.00679 [-0.00941, +0.04043] | +0.04153 [+0.00550, +0.14167] | +0.01317 [-0.00088, +0.05059] |
| Flow volume | -0.02761 [-0.08618, -0.00073] | -0.80219 [-0.92397, -0.50013] | +0.01498 [+0.00199, +0.05071] |

Each family was removed and retrained independently across seeds 42/43/44; thresholds were selected on the same validation captures only. The 12 held-out capture groups were paired across arms with 20,000 bootstrap resamples. The flow-volume seed-43 collapse and sign changes in byte-volume effects show substantial seed sensitivity. Do not select a feature family from these test outcomes or claim a general causal feature ranking.

**Interpretation:** the flow-interaction GraphSAGE experiment and its node-feature sensitivity analysis are now executed, but neither supports the central cross-layer provenance hypothesis. TQH-C2 has only a homogeneous endpoint-interaction relation; typed process/file/build/container edge ablations remain undefined here. The primary artifact is valid, but the full workflow must be rerun after PR #386 to restore CESNET checkpoint reuse.


## Checkpoint compatibility repair and post-fix rerun

PR #386 merged as `b5b215f02df3486af704369d40ba4e5261da12ab`. It restores `flow-graphsage-seed-42.pt` for the full model while retaining distinct ablation checkpoint names, and adds a regression test. The post-merge exact-source-baseline GraphSAGE workflow [#53190235071](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235071) passed. Its end-to-end artifact is [#18422676904](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235071/artifacts/18422676904), ZIP SHA-256 `8d8effd5cd60c62c1851f525cb28d6cc98c6104707c8b71fcd5a454c63f61cbf`. The checkpoint-consumer compatibility path is therefore verified on source baseline `b5b215f0`; the result remains a flow-interaction graph study and does not establish a cross-layer provenance advantage.
