# Chain2Wire-SOC — Final-Year Project Report (Draft)

**Project:** Chain2Wire-SOC  
**Repository:** https://github.com/Shrulex/chain2wire-soc  
**Report date:** 24 December 2026  
**Implementation baseline:** main 75cdf3f5f87f20b4eba73f35ff88cfc4dc460865  
**Status:** technical draft for supervisor/examiner review; not a production certification or a completed research-thesis claim.

## Abstract

Chain2Wire-SOC is a security-operations pipeline intended to investigate multi-stage software supply-chain and CI/CD attacks by correlating code, build, host, network and security telemetry. It combines a streaming ingestion path, normalized event processing, evidence persistence, investigator–challenger–judge triage, provenance/context association, a read-only API/dashboard surface, and separate DEMO and LIVE execution profiles.

The implementation has passed repeatable CPU/contract, dependency-security, relay, full dual-runtime Compose, automated security-audit and bounded k6 load tests. The hosted Render surface passes a 20-check read-only smoke test. Public-data evaluations now include CAM-LDS, THEIA E3/REAPr, a three-seed TQH-C2 GraphSAGE flow-edge benchmark, an independent CESNET known-service benign/TTA evaluation, and a repo-disjoint Bastet vulnerability-finding ICJ comparison. A runtime-derived Foundry/sinkhole mechanism ablation is also recorded.

The results are mixed and include important negative findings. TQH-C2 GraphSAGE scores highly on a Testbed-D profile holdout but has 78.90% false positives on the independent CESNET benign cohort. Gated TTA does not improve the edge-logistic benign FPR. Bastet ICJ does not outperform text-only LLM or TF-IDF. The four-case verifier mechanism result is circular and does not prove independent detection lift. The central cross-layer provenance plus deterministic-verification hypothesis remains unproven. Production LIVE remains NO-GO pending durable off-host recovery, multi-broker failover, identity lifecycle, browser E2E, independent security review and real-world effectiveness evidence.

## 1. Problem statement

Modern CI/CD and software supply-chain attacks can cross repository events, build systems, containers, hosts and network activity. A SOC that evaluates each detector independently may lose the relationship between an initial code/build event and later runtime manifestations. Text-only triage can also overstate relationships when evidence is incomplete, delayed or ambiguous.

The project investigates whether cross-layer provenance correlation, combined with deterministic security verification, can improve multi-stage incident detection and reduce false-positive decisions compared with isolated detectors and text-only multi-agent triage.

## 2. Objectives

1. Ingest security and software-supply-chain telemetry through a bounded streaming path.
2. Normalize events into a consistent evidence representation.
3. Persist event, incident and evidence relationships with idempotency and recovery behaviour.
4. Correlate code/build/host/network context while distinguishing causal provenance from non-causal contextual association.
5. Provide transparent investigator–challenger–judge triage and a read-only dashboard/API.
6. Keep synthetic DEMO data isolated from authorised LIVE-lab telemetry.
7. Build reproducible, rights-aware public-data experiments and document their limitations.

## 3. System architecture

The implemented path is:

1. **Sources and adapters:** CI/build evidence, host/security telemetry, Zeek network context, simulator events and supported normalized inputs.
2. **Broker and relay:** Redpanda-backed event delivery with bounded retries, consumer-group recovery and explicit persistence semantics.
3. **Normalization and evidence handling:** typed event records, OCSF/ECS-oriented fields, raw-object references and SHA-256 integrity metadata.
4. **SOC processing:** idempotent ingestion, evidence/conflict handling, incident correlation, investigator–challenger–judge triage and provenance/context association.
5. **Persistence:** PostgreSQL for LIVE state, isolated DEMO state, and S3-compatible object storage for raw/evidence objects.
6. **API and dashboard:** read-only incident, alert, telemetry and drift views, evidence references, case context and exported findings.

The system keeps causal provenance distinct from contextual association. In the tested late-context scenario, a Zeek connection was associated with Suricata telemetry using endpoint tuple and timestamp proximity. That relationship is explicitly non-causal.

