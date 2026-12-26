# R1 — GraphSAGE transfer, temporal benign calibration and feature-shift results

**Final-main reproduction:** [#51637779788](https://github.com/Shrulex/chain2wire-soc/actions/runs/51637779788), commit `435c470bd2c901da5a04fd404efee3cd8626ac49`.  
**Artifact:** `tqh-c2-graphsage-and-cesnet-benign-results`, artifact ID `17789753083`.  
**Artifact ZIP SHA-256:** `fcfd566f1de75580a319ad8082807b82ccc2eb183c6df27c646a9c5297c06aad`.  
The earlier PR-head reproduction is historical; use this final-main run for release evidence.

## 1. Frozen-threshold independent benign transfer

The evaluation uses 80,013 CESNET-QUIC22 known-service benign flows across 32 day groups. The original TQH validation thresholds were frozen before the CESNET evaluation.

| Model | Frozen threshold | False positives | FPR | Day-cluster bootstrap 95% CI |
|---|---:|---:|---:|---:|
| Flow-interaction GraphSAGE | 0.5272147 | 63,129 | 78.8984% | 77.5935–79.9026% |
| Edge-only logistic baseline | 0.9334492 | 6,407 | 8.0074% | 7.8148–8.2226% |

This confirms the earlier severe GraphSAGE transfer failure. The graph model's TQH results must not be presented as evidence of generalization to independent benign network traffic.

**Exact-current-main reproduction:** [GraphSAGE/CESNET workflow #51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020), commit `197128b2e9f9bff670a29caa44ae54d32d87f34d`, artifact `17792566431`, ZIP SHA-256 `7d7718cd89d882107c93964ca4b14fa4a37c22ce03966c96c365c7d9f3eb59a6`. The same pinned TQH-C2 and CESNET protocol was rerun on the exact release-candidate main commit. CESNET cache DB SHA-256 `669a810ec49b7a9c2d5c9ea9d2bc3fbe9907a787cd9b5af5eeaa41e092cd1aaf`; service map SHA-256 `2c9fb32e48374acbd18da5db1a0cf5db258fe095e0c56c593fbd69088adf5ea7`. The rerun retains the adverse frozen GraphSAGE FPR 78.8984%, edge-logistic 8.0074%, and calibrated W47 results below.

## 2. Independent temporal benign calibration

A predeclared chronological calibration protocol was added:

- Calibration only: W-2022-44 through W-2022-46 (60,010 benign flows, 24 day groups).
- Untouched later-week test: W-2022-47 (20,003 benign flows, 8 day groups).
- Each model's threshold is selected only from the calibration subset to satisfy an empirical 5% benign FPR budget.
- The later-week test is used only once for FPR evaluation. No CESNET attack recall is estimable because this cohort contains no attack labels.

| Model | Calibrated threshold | Calibration FPR | W-2022-47 FPR | W-2022-47 day-bootstrap 95% CI |
|---|---:|---:|---:|---:|
| GraphSAGE | 0.5562751 | 4.9992% | 4.8193% | 3.8999–5.4589% |
| Edge-only logistic | 0.9804578 | 4.9992% | 4.8143% | 4.6269–4.9680% |

Calibration substantially reduces false alerts on the later benign week, but this is a threshold-calibration result only. It does not establish attack recall, precision, or a general detector operating point.

## 3. Feature/domain-shift diagnosis

The GraphSAGE graph uses a 20% per-capture warm-up context. Of the 80,013 target flows, 67,707 had an endpoint appearance not observed in the warm-up context (84.62%). This is a material context-coverage limitation.

Standardized feature differences relative to TQH training scalers show consistent directional shift in graph node-context aggregates:

| Node-context feature | Mean z-score | Mean absolute z-score | p95 absolute z-score |
|---|---:|---:|---:|
| log_in_bytes | -1.256 | 1.344 | 1.777 |
| log_in_flows | -0.718 | 0.750 | 0.773 |
| log_mean_duration | -0.251 | 0.514 | 1.241 |
| log_mean_packets_per_second | -1.508 | 1.517 | 1.883 |
| log_out_bytes | -1.405 | 1.457 | 1.926 |
| log_out_flows | -0.633 | 0.641 | 0.746 |
| log_unique_peers | -1.210 | 1.233 | 1.423 |
| log_unique_ports | -0.994 | 1.021 | 1.186 |

Edge-flow features also shift (notably mean z of +0.896 for log duration and -1.010 for log packets/second), but most features have a low fraction beyond three training standard deviations. The 78.9% frozen FPR is therefore not adequately explained by a few extreme outliers; score calibration and graph-context transfer are the immediate concerns.

## 4. In-domain graph-versus-flow baseline

On the group-disjoint TQH-C2 test split, GraphSAGE achieved:

| Seed | AP | F1 | Recall | FPR |
|---:|---:|---:|---:|---:|
| 42 | 0.9559 | 0.9652 | 0.9842 | 1.029% |
| 43 | 1.0000 | 0.9640 | 0.9305 | 0.000% |
| 44 | 1.0000 | 0.9934 | 0.9869 | 0.000% |

The edge-only logistic baseline AP was 0.2606 on the same held-out TQH split. This is evidence that endpoint-context/graph message passing adds predictive value on this particular in-domain dataset and split. It is not proof that cross-layer provenance improves real SOC decisions.

## 5. What R1 does and does not close

**Completed in this experiment:** independent benign FPR diagnosis; validation-only temporal threshold calibration; untouched later-week benign FPR evaluation; day-cluster uncertainty; edge-only flow baseline comparison; standardized feature-shift reporting.

**Still open:** CESNET has no attack labels, so attack recall/precision are unavailable; no independently labelled cross-domain attack cohort is admitted; the GraphSAGE experiment is a flow-interaction graph, not the repository's cross-layer PR/build/container/contract provenance graph; no direct ablation proves that cross-layer provenance edges add value over tabular/flow-only features.

R1 therefore remains **partially complete**, not closed. Keep the frozen 78.90% result visible and do not use calibrated benign FPR as evidence of attack detection generalization.


## v1.0.0-rc.3 exact-main reproduction

The release-candidate exact-main GraphSAGE/CESNET workflow is [#51773580229](https://github.com/Shrulex/chain2wire-soc/actions/runs/51773580229) on `417b6b5f10d4bb021d9d71371b87e001aa024672`. It retains the metrics above: frozen benign FPR 78.8984% GraphSAGE vs 8.0074% edge logistic; W47 after W44–W46 calibration 4.8193% vs 4.8143%. The source cohort has no attack labels, and this is still a flow-interaction graph—not a cross-layer provenance-vs-tabular attack/benign ablation. R1 remains partial.
