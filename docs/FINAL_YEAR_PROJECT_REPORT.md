## Current verified engineering and research status — 27 December 2026

> **Current reconciliation — 30 December 2026.** The exact main commit after PR #339 is `bf67673958b20d47137028d78c35ac69d7f0f54b`; all 15 push-triggered workflows passed on that SHA. The dashboard Playwright dependency is now 1.66.1, with exact-head Core CI, dependency/security audit, Chromium E2E and dual-runtime checks passed before merge. Latest LIVE/DEMO evidence: [run #52694087748](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087748), 600.016 seconds, 9,600 accepted writes, 1,951 overview reads, p95 15.679 ms, p99 24.555 ms, zero dropped iterations/failed requests/retries, and 0.00652-second post-restart backlog drain. This remains single-host synthetic CI evidence, not production certification. R1 remains blocked by the missing SynthChain source-row crosswalk; R2 remains blocked by independent blinded human adjudication and custodian attestation; R3/R4 remain negative results; production LIVE remains NO-GO. These limitations are intentional and must not be converted into positive claims. See [the current final status and verdict](FINAL_PROJECT_STATUS_AND_VERDICT.md) and [machine-readable ledger](AUTONOMOUS_STATE_LEDGER.json).


**Merged main commit:** `4b35f0fb44e15bf63c1e3350287820254217b20d` (squash merge of PR #323; PR head `6ab6e57b45a30a52d2a22abcfbaf345744d8067b`). The PR head passed **14/14 check-runs across 8 workflows** before merge. The expanded LIVE mixed-load acceptance passed on that exact PR head.

- 600.001-second mixed workload; 9,599 accepted telemetry writes; 0 dropped iterations, 0 failed requests and 0 transient retries.
- 1,950 overview reads; 11,549 total HTTP requests; 100% k6 checks passed.
- p95 HTTP latency 20.856 ms; p99 45.149 ms; maximum 139.655 ms.
- Worker restarted during the burst at 300 seconds. All 9,599 acknowledged writes persisted exactly once; measured post-restart backlog drain was 0.0061 seconds.
- The workload used 300 unique short-lived per-VU JWTs and 150-VU ceilings for each of the two k6 scenarios. DEMO integration, LIVE auth/ingestion, S3 backup and restore, encrypted archive restore, PostgreSQL grants/RLS, dashboard/object-store/Kafka isolation, Keycloak OIDC/RBAC, three-broker Redpanda failover, clean-clone reproducibility, deterministic-verifier ablation, CISA KEV compatibility, security audits and CPU contract tests all passed.

**Evidence scope:** ephemeral, single-host GitHub Actions lab run. These figures are not production capacity, external TLS, multi-host HA, off-host disaster recovery, or production SLO certification. The main-branch post-merge 15-workflow release gate is tracked separately on the exact current main SHA; do not infer its completion from PR-head success.

**Research verdict remains unchanged:** SynthChain v4 archive acquisition and integrity are complete, but the dataset remains NOT_ADMITTED and R1 graph-versus-tabular efficacy is not established. R2 still requires independent execution groups and blinded human adjudication. R3 remains a negative ICJ result. R4 TTA showed no detection lift and remains disconnected from live scoring. Production remains NO-GO pending independent security, identity-governance, off-host DR/key-custody, multi-host failover and operator acceptance.

## Current assessment — 27 December 2026

## Exact-main post-merge CI acceptance — 27 December 2026

**Code baseline:** `b0170de2c77e9ad01d979889a9cde88c0c12e913` (PR #319 merge commit).  
**Result:** all 16 push-triggered GitHub Actions workflows on this exact commit completed with `success`. This resolves the previously pending post-merge CI gate for that code baseline.

- [Core CI — run #52066778950](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778950)
- [Dependency security audit — run #52066778952](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778952)
- [Three-broker Redpanda HA/failover — run #52066778970](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778970)
- [TQH-C2 held-out TTA evaluation — run #52066778963](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778963)
- [Kubernetes LIVE manifest validation — run #52066778981](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778981)
- [Deterministic verification provenance ablation — run #52066778957](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778957)
- [Local LIVE TLS reverse-proxy acceptance — run #52066778962](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778962)
- [Real public telemetry input smoke — run #52066778925](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778925)
- [Live CISA KEV feed compatibility — run #52066778927](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778927)
- [Optional GNN model tests — run #52066778997](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778997)
- [Keycloak OIDC identity lifecycle and RBAC — run #52066778969](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778969)
- [Off-host encrypted PostgreSQL backup/cross-runner restore — run #52066778995](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778995)
- [Dashboard Chromium browser E2E — run #52066778961](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778961)
- [Clean-clone release reproducibility — run #52066778971](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778971)
- [LIVE PostgreSQL TTA quarantine integration — run #52066778928](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778928)
- [Dual-runtime Compose integration — run #52066778930](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778930)

The matrix covers core CI, dependency/security, DEMO/LIVE Compose, PostgreSQL TTA, OIDC/RBAC, browser E2E, clean-clone reproducibility, verifier ablation, held-out TTA evaluation, GNN tests, public telemetry, CISA KEV, three-broker HA/failover, encrypted cross-runner restore, Kubernetes schema validation and local TLS.

**Boundary:** these are bounded CI results on the PR #319 merge commit. They do not establish independent R1/R2 research evidence or production external-operator acceptance. Any later documentation-only commit must receive its own exact-SHA validation before a release is tagged.


**Application code baseline:** `b0170de2c77e9ad01d979889a9cde88c0c12e913` (PR #319).  
**Latest documentation-only main SHA at start of this follow-up:** `c57a7ab8a2cd94743e02979d71e988cc4480fdd6`.  
**Latest published prerelease:** [v1.0.0-rc.3](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.3). No v1.0.0-rc.4 tag or release exists.  
**Latest reviewed engineering PRs:** #317 and #319 are merged. PR #317's exact-head checks passed 11/11. PR #319's exact-head checks passed 13/13, including PostgreSQL 17.6 (25/25), OIDC/RBAC, clean-clone, security, browser E2E, held-out TTA and DEMO/LIVE dual-runtime.  
**Post-merge status:** the main-commit validation matrix on `b0170de2c77e9ad01d979889a9cde88c0c12e913` has completed successfully (16/16 push workflows passed). PR-head success is not a substitute for the final exact-main release matrix.  
**Canonical current report:** [Final project status and verdict](FINAL_PROJECT_STATUS_AND_VERDICT.md).

### Bounded research conclusions

- **R1 — PARTIAL.** SynthChain archive and IOC source-line audit is merged. It verifies 2,919 unique positive file-line references: 2,841 text lines, 78 binary Parquet references explicitly unsupported for line offsets; four text references point to blank lines; 685 of 2,837 non-empty text lines do not contain the literal indicator value. All 82,094 step-event source-file paths map to archive members, but no raw-line IDs exist in the CSV exports. Dataset admission remains NOT_ADMITTED. The seven-fold whole-scenario allocation is frozen in [SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json](research/SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json) and checked by a manifest-invariant test; the dataset adapter, paired graph-versus-tabular experiment and cross-layer PR/build/container lineage remain open.
- **R2 — OPEN.** The verifier benchmark still lacks genuinely independent execution groups and blinded human-adjudicated ground truth.
- **R3 — NEGATIVE RESULT PRESERVED.** TF-IDF macro-F1 0.2815 outperformed text-only LLM 0.0895; ICJ abstained on all 166 selected rows under the predeclared precision gate. This is safe referral, not automated triage success or workload reduction.
- **R4 — SAFETY CONTROL PLANE MERGED; NO DETECTION LIFT.** LIVE PostgreSQL TTA quarantine now binds candidates to persisted drift snapshots and ordered feature names, separates stager/reviewer identities and supports append-only audit/rollback. Keep TTA opt-in and disconnected from scoring; do not claim efficacy without a validated model/normalization contract and independent experiment.

### Engineering and production boundary

PR #319's exact-head LIVE 600-second CI workload passed with 9,600 writes, zero dropped iterations, zero failed requests/retries, a worker restart during the burst and successful backlog drain. p95/p99 latency was 22.24/76.65 ms. This is single-host CI lab evidence, not a production SLO or multi-host HA proof. The latest PR-head DEMO/LIVE, PostgreSQL, OIDC, security, clean-clone and browser checks passed; the post-merge exact-main matrix on the PR #319 merge commit passed 16/16 push workflows.

**Verdict: NOT 100% COMPLETE.** The engineering/lab acceptance work has materially advanced. R1/R2 research evidence remains incomplete. R3 is negative; R4 has no detection lift. Production LIVE remains NO-GO until independent off-site backup/key custody, separate-host DR/multi-host failover, external identity/DNS/certificates, independent penetration testing, authenticated LIVE browser acceptance and operator sign-off are completed.

---

## Historical snapshot — superseded by the canonical v1.0.0-rc.3 release evidence

The earlier snapshot below is retained only as a historical audit trail. It is not the final-main run matrix or final experiment result. Use the current assessment at the beginning of this document for the latest main/PR state; use the immutable v1.0.0-rc.3 release page only for that older tagged release's exact commit and workflow matrix.

## Final-main evidence snapshot — 24 December 2026

**Prior main baseline before PR #296:** `197128b2e9f9bff670a29caa44ae54d32d87f34d`  
**Research/lab release:** [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2) (annotated tag and published GitHub prerelease).  
**Release classification:** engineering/research lab candidate only. This is not production certification and does not close the central research hypothesis.

All 13 required push-triggered workflows passed on this exact main SHA:

| Gate | Run |
|---|---:|
| Core CI | [#51644718051](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718051) |
| CISA KEV compatibility | [#51644718025](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718025) |
| Dependency/security audit | [#51644718170](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718170) |
| DEMO + LIVE Compose integration | [#51644718096](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718096) |
| GraphSAGE + CESNET benign evaluation | [#51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020) |
| TTA + causal replay | [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016) |
| Bastet ICJ four-fold evaluation | [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092) |
| Three-broker HA/failover | [#51644718056](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718056) |
| Encrypted backup/cross-runner restore | [#51644718042](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718042) |
| Clean-clone reproducibility | [#51644718037](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718037) |
| Local TLS reverse proxy | [#51644718149](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718149) |
| Keycloak OIDC lifecycle/RBAC | [#51644718027](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718027) |
| Deterministic verifier mechanism ablation | [#51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022) |

The exact-SHA commit check API returned 30 check-run records: all 30 concluded `success` (including repeated release-gate checks); the 13 distinct required push workflows above are the acceptance matrix. The repository had zero open PRs at the time of this verification.

### Final research evidence and claim boundaries

- **R1 — scoped flow-interaction GNN, not cross-layer provenance proof.** TQH-C2 v1.2.5 (CC BY 4.0; DOI 10.5281/zenodo.23905375) archives: `TQH-C2_features_v110.zip` SHA-256 `c68ab96cd429bf2b999be9d1b6467cf9860b7292e9fc3ead5e79680215723617`; `TQH-C2_features_D.zip` SHA-256 `5f1c6c26329f2d68079514b3cfc926931f4fcfe34284862b2681bf213d11a412`. Three-seed Testbed-D GraphSAGE AP was 0.9559–1.0000 and F1 0.9640–0.9934, but the independent CESNET-QUIC22 known-service benign cohort (80,013 target flows; DOI 10.5281/zenodo.7963302) produced 78.8984% frozen GraphSAGE FPR versus 8.0074% edge-logistic FPR. Validation-only W44–W46 calibration followed by untouched W47 reduced FPR to 4.8193% and 4.8143%, respectively; CESNET has no attack labels, so attack recall is not estimable. The task is a flow-interaction graph, not PR/build/container cross-layer provenance; a direct provenance-versus-tabular ablation remains unrun. Artifact digest for exact-main run #51644718020: `7d7718cd89d882107c93964ca4b14fa4a37c22ce03966c96c365c7d9f3eb59a6`.
- **R2 — mechanism test only; independent effectiveness gate open.** Exact-main run #51644718022 and artifact digest `34a2ececfad41704607cc22a69ce2f7b843fd6a6ca04ff1b43a3de77330dd7dc` reproduce four rows from two Forge and two package executions. Ground truth derives from the same raw runtime evidence consumed by the verifier; this is circular for independent accuracy. No independent execution-group count or grouped bootstrap interval is claimed. External human adjudication is still needed.
- **R3 — negative finding; collapse unresolved.** Exact-main run #51644718092; Bastet CSV SHA-256 `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`; 166 single-tag rows, 42 repository groups, four-fold repo-disjoint out-of-fold evaluation. Macro-F1: TF-IDF 0.2897 (group-bootstrap 95% CI 0.2195–0.3552), text-only LLM 0.0895 (0.0484–0.1300), ICJ 0.0566 (0.0313–0.0845). Judge predicted Access Control on 158/166 rows (95.18%); class collapse persists. Reverse-label-order diagnostic macro-F1 0.1049 and human-review rate 21.08% are sensitivity results, not a calibrated abstention policy. ICJ underperforms TF-IDF.
- **R4 — quarantine primitive implemented; detector and deployed adaptation remain unproven.** Exact-main run #51644718016; artifact digest `74d907020553c0a69f81a0c58f0ffa6d0ac7554f1fc6ca13f4789026aebc207f`. On 11,528 TQH-C2 Testbed-D flows (1,964 C2, 9,564 benign), frozen and confidence-gated TTA both had 2.2912% recall, 1.3384% FPR, 26.01% precision and F1 0.0421; grouped 95% intervals were recall 0–2.870% and FPR 1.159–1.487%. Median/p95 causal classifier-alert delay was 234.93/955.57 seconds. Confidence-only self-training accepted 8 malicious updates across three seeds and 100/9,820 in forced-drift replay; trusted-feedback gate accepted zero. The quarantine/rollback primitive exists, but authenticated reviewer identity, durable audit persistence, crash-safe transactions and live adaptation-plane integration remain open.

### Production deployment boundary

Compose LIVE, local TLS reverse proxy, Keycloak OIDC lifecycle tests, Prometheus/Grafana configs, encrypted backup publisher/restore scripts, and the step-by-step [production operator sign-off runbook](live/PRODUCTION_OPERATOR_SIGNOFF.md) exist. The verified LIVE Compose profile is explicitly single-host, one broker and local S3-compatible storage; it is not production HA or multi-tenant hosted service. PR #296 adds a Kustomize-based Kubernetes LIVE workload reference, one-shot migration Job, restricted pods, NetworkPolicies, TLS ingress, PDB/HPA and a kubeconform schema-validation workflow. This is schema-validated only; no cluster deployment or live external-service acceptance has been performed. No independently administered off-site bucket, Object Lock/retention, offline key custody, multi-host cluster, production DNS/public CA/IdP provisioning, browser E2E, independent penetration test or operator sign-off was executed. Production LIVE remains **NO-GO**.

## Abstract

Chain2Wire-SOC is a security-operations pipeline intended to investigate multi-stage software supply-chain and CI/CD attacks by correlating code, build, host, network and security telemetry. It combines a streaming ingestion path, normalized event processing, evidence persistence, investigator–challenger–judge triage, provenance/context association, a read-only API/dashboard surface, and separate DEMO and LIVE execution profiles.

The implementation has passed repeatable CPU/contract, dependency-security, relay, full dual-runtime Compose, automated security-audit and bounded k6 load tests. On PR #292 exact head, the clean-clone suite passed 940 tests (15 skipped, one warning), the 10-minute LIVE mixed workload passed with 9,600 writes and 1,928 reads (zero dropped iterations or failed requests; p95 46.99 ms, p99 169.24 ms), and Redpanda recovered in 6.39 seconds with all 900 acknowledged records drained in 2.24 seconds. These remain bounded single-host lab tests. The hosted Render surface passes a 20-check read-only smoke test. Public-data evaluations now include CAM-LDS, THEIA E3/REAPr, a three-seed TQH-C2 GraphSAGE flow-edge benchmark, an independent CESNET known-service benign/TTA evaluation, and a repo-disjoint Bastet vulnerability-finding ICJ comparison. A runtime-derived Foundry/sinkhole mechanism ablation is also recorded.

The results are mixed and include important negative findings. TQH-C2 GraphSAGE scores highly on a Testbed-D profile holdout but has 78.90% false positives on the independent CESNET benign cohort. Gated TTA does not improve the edge-logistic benign FPR. Bastet ICJ does not outperform text-only LLM or TF-IDF. The four-case verifier mechanism result is circular and does not prove independent detection lift. The central cross-layer provenance plus deterministic-verification hypothesis remains unproven. R1 lacks a direct cross-layer provenance-versus-tabular ablation and independent attack labels; R2 still lacks independent human-adjudicated ground truth. Production LIVE remains NO-GO pending independently administered off-site recovery, multi-host broker failover, production identity-provider provisioning, browser E2E, independent security review and real-world effectiveness evidence.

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

The GraphSAGE model transfers poorly to this independent benign cohort. Gated TTA slightly worsens the edge-logistic FPR point estimate; the confidence intervals overlap. A separate labelled TQH attack TTA replay has recall 2.291%/FPR 1.338% at the fixed threshold; causal first-alert delay was median 234.93 s and p95 955.57 s. Confidence-only adaptation accepted eight malicious updates across three seeds and 100/9,820 in forced replay. Independent attack-family validation and analyst-confirmed feedback/rollback remain open.

### Bastet real-data ICJ taxonomy comparison

The Bastet public dataset was evaluated as a DeFi vulnerability-finding taxonomy task, not SOC incident triage. The final four-fold StratifiedGroupKFold out-of-fold run scored all 166 selected single-tag rows once across 42 repository groups (CSV SHA-256 `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`). The local Qwen2.5-0.5B-Instruct checkpoint was pinned to `7ae557604adf67be50417f59c2c2f167def9a775` for prompt-separated Investigator, Challenger and Judge roles.

| Method | Accuracy | Macro-F1 | Group-bootstrap 95% macro-F1 CI | Coverage | Human review |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.3133 | 0.2897 | 0.2195–0.3552 | 100.00% | 0.00% |
| Local LLM text-only | 0.1627 | 0.0895 | 0.0484–0.1300 | 98.19% | 1.81% |
| Local LLM ICJ | 0.1446 | 0.0566 | 0.0313–0.0845 | 95.78% | 4.22% |

The fixed Judge predicted Access Control on 158/166 rows (95.18%), Arithmetic once and abstained seven times; it made no predictions for Accounting Error, DoS, Input Validation or Logic error. Class-wise precision/recall/F1 and all confusion matrices are in [R3 full results](research/R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md). Reversing label order on identical inputs produced macro-F1 0.1049 and 21.08% review, still below TF-IDF; this is a prompt-order diagnostic, not a selected model or calibrated abstention policy. ICJ shows no lift and the Judge collapse remains unresolved. The CSV does not contain the full paper-reported 849 annotations or reviewer-status metadata.

### Runtime-derived deterministic-verification mechanism ablation

The M4-E2 controlled runner derives scenario labels from raw Foundry invariant before/after output and sinkhole HTTP bytes; it no longer reads fixture attack booleans. Four scenario rows reuse two base Forge executions and two package executions. Score-only accuracy is 0.75; provenance+score accuracy 0.75; verifier-only accuracy 1.00 is circular because the oracle shares the same underlying executions; provenance+verifier accuracy 0.75. No group-bootstrap interval is reported because the four rows are not independent groups. This is a mechanism/integration check, not proof of independent verifier lift.

### Automated security and load validation

PR #276 added full-history Gitleaks, Trivy configuration and dependency scans, and a Syft CycloneDX SBOM. [Run #51512537090](https://github.com/Shrulex/chain2wire-soc/actions/runs/51512537090) reported zero Gitleaks findings after narrowly scoped generic-api-key false-positive allowlisting, zero HIGH/CRITICAL Trivy config/dependency findings, and 126 SBOM components. PR #271's [k6 run #51504073994](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504073994) exercised 720 requests over 60 seconds with zero failures and 14.68 ms p95 latency. These are automated repository/single-host lab checks, not external penetration certification or production capacity evidence.

### Current acceptance boundary

Encrypted PostgreSQL backup and cross-runner restore passed in [run #51504753055](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504753055), but no operator-owned offsite target or host-loss restore has been proven. The Render deployment remains a synthetic read-only showcase. Three-broker single-host HA and Keycloak OIDC/RBAC lifecycle tests passed on the prior tagged baseline; multi-host HA and production identity-provider configuration remain external deployment gates. Production LIVE remains NO-GO.


## 11. Latest research closeout update — 24 December 2026

### R1 — independent benign calibration and domain shift

The exact-current-main R1 run is [#51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020), artifact `17792566431`, ZIP SHA-256 `7d7718cd89d882107c93964ca4b14fa4a37c22ce03966c96c365c7d9f3eb59a6`. Frozen GraphSAGE CESNET benign FPR was 78.8984% (63,129/80,013 flows; day-cluster bootstrap 95% 77.59–79.90%), versus 8.0074% edge-only logistic. A predeclared chronological calibration protocol selected thresholds only on W-2022-44 through W-2022-46 and evaluated untouched W-2022-47: calibrated FPR 4.8193% GraphSAGE and 4.8143% logistic. This is benign-FPR calibration only; CESNET has no attack labels. The graph's warm-up context did not observe endpoint appearances for 84.62% of target flows. This is a flow-interaction graph, not cross-layer repository/build/container provenance. R1 remains partial, not proof of the central thesis. See [R1 calibration results](research/R1_GNN_CESNET_TEMPORAL_CALIBRATION_RESULTS_2026-12-24.md).

### R2 — deterministic verifier ablation

The exact-current-main deterministic-verifier ablation is [#51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022), artifact `17792008446`, ZIP SHA-256 `34a2ececfad41704607cc22a69ce2f7b843fd6a6ca04ff1b43a3de77330dd7dc`. The four-row Foundry/strace experiment remains a mechanism test. Rows reuse two base Forge and two package executions; its runtime-derived label shares evidence with the verifier and cannot serve as independent ground truth. Group-bootstrap intervals over these rows would be pseudo-replication. R2 is blocked pending a genuinely distinct execution corpus and independent human-adjudicated labels. See [R2 admission gate](research/R2_GROUND_TRUTH_ADMISSION_GATE.md).

### R3 — ICJ Judge collapse

The exact-current-main four-fold out-of-fold Bastet evaluation is [run #51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092), artifact `17793555548` (ZIP SHA-256 `edf3321fe7367a1772f2132b0344f2dcee9a03da9d9daab1e69efb9d5f64d8f0`). It scored 166 selected rows across 42 repository groups. Macro-F1: TF-IDF 0.2897 (group-bootstrap 95% CI 0.2195–0.3552), text-only LLM 0.0895 (0.0484–0.1300), ICJ 0.0566 (0.0313–0.0845). The fixed Judge predicted Access Control on 158/166 rows (95.18%) and abstained seven times; raw abstention is not calibrated human review. Reversing label order on identical findings yielded macro-F1 0.1049 and 21.08% review, still below TF-IDF and not selected. The expanded result confirms persistent prompt-order sensitivity and class collapse, not an ICJ improvement. Bastet is CC BY-NC 4.0; the CSV lacks the full paper-reported 849 annotations and row-level reviewer status. See [R3 full class-wise metrics and confusion matrices](research/R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md).

### R4 — causal TTA and poisoning

The exact-current-main TTA run is [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016), artifact `17792770305`, ZIP SHA-256 `74d907020553c0a69f81a0c58f0ffa6d0ac7554f1fc6ca13f4789026aebc207f`. The TQH-C2 v1.2.5 holdout contains 11,528 rows (9,564 benign; 1,964 malicious C2) across 12 held-out captures. Across KSWIN seeds 42/43/44, frozen and pseudo-label-gated classifier metrics were unchanged: recall 2.2912%, FPR 1.3384%, F1 0.0421 (TP 45, FN 1,919, FP 128, TN 9,436). Group-bootstrap 95% intervals: recall 0–2.8697%, FPR 1.1592–1.4874%, F1 0–0.0537. Median first post-onset classifier-alert delay was 234.93s and p95 955.57s across 12/12 attack captures. The confidence-based update gate accepted eight malicious pseudo-updates across the three seeds; forced-drift replay accepted 100/9,820 attack updates without trusted confirmation, while trusted feedback accepted zero. This is controlled replay, not an independent attack-family campaign or production alert-delivery measurement. TTA did not improve detection. See [R4 results](research/R4_CAUSAL_TTA_AND_POISONING_RESULTS_2026-12-24.md).

### Overall research interpretation

R1's temporal threshold calibration controls benign FPR but cannot estimate attack recall; R2 remains blocked by independent ground truth; R3 shows ICJ below TF-IDF; R4 shows no TTA lift and a poisoning weakness. These results do not support a positive claim that cross-layer provenance plus deterministic verification improves multi-stage attack detection. The report must preserve that negative/unfinished conclusion.

### Operational/release candidate boundary

PR #292's ten-minute mixed LIVE load/backpressure/worker-restart benchmark, sustained three-broker Redpanda recovery, dataset-manifest validator, age key-custody runbook, local TLS profile and clean-clone workflow passed on its exact candidate head and were incorporated into the subsequent mainline. The measurements remain bounded single-host CI evidence: they do not certify multi-host HA, durable separately administered offsite storage, independent penetration testing or production LIVE readiness.


## Release and reproducibility addendum — 24 December 2026

- Current release-candidate main at this report snapshot: `197128b2e9f9bff670a29caa44ae54d32d87f34d`, prerelease `v1.0.0-rc.2`. This SHA has 13 successful required push workflows; PR #296 adds the Kubernetes workload and schema gate; the immutable rc.3 release will be published only after all 15 exact-main workflows pass.
- Subsequent fail-closed pseudo-label quarantine/rollback implementation: PR [#293](https://github.com/Shrulex/chain2wire-soc/pull/293), merged as `fdbd027ed55fbe14de8db05d45285803d3c5b5b4`. Its contract tests require a caller-validated reviewer identity and explicit benign confirmation; this module is a safety primitive, not a substitute for deployed identity authorization or durable audit storage.
- Exact-current-main 13-workflow matrix on `197128b2e9f9bff670a29caa44ae54d32d87f34d` is listed in the Final-main evidence snapshot above and in the published release body. Clean-clone exact-main run #51644718037 passed; see its artifact for the exact suite count and manifest audit. A subsequent release candidate will add the Kubernetes schema validation workflow.
- PR #293 validation on head `3f53c3467d851f25aee9c5333b1bc7bf05801f20`: core #51623071362 passed; security #51623071408 passed; optional GNN #51623071353 passed; clean-clone #51623071434 passed.
- The immutable release body is the canonical record for the tag-target SHA and exact push-run matrix. The release workflow now renders the SHA/tag as literal code spans and gates on Kubernetes schema validation as well.
- Research conclusions are unchanged: R1 direct cross-layer provenance ablation and independent attack labels unavailable; R2 independent adjudicated execution groups unavailable; R3 ICJ underperforms TF-IDF with severe label collapse; R4 TTA shows no detection lift and prior confidence-only pseudo-labeling admitted malicious updates. No thesis-superiority claim is supported.
- Clean-clone command: `git clone https://github.com/Shrulex/chain2wire-soc.git && cd chain2wire-soc && git checkout <release-tag-or-commit> && python -m pip install -r requirements/ci-py311-linux.lock && pytest -q`. Run the repository's documented dataset preflight/evaluation commands separately; the general CPU suite does not automatically reacquire every research archive.

## PR #296 candidate evidence addendum — research and deployment delta

The following are reproducible PR-candidate runs, not post-merge exact-main evidence. The immutable release body is authoritative for the merged tag-target SHA and exact-main 15-workflow matrix.

- **R1:** run [#51657365633](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365633), artifact `17798738530`, ZIP SHA-256 `afb97680cca9843dc445a10cffe12bb16cc4d1baa711fc6295b967583f1bd826`. TQH-C2 Testbed-D GraphSAGE AP 0.9559–1.0000/F1 0.9640–0.9934; independent CESNET benign FPR 78.90% frozen GraphSAGE vs 8.0074% edge logistic, then 4.8193% vs 4.8143% after W44–W46-only calibration and untouched W47. CESNET has no attack labels; this is not cross-layer PR/build/container provenance. R1 remains partial.
- **R2:** run [#51657365709](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365709), artifact `17797830444`, ZIP SHA-256 `e47e9cbf7d8866820612a0dfa0b3778c5634b7e7d71e137fd632e1ed79a7daac`. Four mechanism rows still reuse two Forge and two package executions; labels share evidence with the verifier. No independent accuracy or group-bootstrap inference is valid. R2 remains open.
- **R3:** run [#51657365655](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365655), artifact `17799013259`, ZIP SHA-256 `063db4e11702c789947f3e7267e1ea9a47e95bf1f58b70e4c667a46d36d5958b`. On 166 findings/42 repository groups: TF-IDF macro-F1 0.2815 (group-bootstrap 95% CI 0.2291–0.3393), text-only LLM 0.0895 (0.0484–0.1300), calibrated ICJ gate 0.0000 because it abstained on 166/166 rows (100% human review). All validation folds failed the predeclared Wilson lower-precision threshold of 0.70. Raw forward Judge selected Access Control on 162/166; reverse-order diagnostic macro-F1 0.1147 remains below TF-IDF. The gate safely suppresses low-confidence labels but does not repair class collapse. Full class-wise metrics and confusion matrices are in the R3 result file.
- **R4:** run [#51657365672](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365672), artifact `17796692705`, ZIP SHA-256 `856e2edf1ecb7426116e52156d66a7f18080cc39b440a9b9d9e279e91acac6f1`. Frozen and quarantined-without-review TTA remain recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421; median/p95 causal alert delay 234.93/955.57s. In the 9,820-attempt forced-drift attack replay, confidence-only accepted 100 malicious updates; durable quarantine committed zero unreviewed candidates, bounded pending state at 256, rejected 5,184 overflow attempts and rolled back with no pending/committed candidates. R4 improves fail-closed mechanics, not detection.
- **Kubernetes:** the Kustomize LIVE overlay, TLS ingress, NetworkPolicies, PDB/HPA, restricted workloads and migration Job passed Kustomize render, strict kubeconform, Prometheus config/rules and Grafana JSON validation in [run #51724372270](https://github.com/Shrulex/chain2wire-soc/actions/runs/51724372270). No live cluster deployment is implied.
- Candidate full-history Gitleaks, Trivy configuration/dependency, Python and dashboard audits passed in [run #51724225688](https://github.com/Shrulex/chain2wire-soc/actions/runs/51724225688). Post-merge exact-main runs remain the release gate.

These candidate results do not close R1–R3 and do not certify production LIVE.

## 26 December 2026 — post-RC.3 LIVE TTA engineering addendum

The latest published prerelease remains [v1.0.0-rc.3](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.3). RC.4 is an unpublished draft and must not be described as released.

PR [#319](https://github.com/Shrulex/chain2wire-soc/pull/319) is merged. The LIVE TTA control plane derives reviewer identity and role from a verified, non-revoked LIVE JWT, pins operations to LIVE tenant scope, requires persisted flow-alert and same-scenario drift-observation evidence, enforces ordered feature-name and exact numeric snapshot equality, and separates drift producer, stager and reviewer roles. Candidate staging, review, rollback and audit persistence are transactional; the audit table is append-only for the runtime role. Exact-head PostgreSQL 17.6 passed 25/25 tests; all 13 exact-head checks passed.

On the same PR head, core CI passed 939 tests (38 skipped, one warning), clean-clone passed 954 tests (32 skipped, one warning), Keycloak OIDC passed, dependency/security audit passed, deterministic provenance ablation passed, and CISA KEV compatibility passed. The exact-head dual-runtime DEMO/LIVE Compose run is still in progress; sustained LIVE mixed-load, worker restart and acknowledged-write drain acceptance remain pending.

An earlier complete LIVE/DEMO integration attempt on an older PR head recorded 9,600 writes, 1,922 reads, zero dropped iterations, zero failed requests, p95 17.90 ms and p99 23.55 ms. The worker was restarted during the burst and all 9,600 acknowledged writes drained in 0.0072 seconds. This is single-host CI lab evidence, not a production SLO; the latest-head run remains the acceptance gate.

PR #319 is merged and closes the LIVE TTA quarantine control-plane implementation gap only; it does **not** change the negative TTA efficacy findings and does **not** integrate the persisted transform into TCN+GraphSAGE inference. No validated training-time normalization contract or trained checkpoint is available to support safe scorer integration. R1 cross-layer provenance effectiveness, R2 independent adjudicated execution groups, R4 detection lift, and external production-operation gates remain open. No production certification is claimed.

---

## Current final-lap status — 26 December 2026

**Baseline:** current main `22a4811507d528a99c31dc17cc3091fafcf47f8c`. This section distinguishes merged code from open PR candidates; open PR work is not part of main until merged.

### Merged engineering work
- **PR #301:** Chromium dashboard E2E, 4/4 browser tests. This covers the public/read-only dashboard, not authenticated LIVE operator workflows.
- **PR #302:** R2 intake metadata/protocol validator. It enforces declared grouping and reviewer separation but does not authenticate reviewers or create independent ground truth.
- **PR #303:** initial SynthChain candidate screening.
- **PR #305:** telemetry request-boundary and Zeek/context edge-case tests. Clock skew, NAT without a mapping, reversed direction as non-causal context, and duplicate-row ambiguity have explicit outcomes.

### Open exact-head acceptance work
- **PR #315 and #317 — SynthChain acquisition and IOC audit: MERGED.** PR #317 exact-head checks passed 11/11. Artifact [#17929121158](https://github.com/Shrulex/chain2wire-soc/actions/runs/51991645834/artifacts/17929121158) verifies 2,841 text IOC line references in range, 78 Parquet references unsupported for line offsets, four blank text references, and 685 nonmatching literal-value lines. All 82,094 step-event source paths map to archive members, but row-to-raw-line linkage remains open. Dataset admission and R1 effectiveness are not complete.
- **PR #310 — MERGED** (merge commit `22a4811507d528a99c31dc17cc3091fafcf47f8c`). Adds truncated JSON (422) and oversized request (413) rejection tests, transient idempotent retries, separate accepted-write/attempt counters, and a 160-token/160-VU capacity ceiling. Exact-head dual-runtime run [#51980033127](https://github.com/Shrulex/chain2wire-soc/actions/runs/51980033127) passed DEMO and LIVE: 9,599 accepted writes, 0 dropped iterations, 0 failed requests, 9,599/9,599 persisted once after a worker restart during the burst, 0 quarantined, and 0.0104s backlog drain. LIVE p95/p99 were 28.10/208.92ms in single-host CI only. The previous failed run #51977411073 remains documented; the 9,500 floor and zero-drop requirement were not weakened.
- **PR #313 — LIVE TTA quarantine:** exact head `db58fb15e7808c1eb6e86067c93fbfb15a80f21b`. It requires persisted same-scenario drift evidence, a dedicated Ingestor/Admin `drift:write` scope, Analyst/Admin staging, distinct reviewer identity, and the forward-only event-type migration. Exact-head PostgreSQL, CI, security/OIDC and dual-runtime validation are pending. PR #311's predecessor passed PostgreSQL 19/19; #312 was superseded after two test-fixture issues were corrected.
- PRs #299, #304, #306, #307 and #308 were closed unmerged as superseded. No code from those superseded PRs is in main.

### Research evidence and limitations

**R1 — cross-layer provenance: PARTIAL.** SynthChain v1 and latest public v4 archives have publisher-checksum verification and SHA-256 records. Latest v4 record 23884315 contains 593,729 normalized runtime records across seven controlled scenarios and 11 source types. Its IOC metadata contains 3,223 raw references deduplicated within files to 2,919 unique positive file-line records across 22/22 IOC-bearing files: SC1 656, SC2 78, SC3 289, SC4 51, SC5 833, SC6 377, SC7 635. These are positive IOC annotations, not a complete attack/benign label set.

The separate event-step exports contain 82,094 rows and cover only SC1, SC2 and SC4. Their `source_file` values are absolute paths from the publisher's workstation. A deterministic suffix audit mapped all 82,094 step-event rows to exactly one archive member (zero ambiguous/missing), but the CSVs contain no source-line IDs. File-level source lineage is complete; direct event-step-to-IOC row/line mapping has not been demonstrated. The publisher's 74-to-21 candidate-window reduction is explicitly a candidate-volume proxy; its attack/benign labels derive from scenario attack intervals, and its false-positive helper assumes a caller-supplied pure-benign cohort. Unmatched events remain unknown. The publisher event graph uses temporal adjacency, entity, flow-ID and IP-pair edges; it is not explicit PR/build/container provenance.

The [R1 bounded ablation protocol](../docs/research/R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md) and frozen [seven-fold scenario split manifest](research/SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json) define leakage-safe scenario grouping and positive-only metrics. No Chain2Wire graph-versus-tabular effectiveness result, defensible FPR/specificity estimate or full PR/build/container provenance lift has been produced. Even a successful bounded SynthChain runtime-telemetry experiment would not, by itself, prove the full thesis.

**R2 — deterministic verifier: OPEN.** The existing mechanism rows reuse two Forge and two package executions, and labels derive from evidence also consumed by the verifier. PR #302 validates intake metadata and reviewer separation declarations only. Independent execution groups, independently adjudicated/blinded labels and a valid grouped effectiveness estimate are still absent.

**R3 — ICJ triage: NEGATIVE RESULT PRESERVED.** On the repository-disjoint Bastet benchmark, the simpler TF-IDF baseline outperformed text-only LLM and ICJ. The Judge showed class collapse and prompt-order sensitivity. The calibrated fail-closed gate abstained on all 166 held-out rows and routed them to human review. Bastet is a DeFi vulnerability-finding taxonomy, not a general SOC disposition corpus. Do not claim autonomous triage success or reduced analyst workload.

**R4 — TTA: SAFETY CONTROL, NO DETECTION LIFT.** Frozen and pseudo-label-gated adaptation did not improve the measured held-out recall/FPR. Poisoning tests show why confidence-only self-training is unsafe. TTA remains opt-in and `tta_adapted=false`; no scorer integration is allowed until a trained checkpoint, exact feature order/normalization contract, compatible inference transform and independent efficacy experiment exist. PR #311 is a governance/control-plane implementation, not an efficacy result.

### Production acceptance

Production LIVE remains **NO-GO**. The project has useful single-host CI evidence for worker, PostgreSQL, broker and MinIO fault recovery, plus same-stack backup/restore drills. These do not prove independent off-site backup/key custody, separate-host disaster recovery or multi-host failover. External identity, DNS, certificates, independent penetration testing, authenticated LIVE browser acceptance, SLO/incident-response operations and named operator sign-off remain external acceptance gates. No paid infrastructure or billing change is assumed.

### Final verdict

Chain2Wire-SOC has a substantial engineering foundation and a defensible research/lab direction, but it is **not 100% complete**. PRs #317 and #319 are reviewed and merged with green exact-head suites. The post-merge main validation matrix remains the immediate engineering/release gate. Research completion remains gated on R1 effectiveness evidence and R2 independent adjudication. R3 remains a documented negative result; R4 remains disconnected from scoring absent a valid scorer contract and efficacy evidence. Production certification cannot be claimed under the current external-infrastructure constraints.