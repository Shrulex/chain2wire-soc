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

- **R1 — PARTIAL.** SynthChain archive and IOC source-line audit is merged. It verifies 2,919 unique positive file-line references: 2,841 text lines, 78 binary Parquet references explicitly unsupported for line offsets; four text references point to blank lines; 685 of 2,837 non-empty text lines do not contain the literal indicator value. All 82,094 step-event source-file paths map to archive members, but no raw-line IDs exist in the CSV exports. Dataset admission remains NOT_ADMITTED; the seven-fold whole-scenario split is now frozen; dataset admission, the paired graph-versus-tabular experiment and cross-layer PR/build/container lineage remain open.
- **R2 — OPEN.** The verifier benchmark still lacks genuinely independent execution groups and blinded human-adjudicated ground truth.
- **R3 — NEGATIVE RESULT PRESERVED.** TF-IDF macro-F1 0.2815 outperformed text-only LLM 0.0895; ICJ abstained on all 166 selected rows under the predeclared precision gate. This is safe referral, not automated triage success or workload reduction.
- **R4 — SAFETY CONTROL PLANE MERGED; NO DETECTION LIFT.** LIVE PostgreSQL TTA quarantine now binds candidates to persisted drift snapshots and ordered feature names, separates stager/reviewer identities and supports append-only audit/rollback. Keep TTA opt-in and disconnected from scoring; do not claim efficacy without a validated model/normalization contract and independent experiment.

### Engineering and production boundary

PR #319's exact-head LIVE 600-second CI workload passed with 9,600 writes, zero dropped iterations, zero failed requests/retries, a worker restart during the burst and successful backlog drain. p95/p99 latency was 22.24/76.65 ms. This is single-host CI lab evidence, not a production SLO or multi-host HA proof. The latest PR-head DEMO/LIVE, PostgreSQL, OIDC, security, clean-clone and browser checks passed; the post-merge exact-main matrix on the PR #319 merge commit passed 16/16 push workflows.

**Verdict: NOT 100% COMPLETE.** The engineering/lab acceptance work has materially advanced. R1/R2 research evidence remains incomplete. R3 is negative; R4 has no detection lift. Production LIVE remains NO-GO until independent off-site backup/key custody, separate-host DR/multi-host failover, external identity/DNS/certificates, independent penetration testing, authenticated LIVE browser acceptance and operator sign-off are completed.

---

## Historical snapshot — superseded by the canonical v1.0.0-rc.3 release evidence

The earlier snapshot below is retained only as a historical audit trail. It is not the final-main run matrix or final experiment result. Use the current assessment at the beginning of this document for the latest main/PR state; use the immutable v1.0.0-rc.3 release page only for that older tagged release's exact commit and workflow matrix.

## Final-main evidence snapshot — 25 December 2026

**Prior main baseline before PR #296:** `197128b2e9f9bff670a29caa44ae54d32d87f34d`  
**Published research/lab prerelease:** [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2). All 13 required push-triggered workflows passed on this exact SHA; all 30 commit check-run records concluded success. Zero open PRs were returned by the repository PR query.