## 4. Operating modes

| Mode | Intended use | Data policy |
|---|---|---|
| Public Render showcase | Examiner/reviewer walkthrough | Synthetic data only; read-only |
| Local DEMO | Inert attack scenarios and pipeline-stage demonstration | Synthetic data only; dedicated DEMO resources |
| Local LIVE lab | Controlled ingestion and incident investigation | Only authorised telemetry; separate credentials, resources and tenant boundaries |
| Research evaluation | Reproducible dataset experiments | Rights-cleared, pinned datasets with manifests and split controls |

The public Render deployment is not the interactive LIVE data plane. Its hosted ingestion endpoint is disabled, and write probes are rejected.

## 5. Security and reliability controls

The implementation includes mode separation, JWT/RBAC and revocation behaviour, fixed-tenant database/RLS checks, role-scoped database privileges, broker and object-store boundaries, content-addressed evidence references, audit-chain validation, idempotent persistence and failure/recovery tests.

The latest full DEMO/LIVE Compose acceptance passed:

- DEMO simulator-to-broker-to-worker pipeline, 30-event backlog drain, consumer-member loss/rejoin, broker/database replay recovery, RLS and reset-token boundaries.
- LIVE 48-event backlog drain, consumer-group recovery, broker/database/object-store outage recovery, JWT revocation persistence, stable incident identity and late-context association.
- Unique evidence event IDs, raw bucket/object key/SHA-256 references and telemetry/Zeek event IDs verified before and after PostgreSQL/API restart.
- Dashboard route returned HTTP 200; raw object hash was reverified after restart.

SOAR execution was not performed. The object snapshot/restore exercise was an ephemeral in-cluster test, not proof of off-host disaster recovery.

The public Render smoke passed 20/20 checks: API and dashboard reads returned 200, seven dashboard pages rendered, dashboard feeds matched API feeds, ingestion remained disabled (503), unauthorised candidate inventory was rejected (401), and four write probes were rejected (405).

## 6. Research datasets and experiments

### 6.1 CAM-LDS v2

CAM-LDS v2 is used for attack-step manifestation and technique classification. The filtered inventory covers 883 labelled steps, 34 scenario variants and 97 technique labels. The benchmark uses 5-fold GroupKFold by scenario_variant to prevent variant leakage.

The text-only model uses victim-host log text. Attacker-host files and label-bearing Wazuh files are excluded; consumed files are checked against manifest SHA-256; oversized files are skipped; only aggregate metrics are retained.

| View | Micro-F1 | 95% group-bootstrap CI | Macro-F1 | 95% group-bootstrap CI |
|---|---:|---:|---:|---:|
| Text-only TF-IDF + LinearSVC | 28.75% | 26.12–31.70% | 47.80% | 43.60–50.33% |
| Structured-only, L2-normalized | 3.66% | 3.34–3.97% | 3.81% | 3.61–3.95% |
| Combined text + structured, normalized | 28.21% | 25.80–31.01% | 46.17% | 42.12–48.58% |

Text-only is the strongest observed view. The combined view is close but has no observed gain; confidence intervals overlap. The structured-only view has high recall but very low precision.

**Limit:** CAM-LDS is attack-only. It cannot support benign FPR, specificity or production IDS claims. The experiment is step-level technique classification, not a full SOC incident-detection evaluation.

### 6.2 THEIA E3 / REAPr T3

The pinned THEIA mirror revision is 690e8889c36429db1f62da22ec7ac06254d76e6a. The deterministic allowlist diagnostic follows the official T3 protocol: validation 10 April, training 11 April, test 12–13 April 2018 US/Eastern. It scores active process nodes, treats REAPr attack labels as positives, excludes contaminated nodes, and treats unlabelled active T3 process nodes as benign only under the audited protocol.

