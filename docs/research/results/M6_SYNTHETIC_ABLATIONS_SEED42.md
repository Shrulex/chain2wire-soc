# M6 Synthetic Ablation Results — Seed 42

**Execution:** GitHub Actions run #69, ID `47489680610`  
**Tested source commit:** `bb77d1cd464841fe29c287897fe17d6628a6c0c3`  
**Fixture:** `m6-soc-synthetic-v1`, 16 scenarios  
**Fixture SHA-256:** `bb156146a07d443cb68ceaf2c299750c9a14582d5d1cf746242031c4b078c8de`  
**Runner:** `m6-synthetic-ablation-runner-0.1.0`  
**Runtime:** Python 3.11.18, seed 42  
**Artifact:** `m6-synthetic-ablation-results`, artifact ID `15920370335`, ZIP SHA-256 `55e8f8ab09a72b9a171f0adb941ec55f70f1ccf70e269582530cf43d246b7db3` (14-day retention)

## M6-E1 — Provenance matching

| Comparator | Samples | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Explicit identifier matching | 16 | 14 | 0 | 0 | 2 | 1.000 | 1.000 | 1.000 |
| Scenario-only grouping | 16 | 14 | 2 | 0 | 0 | 0.875 | 1.000 | 0.933 |

The fixture contains 14 labelled cross-layer links and two unrelated code/flow pairs. Scenario-only grouping creates two false links; the explicit identifier comparator does not create an edge for those unrelated pairs.

The isolated detector score-OR baseline was measured only on the eight rows with binary attack/benign labels: 4 TP, 0 FP, 0 FN and 4 TN (precision/recall/F1 all 1.000). This small, deliberately separable fixture is not a meaningful detector benchmark.

## M6-E2 — Dialectical triage

| Comparator | Accuracy | False escalations | False dismissals | Human-review rate |
|---|---:|---:|---:|---:|
| Score threshold only | 0.500 | 4 | 4 | 0.000 |
| Cross-layer scores without verifier | 0.625 | 3 | 3 | 0.125 |
| Full Investigator/Challenger/Judge | 1.000 | 0 | 0 | 0.500 |

The full policy classified all 16 oracle-labelled fixture scenarios correctly: four ESCALATE_BLOCK, four DISMISS_FP and eight NEEDS_HUMAN. Its 50% human-review rate reflects the eight intentionally ambiguous cases in this tiny fixture.

## M6-E3 — Gated feature TTA mechanism test

| Metric | Frozen normalization | Gated feature TTA |
|---|---:|---:|
| Benign false-positive rate | 1.000 (40/40) | 0.000 (0/40) |
| Attack recall | 1.000 (10/10) | 1.000 (10/10) |

The adapter accepted 40 trusted fixture updates (the test harness set the benign-confirmation flag) and rejected all 10 untrusted attack updates. These are synthetic input labels, not independent human analyst confirmations. The drift signal was injected by the test; River KSWIN was not used to detect the shift.

## Interpretation limits

These are measured results on deterministic, repository-owned synthetic oracle fixtures. They demonstrate that the implemented code exercises the intended policy branches and that the output is reproducible for a fixed fixture/seed. They do **not** establish public-dataset generalization, production false-positive reduction, real-world encrypted-traffic performance, KSWIN detection delay, malware detection accuracy, or improved analyst productivity.

The fixture labels and thresholds are designed to test known conditions; they are not independent test-set labels sampled from an operational environment. The next research step is an independently labelled, license-audited dataset and session-/chronology-disjoint evaluation before any external performance claim.


## Fixture-version provenance clarification (24 December 2026)

The metrics above are the historical **v1** execution and must not be attributed to the current repository fixture. The current checked-in fixture is `m6-soc-synthetic-v2` (16 scenarios; see `eval/fixtures/m6_soc_scenarios.json`) and the current runner is `m6-synthetic-ablation-runner-0.2.0`. The v2 runner emits a fresh JSON result with fixture SHA-256 and per-scenario decisions, but the historical v1 artifact does not contain those v2 outputs. Regression coverage has been expanded to assert v2 fixture identity, full oracle-row accounting, per-scenario output shape, and trusted/untrusted TTA update counts. A fresh v2 metric table is intentionally not published until the current runner is executed in CI and its artifact/output is inspected. The v1 figures above remain historical and reproducible only against their recorded v1 fixture/source commit.