| Gate | Exact-main run |
|---|---:|
| Core CI | [#51644718051](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718051) |
| CISA KEV | [#51644718025](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718025) |
| Security audit | [#51644718170](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718170) |
| Dual-runtime DEMO/LIVE | [#51644718096](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718096) |
| GraphSAGE/CESNET | [#51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020) |
| TTA/causal replay | [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016) |
| Bastet ICJ | [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092) |
| Three-broker HA | [#51644718056](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718056) |
| Encrypted backup/restore | [#51644718042](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718042) |
| Clean clone | [#51644718037](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718037) |
| Local TLS | [#51644718149](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718149) |
| Keycloak OIDC | [#51644718027](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718027) |
| Verifier ablation | [#51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022) |

**R1:** TQH-C2 v1.2.5 archive SHA-256 values: `c68ab96cd429bf2b999be9d1b6467cf9860b7292e9fc3ead5e79680215723617` and `5f1c6c26329f2d68079514b3cfc926931f4fcfe34284862b2681bf213d11a412`. GraphSAGE Testbed-D AP 0.9559–1.0000/F1 0.9640–0.9934; independent CESNET benign FPR 78.8984% versus edge-logistic 8.0074%. W44–W46 validation-only calibration then untouched W47 gave 4.8193% versus 4.8143%. CESNET has no attack labels and no direct cross-layer provenance-versus-tabular ablation was run. R1 remains partial.

**R2:** four mechanism rows from two Forge and two package executions; verifier labels derive from the same runtime evidence, so accuracy is circular. No independent grouped bootstrap or effectiveness lift. R2 remains open.

**R3:** the PR #296 four-fold candidate run on 166 findings/42 repositories reports TF-IDF macro-F1 .2815 (95% group-bootstrap CI .2291–.3393), text-only LLM .0895 (.0484–.1300), and calibrated ICJ macro-F1 0.0 because all 166 rows are abstained to human review. All four validation folds failed the predeclared Wilson lower-precision bound .70. Raw forward Judge still selected Access Control 162/166; reverse-order diagnostic macro-F1 .1147 remains below TF-IDF. This is safe abstention, not a fix to class collapse.

**R4:** 11,528 TQH-C2 flows; frozen and quarantined-without-review TTA both recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 .0421. Median/p95 causal alert delay 234.93/955.57 s. Confidence-only self-training accepted 8 malicious updates across three seeds and 100/9,820 forced-drift attempts; durable quarantine committed zero unreviewed candidates, bounded pending at 256, rejected 5,184 overflow attempts and rolled back cleanly. No detection lift. PR #319 has merged the LIVE JWT/role/tenant control-plane adapter; scorer/checkpoint integration and independent efficacy remain open.

**Deployment boundary:** Compose LIVE is one host/one broker/local S3-compatible storage; TLS and Keycloak are local integration profiles; off-site encrypted backup publisher/runbook exist but no independently administered destination was exercised. Prometheus/Grafana configs exist. PR #296 adds Kustomize Kubernetes LIVE manifests and strict schema validation; PR candidate run #51724372270 passed Kustomize render, kubeconform, Prometheus config/rules and Grafana JSON validation. No cluster apply/acceptance has been performed. No independent pentest, external operator sign-off or multi-host DR/HA has been performed. **Production LIVE: NO-GO.**

## Evidence update — candidate acceptance
- Exact PR #292 head passed CI, dependency security, DEMO/LIVE, GraphSAGE, TTA, Bastet, verifier, three-broker HA, encrypted backup/restore, clean-clone reproducibility, local TLS and OIDC workflows.
- Ten-minute single-host LIVE test: 9,600 writes + 1,928 reads; zero dropped iterations/failures; p95 46.99 ms, p99 169.24 ms; all writes persisted after worker restart.
- Three-broker single-host test: 6.39 s recovery; 900/900 acknowledged messages drained in 2.24 s; no duplicates or missing IDs.
- Research findings remain negative/partial; the central hypothesis is not proven and production LIVE remains NO-GO.

## Slide 1 — Title
- Chain2Wire-SOC: provenance-aware security operations for multi-stage CI/CD attack investigation.
- Research question and project team/author details.
- One-line boundary: controlled lab/demo implementation; production certification not claimed.

## Slide 2 — Problem and motivation
- Multi-stage software supply-chain attacks cross repository, build, host and network layers.
- Isolated alerts lose context; text-only triage can overstate causality.
- Need stable evidence identity, cross-layer association and reproducible verification.

## Slide 3 — Research question and hypothesis
- Does cross-layer provenance correlation plus deterministic verification improve detection and reduce false-positive SOC decisions?
- Compare isolated baselines, text-only triage and provenance-aware analysis.
- State clearly: hypothesis is not yet proven; this submission reports architecture and preliminary baselines.

## Slide 4 — Architecture overview
- Source adapters → Redpanda → normalization → evidence store → incident correlation → I-C-J triage → API/dashboard.
- Show raw evidence SHA-256 references and incident identity.
- Distinguish causal provenance edges from contextual associations.

## Slide 5 — DEMO and LIVE isolation
- DEMO: inert scenarios, resettable synthetic state.
- LIVE: authorised telemetry, separate credentials and persistence.
- Render: synthetic, read-only showcase only.
- Emphasise no cross-mode database, broker, bucket or credential reuse.

## Slide 6 — Evidence and security controls
- JWT/RBAC and revocation.
- PostgreSQL RLS and tenant boundaries.
- Content-addressed evidence object keys and SHA-256.
- Idempotency, audit-chain checks and read-only hosted surface.

## Slide 7 — End-to-end LIVE example
- Suricata telemetry and Zeek connection context.
- Endpoint/time association within a bounded window.
- Stable incident ID after enrichment.
- Label association as non-causal; show evidence references.

## Slide 8 — Reliability and integration testing
- DEMO: 30-event backlog, consumer loss/rejoin, RLS/reset boundary.
- LIVE: 48-event backlog, broker/database/object-store recovery, JWT revocation persistence.
- Evidence links and event IDs survive restart.
- Encrypted PostgreSQL backup/restore across separate CI runners.
- k6: 720 requests, zero failures, 14.68 ms p95; single-host synthetic benchmark.
- Dashboard returns 200; SOAR not executed.

## Slide 9 — Public Render verification
- 20/20 read-only checks.
- Seven dashboard pages 200.
- Ingestion disabled 503; missing token 401; write probes 405.
- Render is not the interactive LIVE data plane.

## Slide 10 — CAM-LDS experiment
- 883 steps, 34 scenario groups, 97 labels.
- 5-fold GroupKFold by scenario variant.
- Text-only micro-F1 28.75%, macro-F1 47.80%.
- Structured-only 3.66% micro-F1; combined 28.21%.
- Interpret: no observed gain from simple structured block; attack-only dataset, no FPR.

## Slide 11 — THEIA T3 baseline
- Official temporal split, active process nodes only.
- Executable novelty FPR 0.24%; full-command novelty FPR 9.19%.
- Similar recall but full-command baseline has many more false positives.
- Explain audited REAPr negative semantics and contamination exclusion.

## Slide 12 — TQH-C2 GraphSAGE and independent benign transfer
- Three GraphSAGE seeds: Testbed-D holdout AP 0.9559–1.0000, F1 0.9640–0.9934.
- External CESNET known-service benign cohort: exact-current-main GraphSAGE run #51644718020; frozen FPR 78.8984%.
- Edge-logistic baseline FPR 8.007%; validation-only W44–W46 calibration on untouched W47 gives GraphSAGE 4.8193% and logistic 4.8143%; three-seed gated TTA FPR 8.187–8.249%.
- Interpretation: strong internal holdout does not transfer; TTA does not improve benign FPR.

## Slide 13 — Real-data ICJ and deterministic verification
- Bastet four-fold repository-grouped out-of-fold evaluation (166 findings/42 repo groups): TF-IDF macro-F1 0.2897 (95% group-bootstrap CI 0.2195–0.3552); text-only LLM 0.0895 (0.0484–0.1300); ICJ 0.0566 (0.0313–0.0845).
- Judge predicted Access Control on 158/166 (95.18%); raw abstention 4.22% is not calibrated. Reverse-label-order diagnostic macro-F1 0.1049 with 21.08% review, still below TF-IDF. No ICJ lift; taxonomy task, not SOC incident triage.
- M4-E2 verifier exact-current-main run #51644718022; mechanism test derives labels from raw Foundry invariant and sinkhole HTTP evidence.
- Four rows reuse two base Forge and two package executions; verifier-only 1.0 accuracy is circular, no independent lift claim. Exact-current-main TTA run #51644718016 shows no lift; median/p95 causal alert delay 234.93s/955.57s.

## Slide 14 — Security, operations and production boundary
- Gitleaks full history: 0 findings; Trivy config/dependency: 0 HIGH/CRITICAL; Syft SBOM: 126 components.
- k6: 720 requests, zero failures, p95 14.68 ms.
- Encrypted cross-runner backup/restore passed; durable offsite/host-loss recovery remains open.
- Render is synthetic read-only; no public LIVE data plane; SOAR remains dry-run.

## Slide 15 — Conclusion and remaining gates
- Chain2Wire-SOC is ready for a controlled academic/lab demonstration.
- The central cross-layer provenance + deterministic-verification hypothesis remains unproven; negative findings are reported honestly.
- Three-broker single-host HA and Keycloak OIDC/RBAC lifecycle checks passed on the tagged baseline; multi-host resilience and production issuer/secret configuration remain open.
- Browser E2E, external security review, durable off-host DR, production SLOs and independent detection effectiveness remain gates.
- Demo sequence: start local DEMO, run one scenario, inspect incident/evidence, show API/dashboard, then show acceptance and research artifacts.


## Latest validation evidence update

**Historical evidence baseline:** merged main `8d057505e8d93f283440e1171abca78820c9303e`. This is historical only; use the 24 December exact-main matrix in the final-year report addendum for the tagged baseline. Research gates R1–R4 and external production gates remain open. Do not describe the project as production-certified or claim the central hypothesis is proven.


## Research evidence update for final slides — 24 December 2026

Use the final-main R3 four-fold result:
- 166 selected findings across 42 repository groups; each row tested once.
- Macro-F1: TF-IDF 0.2897 (95% group-bootstrap CI 0.2195–0.3552), text-only LLM 0.0895 (0.0484–0.1300), ICJ 0.0566 (0.0313–0.0845).
- Fixed Judge predicted Access Control on 158/166 (95.18%); raw abstention 4.22% is not calibrated. Reverse-order diagnostic macro-F1 0.1049, review 21.08%.
- Show the updated class-wise confusion matrix from the R3 result report and explain this is DeFi vulnerability taxonomy classification, not SOC incident triage.

Update the TTA slide:
- Causal classifier-alert delay median 234.93 s; p95 955.57 s.
- Frozen vs pseudo-label-gated recall/FPR unchanged at 2.291%/1.338%.
- Eight malicious updates across three ordinary seeds; 100/9,820 attack rows accepted in forced-drift confidence-only replay.
- Conclusion: no TTA improvement; adaptation gate requires independent trusted feedback.

Update the GNN slide:
- Keep the frozen CESNET benign FPR 78.90% visible.
- Add W44–W46 validation-only threshold calibration and untouched W47 benign FPR 4.8193% GraphSAGE vs 4.8143% edge logistic.
- Explicitly state CESNET has no attack labels and this is not cross-layer provenance evaluation.

Update the final conclusion:
- R1 partial; R2 blocked by independent ground truth; R3 negative ICJ comparison; R4 no TTA lift.
- Central thesis unproven; project is a controlled lab/research candidate, not production-certified.
- The ten-minute mixed-load and sustained three-broker HA benchmarks passed on PR #292's exact head; they remain single-host synthetic CI evidence, not production SLO or multi-host availability proof.


## Final evidence and claim boundary

The exact-current-main commit `197128b2e9f9bff670a29caa44ae54d32d87f34d` passed all 13 required workflows listed in the Final-main snapshot above. PR #296 adds the Kubernetes schema-validation workflow; the next immutable release body will carry the exact tag-target SHA and all 15 required workflow links after merge. The central research hypothesis remains unproven; production LIVE remains NO-GO pending external infrastructure, independent human review and operator sign-off.


## PR #296 candidate evidence addendum

- R3's calibrated ICJ gate sent 166/166 cases to human review; the raw Judge class collapse remains unresolved. R4's quarantine replay committed zero unreviewed candidates but did not improve recall/FPR.
- Kubernetes manifests and monitoring configuration pass schema/config validation; this does not constitute deployment to a live cluster.
- Use the published v1.0.0-rc.3 release page for the exact merged commit SHA and 15-workflow exact-main matrix after the release gate completes.


---

## Current final-lap presentation update — 26 December 2026

### Slide: engineering status
- Main baseline: `22a4811507d528a99c31dc17cc3091fafcf47f8c`.
- Merged: #301 dashboard Chromium E2E (public/read-only only); #302 R2 intake validator; #303 dataset screening; #305 telemetry/Zeek boundary tests; #310 request-boundary and zero-drop sustained-load acceptance.
- Merged: #315 SynthChain acquisition; #317 raw-byte IOC source-line audit; #319 LIVE PostgreSQL TTA quarantine bound to persisted drift feature snapshots. The PR-head checks passed; post-merge main validation remains pending.
- Superseded PRs #299, #304, #306, #307 and #308 closed unmerged.

### Slide: SynthChain v4 audit and R1 boundary
- Latest v4 archive integrity verified: SHA-256 `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.
- 2,919 unique positive IOC file-line records from 3,223 raw references across 7 scenarios and 22 files.
- Separate step-event evidence: 82,094 rows in SC1/SC2/SC4 only.
- Step-event source paths are publisher absolute paths; all 82,094 rows map uniquely to archive members, but no source-line IDs exist. No direct IOC-to-step row join is established.
- Publisher's 74-to-21 reduction is candidate volume, not detector accuracy. Unmatched events remain unknown.
- No graph-vs-tabular effectiveness result or full PR/build/container provenance lift.

### Slide: research findings
- R1 partial: a scenario-grouped positive-only protocol exists; no defensible benign FPR or full-thesis experiment.
- R2 open: existing execution labels are not independent; PR #302 validates intake metadata only.
- R3 negative: TF-IDF outperformed text-only LLM/ICJ; Judge class collapse and prompt-order sensitivity remain; fail-closed policy routed 166/166 to human review.
- R4 no detection lift: quarantine improves update safety; TTA remains disabled and disconnected from scorer pending a real model/feature contract and independent efficacy evaluation.

### Slide: operational readiness
- CI covers worker restart, PostgreSQL/MinIO dependency outages, offset retention/replay, and same-stack restore drills.
- PR #310 passed the sustained-load gate: 9,599 accepted and persisted writes, zero dropped iterations, zero failed requests, worker restart during burst, and 0.0104s backlog drain. The earlier 9,400/200-drop failed run remains documented; thresholds were not weakened.
- Production LIVE remains no-go: independent off-site backup/key custody, separate-host DR/multi-host failover, external identity/DNS/certificates, independent penetration test, authenticated LIVE browser acceptance, SLO/incident-response and operator sign-off remain external.

### Closing statement
Chain2Wire-SOC is a substantial engineering/lab platform, not a 100%-complete or production-certified SOC. Its research contribution must be presented with the current R1/R2 limitations and the negative R3/R4 results intact. Do not claim the central cross-layer provenance hypothesis is proven.
