# R3 — Bastet larger repo-disjoint split and Judge-collapse results

**Latest workflow:** [#51565320648](https://github.com/Shrulex/chain2wire-soc/actions/runs/51565320648) (PR #284 head `10b259a89ad3d67c4dae71a8cd851cee3f017690`; success)  
**Artifact:** `bastet-real-data-icj-triage-results`, artifact ID `17760660159`, ZIP SHA-256 `af0509981ee2b37a3937c4d90ec421b78a98056f36194306d777a9bc6dec4de8`  
**Earlier corroborating workflow:** [#51560512472](https://github.com/Shrulex/chain2wire-soc/actions/runs/51560512472), artifact ID `17757409326`.

## Dataset and split

- Downloaded CSV: 4,401 rows; 572 rows expose non-empty tag fields.
- The paper reports 849 expert annotations; the CSV does not expose the complete reviewer identity/status data.
- 251 rows have a single tag plus non-empty text and repository path; 125 multi-tag rows and 196 empty-text/repo rows were excluded.
- The experiment selected 166 rows across six taxonomy classes. CSV SHA-256: `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`.
- Four-fold `StratifiedGroupKFold`: train 87 rows/23 repositories, validation 46/10, test 33/9. Repository groups are disjoint and all six classes are present in each partition.

## Main fixed-prompt results

| Method | Macro-F1 | Accuracy | Coverage | Human-review rate |
|---|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.3624 | 0.3333 | 100% | 0% |
| Text-only local LLM | 0.1133 | 0.1818 | 96.97% | 3.03% |
| Investigator–Challenger–Judge | 0.0370 | 0.1212 | 96.97% | 3.03% |

The fixed alphabetical Judge prompt predicted **Access Control on 32 of 33 test rows**, abstaining once. Its confusion matrix shows zero correct predictions for the other five classes. The Judge therefore still collapses; the larger test split did not fix the problem.

## Predeclared label-order sensitivity diagnostic

The exact same 33 findings and same model weights were evaluated with the allowed tag order reversed. This was not selected or tuned on the test set.

- Macro-F1: 0.1139.
- Coverage: 81.82%; review rate: 18.18%.
- Prediction distribution: Access Control 16, Logic error 10, Arithmetic 1, ABSTAIN 6; no Accounting Error, DoS or Input Validation predictions.

The large prediction-distribution change confirms prompt-order sensitivity. The reverse-order diagnostic is not a new winning model; it remains substantially below TF-IDF and has a high abstention rate.



## Reproduced class-wise metrics and confusion matrices

The current PR #284 run reproduced the same 33-row test partition and metrics. Per-class precision / recall / F1 are shown below (support is the number of true rows).

| Class | Support | TF-IDF P/R/F1 | Text-only LLM P/R/F1 | ICJ P/R/F1 |
|---|---:|---:|---:|---:|
| Access Control | 4 | 0.600 / 0.750 / 0.667 | 0.133 / 1.000 / 0.235 | 0.125 / 1.000 / 0.222 |
| Accounting Error | 5 | 0.667 / 0.400 / 0.500 | 0 / 0 / 0 | 0 / 0 / 0 |
| Arithmetic | 7 | 1.000 / 0.143 / 0.250 | 1.000 / 0.286 / 0.444 | 0 / 0 / 0 |
| DoS | 7 | 0.182 / 0.286 / 0.222 | 0 / 0 / 0 | 0 / 0 / 0 |
| Input Validation | 5 | 0.182 / 0.400 / 0.250 | 0 / 0 / 0 | 0 / 0 / 0 |
| Logic error | 5 | 0.500 / 0.200 / 0.286 | 0 / 0 / 0 | 0 / 0 / 0 |

Confusion matrices use true classes as rows and predicted classes as columns. Column order is Access Control, Accounting Error, Arithmetic, DoS, Input Validation, Logic error, ABSTAIN.

**TF-IDF + LinearSVC**

| True  Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 3 | 0 | 0 | 0 | 1 | 0 | 0 |
| Accounting Error | 1 | 2 | 0 | 0 | 2 | 0 | 0 |
| Arithmetic | 0 | 0 | 1 | 4 | 2 | 0 | 0 |
| DoS | 0 | 1 | 0 | 2 | 3 | 1 | 0 |
| Input Validation | 1 | 0 | 0 | 2 | 2 | 0 | 0 |
| Logic error | 0 | 0 | 0 | 3 | 1 | 1 | 0 |

**Text-only local LLM**

| True  Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Accounting Error | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Arithmetic | 4 | 0 | 2 | 0 | 0 | 0 | 1 |
| DoS | 7 | 0 | 0 | 0 | 0 | 0 | 0 |
| Input Validation | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Logic error | 5 | 0 | 0 | 0 | 0 | 0 | 0 |

**Investigator–Challenger–Judge (fixed alphabetical label order)**

| True  Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Accounting Error | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Arithmetic | 7 | 0 | 0 | 0 | 0 | 0 | 0 |
| DoS | 6 | 0 | 0 | 0 | 0 | 0 | 1 |
| Input Validation | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Logic error | 5 | 0 | 0 | 0 | 0 | 0 | 0 |

The ICJ Judge's single Access Control prediction bias is therefore not an aggregate-metric artefact: the confusion matrix confirms zero correct predictions for five classes. The fixed prompt's macro-F1 95% repository-group bootstrap interval is 0.0117–0.0731, versus 0.2437–0.5566 for TF-IDF. These are wide small-sample intervals and do not imply population-wide performance.

**Reverse-order diagnostic confusion matrix** (same 33 inputs/checkpoint; diagnostic only):

| True  Predicted | Access Control | Accounting Error | Arithmetic | DoS | Input Validation | Logic error | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access Control | 3 | 0 | 0 | 0 | 0 | 1 | 0 |
| Accounting Error | 3 | 0 | 0 | 0 | 0 | 1 | 1 |
| Arithmetic | 1 | 0 | 1 | 0 | 0 | 5 | 0 |
| DoS | 4 | 0 | 0 | 0 | 0 | 1 | 2 |
| Input Validation | 3 | 0 | 0 | 0 | 0 | 1 | 1 |
| Logic error | 2 | 0 | 0 | 0 | 0 | 1 | 2 |

The prompt-order diagnostic changes the distribution but does not produce a credible alternative: macro-F1 0.1139 remains below TF-IDF and the review rate rises to 18.18%. It is not selected as a replacement.

## Interpretation and remaining boundary

R3 is **partially complete**: larger repository-disjoint test split, class-wise metrics, confusion matrices, prediction distributions, raw Judge outputs and a predeclared order-sensitivity diagnostic are now reported.

The dataset is still small (33 test rows/9 repositories), and the CSV does not provide the full 849 paper-reported annotations or reviewer-status fields. The result is DeFi vulnerability taxonomy classification, not end-to-end SOC incident triage. The ICJ system remains inferior to TF-IDF on this evaluation. Do not claim an ICJ lift or production triage capability. A larger independently adjudicated corpus is required for a stronger conclusion.
