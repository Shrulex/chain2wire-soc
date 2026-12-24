# Chain2Wire-SOC — Final-Year Project Report (Draft)

**Project:** Chain2Wire-SOC  
**Repository:** https://github.com/Shrulex/chain2wire-soc  
**Report date:** 23 December 2026  
**Implementation baseline:** main 597473b6c34232c30e9ff838200fa32490b4f934  
**Status:** technical draft for supervisor/examiner review; not a production certification or a completed research-thesis claim.

## Abstract

Chain2Wire-SOC is a security-operations pipeline intended to investigate multi-stage software supply-chain and CI/CD attacks by correlating code, build, host, network and security telemetry. It combines a streaming ingestion path, normalized event processing, evidence persistence, investigator–challenger–judge triage, provenance/context association, a read-only API/dashboard surface, and separate DEMO and LIVE execution profiles.

The implementation has passed repeatable CPU/contract, dependency-security, relay, and full dual-runtime Compose tests. The latest LIVE acceptance verifies event IDs and content-addressed evidence references before and after service restart, while the hosted Render surface passes a 20-check read-only smoke test. Two public-data baselines are now reproducible: a scenario-grouped CAM-LDS multi-label technique-classification experiment and a canonical THEIA E3/REAPr T3 executable/path novelty diagnostic.

The experiments are preliminary baselines. They do not establish that the proposed provenance/GNN system outperforms isolated detectors or text-only triage. CAM-LDS is attack-only and cannot establish benign false-positive rate. THEIA's negative process-node semantics apply only within the audited T3 REAPr protocol. Production LIVE remains NO-GO pending independent security, high-availability and off-host recovery evidence.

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

Chain2Wire-SOC has a substantial integrated SOC implementation and repeatable controlled-lab acceptance. Its evidence pipeline, event registration, evidence references, restart persistence and public read-only boundary have been tested. The public-data experiments provide reproducible baselines and useful negative/neutral ablation findings. The project is suitable for a controlled academic demonstration, but the main research hypothesis and production-readiness requirements remain open.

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