| Baseline | TP | FP | FN | TN | Precision | Recall | F1 | FPR | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Executable novelty | 40 | 186 | 27 | 77,306 | 17.70% | 59.70% | 27.31% | 0.24% | 0.324 |
| Full-command novelty | 42 | 7,126 | 25 | 70,366 | 0.59% | 62.69% | 1.16% | 9.19% | 0.054 |

The full-command novelty baseline adds little recall but greatly increases false positives. Unlabelled event, file and netflow nodes are not treated as benign.

**Limit:** this is a deterministic executable/path baseline, not a trained GNN or Chain2Wire provenance model.

## 7. Evaluation and validation evidence

- CPU/application contract suite and dependency-security workflows passed on the latest PR heads.
- Artifact upload/download round-trip passed across dependent jobs with exact SHA-256 verification.
- Optional GNN model-path tests passed; this is not a trained-model benchmark.
- Optional LangGraph tests passed; this is not evidence of LLM-backed reasoning quality.
- Live relay runtime smoke passed.
- Full DEMO/LIVE Compose integration passed with evidence-link validation across restart.
- Public Render read-only smoke passed 20/20 checks.

Exact run links and evidence boundaries are maintained in [the status and acceptance report](STATUS_AND_ACCEPTANCE_2026-12-23.md).

## 8. Limitations and remaining work

1. The central provenance-correlation/deterministic-verification hypothesis has not yet been established by controlled ablations.
2. No trained graph/GNN detector has a reproducible held-out performance report.
3. No independent benign benchmark is admitted for general FPR/specificity evaluation. CAM-LDS cannot provide that measure.
4. Drift and test-time adaptation need chronological real-data evaluation.
5. The current association of Zeek and Suricata evidence is contextual and non-causal.
6. Off-host restore, host-loss recovery, multi-broker HA, production identity-provider lifecycle, independent penetration testing and capacity/SLO evidence remain open.
7. The Render Free surface is read-only synthetic showcase hosting, not production LIVE.

## 9. Conclusion

Chain2Wire-SOC has a substantial integrated SOC implementation and repeatable controlled-lab acceptance. Its evidence pipeline, event registration, evidence references, restart persistence, public read-only boundary, automated repository security scans and bounded load benchmark have been tested. The expanded public-data experiments provide reproducible baselines, an externally poor GNN transfer result, no ICJ lift and a limited runtime-derived verifier mechanism test. The project is suitable for a controlled academic demonstration, but the main research hypothesis and production-readiness requirements remain open.

## References

1. M. Landauer et al., “CAM-LDS: Cyber Attack Manifestations for Automatic Interpretation of System Logs and Security Alerts,” International Journal of Information Security, 2026. DOI: https://doi.org/10.1007/s10207-026-01318-x.
2. CAM-LDS v2 dataset: https://zenodo.org/records/18861762.
3. THEIA E3 public mirror: https://huggingface.co/datasets/alafage/darpa_tc_e3_theia.
4. Official THEIA/REAPr evaluation implementation: https://github.com/lorenzo9uerra/theseus.
5. THEIA/Theseus evaluation protocol preprint: https://arxiv.org/abs/2608.01454.


## Additional THEIA sensitivity experiment (24 December 2026)

A separate strict chronological sensitivity run was added after the canonical Theseus-comparable baseline. It uses 10 April 2018 for training, 11 April for validation and 12–13 April for test (US/Eastern), excluding attack- and contaminated-labelled training processes from benign vocabulary construction. The canonical and strict protocols are retained as separate outputs.

| Strict chronological baseline | TP | FP | FN | TN | Precision | Recall | F1 | FPR | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Executable novelty | 61 | 104 | 6 | 77,388 | 36.97% | 91.04% | 52.59% | 0.134% | 0.580 |
| Full-command novelty | 63 | 7,412 | 4 | 70,080 | 0.843% | 94.03% | 1.67% | 9.565% | 0.084 |

