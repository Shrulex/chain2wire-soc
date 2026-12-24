# TQH-C2 GraphSAGE held-out evaluation and independent benign transfer

**Execution:** 24 December 2026  
**Source commit:** `0ddb655e945a0464d529c411162da7f0d20f0240`  
**Workflow:** [GitHub Actions run #51504835457](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504835457)  
**Artifact:** `tqh-c2-graphsage-and-cesnet-benign-results`, 712,290 bytes; archive SHA-256 `2d82046156d0c915e5a3a4449246c9006467067ddd87fe860823eba93a4d6c12`.

## Dataset admission and split

TQH-C2 v1.2.5, DOI [10.5281/zenodo.23905375](https://doi.org/10.5281/zenodo.23905375), is CC BY 4.0. The feature/label archives passed the publisher MD5 checks and were SHA-256 hashed. The admitted binary target is benign/benign_external versus malicious_c2. Rows labelled malicious_recon were excluded because the published `y` field encodes C2 specifically; they were not recoded as benign.

- Train: Testbeds A/B/C, 33 captures, 99,816 post-warmup target flows.
- Validation: A/B/C, 3 held-out captures, 12,487 target flows.
- Test: Testbed D, 12 captures, 9,227 target flows.
- Each capture uses the first 20% of chronologically ordered flows as graph context; only later 80% are prediction targets. Target/future flows are excluded from graph adjacency and node aggregates.
- IP addresses are ephemeral graph node keys, not model features and not persisted. Edge features are flow summaries; node features are aggregates from the warmup context.
- Testbed D is a transport/profile holdout, not an adversary-family holdout: the Merlin C2 family also appears in Testbed B.

## Held-out Testbed D results

Three fixed seeds were trained; validation selected each seed's threshold subject to validation FPR no greater than 5%. The held-out test set was evaluated once per seed.

| Seed | AP | F1 | Precision | Recall | FPR |
|---:|---:|---:|---:|---:|---:|
| 42 | 0.9559 | 0.9652 | 0.9470 | 0.9842 | 0.0103 |
| 43 | 1.0000 | 0.9640 | 1.0000 | 0.9305 | 0.0000 |
| 44 | 1.0000 | 0.9934 | 1.0000 | 0.9869 | 0.0000 |

Seed-42 group-bootstrap 95% intervals: F1 0.9304–0.9757; recall 0.9809–0.9896; FPR 0.0065–0.0156. Seed-43 and seed-44 intervals are in the raw report artifact.

The edge-only logistic baseline used the same flow summary features and validation-only threshold selection. On Testbed D it achieved AP 0.2606, F1 0, recall 0, and FPR 0.0131. This is a clear within-dataset advantage for the graph model in this particular controlled testbed split, but the zero-recall baseline and shared Merlin family constrain the strength of the claim.

## Independent CESNET-QUIC22 benign transfer

A frozen-threshold evaluation was run on 80,013 known-service benign QUIC flows from four weeks, 32 daily graph groups. Dataset DOI [10.5281/zenodo.7963302](https://doi.org/10.5281/zenodo.7963302), CC BY 4.0. Unknown/background service classes were excluded; this is a known-service benign cohort, not a full production benign population. No CESNET threshold tuning occurred.

| Model | Benign FPR | Day-cluster bootstrap 95% |
|---|---:|---:|
| TQH-trained GraphSAGE | 78.90% | 77.59–79.90% |
| TQH-trained edge logistic | 8.01% | 7.81–8.22% |

This is a substantial negative-transfer result. The GraphSAGE model that performed well on the held-out TQH profile does **not** generalize safely to this independent benign QUIC cohort at its frozen threshold. It must not be promoted as a general-purpose production detector. The simpler edge baseline transfers materially better on this benign-only test, although this test cannot estimate attack recall.

## Reproducibility and limits

The workflow ran graph construction/model tests, independent benign helper tests, three CPU training seeds, held-out evaluation, and the independent CESNET run. It retained three model checkpoints, predictions, report, logistic baseline, and CESNET FPR report. Raw IPs, ports, UIDs, payloads, SNI and user-agent values were not saved.

This completes a **scoped flow-edge GNN benchmark**, not the project's central cross-layer provenance-GNN claim. It does not establish enterprise SOC effectiveness, causal provenance, multi-stage incident detection, or broad generalization. The external benign result is explicitly adverse and is part of the finding, not an exception to hide.

## TQH-C2 gated TTA addendum

A separate TQH-C2 Testbed D chronological TTA experiment ran in [workflow #51504835384](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504835384), artifact SHA-256 `7c6b02d74cd58bf384af7a50204bc65047775ceefa13f48076b936d995710ae1`. On 11,528 held-out D flows, the frozen classifier at its validation-selected threshold had recall 0.0229 and FPR 0.0134. Pseudo-label-gated adaptation produced the same threshold metrics, accepted 23 updates including 3 attack-labelled flows, and did not improve ranking (AP 0.3231 vs frozen 0.3271). The oracle-confirmed-benign arm is a retrospective upper bound only and is not deployable feedback. This is a negative/neutral controlled-testbed TTA result, not evidence of independent-benign adaptation. CESNET-QUIC22 independent-benign testing was frozen-only; R4 remains open pending a disjoint CESNET adaptation/evaluation experiment with a defensible trust gate.

## Independent CESNET gated-TTA addendum

The same [run #51506601050](https://github.com/Shrulex/chain2wire-soc/actions/runs/51506601050) evaluated the TQH-trained edge logistic baseline with per-day bounded pseudo-label TTA on the 80,013-flow, 32-day CESNET known-service benign cohort. The dataset labels were used only for benign-cohort evaluation; updates used the model's own probability <= 0.15 and drift signals, not CESNET app labels or analyst feedback.

| Seed | Frozen benign FPR | Adapted benign FPR | Accepted pseudo-benign updates | Drift windows |
|---:|---:|---:|---:|---:|
| 42 | 8.0074% | 8.2187% | 91 | 217 |
| 43 | 8.0074% | 8.2487% | 89 | 200 |
| 44 | 8.0074% | 8.1862% | 89 | 189 |

Day-cluster bootstrap 95% intervals: frozen 7.8148–8.2226%; adapted 7.9907–8.4514% (seed 42), 8.0232–8.4647% (seed 43), 7.9758–8.4115% (seed 44). The intervals overlap; the point estimates are slightly worse after adaptation. This is a negative/neutral transfer result, not an adaptation improvement. CESNET has no attack labels, so attack recall and poisoning rate cannot be estimated there. The GNN's independent-benign FPR remains 78.90%, so the graph model is not production-safe on this external cohort.

## Retrospective KSWIN timing and pseudo-label poisoning diagnostic

The updated held-out TTA workflow [run #51537428369](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537428369) retained the original replay protocol and added a capture-level timing diagnostic. The artifact SHA-256 is `7c78d72f96638c10eb8a3a78df52062312d3ede6b96d48b050c22a3fb6009124`.

Across the 12 held-out attack-containing captures, KSWIN emitted at least one post-onset feature-distribution signal in 11 captures; one capture had no post-onset signal. No capture had a signal before its first labelled C2 flow. The median time from first labelled C2 flow to the first subsequent KSWIN signal was 746.86 seconds (12.45 minutes); the 95th percentile was 3,529.94 seconds (58.83 minutes). Thirty drift windows were signalled across the full replay. There were no benign-only captures in Testbed D, so this run cannot estimate benign drift-alert frequency.

This is a **retrospective distribution-shift timing diagnostic**, not a classifier alert or causal detection delay. The first C2 label is used only after replay to calculate timing; it is not passed to KSWIN or the pseudo-label update gate.

At the validation-selected threshold, frozen and pseudo-label-gated results remained identical: recall 2.291%, FPR 1.338%, F1 4.212%. Pseudo-label adaptation accepted 23 updates, including 3 flows later identified as malicious C2 (13.0% of accepted updates). This is direct evidence that the current confidence-only pseudo-label gate can absorb attack flows and did not improve this test. The oracle-confirmed-benign upper bound accepted 20 updates and no attack flows, but is not deployable feedback.

**R4 remains open.** The attack-side replay has only one model/drift seed and uses the same controlled testbed's labels. It does not supply an independent attack benchmark, adversarial feature/replay poisoning stress, or operational detection latency. The independent CESNET benign TTA experiment remains negative/neutral and cannot estimate attack recall because CESNET labels are benign service classes only.


## Final merged-main evidence rerun

The final three-seed GraphSAGE and CESNET benign/TTA workflow was re-executed on the PR #279 head that merged to main: [run #51537768128](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537768128), artifact SHA-256 `b0771328e6dcb4f0a6888ee95fd8a5576ad5a4b756305579ffcbaf6e7f59ac1f`.

| Seed | Test AP | F1 | Recall | FPR |
|---:|---:|---:|---:|---:|
| 42 | 0.9559 | 0.9652 | 0.9842 | 0.0103 |
| 43 | 1.0000 | 0.9640 | 0.9305 | 0.0000 |
| 44 | 1.0000 | 0.9934 | 0.9869 | 0.0000 |

The validation-thresholded edge-logistic baseline on this held-out split had AP 0.2606, zero recall/F1 and FPR 0.0131. On the independent CESNET known-service benign cohort, the GraphSAGE FPR remained 78.90% (day-cluster bootstrap 95% 77.59–79.90%). The edge-logistic baseline FPR was 8.007% (7.81–8.22%). Gated edge-logistic TTA across seeds 42/43/44 yielded 8.187%, 8.249% and 8.186% adapted FPR, with overlapping intervals. The negative external-transfer/adaptation result is unchanged.
