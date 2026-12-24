# R4 — Causal TTA replay, drift seeds and poisoning stress results

**Workflow:** [#51561906477](https://github.com/Shrulex/chain2wire-soc/actions/runs/51561906477)  
**Evaluated commit:** `a9bf226d9afcdf571cec964cf182b578bd37e58c`  
**Artifact ID:** `17758800378` (`tqh-c2-held-out-tta-results`)

**Integrated candidate rerun:** [workflow #51563435312](https://github.com/Shrulex/chain2wire-soc/actions/runs/51563435312), artifact ID `17758462125`, passed with the same frozen-versus-adapted metrics and poisoning findings.

## Dataset and evaluation scope

- Chronological held-out TQH-C2 Testbed D replay.
- 11,528 evaluated flows; 12 attack captures.
- Frozen logistic classifier, train/validation split and operating threshold are held fixed.
- KSWIN randomness is varied across seeds 42, 43 and 44. The classifier is deterministic and is not retrained per seed.
- The testbed D capture family shares the Merlin C2 family with training Testbed B; this is not an independent attack-family benchmark.

## Frozen versus pseudo-label-gated TTA

All three KSWIN seeds produced identical frozen and pseudo-label-gated classifier metrics at the selected operating threshold:

| Metric | Frozen | Pseudo-label gated |
|---|---:|---:|
| Recall | 2.291% | 2.291% |
| FPR | 1.338% | 1.338% |
| Precision | 26.01% | 26.01% |
| F1 | 0.0421 | 0.0421 |

Group-bootstrap 95% intervals for the frozen/pseudo classifier were FPR 1.159–1.487% and recall 0–2.870%. The unchanged results mean the tested adaptation did not improve the detector on this held-out replay.

## Causal classifier-alert delay

Predictions are generated in timestamp order. Labels are consulted only after replay to identify the first labelled C2 flow in each capture; they are not supplied to the classifier or pseudo-label update path.

- 12/12 attack captures had at least one post-onset classifier alert.
- 0/12 had a classifier alert before the labelled attack onset.
- Median first post-onset classifier-alert delay: **234.93 seconds**.
- 95th percentile delay: **955.57 seconds**.

This is causal offline replay latency from labelled onset to an emitted classifier decision. It is not end-to-end production alert delivery latency.

## Poisoning and replay stress

The ordinary self-score pseudo-label gate accepted malicious samples in every KSWIN seed:

| KSWIN seed | Accepted pseudo-updates | Accepted malicious updates |
|---:|---:|---:|
| 42 | 23 | 3 |
| 43 | 25 | 4 |
| 44 | 14 | 1 |
| **Total** | **62** | **8** |

The bounded forced-drift replay used 1,964 held-out malicious feature rows repeated five times (9,820 attack update attempts). The confidence-only self-label gate accepted 100 updates (1.018%) before reaching its 100-update cap; the gate requiring trusted-benign confirmation accepted zero attack updates. This is a controlled stress test using the existing held-out capture, not an independently sampled attacker campaign.

## R4 interpretation

**Completed:** causal classifier-alert delay metric; multi-seed KSWIN replay with frozen-versus-adapted FPR/recall; forced-drift attack replay stress; explicit comparison against a trusted-feedback gate.

**Negative result:** TTA did not improve FPR or attack recall in this experiment. Pseudo-label self-training admitted 8 malicious updates across the three seeds, and the forced replay admitted 100 attack updates before its cap. Do not claim safe online adaptation or improved detection.

**Still open:** independent attack-family benchmark, independent analyst-confirmed benign feedback, online rollback/recovery under adversarial label corruption, and end-to-end production alert delivery latency.