The 77,559-process test scoring universe contains 67 attack-labelled positives; contaminated processes are excluded and unlabelled process nodes are treated as benign only under the audited T3 protocol. This one-slice sensitivity result is not a causal comparison because the training window and resulting vocabulary differ from the canonical split. No confidence interval or multi-seed result is claimed. The executable novelty baseline is still not a GNN or cross-layer provenance detector and does not test the central Chain2Wire hypothesis. Evidence: [workflow #51443043375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375).


## Additional research and engineering evaluation (24 December 2026)

### TQH-C2 GraphSAGE flow-edge benchmark

TQH-C2 v1.2.5 (CC BY 4.0; DOI 10.5281/zenodo.23905375) was used for a narrow benign-versus-C2 flow-edge task. Three GraphSAGE seeds were trained on Testbeds A/B/C and evaluated once on 12 Testbed D captures. The first 20% of each capture formed chronological graph context; the later 80% were prediction targets. Reconnaissance labels were excluded, not recoded as benign. Testbed D is a profile holdout, not an adversary-family holdout; Merlin appears in both training Testbed B and test Testbed D.

| Seed | AP | F1 | Precision | Recall | FPR |
|---:|---:|---:|---:|---:|---:|
| 42 | 0.9559 | 0.9652 | 0.9470 | 0.9842 | 0.0103 |
| 43 | 1.0000 | 0.9640 | 1.0000 | 0.9305 | 0.0000 |
| 44 | 1.0000 | 0.9934 | 1.0000 | 0.9869 | 0.0000 |

The edge-logistic baseline achieved AP 0.2606, recall 0 and F1 0 at its validation-selected threshold. These internal results are not a cross-layer provenance detector result.

### Independent CESNET benign transfer and gated TTA

CESNET-QUIC22 (CC BY 4.0; DOI 10.5281/zenodo.7963302) contributed 80,013 target flows from 32 day groups and 102 known application/service classes. The labels identify service class, not maliciousness or analyst feedback.

| Model/policy | Benign FPR | Day-cluster bootstrap 95% |
|---|---:|---:|
| Frozen TQH-trained GraphSAGE | 78.90% | 77.59–79.90% |
| Frozen edge logistic | 8.007% | 7.815–8.223% |
| Gated TTA, seed 42 | 8.219% | 7.991–8.451% |
| Gated TTA, seed 43 | 8.249% | 8.023–8.465% |
| Gated TTA, seed 44 | 8.186% | 7.976–8.412% |

The GraphSAGE model transfers poorly to this independent benign cohort. Gated TTA slightly worsens the edge-logistic FPR point estimate; the confidence intervals overlap. A separate labelled TQH attack TTA replay has recall 0.0229/FPR 0.0134 at the fixed threshold and accepts 23 pseudo-label updates, including three attack-labelled flows. Detection delay and replay/poisoning stress tests remain open.

### Bastet real-data ICJ taxonomy comparison

The Bastet public dataset was evaluated as a vulnerability-finding taxonomy task, not SOC incident triage. The repo-disjoint split used 27 train, 10 validation and five test groups (20 test rows). The local Qwen2.5-0.5B model served prompt-separated Investigator, Challenger and Judge roles.

| Method | Accuracy | Macro-F1 |
|---|---:|---:|
| TF-IDF + LinearSVC | 0.25 | 0.1606 |
| Local LLM text-only | 0.25 | 0.0694 |
| Local LLM ICJ | 0.25 | 0.0667 |

The Judge selected Access Control for all 20 test rows. ICJ shows no lift and is slower than text-only. The public CSV has incomplete reviewer-level provenance and the test set is small.

### Runtime-derived deterministic-verification mechanism ablation

The M4-E2 controlled runner derives scenario labels from raw Foundry invariant before/after output and sinkhole HTTP bytes; it no longer reads fixture attack booleans. Four scenario rows reuse two base Forge executions and two package executions. Score-only accuracy is 0.75; provenance+score accuracy 0.75; verifier-only accuracy 1.00 is circular because the oracle shares the same underlying executions; provenance+verifier accuracy 0.75. No group-bootstrap interval is reported because the four rows are not independent groups. This is a mechanism/integration check, not proof of independent verifier lift.

### Automated security and load validation

PR #276 added full-history Gitleaks, Trivy configuration and dependency scans, and a Syft CycloneDX SBOM. [Run #51512537090](https://github.com/Shrulex/chain2wire-soc/actions/runs/51512537090) reported zero Gitleaks findings after narrowly scoped generic-api-key false-positive allowlisting, zero HIGH/CRITICAL Trivy config/dependency findings, and 126 SBOM components. PR #271's [k6 run #51504073994](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504073994) exercised 720 requests over 60 seconds with zero failures and 14.68 ms p95 latency. These are automated repository/single-host lab checks, not external penetration certification or production capacity evidence.

### Current acceptance boundary

Encrypted PostgreSQL backup and cross-runner restore passed in [run #51504753055](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504753055), but no operator-owned offsite target or host-loss restore has been proven. The Render deployment remains a synthetic read-only showcase. Multi-broker failover and Keycloak OIDC/RBAC lifecycle workflows are still under validation in PRs #273 and #270 at this report snapshot. Production LIVE remains NO-GO.


## Final engineering and evaluation closeout — 24 December 2026

The latest merged main baseline is `75cdf3f5f87f20b4eba73f35ff88cfc4dc460865`. The final engineering batch merged three-broker Redpanda HA (PR #273), raw-evidence deterministic-verifier mechanism testing (PR #277), encrypted offsite backup publication/cross-runner restore (PR #278), PostgreSQL-backed local Keycloak OIDC lifecycle/RBAC (PR #270), and expanded TQH-C2 GraphSAGE/TTA diagnostics (PR #279).

### Final measured results

- Three-seed GraphSAGE on the TQH-C2 Testbed-D profile holdout: F1 0.9640–0.9934 and AP 0.9559–1.0000. The edge-logistic baseline at its frozen validation threshold had zero recall on that holdout.
- Independent CESNET-QUIC22 known-service benign cohort (80,013 flows): GraphSAGE FPR 78.90%; edge-logistic FPR 8.01%. Three-seed gated TTA adapted FPR 8.19–8.25%, with no improvement over frozen.
- Attack-side TQH-C2 TTA: frozen and gated recall/FPR/F1 2.291%/1.338%/4.212%; 3 of 23 accepted pseudo-label updates were later-labelled malicious C2. Retrospective KSWIN signal delay was median 746.86 s, p95 3,529.94 s; this is not classifier alert latency.
- Bastet vulnerability-finding taxonomy comparison: ICJ macro-F1 0.0667, text-only LLM 0.0694, TF-IDF 0.1606. The Judge predicted Access Control for all 20 test rows; no ICJ lift.
- M4-E2 verifier/provenance mechanism ablation: four controlled rows, with verifier-only accuracy 1.0 due to a circular raw-execution oracle; this does not establish independent verifier effectiveness.
- Production engineering: three-broker RF=3 single-host failover passed; encrypted backup S3 API emulator/read-back and cross-runner restore passed; Keycloak OIDC lifecycle/RBAC and dual-runtime DEMO/LIVE Compose acceptance passed.

### Deployment and research limitations

The project is ready for a controlled academic/lab demonstration, not production-certified. The offsite publisher has not been exercised against a genuinely independent operator-controlled destination; three brokers share one Docker host; production IdP/TLS/secret custody are not provisioned; no independent penetration test or sustained multi-host SLO review has been performed.

The central research hypothesis—cross-layer provenance correlation plus deterministic verification improving real-world multi-stage attack detection and reducing false-positive SOC decisions—remains unproven. The deterministic-verifier experiment lacks an independent oracle and sufficient independent execution groups; Bastet is vulnerability taxonomy rather than incident disposition; the flow-edge GNN is not the cross-layer provenance graph. An independently adjudicated SOC incident dataset and an independent execution oracle are still required.
