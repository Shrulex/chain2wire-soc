# Research Paper Draft — Chain2Wire-SOC

**Working title:** Architecture and Preliminary Benchmarking of Chain2Wire-SOC for Multi-Stage CI/CD Attack Investigation  
**Date:** 23 December 2026  
**Status:** preliminary research draft; not submission-ready until graph/provenance ablations and the remaining evaluation gates are completed.

## Abstract

Multi-stage CI/CD and software supply-chain attacks generate evidence across repository events, build systems, host telemetry and network activity. Isolated detectors and text-only triage can miss cross-layer relationships or overstate causality when evidence is incomplete or delayed. This paper presents Chain2Wire-SOC, a dual-mode security-operations pipeline designed to ingest, normalize, correlate and preserve multi-source evidence while distinguishing causal provenance from contextual association.

The implementation combines a Redpanda-backed event pipeline, typed evidence normalization, durable incident/evidence storage, investigator–challenger–judge triage, provenance/context association, and a read-only dashboard/API surface. Controlled DEMO and LIVE Compose acceptance verifies backlog recovery, consumer loss recovery, database/object-store recovery, JWT revocation persistence and content-addressed evidence links across restart. A public Render read-only showcase passed 20/20 checks.

Two public-data baselines are evaluated. On CAM-LDS v2, a 5-fold scenario-grouped TF-IDF/LinearSVC model reaches 28.75% micro-F1 and 47.80% macro-F1. L2-normalized structured-only features perform substantially worse; combined text+structured features show no observed gain over text-only. On THEIA E3/REAPr T3, an executable novelty allowlist obtains 0.24% FPR under the audited process-node protocol, while full-command novelty obtains 9.19% FPR for only modest recall gain. These results establish reproducible baselines, not evidence that Chain2Wire's graph/GNN or deterministic-verification approach improves detection. Production LIVE remains NO-GO.

**Keywords:** security operations, software supply chain, CI/CD security, provenance, event correlation, evidence integrity, SOC, multi-label classification.

## 1. Introduction

Software supply-chain incidents can span source-control activity, CI execution, artifacts, containers, host behaviour and network connections. A useful SOC investigation must preserve event identity, evidence integrity and the distinction between a causal edge and a contextual association. A detector that links events solely by time or endpoint similarity risks overstating causality; a triage agent that receives only text can omit important structured relationships.

Chain2Wire-SOC addresses the engineering problem by providing an event/evidence pipeline and a research platform for evaluating cross-layer correlation. The research hypothesis is that cross-layer provenance correlation combined with deterministic security verification can improve multi-stage attack detection and reduce false-positive SOC decisions relative to isolated detectors and text-only multi-agent triage.

This paper reports the architecture and preliminary benchmark baselines. It does not claim that the hypothesis has been proven.

## 2. System design

The system ingests typed code/build, host/security and network context through a broker-backed pipeline. Events are normalized and persisted with stable identifiers and content-addressed raw-object references. The SOC engine applies evidence/conflict handling, incident correlation and investigator–challenger–judge triage. A read-only API and dashboard expose incidents, alerts, evidence and drift information.

The design separates:
- DEMO mode, which uses inert synthetic scenarios and resettable isolated state;
- LIVE lab mode, which processes only authorised telemetry with separate credentials and persistence;
- public Render showcase mode, which is synthetic and read-only.

Contextual association is not represented as causal provenance. In the tested late-context scenario, Zeek and Suricata events are associated by endpoint tuple and a bounded time window; the result is explicitly non-causal.

## 3. Reliability and security validation

The latest full DEMO/LIVE Compose acceptance passed. It exercised 30-event DEMO backlog drain, 48-event LIVE backlog drain, consumer-group recovery, broker/database/object-store outage recovery, JWT revocation persistence, stable incident identity and evidence-link durability across restart. Each incident evidence row was checked for a unique event ID, raw bucket, content-addressed object key and SHA-256. The telemetry and Zeek event IDs and their references remained present after PostgreSQL/API restart.

The hosted Render smoke passed 20/20 read-only checks. It verified API and dashboard reads, seven rendered pages, dashboard/API feed consistency, disabled ingestion, unauthorised candidate inventory and rejected write operations.

These tests are controlled lab/showcase evidence. They do not prove multi-broker HA, off-host disaster recovery, production identity lifecycle, independent security certification or production capacity.

## 4. Datasets and methodology

### 4.1 CAM-LDS v2

CAM-LDS v2 is an attack-manifestation dataset. The filtered inventory contains 883 step samples across 34 scenario variants and 97 technique labels. The experiment uses 5-fold GroupKFold by scenario_variant to avoid variant leakage. Victim-host log text is used for the text view; attacker-host files and Wazuh files containing ATT&CK identifiers or known technique names are excluded. Consumed files are SHA-256 checked against the manifest. Structured source/file/byte features are L2-normalized; the combined text+structured vector is also row-normalized.

### 4.2 THEIA E3 / REAPr

THEIA E3 is evaluated using the canonical T3 temporal split from the official Theseus protocol: validation 10 April, training 11 April, test 12–13 April 2018 US/Eastern. The allowlist diagnostic uses active process nodes, REAPr attack labels as positives, excludes contaminated nodes, and treats unlabelled process nodes as benign only within the audited T3 scoring universe.

