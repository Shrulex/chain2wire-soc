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

The current graph is a single homogeneous endpoint-interaction relation. Therefore a process/file/build/container edge-type ablation is not defined for this dataset. Adding typed edge ablations to this flow graph would invent semantics. The node-feature-family ablation is implemented in `eval/run_tqh_c2_gnn.py` on a dedicated branch for exact-head validation. It retrains GraphSAGE after removing one pre-registered node-feature family at a time (flow volume, byte volume, endpoint diversity, duration/rate), with the same capture-disjoint train/validation/test groups and seed-matched full-model comparator. Each threshold is selected on validation only; held-out Testbed D is used only for final paired reporting. The workflow result is pending. These feature-family tests cannot establish the cross-layer thesis. The cross-layer PR/build/container edge-family ablation remains blocked by lack of an admitted dataset with those edges and independent labels.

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
