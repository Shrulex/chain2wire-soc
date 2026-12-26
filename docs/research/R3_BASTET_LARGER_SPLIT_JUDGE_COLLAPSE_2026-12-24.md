# R3 — Bastet four-fold repository-disjoint ICJ evaluation (166 rows)

**Exact-current-main reproducibility run:** [GitHub Actions #51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092) on `197128b2e9f9bff670a29caa44ae54d32d87f34d`.  
**Artifact:** `bastet-real-data-icj-triage-results`, artifact ID `17793555548`, ZIP SHA-256 `edf3321fe7367a1772f2132b0344f2dcee9a03da9d9daab1e69efb9d5f64d8f0`.  
**Conclusion:** ICJ and text-only LLM both underperform TF-IDF. The Judge's Access Control collapse is confirmed on a larger out-of-fold evaluation and remains unresolved. The label-order diagnostic shows sensitivity, not a validated fix.

## Dataset and split

- Source: Bastet, *Fine-Grained Expert-Labeled DeFi Vulnerability Findings* (arXiv:2606.03387); license CC BY-NC 4.0.
- Downloaded `dataset_0831.csv` SHA-256: `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`.
- The paper reports 849 expert-labelled findings; this CSV exposes 572 rows with non-empty tag fields. The evaluation does not infer missing annotations or reviewer status.
- 166 selected single-tag rows across six classes and 42 repository groups; 196 rows without usable text/repository were excluded, as were 125 multi-tag rows. Raw contract code and raw text were not stored in the result artifact.
- Four-fold `StratifiedGroupKFold`, grouped by repository; each selected row is test exactly once, no test fold is used for training or model selection. Each fold's test set contains 33–49 rows and 9–12 repository groups.
- Model: `Qwen/Qwen2.5-0.5B-Instruct`, pinned revision `7ae557604adf67be50417f59c2c2f167def9a775`, CPU, deterministic decoding, max 32 new tokens. Investigator, Challenger and Judge share the same checkpoint.

This is DeFi vulnerability-taxonomy classification, not SOC incident triage. The source CSV is incomplete relative to the paper-reported annotation count and has no row-level reviewer-status field.

## Aggregate metrics

All metrics are out-of-fold over 166 rows. Abstentions count as errors in all-case accuracy and macro-F1; coverage and human-review rate are reported separately.

| Comparator | Accuracy | Macro-F1 | Group-bootstrap 95% CI (macro-F1) | Coverage | Human review |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.3133 | 0.2897 | 0.2195–0.3552 | 100.00% | 0.00% |
| Local LLM, text-only | 0.1627 | 0.0895 | 0.0484–0.1300 | 98.19% | 1.81% |
| Local LLM, ICJ | 0.1446 | 0.0566 | 0.0313–0.0845 | 95.78% | 4.22% |

ICJ is 0.2331 macro-F1 below TF-IDF and 0.0329 below the text-only LLM. The group-bootstrap intervals are descriptive of this repository-group sample; they do not repair the source annotation limitations or establish generalization to SOC incidents.

## Class-wise precision, recall and F1

Each cell is precision / recall / F1; support is the true-class count. The full confusion matrices follow.

| Class | Support | TF-IDF P/R/F1 | Text-only LLM P/R/F1 | ICJ P/R/F1 |
|---|---:|---:|---:|---:|
| Access Control | 24 | 0.2222 / 0.3333 / 0.2667 | 0.1456 / 0.9583 / 0.2527 | 0.1456 / 0.9583 / 0.2527 |
| Accounting Error | 21 | 0.3846 / 0.2381 / 0.2941 | 0 / 0 / 0 | 0 / 0 / 0 |
| Arithmetic | 22 | 0.3333 / 0.3182 / 0.3256 | 1.0000 / 0.1364 / 0.2400 | 1.0000 / 0.0455 / 0.0870 |
| DoS | 44 | 0.4490 / 0.5000 / 0.4731 | 1.0000 / 0.0227 / 0.0444 | 0 / 0 / 0 |
| Input Validation | 34 | 0.2188 / 0.2059 / 0.2121 | 0 / 0 / 0 | 0 / 0 / 0 |
| Logic error | 21 | 0.2000 / 0.1429 / 0.1667 | 0 / 0 / 0 | 0 / 0 / 0 |

The fixed Judge predicted Access Control for 158/166 rows (95.18%), Arithmetic once, and abstained seven times. It made zero predictions for Accounting Error, DoS, Input Validation and Logic error. The raw 4.22% abstention rate is **not calibrated abstention** and does not constitute a validated human-review policy.

## Confusion matrices

Rows are true classes; columns are predicted classes. Column order is Access Control, Accounting Error, Arithmetic, DoS, Input Validation, Logic error, ABSTAIN.

**TF-IDF + LinearSVC**

| True \ Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 8 | 1 | 0 | 5 | 8 | 2 | 0 |
| Accounting Error | 4 | 5 | 5 | 3 | 3 | 1 | 0 |
| Arithmetic | 2 | 3 | 7 | 4 | 5 | 1 | 0 |
| DoS | 7 | 2 | 4 | 22 | 5 | 4 | 0 |
| Input Validation | 10 | 1 | 4 | 8 | 7 | 4 | 0 |
| Logic error | 5 | 1 | 1 | 7 | 4 | 3 | 0 |

**Local LLM, text-only**

| True \ Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 23 | 0 | 0 | 0 | 0 | 0 | 1 |
| Accounting Error | 21 | 0 | 0 | 0 | 0 | 0 | 0 |
| Arithmetic | 18 | 0 | 3 | 0 | 0 | 0 | 1 |
| DoS | 42 | 0 | 0 | 1 | 1 | 0 | 0 |
| Input Validation | 33 | 0 | 0 | 0 | 0 | 0 | 1 |
| Logic error | 21 | 0 | 0 | 0 | 0 | 0 | 0 |

**Local LLM, ICJ (fixed alphabetical label order)**

| True \ Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 23 | 0 | 0 | 0 | 0 | 0 | 1 |
| Accounting Error | 19 | 0 | 0 | 0 | 0 | 0 | 2 |
| Arithmetic | 21 | 0 | 1 | 0 | 0 | 0 | 0 |
| DoS | 42 | 0 | 0 | 0 | 0 | 0 | 2 |
| Input Validation | 33 | 0 | 0 | 0 | 0 | 0 | 1 |
| Logic error | 20 | 0 | 0 | 0 | 0 | 0 | 1 |

## Prompt-order sensitivity diagnostic

The same 166 findings were rerun with the allowed-label list reversed. This was a predeclared diagnostic only; it was not selected as a replacement model or used to tune the primary result.

- Accuracy 0.1386; macro-F1 0.1049; coverage 78.92%; observed review rate 21.08%.
- Group-level calibration was not performed for this diagnostic. The higher abstention rate is not a calibrated operating point.
- Prediction distribution changed to Access Control 79, Logic error 49, Arithmetic 2, Input Validation 1, ABSTAIN 35; Accounting Error and DoS remained unpredicted.
- Macro-F1 remains far below TF-IDF (0.2897). Prompt-order sensitivity is evidence of instability, not a resolution of class collapse.

**Reverse-order confusion matrix**

| True \ Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 15 | 0 | 0 | 0 | 0 | 4 | 5 |
| Accounting Error | 7 | 0 | 0 | 0 | 0 | 7 | 7 |
| Arithmetic | 3 | 0 | 2 | 0 | 0 | 16 | 1 |
| DoS | 23 | 0 | 0 | 0 | 1 | 11 | 9 |
| Input Validation | 25 | 0 | 0 | 0 | 0 | 5 | 4 |
| Logic error | 6 | 0 | 0 | 0 | 0 | 6 | 9 |

## R3 verdict and remaining work

R3 now has a stronger four-fold repository-disjoint 166-row out-of-fold evaluation, class-wise precision/recall/F1, full confusion matrices, group-bootstrap intervals for the primary comparators, and a prompt-order sensitivity diagnostic. **R3 is not closed as a successful triage method.** The Judge collapse persists; ICJ underperforms both TF-IDF and text-only LLM; abstention is not calibrated; the CSV annotation coverage is incomplete.

Remaining requirements: an independently adjudicated, larger incident/triage corpus; a collapse-detection and calibrated abstention policy selected on validation data only; human-review workflow validation; and evaluation on SOC incident labels rather than a DeFi vulnerability taxonomy. Do not claim ICJ lift, calibrated human review, or production triage capability.


## Follow-up v3 protocol — validation-calibrated order-stability abstention

The prior 166-row result showed that the Judge's output was sensitive to allowed-label order. The follow-up changes the primary ICJ decision to a fail-closed stability policy: for each finding, the same frozen Judge sees identical Investigator/Challenger evidence under alphabetical and reverse-alphabetical label orders. A tag is eligible for automatic emission only when both outputs agree and a repository-disjoint validation fold enables the gate. The per-outer-fold validation gate requires at least 10 stable validation predictions and a 95% Wilson lower bound for selective precision of at least 0.70; otherwise every test finding in that fold is routed to human review. Each outer fold uses one disjoint validation repository fold and two folds for the TF-IDF fit; the outer test fold is untouched. The 0.70 target and minimum count are fixed in code before evaluating the held-out rows.

Implementation tests cover Wilson bounds, fail-closed disagreement, small-sample rejection and validation-gate disabling. The full four-fold real-data workflow on the PR candidate is [#51653701721](https://github.com/Shrulex/chain2wire-soc/actions/runs/51653701721) (currently queued at time of this edit). Do not replace the previous result metrics until this run completes and its artifact is inspected. If validation evidence cannot enable the gate, the correct outcome is 100% human review, not a forced prediction; R3 remains a negative effectiveness result if ICJ does not beat TF-IDF.


## PR #296 follow-up — predeclared order-stability and abstention gate

**Candidate run:** [#51657365655](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365655), code head `f3b91c1951ee2ff070b9d46f16c5316b90d08a7a`.  
**Artifact:** `bastet-real-data-icj-triage-results`, artifact ID `17799013259`, ZIP SHA-256 `063db4e11702c789947f3e7267e1ea9a47e95bf1f58b70e4c667a46d36d5958b`. This is PR-candidate evidence; it is not an exact post-merge-main run.

The expanded run applies identical findings and the same frozen Judge checkpoint to forward and reverse label order. A test prediction is automatically accepted only when both orders agree and a repository-disjoint validation fold has at least 10 stable predictions and a Wilson 95% lower bound for selective precision of at least 0.70. The threshold and minimum count were fixed before test evaluation.

| Comparator / policy | Accuracy (abstention = error) | Macro-F1 | Group-bootstrap 95% CI (macro-F1) | Coverage | Human review |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.3133 | 0.2815 | 0.2291–0.3393 | 100% | 0% |
| Text-only LLM | 0.1627 | 0.0895 | 0.0484–0.1300 | 98.19% | 1.81% |
| ICJ with calibrated order-stability gate | 0.0000 | 0.0000 | 0.0000–0.0000 | 0% | 100% |

The ICJ gate auto-accepted **0/166** held-out findings and sent **166/166** to human review. Across the four validation folds, stable-prediction counts were 9, 16, 18 and 7; Wilson lower precision bounds were 0.0632, 0.1416, 0.0900 and 0.1582, all below the predeclared 0.70 target. Therefore the gate correctly failed closed rather than emitting low-confidence labels. The ICJ confusion matrix is six true-class rows by seven prediction columns (six classes plus ABSTAIN); all 166 counts are in the ABSTAIN column. The artifact contains the full TF-IDF, text-only, gated-ICJ and reverse-order diagnostic confusion matrices and per-class precision/recall/F1.

For diagnosis, the forward-order raw Judge emitted Access Control on 162/166 findings (97.59%), Arithmetic on 2, Input Validation on 1 and abstained on 1. The reverse-order diagnostic produced macro-F1 0.1147, coverage 96.39% and human-review rate 3.61%; it still underperformed TF-IDF and is not selected as a replacement model. Validation precision was insufficient in every fold. This is evidence of prompt-order sensitivity and a conservative abstention response, **not** a successful resolution of the underlying classifier collapse or evidence of useful ICJ triage. The defensible outcome remains: no automated ICJ class assignment; human review required for all rows on this benchmark.


### Candidate class-wise metrics and confusion matrices

For all matrices below, rows are true classes and columns are predicted classes in this fixed order: Access Control, Accounting Error, Arithmetic, DoS, Input Validation, Logic error, ABSTAIN. A zero metric for gated ICJ is intentional: all cases were abstained and sent to review.

| Comparator / true class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| TF-IDF — Access Control | 0.3529 | 0.5000 | 0.4138 | 24 |
| TF-IDF — Accounting Error | 0.4167 | 0.2381 | 0.3030 | 21 |
| TF-IDF — Arithmetic | 0.1667 | 0.1364 | 0.1500 | 22 |
| TF-IDF — DoS | 0.3860 | 0.5000 | 0.4356 | 44 |
| TF-IDF — Input Validation | 0.2258 | 0.2059 | 0.2154 | 34 |
| TF-IDF — Logic error | 0.2143 | 0.1429 | 0.1714 | 21 |
| Text-only LLM — Access Control | 0.1456 | 0.9583 | 0.2527 | 24 |
| Text-only LLM — Accounting Error | 0.0000 | 0.0000 | 0.0000 | 21 |
| Text-only LLM — Arithmetic | 1.0000 | 0.1364 | 0.2400 | 22 |
| Text-only LLM — DoS | 1.0000 | 0.0227 | 0.0444 | 44 |
| Text-only LLM — Input Validation | 0.0000 | 0.0000 | 0.0000 | 34 |
| Text-only LLM — Logic error | 0.0000 | 0.0000 | 0.0000 | 21 |
| Gated ICJ — each of six classes | 0.0000 | 0.0000 | 0.0000 | see row supports above |

**TF-IDF confusion matrix**

| True \ Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 12 | 0 | 1 | 6 | 3 | 2 | 0 |
| Accounting Error | 3 | 5 | 5 | 3 | 4 | 1 | 0 |
| Arithmetic | 1 | 2 | 3 | 10 | 6 | 0 | 0 |
| DoS | 4 | 2 | 5 | 22 | 7 | 4 | 0 |
| Input Validation | 9 | 2 | 3 | 9 | 7 | 4 | 0 |
| Logic error | 5 | 1 | 1 | 7 | 4 | 3 | 0 |

**Text-only LLM confusion matrix**

| True \ Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 23 | 0 | 0 | 0 | 0 | 0 | 1 |
| Accounting Error | 21 | 0 | 0 | 0 | 0 | 0 | 0 |
| Arithmetic | 18 | 0 | 3 | 0 | 0 | 0 | 1 |
| DoS | 42 | 0 | 0 | 1 | 1 | 0 | 0 |
| Input Validation | 33 | 0 | 0 | 0 | 0 | 0 | 1 |
| Logic error | 21 | 0 | 0 | 0 | 0 | 0 | 0 |

**ICJ calibrated-gate confusion matrix**

| True \ Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 0 | 0 | 0 | 0 | 0 | 0 | 24 |
| Accounting Error | 0 | 0 | 0 | 0 | 0 | 0 | 21 |
| Arithmetic | 0 | 0 | 0 | 0 | 0 | 0 | 22 |
| DoS | 0 | 0 | 0 | 0 | 0 | 0 | 44 |
| Input Validation | 0 | 0 | 0 | 0 | 0 | 0 | 34 |
| Logic error | 0 | 0 | 0 | 0 | 0 | 0 | 21 |


## v1.0.0-rc.3 exact-main result superseding earlier snapshots

**Workflow:** [#51773580129](https://github.com/Shrulex/chain2wire-soc/actions/runs/51773580129), exact main SHA `417b6b5f10d4bb021d9d71371b87e001aa024672`. The final 166-row, 42-repository four-fold evaluation gives TF-IDF macro-F1 **0.2815** (95% group-bootstrap CI **0.2291–0.3393**) and text-only LLM **0.0895** (CI **0.0484–0.1300**). The calibrated ICJ order-stability gate abstained on **166/166** rows (100% human review) because all four validation folds failed the predeclared Wilson precision lower-bound threshold of 0.70. Raw forward-order Judge output still selected Access Control on **162/166**; reverse-order diagnostic macro-F1 was **0.1147**, below TF-IDF. This is fail-closed routing, not a successful classifier fix. Use the release page for this final run; older numbers in this file are historical.



## Final disposition for the current benchmark

The R3 result is closed as a **negative benchmark finding**, not as a successful triage capability. The primary comparison and prompt-order diagnostic are frozen; no further prompt-order or label-list tuning will be performed against these 166 held-out rows. The TF-IDF + LinearSVC baseline remains the reference comparator and outperforms both LLM variants.

The predeclared fail-closed precision gate abstained on all 166 held-out rows. That is an explicit safety policy, not a calibrated operating point. It implies a 100% human-review referral rate on this benchmark; it does not establish human-review throughput, reviewer agreement, or lower analyst workload. No operational workload reduction is claimed.

The broader R3 question remains open: the current data is a DeFi vulnerability-finding taxonomy, not general SOC incidents. Any future ICJ improvement must be selected on a separate validation corpus, frozen before an independent test corpus, and evaluated with independently adjudicated SOC disposition labels. The negative result in this paper must remain unchanged.
