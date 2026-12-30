# Chain2Wire-SOC — final project status and verdict

## Current audited snapshot — 30 December 2026

**Audited main SHA:** bf67673958b20d47137028d78c35ac69d7f0f54b (exact main commit after PR #339).
**Repository visibility:** public (confirmed from live GitHub metadata).
**Open PRs:** 0.
**Latest published prerelease:** [v1.0.0-rc.5](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.5), tag target `756aab9fbc4743a5d5c60dd2796235349a504411`. This remains a research/lab prerelease, not a production release.

**Exact-main push acceptance:** **15/15 workflows successful, 0 failed, 0 in progress** on `bf67673958b20d47137028d78c35ac69d7f0f54b`. This matrix includes the current Playwright 1.66.1 dependency update merged in PR #339.

| Workflow | Run | Result |
|---|---:|---|
| Off-host encrypted PostgreSQL backup and cross-runner restore | [#52694087861](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087861) | success |
| Live CISA KEV feed compatibility | [#52694087794](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087794) | success |
| TQH-C2 held-out flow interaction GraphSAGE evaluation | [#52694087747](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087747) | success |
| Chain2Wire-SOC optional GNN model tests | [#52694087778](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087778) | success |
| Clean-clone release reproducibility | [#52694087764](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087764) | success |
| Three-broker Redpanda HA and failover acceptance | [#52694087766](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087766) | success |
| Chain2Wire-SOC CI | [#52694087772](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087772) | success |
| Local LIVE TLS reverse-proxy acceptance | [#52694087741](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087741) | success |
| Chain2Wire-SOC Dependency Security Audit | [#52694087702](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087702) | success |
| Keycloak OIDC identity lifecycle and RBAC integration | [#52694087724](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087724) | success |
| TQH-C2 held-out encrypted-flow TTA evaluation | [#52694087785](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087785) | success |
| Kubernetes LIVE manifest validation | [#52694087759](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087759) | success |
| Deterministic verification provenance ablation | [#52694087774](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087774) | success |
| Dual-runtime Compose integration | [#52694087748](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087748) | success |
| Dashboard Chromium browser E2E | [#52694087757](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087757) | success |

### Latest dual-runtime LIVE/DEMO evidence

[Dual-runtime Compose run #52694087748](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087748) passed on the exact audited main SHA. Its LIVE artifact is [dual-runtime-live-compose-evidence, artifact #18217053562](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087748/artifacts/18217053562), SHA-256 `1fe82dbfd14a1056d9c83026ab76b5d818dff674fd5b10e911b65cff31d742b3`.

- 600.016-second controlled mixed-load test; 9,600 accepted writes; 1,951 overview reads; 11,551 total HTTP requests.
- p95 15.679 ms; p99 24.555 ms; zero dropped iterations, zero failed requests and zero transient retries.
- Worker restarted during the burst; all 9,600 accepted writes persisted exactly once; post-restart backlog drain 0.00652 seconds.
- DEMO and LIVE end-to-end, tenant/RLS, object-store/Kafka isolation, recovery, security, and cleanup checks passed.

**Evidence boundary:** this is an ephemeral, single-host GitHub Actions lab benchmark with synthetic telemetry. It is not production capacity, externally operated disaster recovery, multi-host/multi-zone failover, external TLS or production SLO certification.

### Research and production verdict

- **R1 remains BLOCKED_EXTERNAL / dataset NOT_ADMITTED.** The SynthChain v4 positive-only adapter and archive integrity checks pass, but exact step-event-to-source-record crosswalk is missing. No paired graph-versus-tabular efficacy claim is supported.
- **R2 remains BLOCKED_EXTERNAL.** Independent execution groups, blinded human labels, a distinct adjudicator and independent custodian attestation are not present. Fixture-only scoring is not research evidence.
- **R3 remains a verified negative result.** Calibrated ICJ coverage is 0%; 100% of rows route to human review. Do not claim automated triage lift.
- **R4 remains a verified negative result.** Held-out TTA shows no detection lift; `tta_adapted=false` remains locked and TTA is not integrated into live scoring.
- **GraphSAGE transfer remains non-positive.** Temporal calibration brings W47 benign FPR to approximately 4.8193%, essentially equal to edge-logistic at 4.8143%; CESNET has no attack labels.
- **Production LIVE remains NO-GO** pending independent penetration test/retest, PII review, external identity/secrets/DNS/TLS governance, independently administered off-host recovery and key custody, multi-host/multi-zone failover, authenticated LIVE browser acceptance, and operator sign-off.

**Completion decision:** repository engineering and automated lab acceptance are green on the exact main SHA. The full research and production programme is **not 100% complete** because R1/R2 and production gates require independent external evidence that cannot be generated honestly by repository-only automation. Preserve this distinction; do not promote RC.5 to production or claim the central research hypothesis is proven.

### Research evidence

- **R1 — adapter verified; paired experiment BLOCKED_EXTERNAL.** SynthChain v4 archive SHA-256 b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893. Adapter run #52146687533; adapter output SHA-256 ea2b90b1b9cdd5e0de73b20926c7637524a2094e7bf47e9cd8b908cc1e06b1e4. Counts: 2,152 IOC_POSITIVE; 685 non-literal UNKNOWN; 4 blank UNKNOWN; 78 Parquet UNKNOWN. Seven whole-scenario folds validate. The 82,094 step-event rows lack an exact source-row crosswalk; no event-level detector metric, FPR or lift is claimed.
- **R2 — BLOCKED_EXTERNAL.** PR #328 merged the intake validator, blinded-review protocol, custodian attestation schema and scorer/bootstrap tests. Synthetic tests are FIXTURE_ONLY; no human labels are admitted. Handoff commands are in docs/research/R2_SCORING_AND_CUSTODIAN_HANDOFF.md.
- **R3 — NEGATIVE_RESULT_VERIFIED.** Current exact-main run #52157230008 passed; artifact ZIP SHA-256 9315697f3a405268b210d8f8781a73b69542e1a3185efdeba4fb23506ad05745; report SHA-256 aed1614d04dd38dca2af11985f3f847fac3555b57f97d93c06be6c13f6e74781. On 166 findings/42 repository groups: TF-IDF Macro-F1 0.2815467 (95% CI 0.2290640–0.3392886); text-only Qwen 0.0895319 (0.0484094–0.1299752); calibrated ICJ 0.0000000 (0–0), 0% coverage, 100% human review, all 166 rows abstained. Vulnerability-finding taxonomy classification only, not end-to-end SOC incident triage.
- **R4 — NEGATIVE_RESULT_VERIFIED.** Current exact-main TTA run #52157230075 passed; artifact ZIP SHA-256 354e001b72192ab9f3a4afe5825a5112f4347679b54d0f73d36ac4ace1d9739a; report SHA-256 d40c38eef99ed9782e9c7c84c44d2c33fdfe321bb77aaddc2de5b605160293e1. On 11,528 TQH-C2 flows, frozen and gated TTA identical: recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421. tta_adapted=false remains locked. CESNET has no attack labels.
- **GraphSAGE transfer:** Current run #52157230021; frozen CESNET known-service benign FPR 78.8984% versus edge-logistic 8.0074%. Validation-only W44–W46 calibration and untouched W47 test: GraphSAGE 4.8193% versus edge-logistic 4.8143%. CESNET is benign-only; attack recall is not estimable.
- **Dual-runtime Compose:** Current run #52157230041 passed. LIVE artifact ZIP SHA-256 f6ab4ab049c0ea251655db2b76087601ce1c46f630b86769fb9e399b15bf2bab. 9,600 writes, 1,951 reads, 11,551 HTTP requests, zero drops/failures/retries; p95 65.406 ms, p99 166.681 ms; worker restart; backlog drain 0.00832 s. Single-host ephemeral CI only.

### Production and operator boundary

Operator runbooks exist for readiness, sign-off, offsite backup, key custody/rotation, OIDC, TLS reverse proxy and operations. External acceptance remains required: independent penetration test/retest; external IdP/DNS/TLS/secrets governance; independently administered off-host DR and offline key custody; multi-host/multi-zone failover and SLO validation; authenticated LIVE browser acceptance; monitoring/incident-response ownership and operator sign-off. Production LIVE remains **NO-GO**.

### Release and snapshot semantics

RC.5 is published and targets `756aab9fbc4743a5d5c60dd2796235349a504411`; this later audit snapshot is main SHA `b9fb020299dc67a7fe4f4aba5e35c4c7ee26fa2d`. No production v1.0.0 release is claimed. This report and ledger identify the audited parent SHA; the containing PR merge commit and its exact-head workflow matrix must be reported separately.

---
## Historical project-status snapshot (superseded by the exact-main section above)

The material below records earlier PR #323/#324 and PR #319 baselines. Its commit SHAs, release-tag state, workflow counts and historical metrics must not be interpreted as the current main/release status. They are retained as an audit trail.

## PR #323 merged — expanded LIVE acceptance passed (27 December 2026)

**Merged main commit:** `4b35f0fb44e15bf63c1e3350287820254217b20d` (squash merge of PR #323; PR head `6ab6e57b45a30a52d2a22abcfbaf345744d8067b`). The PR head passed **14/14 check-runs across 8 workflows** before merge. The expanded LIVE mixed-load acceptance passed on that exact PR head.

- 600.001-second mixed workload; 9,599 accepted telemetry writes; 0 dropped iterations, 0 failed requests and 0 transient retries.
- 1,950 overview reads; 11,549 total HTTP requests; 100% k6 checks passed.
- p95 HTTP latency 20.856 ms; p99 45.149 ms; maximum 139.655 ms.
- Worker restarted during the burst at 300 seconds. All 9,599 acknowledged writes persisted exactly once; measured post-restart backlog drain was 0.0061 seconds.
- The workload used 300 unique short-lived per-VU JWTs and 150-VU ceilings for each of the two k6 scenarios. DEMO integration, LIVE auth/ingestion, S3 backup and restore, encrypted archive restore, PostgreSQL grants/RLS, dashboard/object-store/Kafka isolation, Keycloak OIDC/RBAC, three-broker Redpanda failover, clean-clone reproducibility, deterministic-verifier ablation, CISA KEV compatibility, security audits and CPU contract tests all passed.

**Evidence scope:** ephemeral, single-host GitHub Actions lab run. These figures are not production capacity, external TLS, multi-host HA, off-host disaster recovery, or production SLO certification. The main-branch post-merge 15-workflow release gate is tracked separately on the exact current main SHA; do not infer its completion from PR-head success.

**Research verdict remains unchanged:** SynthChain v4 archive acquisition and integrity are complete, but the dataset remains NOT_ADMITTED and R1 graph-versus-tabular efficacy is not established. R2 still requires independent execution groups and blinded human adjudication. R3 remains a negative ICJ result. R4 TTA showed no detection lift and remains disconnected from live scoring. Production remains NO-GO pending independent security, identity-governance, off-host DR/key-custody, multi-host failover and operator acceptance.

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


**Assessment date:** 27 December 2026 (IST)  
**Repository:** https://github.com/Shrulex/chain2wire-soc  
**Application code baseline:** `b0170de2c77e9ad01d979889a9cde88c0c12e913` (PR #319).  
**Latest documentation-only main SHA at start of this follow-up:** `c57a7ab8a2cd94743e02979d71e988cc4480fdd6`.  
**Latest published research/lab prerelease:** [v1.0.0-rc.3](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.3). There is no published v1.0.0-rc.4 release or tag.  
**Open pull requests after the latest merges:** zero.  
**Release status:** all 16 push-triggered workflows passed on PR #319 merge commit `b0170de2c77e9ad01d979889a9cde88c0c12e913`. Documentation reconciliation PR #322 merged at `13d31c5e7421c3ee486bf8b163b58f69546be21d`. Its CISA KEV workflow passed (#52068834582); the subsequent final-status documentation commit passed Kubernetes LIVE manifest validation (#52068861217). These documentation-only commits did not change application code, and the 16/16 matrix refers specifically to the PR #319 code baseline.

## Executive verdict

The P0 engineering work in scope has materially advanced and the two final reviewed PRs have been merged. Chain2Wire-SOC is a substantial dual-runtime research/lab platform with durable evidence processing, authentication and tenant boundaries, a read-only browser-tested dashboard, and reproducible CI failure-recovery tests.

It is **not 100% complete**. The central research hypothesis is still unproven; R1 and R2 require independent comparative evidence. R3 remains a negative result. R4 now has a stronger, persisted and authenticated TTA quarantine control plane, but the measured adaptation still has no detection lift and remains disconnected from scoring. Production LIVE remains a no-go pending external operational acceptance.

## Latest merged work and exact-head evidence

| PR | Disposition | Evidence and boundary |
|---|---|---|
| #301 | Merged | Public/read-only dashboard Chromium E2E, 4/4 browser tests. This is not authenticated LIVE browser acceptance. |
| #302 | Merged | R2 intake metadata/protocol validation. It does not authenticate reviewers or create independent ground truth. |
| #303 | Merged | SynthChain candidate screening; admission remains a separate decision. |
| #305 | Merged | Zeek/context boundary outcomes for clock skew, NAT without explicit mapping, reversed direction as non-causal context and duplicate-row ambiguity. |
| #310 | Merged | Truncated JSON and oversized request rejection; sustained-load acceptance with zero dropped iterations and durable idempotent writes. |
| #315 | Merged | Pinned SynthChain v1/v4 acquisition and bounded archive audit. |
| #317 | Merged at `05590df2785a498aa847b7c8070e1468a6dd115d` | Raw-byte IOC source-line verification. Exact PR-head check suite: 11 checks, all successful. Acquisition/audit artifact: [run #51991645834, artifact #17929121158](https://github.com/Shrulex/chain2wire-soc/actions/runs/51991645834/artifacts/17929121158). |
| #319 | Merged at `b0170de2c77e9ad01d979889a9cde88c0c12e913` | LIVE PostgreSQL TTA quarantine bound to persisted drift snapshots and an ordered feature contract. Exact PR-head check suite: 13 checks, all successful. PostgreSQL 17.6 integration: 25/25 ([run #51993649144](https://github.com/Shrulex/chain2wire-soc/actions/runs/51993649144)). DEMO/LIVE dual-runtime passed ([run #51993649096](https://github.com/Shrulex/chain2wire-soc/actions/runs/51993649096)). |

### PR #319 dual-runtime evidence

The exact PR-head LIVE workload completed a 600-second mixed-load test with 9,600 write attempts/writes, 0 dropped iterations, 0 failed requests, 0 transient retries, a worker restart during the burst, and a successful backlog drain in approximately 0.0075 seconds. Measured p95/p99 latency was approximately 22.24/76.65 ms. This is a reproducible **single-host CI lab measurement**, not a production SLO, multi-host failover result or real-sensor capacity certification. DEMO and LIVE Compose jobs both passed.

The exact PR-head suite also passed core CI, clean-clone reproducibility, dependency/security audits, Keycloak OIDC lifecycle/RBAC, dashboard Chromium E2E, deterministic-verifier ablation, CISA KEV compatibility and the held-out TTA evaluation. The post-merge exact-main matrix on `b0170de2c77e9ad01d979889a9cde88c0c12e913` has completed successfully (16/16 push workflows passed).

### LIVE TTA control-plane contract now merged

- Drift evidence is persisted as a typed non-alert event and may only be ingested by Ingestor/Admin principals.
- Candidate staging requires a persisted LIVE flow alert and a separate same-scenario drift observation.
- Candidate features must match the persisted numeric feature snapshot and the exact ordered feature-name contract.
- The candidate anomaly score must match the persisted alert.
- Stager and reviewer must be different authenticated subjects; review requires a meaningful rationale.
- PostgreSQL model state, candidates and append-only hash-chained audit are transactional; model-version checks and Admin rollback are enforced.
- TTA remains opt-in. Leave `LIVE_TTA_INITIAL_MEAN` and `LIVE_TTA_FEATURE_NAMES` unset until a trained checkpoint and exact training/inference feature-normalization contract are approved. Keep `tta_adapted=false`. This is a safety/control-plane result, not scorer integration or a detection-efficacy result.

## Research status

### R1 — cross-layer provenance: PARTIAL; central ablation still open

The SynthChain acquisition and IOC audit tooling is now merged. The byte-level audit reproduces 2,919 unique positive IOC file-line references from 3,223 publisher references across seven scenarios and 22 files:

- 2,841 references resolve to unique text archive members and in-range one-indexed physical lines.
- 78 references point to binary `SC2/azure_events.parquet`; they are explicitly marked unsupported for text-line offsets.
- Four SC1 `azure_process.csv` references point to blank physical lines. No neighbouring-line correction is inferred.
- Of the 2,837 non-empty text-line locations, 2,152 contain the literal indicator value as a substring and 685 do not. This is diagnostic only; a nonmatch is not a benign label or proof the publisher annotation is false.
- All 82,094 step-event `source_file` references map to a unique archive member, but the CSV exports contain no raw source-line IDs. Exact step-row-to-IOC-line linkage remains unproven.

**Dataset admission remains NOT_ADMITTED.** The audit validates archive integrity and publisher annotation references; it does not establish independently adjudicated truth, benign labels or enterprise incident ground truth. The publisher's 74-to-21 candidate reduction is a candidate-volume proxy, not detector accuracy.

The seven-fold whole-scenario allocation is now frozen in [SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json](research/SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json) and covered by a manifest-invariant test. Still required: execute the dataset-specific adapter, resolve eligible IOC positives to normalized evidence without inferring negatives, run the paired graph/tabular comparison on identical evidence, and report per-scenario outcomes. Dataset admission and the effectiveness experiment remain open; do not claim PR/build/container provenance lift from SynthChain runtime telemetry alone.

### R2 — deterministic verifier: OPEN

The intake schema and reviewer-separation protocol are implemented, but the current verifier experiment still reuses two Forge and two package execution pairs, with labels derived from runtime evidence consumed by the verifier. That is not independent ground truth and does not support an independent effectiveness estimate.

Still required: obtain genuinely distinct vulnerable and benign execution groups; have independent reviewers adjudicate without seeing verifier predictions; freeze grouping/splits; then compare score-only, provenance-only, verifier-only and combined variants with group-level accuracy, FP/FN and uncertainty. Do not manufacture more copies of the existing pairs.

### R3 — ICJ triage: NEGATIVE RESULT PRESERVED

On 166 selected single-tag Bastet rows across 42 repository groups, the simpler TF-IDF baseline achieved macro-F1 0.2815 (group-bootstrap 95% CI 0.2291–0.3393), versus 0.0895 for the text-only LLM. The ICJ policy abstained on all 166 rows because the predeclared precision lower-bound gate failed in every validation fold. The Judge's forward-order output collapsed to Access Control on 162/166; reverse-order diagnostic macro-F1 was 0.1147.

The fail-closed route is safer than unsupported automated classification, but 100% human referral is not a demonstrated workload reduction. Preserve the negative result. Any future improvement must be validated on a separate validation corpus and an independent SOC incident test set; do not tune on the frozen benchmark.

### R4 — TTA: SAFETY CONTROL PLANE MERGED; NO DETECTION LIFT

The held-out TQH-C2 experiment still shows frozen and quarantined-without-review TTA with the same recall 2.2912%, FPR 1.3384%, precision 26.01% and F1 0.0421. Confidence-only self-training admitted malicious updates in poisoning tests; trusted-feedback/quarantine controls prevented unreviewed updates from being committed. The new PostgreSQL control plane improves authorization, evidence binding, reviewer separation, auditability and rollback. It does not improve the detector's measured performance.

Still required before any scorer integration: a real trained checkpoint; exact feature order and normalization metadata; a compatible inference transformation; an independent attack-family evaluation; and controlled with/without-adaptation results plus poisoning and rollback tests. Until then, keep TTA disabled from scoring.

## Engineering acceptance matrix

| Area | Current assessment | Remaining boundary |
|---|---|---|
| Shared SOC engine and DEMO/LIVE separation | Substantially implemented and exercised in CI | Operator-owned external deployment |
| Telemetry ingestion and request boundaries | Partial-body, oversized-body and malformed-input gates implemented | Continue edge-case regression and external sensor validation |
| Zeek/context correlation | Explicit outcomes for clock skew, NAT mismatch, reversed direction and duplicate rows | Broader field telemetry and ambiguous network identity |
| Durable evidence and idempotency | PostgreSQL/object-store/broker/worker recovery exercised in CI | Independent off-site recovery and external failure domains |
| Tenant isolation and JWT/RBAC | Strong CI/OIDC/PostgreSQL evidence | External IdP, secrets custody and independent security review |
| Provenance correlation | Mechanism implemented; SynthChain lineage audited | Direct graph-versus-tabular effectiveness ablation |
| Deterministic verifier | Mechanism and ablation harness exist | Independent execution labels/groups |
| GraphSAGE | Narrow controlled-flow experiments evaluated | Cross-layer provenance graph experiment and generalization |
| ICJ | Negative benchmark and abstention policy documented | Independent triage corpus and human-workflow workload study |
| TTA | Authenticated PostgreSQL quarantine merged and tested | Valid scorer contract and efficacy study |
| Dashboard | Public/read-only browser E2E passed | Authenticated LIVE browser acceptance |
| CI/security | Extensive automated audits and integration tests | Independent penetration test and remediation |
| DR and HA | Single-host broker/object-store/database recovery tests | Separate-host restore and multi-host/multi-zone failover |
| Final-year documentation | Existing drafts reconciled in this status document | Final screenshots, supervisor review and tag-matched reproduction |
| Production certification | NO-GO | External infrastructure, independent security review and operator sign-off |

## Production acceptance — NO-GO

The zero-purchase constraint remains respected. Code and single-host CI cannot provide the missing external failure domains or independent operators. Production certification still requires:

1. Independently administered off-site encrypted backups, tested retention and offline key custody.
2. Separate-host restore and multi-host/multi-zone failover.
3. External identity provider, production DNS, certificates and secrets lifecycle.
4. Independent penetration test, remediation and retest.
5. Authenticated LIVE browser acceptance.
6. Monitoring/SLO ownership, incident-response process and operator sign-off.

The public Render showcase remains read-only and is not production LIVE. CI's local Keycloak/TLS and Compose tests do not satisfy external provisioning or production certification.

## Final decision and next gates

**Engineering/lab:** the latest reviewed P0 PRs are merged and their exact PR-head checks passed. The post-merge exact-main matrix passed 16/16 push workflows on the PR #319 merge commit; later documentation changes require a fresh exact-SHA check. Once it passes, reconcile the final report/manuscript/presentation to that exact main SHA and publish a clearly labelled research/lab release candidate only if the release workflow's complete exact-SHA matrix passes.

**Research:** not complete. R1 direct provenance-versus-tabular effectiveness and R2 independent adjudicated execution groups remain the critical academic blockers. R3 is a defensible negative result. R4 is a safety-control result without detection lift.

**Production:** not certified and remains no-go until the external operational programme is completed.

Do not state 100% completion, central-hypothesis success, enterprise generalization, automated SOC triage effectiveness, TTA detection lift or production certification without the corresponding independent evidence.


## PR #324 — LIVE request-path hardening and release-gate correction

PR #324 merged the exact-head follow-up after the PR #323 benchmark. The first retest failed the unchanged HTTP failure-rate gate with 17 EOFs (0.147% of 11,568 attempts). The blocking synchronous ingestion work was moved out of the ASGI event loop into Starlette's thread pool; a concurrency regression test verifies health requests remain responsive during a blocked publisher. The LIVE Uvicorn keep-alive timeout is 30 seconds. No acceptance thresholds or load rates were relaxed.

The successful exact-head run [#52078862711](https://github.com/Shrulex/chain2wire-soc/actions/runs/52078862711) completed 600.023 seconds: 9,600 writes accepted, zero dropped iterations, zero failed requests, zero retries, 1,951 overview reads, 100% checks, p95 22.758 ms, p99 128.839 ms, max 322.010 ms. Worker restart occurred during burst; 9,600 acknowledged writes persisted exactly once; worker quarantine delta was zero; backlog drain was 0.0091 seconds. This is ephemeral single-host CI evidence only.

PR #324 also removed push path filters from the 15 required exact-main release workflows and added `tests/test_release_gate_workflows.py` so every main push produces the complete release evidence matrix. PR #321 was superseded and closed without merge. The final release still requires all 15 push workflows to pass on the same main SHA, no other failed push workflow, and zero open PRs.
