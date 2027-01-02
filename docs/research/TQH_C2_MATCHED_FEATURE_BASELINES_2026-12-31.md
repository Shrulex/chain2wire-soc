# TQH-C2 GraphSAGE versus matched-feature tabular baselines

**Evidence type:** exact-PR-head experimental result; not yet a post-merge main result.  
**Experiment source commit:** `f0fe493c0c288f16db4aece4109bf40aa226303e`.  
**Workflow:** [TQH-C2 held-out flow interaction GraphSAGE evaluation #52900425961](https://github.com/Shrulex/chain2wire-soc/actions/runs/52900425961) — success.  
**Artifact:** [tqh-c2-graphsage-and-cesnet-benign-results #18303203771](https://github.com/Shrulex/chain2wire-soc/actions/runs/52900425961/artifacts/18303203771).  
**Artifact ZIP SHA-256:** `d1b151c12a806c12fa41c5e59cdd4677665e31960252604ea19d31da484eae86`.  
**GraphSAGE report SHA-256:** `7771261c649dcbe197ef50a79194e3cf2439dfa019a005464e4674f4ab898f0a`.  
**Matched tabular baseline report SHA-256:** `f465976ee4d725bf2ddf6000a9a44123158e1cb624648bc3e4014f1b169e6fea`.  
**Predictions CSV SHA-256:** `7245b3e4dea23fe8b6216aec062beabf42c60d42118bba131fe23f2f135cd259`.  
**CESNET benign-transfer report SHA-256:** `0242930f7614cea65fd07fa94865241028febd8f56f5fdcc09947f1089de9449`.

> Re-run this experiment on the exact post-merge `main` SHA before treating these values as the canonical release snapshot. The result below is the completed PR-head run, not evidence that the current `main` already contains the experiment.

## 1 January 2027 exact-main replication

**Exact main SHA:** a9abc98ccb474273fb3d4523e314c965a54f038e  
**Workflow:** [TQH-C2 held-out flow interaction GraphSAGE evaluation #53172457252](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457252) — completed successfully.  
**Artifact:** [tqh-c2-graphsage-and-cesnet-benign-results #18415316552](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457252/artifacts/18415316552).  
**Artifact ZIP SHA-256:** 031a03e342be525337291158160a9eafe8d33fc89ea621b7fe610bac8c8566fb.  
**GraphSAGE report SHA-256:** 9d1060b7ed72dcc29d5794201d1857c906277041a06b0715ffc0059e88782b70.

The exact-main replication retains the seed-level held-out Testbed D metrics already reported above: GraphSAGE seeds 42/43/44 F1 0.9652/0.9640/0.9934; matched logistic F1 0.9761; matched histogram gradient boosting F1 0.9554. The paired 20,000-resample, 12-capture-group intervals remain seed-sensitive: GraphSAGE seed 42 vs logistic mean delta -0.00685 (95% -0.02690 to +0.03595); seed 43 -0.01590 (95% -0.05309 to -0.00239); seed 44 +0.02272 (95% +0.00458 to +0.07283). Against histogram gradient boosting, all three intervals cross zero. The evidence still does not establish a stable graph advantage.

The exact-main CESNET known-service benign transfer test also reproduces the near-equal temporal-calibrated FPRs: GraphSAGE 4.8193% (day-group bootstrap 95% 3.8998%–5.4588%) versus edge-only logistic 4.8143% (95% 4.6269%–4.9680%). Attack recall remains not estimable because CESNET has no attack labels. The uncalibrated/frozen GraphSAGE benign FPR is 78.8984%; do not conceal this with only the calibrated number.

The report retains the same scope boundaries: TQH-C2 is a flow-interaction graph and does not test PR/build/container provenance; the shared Merlin C2 family and 12 held-out capture groups limit generalization; no edge-type or node-feature ablation is included in this run. The new graph ablation protocol specifies these missing studies, but they remain unexecuted pending an admitted cohort and pre-registered execution.

## 1. Why a matched-feature comparison was required

The earlier TQH-C2 comparator was edge-only logistic regression with five standardized per-flow attributes. GraphSAGE additionally received endpoint context derived from the first 20% chronological warmup flows in each capture and performed message passing. This is a different feature view, so a direct performance comparison was not feature-matched.

This evaluation preserves the original edge-only baseline and adds two non-graph comparators that receive the same 29 numerical input features as GraphSAGE:

- 5 standardized flow-edge features: log total bytes, log total packets, log duration, log packets/second and directional byte ratio.
- 8 source endpoint warmup aggregates and 8 destination endpoint warmup aggregates.
- 8 absolute source/destination endpoint deltas.

The logistic and histogram-gradient-boosting models do not receive adjacency, graph topology, neighbor aggregation or message passing. Endpoint context uses only the chronological warmup flows; target-flow values are used only as their own edge features. The model scaler state is fit on the training captures and applied unchanged to validation and test.

## 2. Dataset, split and label semantics

The publisher dataset is TQH-C2, version 1.2.5, [Zenodo DOI 10.5281/zenodo.23905375](https://doi.org/10.5281/zenodo.23905375), licensed CC BY 4.0. The artifact verifies the publisher MD5 values and records SHA-256 hashes for both downloaded archives.

| Split | Profiles | Captures | Target flows | Context warmup flows |
|---|---|---:|---:|---:|
| Train | A, B, C | 33 | 99,816 | 24,934 |
| Validation | held validation captures from A/B/C | 3 | 12,487 | 3,120 |
| Held-out test | D | 12 | 9,227 | 2,301 |

Each capture uses a 20% chronological warmup for endpoint aggregates. Testbed D contains 1,453 malicious C2 target flows and 7,774 benign target flows (9,227 total). The published target encodes C2: malicious reconnaissance rows are excluded (690 train, 190 validation, 0 test), not relabeled benign or malicious C2. The test profiles are capture-disjoint from train/validation.

**Generalization caveat:** Testbed D shares the Merlin C2 family with training Testbed B. This is a controlled cross-profile test, not a fully independent-adversary, enterprise-network or production-stream evaluation. The workflow is not an evaluation of R1's cross-layer PR/build/container provenance graph and does not close R1 or R2.

## 3. Model selection and uncertainty protocol

All three model families use the same capture-disjoint partitions. Logistic regression and histogram gradient boosting are fit on training captures. GraphSAGE is trained with three fixed seeds (42, 43, 44). No test labels or test metrics are used for threshold/model selection.

For each model, the decision threshold is selected on validation only by maximizing recall subject to validation FPR at or below 0.05. Fixed non-graph configurations:

- Logistic regression: balanced class weights, `max_iter=2000`, `solver=liblinear`, `random_state=42`.
- Histogram gradient boosting: balanced class weights, learning rate 0.06, 150 iterations, 15 max leaf nodes, minimum leaf size 50, L2 regularization 1.0, `random_state=42`, `early_stopping=False`.

The gradient-boosting row-random internal early-stopping split is disabled so it cannot bypass the capture-disjoint outer validation design.

Uncertainty for individual test metrics is estimated by a test-capture group bootstrap. Pairwise comparison uses a paired 20,000-replicate bootstrap over the same 12 held-out capture groups for each model pair, seed 20261231. These intervals describe variation over the available capture groups; only 12 groups are available, and they do not establish performance across independent adversaries or networks.

## 4. Held-out Testbed D results

### Point metrics

| Model | Test F1 | Precision | Recall | FPR | Accuracy | Average precision |
|---|---:|---:|---:|---:|---:|---:|
| Original edge-only logistic (5 features) | 0.0000 | 0.0000 | 0.0000 | 0.01312 | 0.8315 | 0.2606 |
| Matched-feature logistic (29 features) | 0.9761 | 0.9993 | 0.9539 | 0.000129 | 0.9926 | 0.9998 |
| Matched-feature histogram gradient boosting (29 features) | 0.9554 | 1.0000 | 0.9147 | 0.000000 | 0.9866 | 1.0000 |
| GraphSAGE seed 42 | 0.9652 | 0.9470 | 0.9842 | 0.010291 | 0.9888 | 0.9559 |
| GraphSAGE seed 43 | 0.9640 | 1.0000 | 0.9305 | 0.000000 | 0.9891 | 1.0000 |
| GraphSAGE seed 44 | 0.9934 | 1.0000 | 0.9869 | 0.000000 | 0.9979 | 1.0000 |

The original five-feature edge-only logistic baseline's zero recall/F1 at its validation-selected operating threshold underscores why it is not a fair feature-matched comparator. It remains preserved as an earlier comparator, including for the existing CESNET workflow; it is not used to support a claim of graph superiority here.

Matched logistic has the highest point F1 of the fixed tabular comparators (0.9761). GraphSAGE varies across seeds: 0.9652, 0.9640 and 0.9934. The descriptive mean of the three GraphSAGE F1 values is 0.9742; this mean is not a pooled capture-level model and is not assigned a new pooled confidence interval.

### Test-capture bootstrap intervals

| Model | F1 95% interval | Recall 95% interval | FPR 95% interval |
|---|---:|---:|---:|
| Matched logistic | 0.9063–0.9932 | 0.8286–0.9866 | 0.0000–0.00044 |
| Matched histogram gradient boosting | 0.9464–0.9750 | 0.8983–0.9512 | 0.0000–0.0000 |
| GraphSAGE seed 42 | 0.9304–0.9757 | 0.9809–0.9896 | 0.00654–0.01564 |
| GraphSAGE seed 43 | 0.8469–0.9892 | 0.7346–0.9786 | 0.0000–0.0000 |
| GraphSAGE seed 44 | 0.9748–0.9994 | 0.9508–0.9987 | 0.0000–0.0000 |

### Paired capture-group bootstrap: GraphSAGE minus matched tabular model

Each row uses 20,000 paired resamples over the same 12 held-out capture groups. Positive deltas favour GraphSAGE.

| GraphSAGE seed | Comparator | Mean F1 delta | Paired 95% interval | P(delta > 0) |
|---|---|---:|---:|---:|
| 42 | Matched logistic | -0.00685 | -0.02690 to +0.03595 | 0.2088 |
| 43 | Matched logistic | -0.01590 | -0.05309 to -0.00239 | 0.0000 |
| 44 | Matched logistic | +0.02272 | +0.00458 to +0.07283 | 1.0000 |
| 42 | Matched histogram gradient boosting | +0.00480 | -0.04613 to +0.02726 | 0.7115 |
| 43 | Matched histogram gradient boosting | -0.00424 | -0.12035 to +0.03843 | 0.6013 |
| 44 | Matched histogram gradient boosting | +0.03438 | -0.00085 to +0.04986 | 0.9732 |

## 5. Interpretation

This experiment does not establish a stable GraphSAGE advantage.

- Against matched logistic regression, seed 43 is significantly below the comparator under the paired capture bootstrap, while seed 44 is significantly above it; seed 42 is unresolved. The direction changes with model seed.
- Against matched histogram gradient boosting, all three paired 95% intervals include zero. Seed 44 is close to but still crosses zero at the lower endpoint.
- The descriptive three-seed mean GraphSAGE F1 (0.9742) is slightly below matched logistic F1 (0.9761) and above matched gradient-boosting F1 (0.9554), but a descriptive mean is not a paired inferential result.
- The original edge-only baseline is substantially weaker because it omits endpoint context available to GraphSAGE; this demonstrates comparator feature mismatch, not a graph benefit.
- Twelve test capture groups and the shared Merlin C2 family limit claims about independent network environments or adversaries.

**Research conclusion:** preserve the result as a seed-sensitive, inconclusive graph-versus-matched-tabular comparison. Do not claim message passing improves detection, do not substitute these TQH-C2 flow findings for R1 provenance-graph efficacy, and do not tune thresholds against the held-out test to improve the comparison.

## 6. Separate CESNET benign-transfer check

The same workflow ran a separate known-service CESNET-QUIC22 benign-only temporal test. It calibrated on earlier weeks W-2022-44 through W-2022-46 and evaluated the later untouched W-2022-47 week. This is temporal calibration on separate earlier benign data, not a test-week threshold search.

- GraphSAGE held-out W47 benign FPR: 4.8193%; day-cluster bootstrap 95% interval 3.8998%–5.4588%.
- Edge-only logistic held-out W47 benign FPR: 4.8143%; day-cluster bootstrap 95% interval 4.6269%–4.9680%.
- No general benign-transfer advantage is demonstrated.
- CESNET contains known service/application labels, not attack labels; attack recall and poisoning rates are not estimable.
- The evaluated known-service cohort excludes the three background classes; this result does not describe unknown/background QUIC traffic.

## 7. Reproduction and artifact manifest

Workflow run and artifact links above pin the exact source commit and report. The ZIP contains:

- `tqh-c2-gnn/edge-logistic-baseline.json` — preserved original five-feature baseline.
- `tqh-c2-gnn/matched-feature-tabular-baselines.json` — new 29-feature non-graph comparators and point metrics.
- `tqh-c2-gnn/tqh-c2-graphsage-report.json` — split manifest, model protocol, seed-level metrics and paired bootstrap results.
- `tqh-c2-gnn/tqh-c2-graphsage-predictions.csv` — anonymized capture IDs, labels and per-model probabilities.
- Three GraphSAGE seed checkpoints.
- `cesnet-independent-benign/cesnet-quic22-independent-benign-fpr.json` — independent known-service benign-only calibration/test analysis.

Reproduce from the matching source commit using the workflow [tqh-c2-gnn.yml](../../.github/workflows/tqh-c2-gnn.yml). The workflow uses a CPU PyTorch stack, fixed package versions and licensed dataset archive hashes. The report includes model/checkpoint hashes; do not substitute newly downloaded or differently versioned inputs without recording a new experiment.

**Status boundary:** the exact-PR-head workflow succeeded. Once PR #376 is merged, rerun the workflow on the exact merge/main SHA and replace this as the canonical main-branch evidence if the result differs. These results do not close R1, R2, R3, R4 or Track C production acceptance.


## 2 January 2027 exact-main feature-family ablation addendum

**Main SHA:** `baf1fa26040ddc7b8b854052aaaeb495173c4db2`.  
**Workflow:** [#53189280254](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254) (primary GraphSAGE/ablation stage completed; downstream CESNET consumer failed on the legacy checkpoint filename).  
**Artifact:** [#18421361733](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254/artifacts/18421361733), ZIP SHA-256 `0624ee4235a7584ef99c7844891b1026ee2f6444c760151f70e2a301ccfd4e88`.

The primary artifact includes full GraphSAGE seeds 42/43/44, all four node-feature-family ablations across all three seeds, paired 20,000-resample capture-group comparisons, matched-feature logistic and histogram-gradient-boosting baselines, and test predictions. Dataset and split semantics are detailed in [the graph ablation protocol](GRAPH_ABLATION_AND_PAIRED_EVALUATION_PROTOCOL.md).

The three-seed mean GraphSAGE F1 is 0.9725 versus matched-feature logistic 0.9761 and histogram-gradient-boosting 0.9554. Paired GraphSAGE-minus-logistic intervals change sign across seeds; the GraphSAGE-minus-HGB intervals cross zero in all three seeds. The node-family removal effects are also seed-sensitive, including a severe flow-volume seed-43 drop and opposite-signed byte-volume effects. No stable graph or feature-family advantage is established.

The workflow's final CESNET known-service benign transfer stage failed because the full-model checkpoint was emitted as `flow-graphsage-full-seed-42.pt`, while the downstream consumer expects `flow-graphsage-seed-42.pt`. PR #386 restores that filename and adds a regression test. Do not describe the entire workflow as passed until the exact-head rerun completes. The primary graph and feature-ablation results are recorded as a completed experiment stage, not as a successful end-to-end workflow.



### Complete node-feature-family ablation table

Each ablation removes one two-feature node family, retrains from scratch on the same capture-disjoint training groups and seed, selects its threshold on validation only, and is compared with the full model on the same 12 held-out Testbed D capture groups. Confidence intervals below are paired 20,000-resample group-bootstrap intervals for the difference in F1 (ablation minus full). They are not independent-sample intervals.

| Removed feature family | Seed | Ablation F1 | Mean paired ΔF1 | 95% paired CI for ΔF1 |
|---|---:|---:|---:|---:|
| Byte volume | 42 | 0.944206 | −0.024666 | [−0.061835, −0.007380] |
| Byte volume | 43 | 0.996226 | +0.043068 | [+0.007492, +0.142034] |
| Byte volume | 44 | 0.965468 | −0.030209 | [−0.103437, −0.003420] |
| Duration/rate | 42 | 0.963287 | −0.001110 | [−0.008066, +0.009380] |
| Duration/rate | 43 | 0.963804 | +0.000253 | [−0.002345, +0.005429] |
| Duration/rate | 44 | 0.960708 | −0.034880 | [−0.107433, −0.008519] |
| Endpoint diversity | 42 | 0.968990 | +0.006787 | [−0.009406, +0.040429] |
| Endpoint diversity | 43 | 0.994505 | +0.041533 | [+0.005502, +0.141674] |
| Endpoint diversity | 44 | 0.997587 | +0.013166 | [−0.000883, +0.050590] |
| Flow volume | 42 | 0.942650 | −0.027614 | [−0.086185, −0.000731] |
| Flow volume | 43 | 0.137179 | −0.802186 | [−0.923969, −0.500134] |
| Flow volume | 44 | 0.999656 | +0.014976 | [+0.001989, +0.050705] |

These estimates are visibly seed-dependent. The same feature removal can hurt one seed and help another; even some nominally non-zero bootstrap intervals reverse sign across seeds. The seed-43 flow-volume removal is a major collapse, but it does not prove universal causal feature importance. No single feature-family ranking or general graph advantage is inferred. This remains a homogeneous endpoint-interaction graph ablation, not a cross-layer repository/build/container provenance experiment.

## Post-PR-#386 exact-main rerun

PR #386 merged as `b5b215f02df3486af704369d40ba4e5261da12ab`, restoring the legacy full-model checkpoint filename required by the CESNET benign consumer. The exact-main GraphSAGE/feature-ablation workflow [#53190235071](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235071) is in progress at the 2 January 2027 19:52 UTC audit. Do not mark the end-to-end workflow passed until the GraphSAGE stage, CESNET benign transfer stage and artifact upload all complete successfully.


## Exact-main rerun sensitivity — 2 January 2027

A second exact-main run on `995eccbee2a79da5d605350603adfaac965971cf` completed successfully: [workflow #53260235904](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235904), [artifact #18450358496](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235904/artifacts), ZIP SHA-256 `c6a21b974d1d382dfba2eae2b9a0946f86ac3dc0f306bfa149508d6b435f3037`.

| Model/run | Seed 42 F1 | Seed 43 F1 | Seed 44 F1 |
|---|---:|---:|---:|
| Earlier exact-main #53199098856 | 0.9652379 | 0.9639929 | 0.9881616 |
| Rerun exact-main #53260235904 | 0.9652379 | 0.9639929 | 0.9934188 |

The seed-44 checkpoint SHA changed from `d1caf7271a75e2bd5470abbca88b9efe828e2cbd650733a4bdc9c6f247636b04` to `33f53b895706303782295620367aa399eac10d187f54a80f9953b12c97f8dc0e`. The two main commits differ only in documentation/ledger files; the TQH-C2 inputs are pinned. The cause of the seed-44 variation has not been isolated. The first two seeds match to the reported precision, but the seed-44 run is not bitwise reproducible. Retain both runs as separate observations; do not select the higher score or pool the two runs. This strengthens the seed/run-sensitivity limitation and does not change the conclusion: no stable GraphSAGE advantage over the matched tabular baselines is established.

The CESNET benign-only transfer result remains effectively unchanged: frozen GraphSAGE FPR 78.8984%; temporally calibrated GraphSAGE FPR 4.8193%; matched edge-logistic FPR 4.8143%. CESNET has no attack labels, so attack recall remains not estimable.

## Exact-main GraphSAGE and matched-feature ablation — 2 January 2027

**PRs:** #384 merged node-feature-family ablations (merge `baf1fa26040ddc7b8b854052aaaeb495173c4db2`); #386 restored the full-model checkpoint filename consumed by the CESNET evaluator (merge `b5b215f02df3486af704369d40ba4e5261da12ab`). Exact-main workflow [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) then completed successfully on `ec02b28eb751a10737966e71e48b36063e408dd2`.

**Artifact:** [#18426325640](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856/artifacts/18426325640), downloaded ZIP SHA-256 `2db60b5c4fb316769faebe2de2b79ec19a6e615479bcff35e301aeeae30bf136`, matching GitHub artifact metadata. Embedded report JSON SHA-256 `2b46dca05eeabfac47a047a9c92bd8349edbffbb595a871c70227e9156f072a1`; matched-feature baseline JSON `f465976ee4d725bf2ddf6000a9a44123158e1cb624648bc3e4014f1b169e6fea`; edge-only logistic baseline `fa6fa348ddae668740e236767eb3eca193c51395b3409ceddb7c978f5394111e`; prediction CSV `75ab7831a3625a92c2e14e57413e5fb97f301944ee2bf2a8524d072200c0a477`. The downloaded archive contains three full checkpoints and twelve ablation checkpoints; all 15 checkpoint SHA-256 values match the hashes in the report metadata.

**Dataset and protocol:** TQH-C2 v1.2.5, CC BY 4.0, record 23905375; train 33 captures, validation 3 captures, held-out Testbed D 12 captures / 9,227 target flows. Each capture reserves a chronological 20% warmup. All matched models receive the same 29 features (five flow features, eight source endpoint aggregates, eight destination endpoint aggregates, eight absolute deltas). Logistic and histogram-gradient-boosting do not receive adjacency or message passing. Thresholds are selected on validation only. Paired uncertainty uses 20,000 resamples of the same 12 capture groups.

| Model / seed | Test F1 | Test recall | Test FPR |
|---|---:|---:|---:|
| GraphSAGE seed 42 | 0.96524 | 0.98417 | 0.01029 |
| GraphSAGE seed 43 | 0.96399 | 0.93049 | 0.00000 |
| GraphSAGE seed 44 | 0.98816 | 0.97660 | 0.00000 |
| Matched logistic | 0.97606 | 0.95389 | 0.00013 |
| Matched histogram gradient boosting | 0.95543 | 0.91466 | 0.00000 |

GraphSAGE vs matched logistic paired F1 deltas by seed are −0.00685 (95% CI −0.02690 to +0.03595), −0.01590 (−0.05309 to −0.00239), and +0.01583 (+0.00247 to +0.05277). Against matched histogram gradient boosting, all three 95% intervals cross zero. This is seed-sensitive: seed 43 favours logistic, seed 44 favours GraphSAGE, seed 42 is inconclusive. No stable general graph advantage is established.

Node-feature-family removals were retrained from scratch for all three seeds, with thresholds selected on validation and paired 12-capture bootstrap. The ablation-minus-full deltas also vary materially by seed. Examples: removing flow-volume features changed F1 by −0.0276 (seed 42), −0.8022 (seed 43) and +0.0150 (seed 44); removing endpoint-diversity features changed F1 by +0.0068, +0.0415 and +0.0132. Other feature-family intervals also cross or reverse direction. These are sensitivity results, not robust causal feature importance.

CESNET benign transfer uses 80,013 known-service benign flows and no attack labels. Frozen GraphSAGE FPR was 78.8984%; after the predeclared temporal benign calibration it was 4.8193%, compared with 4.8143% for edge-only logistic. Attack recall is not estimable. Calibration makes the benign FPRs near-equal; it does not establish GraphSAGE superiority or TTA efficacy.

**Interpretation:** checkpoint compatibility is fixed and the exact-main pipeline now passes; the matched-feature graph comparison remains seed-sensitive and does not establish a stable graph advantage. Testbed D shares the Merlin C2 family with training Testbed B, and the endpoint-interaction graph is not the cross-layer PR/build/container provenance graph required by the central thesis.