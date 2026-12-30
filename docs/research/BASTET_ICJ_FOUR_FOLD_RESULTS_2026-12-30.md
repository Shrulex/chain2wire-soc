# R3 Bastet four-fold repository-disjoint ICJ evaluation — 30 December 2026

**Status:** completed on exact main SHA `2823365c86286cc82954810e1c6417d8bda8bf0b`; negative result retained.
**Workflow:** [#52706704902](https://github.com/Shrulex/chain2wire-soc/actions/runs/52706704902), job `local-llm-triage`, success.
**Artifact:** [bastet-real-data-icj-triage-results #18225426227](https://github.com/Shrulex/chain2wire-soc/actions/runs/52706704902/artifacts/18225426227), 24,772 bytes, ZIP SHA-256 `35f6ec387eee708ccc7959be173ef976dd37864ec720320e286a9ec83444cdae`.
**Report SHA-256:** `b248c188e60848e6aff9d083be0c4496ae95d5f889ce1377923aab3a18cf0078`.
**Prediction file SHA-256:** `89a770ca5f2d336afaae24ea3921f23dd92ff80fd489d98833a84e2a80f87e2c`.

## Dataset and protocol

- Bastet expert-labelled DeFi vulnerability findings, arXiv:2606.03387, CC BY-NC 4.0 (non-commercial academic use only).
- Downloaded `dataset_0831.csv`, SHA-256 `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`.
- 4,401 rows; 572 with non-empty tag fields versus 849 expert annotations reported by the paper. 196 empty text/repository rows and 125 multi-tag rows excluded; 251 single-tag rows with text and repository; 166 selected for evaluation.
- Six taxonomy labels; 42 repository groups. Four-fold StratifiedGroupKFold; each row scored once; repository groups disjoint across fit, validation and test partitions; no test fold used for training or model selection.
- Qwen2.5-0.5B-Instruct pinned to `7ae557604adf67be50417f59c2c2f167def9a775`, CPU inference, deterministic decoding. Investigator, Challenger and Judge share model weights; roles are prompt-separated, not independently trained agents.
- The CSV exposes no row-level reviewer identities/status values; the paper's two-annotator consensus cannot be independently verified from the downloaded file.

## Aggregate results

| Method | Macro-F1 | Group-bootstrap 95% CI | Accuracy | Coverage | Human-review rate |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.2815467 | 0.2290640–0.3392886 | 0.3132530 | 100% | 0% |
| Text-only Qwen 0.5B | 0.0895319 | 0.0484094–0.1299752 | 0.1626506 | 98.19% | 1.81% |
| Calibrated ICJ Judge | 0.0000000 | 0–0 | 0.0000000 | 0% | 100% |

All 166 calibrated Judge predictions were `ABSTAIN`. Each fold failed the predeclared validation gate (minimum 10 stable validation predictions and Wilson 95% lower precision bound at least 0.70), so all test rows were sent to human review. This is conservative abstention but provides no automated triage utility.

## Prompt-order diagnostic

- Raw forward-order Judge: Macro-F1 0.0707885, accuracy 0.1566265, coverage 99.40%.
- Reverse label-order diagnostic: Macro-F1 0.1146502, accuracy 0.1566265, coverage 96.39%.
- Only 50/166 predictions (30.12%) were order-stable.
- The diagnostic was predeclared and not used to select a prompt variant on held-out predictions.

## Judge decision and limits

**NEGATIVE_RESULT_VERIFIED.** TF-IDF is the strongest evaluated method on this selected cohort. The calibrated ICJ Judge abstained on every test case. This result is taxonomy classification, not end-to-end SOC incident triage, attack detection, severity classification or analyst disposition. The annotation-count discrepancy and missing reviewer metadata remain unresolved. No ICJ improvement is claimed.

