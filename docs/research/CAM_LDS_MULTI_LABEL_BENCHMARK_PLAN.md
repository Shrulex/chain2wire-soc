# CAM-LDS multi-label technique benchmark plan

## Status

**Baseline experiment implemented and run.** The filtered step-manifest inventory passed with 883/883 label-key coverage; the 5-fold GroupKFold benchmark uses 34 scenario variants and 97 technique labels. The baseline results below are attack-step classification metrics, not benign FPR or production IDS effectiveness.

## Evaluation unit and targets

- One directory under the filtered archive's steps tree is one sample, keyed by scenario_variant-event_id.
- 883 step groups across 34 scenario variants and seven scenario families.
- 97 subtechnique IDs, 81 top-level techniques and 13 tactics.
- 198 step groups have multiple technique labels; 18 step keys have multiple time intervals.
- Preserve all intervals, but do not treat intervals as independent samples.
- Use the step label metadata; do not infer techniques from command text.
- Do not include scenario key, event ID, technique folder paths or attacker command content as model features.

## Feature views and leakage controls

1. **Host text-only:** TF-IDF over victim-side host logs; exclude the attacker host.
2. **Source-isolated:** one model per available log source family (auditd, authentication, kernel, web, Wazuh and other).
3. **Structured source view:** per-step file/source counts, host-group counts and normalized event-type counts.
4. **Combined multi-source:** concatenate victim-side host text and structured source features.
5. **SIEM leakage audit:** inspect Wazuh fields for explicit ATT&CK/technique tags. If present, keep Wazuh as a separately reported ablation and exclude direct label-bearing fields from the primary model.
6. **Network extension:** acquire the raw manifestations archive separately; the filtered archive inventory contains no Suricata EVE network files.

The manifest found 107 identical-content file groups, all within a single step folder, and zero exact-content duplicates across steps or scenario variants. Deduplicate identical files within each step before text aggregation. Keep scenario_variant as the primary group boundary; do not randomly split rows or files.

## Models and baselines

- Majority/frequency baseline.
- One-vs-rest TF-IDF plus LinearSVC or SGDClassifier.
- Structured metadata-only baseline.
- Source-isolated classifiers.
- Combined multi-source text + structured classifier.
- GNN/heterogeneous graph model only after the CPU baselines and split manifests are stable.

## Splits

- Primary: five-fold GroupKFold by scenario_variant (34 groups), with label-support and unseen-label coverage reported for every fold.
- Stress test: leave-one-scenario-family-out across seven scenarios. Report sparse-fold limitations and classes absent from training.
- All preprocessing/vectorizer fitting occurs inside each training fold.
- Keep the 29 technique IDs with fewer than five labelled steps visible in reports. Do not silently remove them; report both supported-label metrics and full-label coverage.

## Metrics

- Micro-, macro- and sample-level precision, recall and F1.
- Top-1, top-5 and top-10 technique ranking accuracy; mean reciprocal rank.
- Per-technique support, rare-label coverage and unseen-label rate.
- Per-source and combined ablation results.
- Confidence intervals via group-level bootstrap where support permits.

## Hypotheses

- H1: combined multi-source host telemetry improves technique ranking over text-only and source-isolated baselines.
- H2: structured source/host context improves macro performance and coverage on held-out scenario variants.
- H3: a graph model improves over the strongest CPU baseline without violating group-disjoint splits.

These hypotheses are not accepted until the grouped experiments pass and results are independently reproducible.

## Interpretation boundaries

CAM-LDS is a controlled attack-testbed dataset with no benign-user simulation. It supports attack-step/technique classification and parser/correlation robustness, not FPR, specificity, benign accuracy or production IDS effectiveness. Step-level labels do not imply every log line in a step folder is a direct consequence of every associated technique. The filtered archive is a selected direct-manifestation view; the raw archive must be a separate sensitivity experiment.


## 23 December 2026 — first grouped baseline and normalized ablations

The pinned-data workflow runs TF-IDF text-only, L2-normalized structured-only and normalized combined views with LinearSVC. It uses GroupKFold by scenario_variant, keeps each variant in exactly one fold, verifies consumed files against manifest SHA-256, excludes attacker-host files and label-bearing Wazuh files, and uploads aggregate-only metrics. A group bootstrap with 500 resamples provides confidence intervals.

| View | Micro-F1 | 95% group-bootstrap CI | Macro-F1 | 95% group-bootstrap CI |
|---|---:|---:|---:|---:|
| Text-only TF-IDF + LinearSVC | 28.75% | 26.12–31.70% | 47.80% | 43.60–50.33% |
| Structured-only (L2-normalized) | 3.66% | 3.34–3.97% | 3.81% | 3.61–3.95% |
| Combined text + structured (both normalized) | 28.21% | 25.80–31.01% | 46.17% | 42.12–48.58% |

Text-only is the strongest observed view. The combined view is close but does not show an observed gain; confidence intervals overlap. The structured-only view has high recall but very low precision. This is a useful negative/neutral ablation result, not evidence against richer provenance graphs.

The audit read 1,776 victim-side files (103,925,221 bytes), excluded 2,786 attacker-host files and 115 label-bearing Wazuh files, skipped 67 oversized files, and recorded 237 step documents with no remaining text. Each fold reports test labels absent from its training split (2–7 per fold). The default LinearSVC decision threshold is zero; no validation-set threshold calibration is claimed.

**Interpretation boundary:** CAM-LDS is attack-only. It cannot establish benign false-positive rate, specificity or production IDS effectiveness. Step-level technique classification is not the same task as multi-stage incident detection or provenance-graph classification.

**Evidence:** normalized pinned-data run [#51407608744](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608744); implementation and tests merged in [PR #256](https://github.com/Shrulex/chain2wire-soc/pull/256).