## 5. Results

### 5.1 CAM-LDS multi-label technique classification

| View | Micro-F1 | 95% group-bootstrap CI | Macro-F1 | 95% group-bootstrap CI |
|---|---:|---:|---:|---:|
| Text-only TF-IDF + LinearSVC | 28.75% | 26.12–31.70% | 47.80% | 43.60–50.33% |
| Structured-only | 3.66% | 3.34–3.97% | 3.81% | 3.61–3.95% |
| Combined | 28.21% | 25.80–31.01% | 46.17% | 42.12–48.58% |

Text-only is the strongest observed view. The combined view is close but does not show an observed gain; confidence intervals overlap. Structured-only features have high recall but very low precision. This indicates that the current simple structured block does not add useful discrimination beyond text in this benchmark configuration.

CAM-LDS contains attack manifestations only. It cannot establish benign false-positive rate or specificity. The experiment is not an end-to-end SOC detection test.

### 5.2 THEIA T3 deterministic allowlist

| Baseline | TP | FP | FN | TN | Precision | Recall | F1 | FPR | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Executable novelty | 40 | 186 | 27 | 77,306 | 17.70% | 59.70% | 27.31% | 0.24% | 0.324 |
| Full-command novelty | 42 | 7,126 | 25 | 70,366 | 0.59% | 62.69% | 1.16% | 9.19% | 0.054 |

The test universe contains 77,559 active process nodes: 67 attack-labelled and 77,492 unlabelled process nodes treated as benign under the audited T3 protocol, with one contaminated process excluded. Full-command novelty produces many more false positives for little recall gain.

This is a deterministic baseline, not a GNN or Chain2Wire graph-model result. The negative semantics are not extended to unlabelled events, files or netflow nodes.

## 6. Discussion

The experiments demonstrate that dataset protocol and feature design matter. Group-disjoint CAM-LDS evaluation prevents scenario-variant leakage, while the normalized ablation shows no observed gain from the simple structured feature block. THEIA's executable-level allowlist is more selective than full-command novelty under the official T3 process protocol.

Neither result establishes the central hypothesis. The next experiment must compare isolated detectors, provenance-aware graph features/model, deterministic verification and multi-agent triage on a common leakage-controlled evaluation protocol. It must separate causal edges from contextual associations, report per-group variability and include benign negatives only where label semantics are defensible.

## 7. Limitations

1. No trained graph/GNN detector has a reproducible held-out effectiveness result.
2. No controlled ablation isolates deterministic verification or the multi-agent triage contribution.
3. CAM-LDS is attack-only and cannot support benign FPR/specificity.
4. THEIA negative labels are defensible only for active T3 process nodes under the audited protocol.
5. The tested Zeek/Suricata association is contextual and non-causal.
6. Off-host restore, host-loss recovery, multi-broker HA, external IdP lifecycle, independent penetration testing and production capacity/SLO evidence remain open.
7. The public Render deployment is read-only synthetic showcase hosting, not the LIVE data plane.

## 8. Conclusion

Chain2Wire-SOC provides a substantial integrated SOC pipeline with repeatable controlled-lab acceptance and a public read-only showcase. Two public-data baselines are now reproducible and reveal useful feature/protocol trade-offs. The results are preliminary and do not prove that the proposed provenance/GNN approach improves detection. Further graph-model, deterministic-verification and triage ablations are required before a definitive research conclusion or production claim.

## References

1. M. Landauer et al., “CAM-LDS: Cyber Attack Manifestations for Automatic Interpretation of System Logs and Security Alerts,” International Journal of Information Security, 2026. https://doi.org/10.1007/s10207-026-01318-x.
2. CAM-LDS v2 dataset. https://zenodo.org/records/18861762.
3. THEIA E3 dataset mirror. https://huggingface.co/datasets/alafage/darpa_tc_e3_theia.
4. Official THEIA/REAPr evaluation code. https://github.com/lorenzo9uerra/theseus.
5. THEIA/Theseus evaluation protocol. https://arxiv.org/abs/2608.01454.


### Chronological sensitivity analysis

To test sensitivity to the canonical T3 validation-before-training ordering, a separate strict chronological allowlist diagnostic trained on 10 April, validated on 11 April, and tested on 12–13 April 2018 (US/Eastern). Attack- and contaminated-labelled training processes were excluded from benign vocabulary construction. Executable novelty yielded TP=61, FP=104, FN=6, TN=77,388 (precision 36.97%, recall 91.04%, F1 52.59%, FPR 0.134%, MCC 0.580). Full-command novelty yielded TP=63, FP=7,412, FN=4, TN=70,080 (precision 0.843%, recall 94.03%, F1 1.67%, FPR 9.565%, MCC 0.084%). The strict and canonical outputs are not pooled. The apparent improvement over the canonical executable baseline is descriptive only: the training period and learned vocabulary differ, the test contains only 67 attack-labelled processes, and no multi-seed or confidence interval is available. The result remains a deterministic novelty baseline, not a graph/provenance model or evidence for the central hypothesis. See [workflow #51443043375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375).
