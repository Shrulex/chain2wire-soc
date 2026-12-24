# R3 — Bastet larger repo-disjoint split and Judge-collapse results

**Workflow:** [#51560512472](https://github.com/Shrulex/chain2wire-soc/actions/runs/51560512472)  
**Artifact:** `bastet-real-data-icj-triage-results`, artifact ID `17757409326`  
**Evaluated commit:** `df044f826336ee2bc0ee58001e028ab591d1571d`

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

## Interpretation and remaining boundary

R3 is **partially complete**: larger repository-disjoint test split, class-wise metrics, confusion matrices, prediction distributions, raw Judge outputs and a predeclared order-sensitivity diagnostic are now reported.

The dataset is still small (33 test rows/9 repositories), and the CSV does not provide the full 849 paper-reported annotations or reviewer-status fields. The result is DeFi vulnerability taxonomy classification, not end-to-end SOC incident triage. The ICJ system remains inferior to TF-IDF on this evaluation. Do not claim an ICJ lift or production triage capability. A larger independently adjudicated corpus is required for a stronger conclusion.
