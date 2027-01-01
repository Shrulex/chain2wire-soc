# Graph topology and provenance ablation protocol

**Status:** protocol frozen for future admitted datasets; current public-data runs do not establish the central cross-layer thesis.

## Scope separation

Three distinct evaluations must not be conflated:

1. TQH-C2 GraphSAGE: flow-interaction graph over an encrypted-flow cohort. Useful for graph transfer/drift and baseline comparisons; not PR/build/container provenance.
2. SynthChain v4 R1: multi-source runtime telemetry with partial source-line candidate linkage. Not admitted for supervised event-level metrics until independent lineage review and publisher/custodian semantics confirmation.
3. Chain2Wire cross-layer thesis: explicit PR/commit/build/container/runtime/verification provenance. No independently labelled, group-disjoint public cohort currently establishes this end-to-end.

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
