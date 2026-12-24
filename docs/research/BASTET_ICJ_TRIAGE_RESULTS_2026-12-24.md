# Bastet real-data text-only vs Investigate–Challenge–Judge comparison

**Execution:** 24 December 2026  
**Source commit:** `079d57873b7a31c5f6051a71d677031db6e9452d`  
**Workflow:** [GitHub Actions run #51504850518](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504850518)  
**Artifact:** `bastet-real-data-icj-triage-results`, archive SHA-256 `4a33ade92f1fe990c94c98b86efe16e9a7011108fb7182198933ec9daf8fcba6`.

## Task and dataset

This is a **vulnerability-finding taxonomy classification** experiment on the public Bastet DeFi audit findings dataset, not end-to-end SOC incident triage. The dataset is CC BY-NC 4.0 and therefore restricted to non-commercial academic research. The paper reports 849 expert-annotated findings, but the downloaded public CSV contained 572 rows with non-empty tag fields. The experiment did not infer missing annotations.

From 4,401 CSV rows, 166 eligible single-tag rows were selected after excluding empty text/repository rows and multi-tag findings. The six-class task used repo-disjoint grouping: 27 training repo groups (110 rows), 10 validation groups (36 rows), and 5 test repo groups (20 rows). The downloaded CSV exposed no non-empty reviewed-status values or row-level reviewer identities, so the paper's two-annotator consensus process cannot be independently checked for each selected row.

The local model was Qwen2.5-0.5B-Instruct, pinned to revision `7ae557604adf67be50417f59c2c2f167def9a775`. ICJ roles share the same model weights and are prompt-separated; they are not independent trained agents.

## Test-set comparison

| Method | Accuracy | Macro-F1 | Coverage | Human-review rate | Inference time |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.25 | 0.1606 | 1.00 | 0.00 | n/a |
| Local LLM text-only | 0.25 | 0.0694 | 0.95 | 0.05 | 32.39 s |
| Local LLM ICJ | 0.25 | 0.0667 | 1.00 | 0.00 | 107.22 s |

All methods were evaluated on the same 20 repo-disjoint test rows. Group-bootstrap 95% intervals are wide because only five repository groups were in the test set. ICJ macro-F1 interval: 0.0303–0.1538; text-only LLM: 0.0317–0.1538; TF-IDF: 0.0426–0.3333. These intervals do not support a reliable ICJ improvement.

The ICJ Judge predicted Access Control for all 20 test rows. Although the Investigator and Challenger each abstained once, the Judge did not pass an abstention through; the final human-review rate was zero. The ICJ system therefore did not improve over the text-only LLM and performed worse than TF-IDF on macro-F1, while using about 3.3x the LLM inference time. The result is a negative finding, not evidence that multi-agent triage improves SOC decisions.

## Claim boundary and next work

- This benchmark classifies vulnerability-finding tags; it does not measure cross-layer provenance, incident severity, alert deduplication, or analyst disposition.
- The public CSV's 572 observed tagged rows differ from the paper's 849 reported annotations; 125 multi-tag rows and 196 empty text/repo rows were excluded.
- The paper describes two-annotator consensus, but row-level reviewer identities/status are not exposed in the downloaded CSV.
- The test set contains only 20 rows across five repository groups, so uncertainty is large.
- ICJ roles share one 0.5B model; the result does not test independent agents or independent analyst adjudication.
- Bastet's CC BY-NC 4.0 terms restrict this experiment to non-commercial academic use.

**Conclusion:** the requested real-data ICJ comparison is executed within this narrow labelled taxonomy task. It shows no ICJ lift. A separate, larger public incident/alert dataset with auditable case-level dispositions and stronger test-group coverage is still needed before claiming real SOC incident-triage effectiveness.
