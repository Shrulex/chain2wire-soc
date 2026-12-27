# R3 Bastet four-fold repository-disjoint ICJ evaluation — 27 December 2026

**Status:** completed on exact main SHA `7a0b5a90440513271b276737aea5f269d32ce3bf`; negative result retained.  
**Workflow:** [#52138964008](https://github.com/Shrulex/chain2wire-soc/actions/runs/52138964008)  
**Job:** `local-llm-triage`, ID `161223135577`, success.  
**Artifact:** `bastet-real-data-icj-triage-results`, ID `17989487504`.  
**Artifact archive:** 24,777 bytes; prediction-only outputs, no raw contract code or raw finding text.

## Artifact integrity

| File | SHA-256 |
|---|---|
| `bastet-triage-report.json` | `a99b3b4f857dc3720178b4325cc2cd0ed56f519472ae6b4304f992ef04f94fb5` |
| `bastet-triage-predictions.json` | `89a770ca5f2d336afaae24ea3921f23dd92ff80fd489d98833a84e2a80f87e2c` |

## Dataset and protocol

- Source: Bastet expert-labelled DeFi vulnerability findings, arXiv:2606.03387; CC BY-NC 4.0 (non-commercial academic use only).
- Downloaded CSV: `dataset_0831.csv`, SHA-256 `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`.
- 4,401 total rows; 572 rows with non-empty tag fields, versus 849 expert annotations reported by the paper.
- 196 empty text/repository rows and 125 multi-tag rows excluded.
- 251 single-tag rows with text and repository; 166 selected for the four-fold experiment.
- Six labels: Access Control (24), Accounting Error (21), Arithmetic (22), DoS (44), Input Validation (34), Logic error (21).
- 42 repository groups; each row scored once; repository groups disjoint per outer fold; no test fold used for training or model selection.
- Qwen2.5-0.5B-Instruct pinned to `7ae557604adf67be50417f59c2c2f167def9a775`; CPU inference, deterministic decoding.
- Same model weights shared across Investigator, Challenger and Judge; these are prompt-separated roles, not independently trained agents.
- Abstention calibration uses a repository-disjoint validation fold. Gate requires at least 10 stable predictions and Wilson 95% lower bound at least 0.70. No fold passed.

## Aggregate results

| Method | Macro-F1 | Group-bootstrap 95% CI | Accuracy | Coverage | Human-review rate |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.28155 | 0.22906–0.33929 | 0.31325 | 100% | 0% |
| Text-only Qwen 0.5B | 0.08953 | 0.04841–0.12998 | 0.16265 | 98.19% | 1.81% |
| Calibrated ICJ Judge | 0.00000 | 0.00000–0.00000 | 0.00000 | 0% | 100% |

All 166 calibrated ICJ Judge predictions were `ABSTAIN`. This is conservative safety behaviour under the predeclared gate, but it provides no automated triage utility on this cohort.

### Per-fold macro-F1

| Outer fold | Test rows | TF-IDF | Text-only Qwen | Calibrated ICJ |
|---:|---:|---:|---:|---:|
| 0 | 33 | 0.36243 | 0.11329 | 0.00000 |
| 1 | 46 | 0.20953 | 0.04044 | 0.00000 |
| 2 | 38 | 0.34133 | 0.05797 | 0.00000 |
| 3 | 49 | 0.21931 | 0.09105 | 0.00000 |

### Prompt-order diagnostic

Raw forward-order Judge: macro-F1 0.07079, accuracy 0.15663, coverage 99.40%. Alternative reverse label-order diagnostic: macro-F1 0.11465, accuracy 0.15663, coverage 96.39%. Only 50/166 predictions (30.12%) were order-stable. The calibrated gate abstained on every test case. The diagnostic was predeclared and not used to select a model using held-out predictions. No group-bootstrap CI is claimed for the diagnostic-only prompt-order variants.

## Challenger audit

- **Leakage:** repository-group disjointness is true per outer fold; all 166 selected rows are scored once; no test fold is used for fitting or model selection.
- **Dataset provenance:** source CSV exposes 572 tagged rows, not the 849 reported by the paper. Row-level reviewer identities/status are absent; two-annotator consensus cannot be independently verified from this CSV.
- **Task scope:** vulnerability-finding taxonomy classification only; not end-to-end SOC incident triage, attack detection, severity classification or analyst disposition.
- **Agent independence:** shared model weights across roles; this does not test independently trained agents.
- **Abstention:** 100% abstention is counted as zero coverage and zero macro-F1, not hidden by selective-only scoring.
- **Prompt order:** 30.12% stability and differing diagnostic scores show material label-order sensitivity.
- **Uncertainty:** group-bootstrap intervals are available for aggregate TF-IDF, text-only and calibrated ICJ metrics; no fold-level CI or diagnostic-variant CI is claimed.

## Judge decision

**NEGATIVE_RESULT_VERIFIED.** The calibrated ICJ workflow completed successfully, but all-abstain output does not beat either baseline in useful automated coverage. TF-IDF remains the strongest evaluated method on this selected corpus. This supersedes the earlier statement that the expanded four-fold result was pending. Do not claim ICJ improvement.

## Scope and limitations

This result concerns a selected non-commercial vulnerability-finding taxonomy dataset. It does not validate the full Chain2Wire cross-layer provenance hypothesis, deterministic verifier accuracy, or production SOC triage. The source annotation-count discrepancy and absent reviewer metadata remain unresolved.
