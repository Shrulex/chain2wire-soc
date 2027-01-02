# Chain2Wire-SOC

**Audited main parent SHA:** ec02b28eb751a10737966e71e48b36063e408dd2.

## Live repository snapshot — 2 January 2027, 06:50 UTC

- Current main: `995eccbee2a79da5d605350603adfaac965971cf`.
- PRs #388, #389 and #390 are merged; no pull requests are currently open.
- Exact-main push matrix: 15/16 workflows succeeded; only Bastet/ICJ [#53260235692](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235692) remains in progress.
- Dual-runtime Compose [#53260235785](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235785) passed in both DEMO and LIVE jobs. LIVE evidence includes dashboard 200, JWT revocation across PostgreSQL/API restart, worker restart during load, database/object-store recovery and worker heartbeat recovery. It remains a one-host CI lab, not external production acceptance.
- GraphSAGE [#53260235904](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235904) and TTA [#53260235705](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235705) passed on this SHA. The GraphSAGE seed-44 rerun variation is documented separately.
- Latest published release remains [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7). Guarded RC.8 evaluation is still waiting for the Bastet run; no RC.8 tag/release exists.
- GitHub reports `main` as unprotected and no repository rulesets were returned. This is a governance gap; no configured branch rule was bypassed.
- Research verdict: R1/R2 remain not admitted; R3/R4 negative findings are preserved; GraphSAGE has no stable advantage; M5/M6 are synthetic mechanism evidence only. Production LIVE remains NO-GO pending C1–C6 external acceptance.

This is a timestamped in-progress snapshot, not a final closeout. It supersedes older status statements below that still describe PR #388 as open or RC.8 as already evaluated against an older main SHA.



**Academic closeout update (2 January 2027):** the final-year report now includes a dedicated abstract, problem statement and numbered references; the research manuscript cites the key datasets and GraphSAGE method; the exact-main GraphSAGE appendix includes all 12 feature-family/seed ablation intervals. These changes preserve the negative and inconclusive findings and do not establish the central hypothesis.

## Current evidence snapshot — 2 January 2027

**Exact-main audit — 2 January 2027.** GitHub `main` resolved to `ec02b28eb751a10737966e71e48b36063e408dd2`. All 17 push-triggered workflow runs returned for this exact SHA have that same `head_sha` and completed successfully (**17/17; zero failed, cancelled, skipped, pending or in progress**). The 17 comprise the 15 mandatory release gates plus deterministic synthetic-ablation and Track C evidence-integrity workflows. This is repository/CI evidence, not production acceptance. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed workflow checks but withheld tag creation because PR #388 remained open; its publish step was skipped.

**PR state at this snapshot:** PR #387 is merged as `ec02b28eb751a10737966e71e48b36063e408dd2`; PR #388 is the only open documentation closeout. The rulesets API returned an empty list, but the connected GitHub integration received HTTP 403 when reading standard branch protection. Required-review and required-check settings therefore could not be verified. PR #388 had no submitted reviews or review threads at the observed head. Do not treat mergeability or green CI as independent approval; verify Repository Settings → Branches before relying on protection conditions or merging.



### Exact-main workflow snapshot

**Exact-main audit — 2 January 2027.** GitHub `main` resolved to `ec02b28eb751a10737966e71e48b36063e408dd2`. All 17 push-triggered workflow runs returned for this exact SHA have that same `head_sha` and completed successfully (**17/17; zero failed, cancelled, skipped, pending or in progress**). The 17 comprise the 15 mandatory release gates plus deterministic synthetic-ablation and Track C evidence-integrity workflows. This is repository/CI evidence, not production acceptance. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed workflow checks but withheld tag creation because PR #388 remained open; its publish step was skipped.

| Workflow | Exact-SHA run | Outcome |
|---|---:|---|
| Kubernetes LIVE manifest validation | [#53199098669](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098669) | PASS |
| Dual-runtime Compose integration | [#53199098857](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098857) | PASS |
| Bastet real-data text-only vs ICJ triage evaluation | [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) | PASS |
| Live CISA KEV feed compatibility | [#53199098911](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098911) | PASS |
| Deterministic synthetic SOC ablations | [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719) | PASS |
| Local LIVE TLS reverse-proxy acceptance | [#53199099013](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199099013) | PASS |
| Deterministic verification provenance ablation | [#53199098671](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098671) | PASS |
| Chain2Wire-SOC Dependency Security Audit | [#53199098731](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098731) | PASS |
| Chain2Wire-SOC optional GNN model tests | [#53199098715](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098715) | PASS |
| Clean-clone release reproducibility | [#53199098970](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098970) | PASS |
| Keycloak OIDC identity lifecycle and RBAC integration | [#53199098810](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098810) | PASS |
| Chain2Wire-SOC CI | [#53199098679](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098679) | PASS |
| Off-host encrypted PostgreSQL backup and cross-runner restore | [#53199098684](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098684) | PASS |
| Three-broker Redpanda HA and failover acceptance | [#53199098697](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098697) | PASS |
| TQH-C2 held-out encrypted-flow TTA evaluation | [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633) | PASS |
| TQH-C2 held-out flow interaction GraphSAGE evaluation | [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) | PASS |
| Track C acceptance evidence integrity | [#53199098680](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098680) | PASS |


**Release:** RC.7 remains the latest release and points to 9cb2db493f14fdb93ff1a53d33a380693114c9b9, not current main. Its annotated tag is unsigned (verified=false) and GitHub reports immutable=false. No RC.8 exists. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed mandatory workflow checks and all 17 exact-main push workflows, but returned **WAITING** because PR #388 remained open; tag creation was skipped. RC.7 remains latest, targeting `9cb2db493f14fdb93ff1a53d33a380693114c9b9`; its annotated tag is unsigned and GitHub reports `immutable=false`. RC.8 was not published. The release script also requires all 15 named mandatory workflows successful, all exact-main push workflows complete without failure, and zero open PRs.

**Research:** R1 is NOT_ADMITTED pending the publisher crosswalk and independent source review. R2 is NOT_EVALUATED pending independent execution groups, two blinded reviewers, third-party adjudication and custodian attestation. R3 remains negative (TF-IDF ahead of text-only LLM and ICJ; Judge coverage 0% and human review 100% in the prior frozen evaluation); the exact-main Bastet run #53199098722 completed successfully: calibrated ICJ abstained on 166/166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000), versus TF-IDF Macro-F1 0.28155 and text-only Qwen 0.08953. This is a vulnerability-taxonomy benchmark, not SOC incident-triage ground truth. R4 remains negative; exact-main TTA run #53199098633 passed and its downloaded artifact ZIP SHA-256 verified as 61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae. M6 synthetic run #53199098719 passed; its ZIP and embedded manifest/results hashes were verified, but they remain repository-authored synthetic mechanism evidence. GraphSAGE run #53199098856 completed successfully; its artifact and all 15 checkpoint hashes were verified. Matched-feature and ablation results are seed-sensitive and establish no stable graph advantage.

**Production:** LIVE remains **NO-GO**. C1, C2, C3, C5 and C6 are BLOCKED_EXTERNAL; C4 is PARTIAL/BLOCKED_EXTERNAL. None is closed by local CI, templates, a public synthetic demo or an automated check.

## Previous evidence snapshot — 31 December 2026, 05:10 UTC (superseded)

**Audited main parent SHA:** 663d31c5ccd56cc061fcdbb6932859dc3ef9583d. This is the immutable 15/15 workflow evidence snapshot. **Current main after PR #377:** 629016eeb27cebeddae4916008fe7c790fa48839; its separate workflow matrix stood at 12/15 success with Dual-runtime Compose, GraphSAGE and Bastet still running at the latest audit.
**Repository visibility:** public. **Open PRs at snapshot:** #378 (documentation/Track C/research handoff) and #379 (dynamic release candidate automation).
**Merged engineering PRs:** [#375](https://github.com/Shrulex/chain2wire-soc/pull/375) documentation/evidence reconciliation; [#377](https://github.com/Shrulex/chain2wire-soc/pull/377) matched-feature tabular baselines, paired capture bootstrap and narrowly scoped secret-scan false-positive handling.
**Latest published prerelease:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7), whose target is still `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, not current main. GitHub reports `immutable=false`; the annotated tag is unsigned. Do not call RC.7 immutable or signed.

**Exact-main workflow matrix:** 15 workflows were queued on `629016eeb27cebeddae4916008fe7c790fa48839` at snapshot time. Their current statuses are recorded in [the machine-readable ledger](docs/AUTONOMOUS_STATE_LEDGER.json). This section must not be read as 15/15 success until all exact-head runs finish:
- Core CI [#52967185580](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185580)
- Dependency Security Audit [#52967185604](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185604)
- Dual-runtime Compose [#52967185523](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185523)
- GraphSAGE held-out [#52967185641](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185641)
- TTA held-out [#52967185585](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185585)
- Bastet ICJ [#52967185645](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185645)
- Redpanda HA [#52967185635](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185635)
- Encrypted PostgreSQL backup/restore [#52967185611](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185611)
- Clean-clone reproducibility [#52967185623](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185623)
- Local LIVE TLS [#52967185743](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185743)
- Keycloak OIDC/RBAC [#52967185629](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185629)
- Deterministic verifier ablation [#52967185583](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185583)
- Kubernetes LIVE validation [#52967185563](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185563)
- Optional GNN model tests [#52967185640](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185640)
- CISA KEV compatibility [#52967185492](https://github.com/Shrulex/chain2wire-soc/actions/runs/52967185492)

### Research findings and limits

- **R1 — PARTIAL / dataset NOT_ADMITTED.** SynthChain v4 has 82,094 step-event rows but no exact event-to-source-record/physical-line crosswalk. Timestamp-policy audit reports 2,623 conservative candidates, 28,910 UTC-normalized candidates and 5,144 ambiguous rows. UTC-only matches remain sensitivity-only. Independent reviewer decisions and publisher/custodian attestation are missing; no event-level detector FPR or lift is claimed.
- **R2 — BLOCKED_EXTERNAL / NOT_ADMITTED.** The four-case corpus reuses execution pairs and verifier-derived labels. Independent execution groups, blinded reviewer labels, third-party adjudication and custodian attestation remain outstanding.
- **R3 — NEGATIVE_RESULT_VERIFIED.** Exact-main four-fold benchmark: TF-IDF Macro-F1 0.2815467, text-only Qwen 0.0895319, calibrated ICJ 0.0000000; ICJ coverage 0%, human review 100%. Paired group bootstrap does not favor ICJ.
- **R4 — NEGATIVE_RESULT_VERIFIED.** Held-out TQH-C2 recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421; no adaptation lift. Forced-drift confidence-only self-training admitted 100 malicious updates; durable quarantine committed zero. `tta_adapted=false` remains mandatory.
- **GraphSAGE matched-feature comparison — seed-sensitive / no stable graph advantage.** Matched logistic F1 0.9761, matched HGB 0.9554; GraphSAGE seeds 0.9652, 0.9640 and 0.9934. Paired capture bootstrap changes direction against logistic by seed; intervals against HGB cross zero. The 12 Testbed D capture groups are cross-profile, not independent-adversary validation. See [matched-feature report](docs/research/TQH_C2_MATCHED_FEATURE_BASELINES_2026-12-31.md).

**Security evidence:** current-main security run is queued and must be checked before release claims. The PR #377 exact-head security workflow passed, including the full-history Gitleaks scan with one fingerprint-specific ignore for a literal documentation placeholder. Generic secret detection remained enabled. Automated scanning is not a penetration test or PII review.

**Production LIVE: NO-GO.** C1–C6 external gates remain. Operator-owned IdP/infrastructure governance, independent pen test/retest, external off-host DR/key custody, production alert delivery/SLO/on-call, authenticated LIVE acceptance and independent sign-off are not present.

**Completion verdict:** repository engineering continues; the matched-feature study and handoff packages are present in this branch pending exact-head CI/merge. R1/R2 and Track C external acceptance are not complete.


## Historical status snapshots (superseded; retained as audit trail)

## PR #323 merged — expanded LIVE acceptance passed (27 December 2026)

**Merged main commit:** `4b35f0fb44e15bf63c1e3350287820254217b20d` (squash merge of PR #323; PR head `6ab6e57b45a30a52d2a22abcfbaf345744d8067b`). The PR head passed **14/14 check-runs across 8 workflows** before merge. The expanded LIVE mixed-load acceptance passed on that exact PR head.

- 600.001-second mixed workload; 9,599 accepted telemetry writes; 0 dropped iterations, 0 failed requests and 0 transient retries.
- 1,950 overview reads; 11,549 total HTTP requests; 100% k6 checks passed.
- p95 HTTP latency 20.856 ms; p99 45.149 ms; maximum 139.655 ms.
- Worker restarted during the burst at 300 seconds. All 9,599 acknowledged writes persisted exactly once; measured post-restart backlog drain was 0.0061 seconds.
- The workload used 300 unique short-lived per-VU JWTs and 150-VU ceilings for each of the two k6 scenarios. DEMO integration, LIVE auth/ingestion, S3 backup and restore, encrypted archive restore, PostgreSQL grants/RLS, dashboard/object-store/Kafka isolation, Keycloak OIDC/RBAC, three-broker Redpanda failover, clean-clone reproducibility, deterministic-verifier ablation, CISA KEV compatibility, security audits and CPU contract tests all passed.

**Evidence scope:** ephemeral, single-host GitHub Actions lab run. These figures are not production capacity, external TLS, multi-host HA, off-host disaster recovery, or production SLO certification. The main-branch post-merge 15-workflow release gate is tracked separately on the exact current main SHA; do not infer its completion from PR-head success.

**Research verdict remains unchanged:** SynthChain v4 archive acquisition and integrity are complete, but the dataset remains NOT_ADMITTED and R1 graph-versus-tabular efficacy is not established. R2 still requires independent execution groups and blinded human adjudication. R3 remains a negative ICJ result; the completed four-fold evaluation and prompt-order diagnostic are documented in the dated result report. R4 TTA showed no detection lift and remains disconnected from live scoring. Production remains NO-GO pending independent security, identity-governance, off-host DR/key-custody, multi-host failover and operator acceptance.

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


> **Operator guide:** [Service user and operator manual](docs/USER_OPERATOR_MANUAL.md)  
> **Local LIVE HTTPS:** [TLS reverse-proxy runbook](docs/live/TLS_REVERSE_PROXY_RUNBOOK.md) describes the loopback-only Caddy development profile and its production boundary.  
> The [operator manual](docs/USER_OPERATOR_MANUAL.md) explains the public read-only Render showcase, isolated local interactive DEMO, local LIVE lab, credentials, telemetry workflow and production limitations. The dashboard also includes an **Operator manual** page.


## Historical release and engineering snapshot — 27 December 2026 (superseded)

**Latest published prerelease:** [v1.0.0-rc.4](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.4). It is an unsigned research/lab prerelease targeting `b6fe45fcfc3c6655f68bd79f4ae48be9cc1e3ae0`, not the newer audited main HEAD `7a0b5a90440513271b276737aea5f269d32ce3bf` and not a production release.

**Current audited main HEAD:** `7a0b5a90440513271b276737aea5f269d32ce3bf`; 15/15 push-triggered release-gate workflows pass on this exact SHA; open PR count was 0. The full latest-run matrix, security scan hashes, current research evidence and external blockers are recorded in [docs/AUTONOMOUS_STATE_LEDGER.json](docs/AUTONOMOUS_STATE_LEDGER.json) and [Final project status and verdict](docs/FINAL_PROJECT_STATUS_AND_VERDICT.md).

**Repository visibility:** The owner explicitly authorized public visibility on 28 December 2026. GitHub metadata confirms `public`; this is the current intended state. Full-history Gitleaks on the audited SHA reported zero findings, but that is not a PII review or a substitute for safe public-repository hygiene.

**Latest R3 result:** [Four-fold repository-disjoint Bastet/ICJ evaluation](docs/research/BASTET_ICJ_FOUR_FOLD_RESULTS_2026-12-27.md). The calibrated ICJ Judge abstained on all 166 findings (0% coverage); TF-IDF remains stronger. This is a negative taxonomy-classification result, not proof of end-to-end SOC incident triage.

**Latest reviewed P0 work merged:** PR #317 adds byte-level verification of publisher IOC file/line references; PR #319 adds the PostgreSQL LIVE TTA quarantine bound to persisted same-scenario drift evidence, exact ordered feature snapshots, separate authenticated stager/reviewer identities, mandatory review rationale and append-only audit. Both were reviewed and merged. PR #317 exact-head checks passed 11/11. PR #319 exact-head checks passed 13/13, including PostgreSQL 17.6 (25/25), Keycloak OIDC/RBAC, clean clone, security audit, browser E2E, held-out TTA evaluation and DEMO/LIVE dual-runtime.

The PR #319 LIVE single-host CI workload completed 9,600 writes in 600 seconds with zero dropped iterations, failed requests or retries, a worker restart during the burst and a successful backlog drain. p95/p99 latency was 22.24/76.65 ms. This is lab CI evidence, not a production SLO or multi-host availability result. The PR #319 code baseline `b0170de2c77e9ad01d979889a9cde88c0c12e913` passed 16/16 push-triggered workflows. Documentation-only reconciliation followed; the latest documentation commit at the start of this follow-up was `c57a7ab8a2cd94743e02979d71e988cc4480fdd6`, whose Kubernetes validation passed. This does not imply a new 16-workflow matrix on the documentation commit.

**Current detailed assessment:** [Final project status and verdict](docs/FINAL_PROJECT_STATUS_AND_VERDICT.md). The latest main change is not yet represented by a new release tag; RC.4 still targets its earlier commit. TTA remains opt-in, disconnected from scoring and tta_adapted=false; no detection-lift claim.

### Research findings remain bounded

- **R1:** TQH-C2 GraphSAGE results are narrow controlled flow-edge results. CESNET benign calibration achieved 4.8193% FPR on untouched W47, but CESNET has no attack labels and the model is not the cross-layer PR/build/container provenance graph.
- **R2:** The deterministic verifier ablation uses only two independent execution pairs and runtime-derived labels sharing evidence with the verifier. Independent execution groups and human-adjudicated labels remain required.
- **R3:** ICJ safely abstains under the predeclared precision gate, but class collapse and low automated triage performance remain unresolved.
- **R4:** TTA quarantine improves update safety, not detection metrics. The LIVE PostgreSQL quarantine is a control-plane capability; it is not connected to the TCN+GraphSAGE scoring path because no validated training-time feature-normalization contract/checkpoint exists.

The project is a research/lab candidate, **not production-certified**. Kubernetes/operator deployment, external identity/DNS/CA, independent off-site backup and key custody, penetration testing, browser E2E, multi-host failover, independent ground truth and measured detection effectiveness remain open. The zero-purchase constraint remains in force.

## Final-year submission documents

- **Final closeout addendum (2 January 2027):** [FINAL_CLOSEOUT_ADDENDUM_2027-01-02.md](docs/FINAL_CLOSEOUT_ADDENDUM_2027-01-02.md) — exact-main 17/17 CI, final R3 result, release gate and C1–C6 status.

- **Research manuscript (submission-oriented draft):** [CHAIN2WIRE_SOC_RESEARCH_MANUSCRIPT.md](docs/research/CHAIN2WIRE_SOC_RESEARCH_MANUSCRIPT.md) — standalone abstract, methodology, results, limitations and references; negative and inconclusive findings are preserved.
- **Viva preparation:** [VIVA_QUESTIONS_AND_ANSWERS.md](docs/VIVA_QUESTIONS_AND_ANSWERS.md) — 30 likely questions, safe answers and metric interpretation.

- [Final-year project report](docs/FINAL_YEAR_PROJECT_REPORT.md)
- [Research manuscript](docs/RESEARCH_MANUSCRIPT.md)
- [Presentation outline](docs/PRESENTATION_OUTLINE.md)
- [Overall status and acceptance report](docs/STATUS_AND_ACCEPTANCE_2026-12-24.md)

These are consolidated, evidence-grounded submission documents. The research manuscript is not camera-ready or suitable for a central-hypothesis claim until the graph/provenance and deterministic-verification ablations are completed and independently adjudicated.
Earlier merged milestones remain relevant: PR #146 unified the DEMO/LIVE runtime; #155/#158/#159 established database, tenant and object-store controls; #161/#172 added worker replay; #170/#192/#195/#197/#200/#203/#205 cover bounded failure and broker-recovery tests; #181–#191 add OIDC/JWKS, revocation and encrypted backup/restore; #206 governs dataset admission; and #208/#210/#211 update parser, Node typing and provenance-artifact workflows. Kafka transport remains at-least-once; idempotent persistence/replay tests do not establish end-to-end exactly-once delivery. All queue/rebalance tests are bounded single-node CI observations, not HA or a throughput SLA. No balanced independently label-audited benign dataset is admitted. Public-data baseline classifiers have been run on CAM-LDS and THEIA, but no Chain2Wire graph/GNN detector checkpoint or central-thesis performance result is claimed.

The merged codebase supports one shared typed SOC processing engine with separate `SOC_MODE=demo` and `SOC_MODE=live` runtime boundaries. DEMO has an inert scenario simulator and epoch-fenced DEMO-only reset. LIVE has a separate API/worker, PostgreSQL evidence store, S3-compatible raw/evidence buckets, Kafka transport, JWT/RBAC, case workflow and DRY_RUN-only SOAR planning. Each mode has separate environment configuration, database/schema, buckets, topics and operator paths.

### Exact-head validation

All eight configured GitHub Actions workflows passed on the exact PR #146 head `788a24dd3ddf51cb0131a98bf85db877ec972b4d`:
- [Application/CPU contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100249): **652 passed, 11 skipped, 1 warning**.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100222): success.
- [Live Relay Runtime Smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100219): success.
- [Real public telemetry input smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100204): success.
- [Live malicious package manifest compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100355): success.
- [Live CISA KEV feed compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100214): success.
- [OpenSSF malicious package dataset admission](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100277): success.
- [SmartBugs Curated parser preflight](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100255): success.

The CPU-job skips cover optional PyTorch/LangGraph and Foundry tests assigned to separate execution paths. A distinct post-merge [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318) run subsequently started both full Compose profiles on ephemeral GitHub-hosted Linux runners and passed end-to-end synthetic smoke checks. DEMO completed an inert scenario through simulator, broker and worker/ingestion stages while retaining `DRY_RUN`; LIVE accepted a CI-generated-JWT synthetic Suricata record, stored its raw object with SHA-256, observed worker persistence in the LIVE PostgreSQL event store and confirmed `/live` returned HTTP 200. Both API/dashboard ports were restricted to loopback, and ephemeral credentials and volumes were destroyed after each run. The PR #146 run proves the tested happy paths. PR #155 added separate restart, least-privilege, fixed-tenant RLS and scratch-restore acceptance; see below. These checks still do not prove abrupt-outage recovery, off-host disaster recovery, production identity-provider integration, cross-mode penetration testing across every service boundary, browser-level interaction, hostile-code isolation or real-world detection quality.

### Database security and recovery acceptance — PR #155

PR [#155](https://github.com/Shrulex/chain2wire-soc/pull/155) merged a forward-only migration that pins SOC row-level security policies to the deployment tenant and removes legacy permissive policies. All three configured PR workflows passed on exact head `f85d89aff3325675b0636488e5ab82b63c5f566d`:
- [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385209): success.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385076): success.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150): both DEMO and LIVE jobs passed.

The LIVE verifier checked 75 table privileges, six explicit forbidden operations, denial of both spoofed-tenant RLS reads and writes, and a custom-format PostgreSQL dump restored into a temporary database with matching table-count and audit-chain-continuity snapshots. The LIVE ingest verifier also restarted PostgreSQL, MinIO, Redpanda, the worker and API, then re-checked the persisted event, raw-object SHA-256, worker heartbeat and dashboard response. The scratch restore is an ephemeral in-stack test; it is not an off-host backup or disaster-recovery exercise.

### Current operational boundary

The existing Render Free API/dashboard remain the older read-only synthetic showcase. The newly merged interactive DEMO and LIVE profiles are local Compose targets and have not been deployed to Render. LIVE is not hosted and must not receive real production traffic. The no-purchase constraint remains in force.

See [LIVE operations](docs/live/OPERATIONS.md), [production readiness](docs/live/PRODUCTION_READINESS.md), [the operator manual](docs/USER_OPERATOR_MANUAL.md), and [the execution/audit plan](docs/EXECUTION_VALIDATION_AUDIT_PLAN.md).

### Render deployment

Both existing services are one-instance Free web services in Singapore. The latest provider-reported live deployments are on commit `0b31dd53ef9ac7b27580c9f69d64ffb0b2cbe22f`; later main changes are research/CI/workflow-only. These remain a read-only synthetic showcase:
- API: [https://chain2wire-soc-api-y299.onrender.com](https://chain2wire-soc-api-y299.onrender.com), deploy `dep-dcl7s9s9v7es73a5bkgg` (live).
- Dashboard: [https://chain2wire-soc-dashboard-y299.onrender.com](https://chain2wire-soc-dashboard-y299.onrender.com), deploy `dep-dcl7s9s9v7es73a5bkc0` (live).

The Render environment-variable **name** inventory includes `SOC_API_READ_TOKEN` on the API and dashboard and `SOC_CANDIDATES_UI_TOKEN` on the dashboard; secret values are not read or written in this repository. The deployment provider reports both deploys live, but an authenticated browser session and external HTTP health checks have not been independently verified in this environment.

**Hosted boundary:** the public SOC API is configured for deterministic synthetic M8 startup seeding while remaining read-only. The hosted sample contains eight scenarios, seven correlated incidents and one drift-only observation; all are fixtures, not live detections. Candidate writes remain disabled, the private candidate inventory may be empty, graph analysis and npm analysis remain local-only, and telemetry file ingestion through the dashboard proxy is disabled. Do not treat the hosted page as a live scanner, ingestion endpoint, or detection service.

### SmartBugs parser/localization evidence

The pinned SmartBugs Curated source snapshot (`230e649123477eff332742a59a1c7cc6dc286cab`) was checked out transiently on ephemeral GitHub runners and parsed twice successfully:
- **143/143** contracts imported; 0 skipped.
- **72,028** syntax nodes; **212** nodes mapped to upstream annotated vulnerable source lines.
- Deterministic contract groups: 100 train / 21 validation / 22 test; grouping is exact source SHA only and does not prevent clone/template/repository-family leakage.
- All 143 contract files lacked SPDX declarations. Their original per-file licences remain **UNREVIEWED**; `license_verified=false`.
- Only aggregate reports were retained; source checkout and graph JSONL were removed from the ephemeral runner.

This validates parser/import and weakly supervised line-localization coverage only. SmartBugs is not a balanced safe/vulnerable corpus, unannotated syntax nodes are not verified safe, and no model was trained or detection metric computed. It is not admitted for classifier training, FPR estimation or generic vulnerability-detection claims.

### Research and spend status

The research question compares explicit provenance/evidence-reference correlation plus deterministic verification against isolated detectors and text-only alert triage. The 20-paper IEEE shortlist and dataset/method protocol are documented under `research/`. The shortlist is not a systematic review or novelty proof; publisher/author PDFs are linked only where access is verified, and restricted PDFs are not mirrored.

No balanced independently label-audited public dataset has passed the admission gate. DIVE, OpTC, LANL, MalwareBench and the newer npm corpora remain unadmitted for model-performance claims. No public-dataset HeteroGNN checkpoint is trained, and no Chain2Wire real-world detection metric is claimed. Synthetic M4/M6/M8 scenarios remain mechanism/regression evidence only.

Both existing Render services remain on Free plans. No paid resources, billing activation, payment method, paid API/dataset or additional hardware was used.

**Cross-layer AI-assisted security operations for software supply-chain and DeFi threat detection.**

Chain2Wire-SOC investigates whether correlating pre-deployment code provenance with runtime encrypted-flow telemetry, then requiring deterministic verification before SOC disposition, can improve multi-stage attack detection and reduce false-positive triage.

## Research question

Does cross-layer provenance correlation combined with deterministic security verification (`forge test` and `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage?

## Project status

- **Phase 0:** architecture, threat model, schemas, dataset protocol, and CPU CI baseline established.
- **M1 — Lab & Telemetry:** typed PR/build/Zeek/drift ingestion, SQLite outbox, HMAC-verified GitHub webhooks, and the schema-validating Kafka-to-SOC relay are implemented. Versioned Sigma rule-match events are derived only from validated stored telemetry and a pinned rule version/digest, published through the durable outbox to security.sigma.matches, consumed by the mTLS/ACL Redpanda relay, and stored separately in SOC evidence. Each match links only to its exact source telemetry event; Sigma-only triage remains NEEDS_HUMAN and SARIF exports context only. PR #98 passed CPU/application CI, dashboard production build, full-stack HTTP smoke, dependency audit, live public-input compatibility, OpenSSF admission and live Redpanda mTLS/ACL runtime verification. A bounded normalizer accepts JSON/JSONL, OCSF JSON, GELF JSON, CSV/TSV, Zeek JSONL/TSV, CEF, RFC5424 syslog, Windows Event/generic XML and payload-free PCAP/PCAPNG IPv4/IPv6 flow summaries; supported uploads can use one bounded gzip wrapper (`.jsonl.gz`, `.ndjson.gz`, and `.pcap.gz`). XML rejects DTD/entity declarations; PCAP parsing has byte, packet and unique-flow limits and stores metadata only. Full limits and unsupported formats are documented in [the telemetry import contract](docs/integration/TELEMETRY_INPUTS.md). An optional investigation scope only groups rows; exact identifiers are still required for graph edges. The official Zeek trace-derived conn.log documentation record is used for parser integration tests only, not as a benchmark dataset. The latest Redpanda runtime smoke run [#40](https://github.com/Shrulex/chain2wire-soc/actions/runs/48825234035) passed on Redpanda v26.3.2: four typed source records persisted, duplicate delivery remained idempotent, offsets advanced after handling, and schema-invalid data was quarantined with metadata only. Raw PR/build/Zeek/drift events alone created zero incidents. Live Neo4j/Zeek sensor integration remains unverified.
- **M2 — Code Graph & QLoRA:** Tree-sitter heterogeneous graph extraction, static analysis adapters, graph model and QLoRA training foundations merged. No audited training corpus or trained checkpoint exists.
- **M3 — Encrypted Flow & TTA:** metadata-only PCAP extraction, flow features, TCN/session-context GraphSAGE training path, KSWIN integration and guarded TTA merged. No approved traffic corpus or trained checkpoint exists.
- **M4 — Deterministic Verification:** fixed synthetic Docker/strace package fixtures and Foundry local-EVM invariant verifier are now exercised on ephemeral GitHub-hosted Linux runners. The latest Docker integration run passed 20 tests across benign, denied-egress, sinkhole connect-only, sinkhole upload and timeout fixtures; the latest Foundry run passed 10 tests, including the vulnerable-vault `PASS_EXPLOIT` and patched-vault `NO_EXPLOIT` cases. See [M4 integration evidence](docs/sandbox/M4_INTEGRATION_RESULTS.md). This validates fixed fixtures, not arbitrary hostile-code isolation.
- **M5 — Provenance & Dialectical SOC:** SQLite evidence store, explicit cross-layer correlation, deterministic Investigator/Challenger/Judge policy, and SARIF export merged. External telemetry can join an incident as context only through exact PR/commit/build/container identifiers or shared evidence references; derived Sigma matches link by exact source_event_id. Sigma-only triage remains NEEDS_HUMAN and SARIF treats the match as a context-only note; this path is merged and live-relay verified in PR #98.
- **M6 — Dashboard & Synthetic Ablations:** the Next.js dashboard provides incident overview/detail, explicit-edge provenance, read-only verification records and flow/drift context. Synthetic scenarios remain regression/ablation inputs, not user telemetry or detection evidence. The hosted Render API is configured with synthetic startup seeding enabled and remains read-only.
- **M7 — Research Evaluation:** generic manifest-gated evaluator, SmartBugs Curated weak-localization importer, dataset-agnostic graph-level HeteroGNN head, group-isolated contract loader, and manifest-gated trainer merged to `main` on 2026-12-09 (PR #12). CPU CI passed 167 tests with 8 optional tests skipped on the validated PR head. No primary public dataset has passed license and label review; no public model has been trained.
- **M7-E1 dataset audit:** the pinned CVE Smart Contracts 2026-08-14 release has 491 selected CVE-linked contracts but only one SWC-107/Iuliano 1A1 Reentrancy case. The upstream says CVE claims are not independently verified, and third-party contract sources are excluded from its repository-wide CC BY 4.0 grant. It is not admitted as the primary Reentrancy benchmark; no archive/source files were downloaded. See `docs/research/CVE_SMART_CONTRACTS_DATASET_AUDIT.md`.
- **M7-E2 — Source-line localization:** SmartBugs Curated remains weakly supervised exploration only. Its importer now records each source file's SHA-256, size and SPDX declaration(s) in the graph JSONL and sidecar manifest. Missing or multiple declarations are flagged, and every file remains `UNREVIEWED` with `license_verified=false` until human per-file review. No source archive has been downloaded.
- **M7 evaluation integrity:** held-out predictions are now bound to the evaluated Git source commit, and the evaluator independently requires at least two distinct leakage groups per class in every split. Reports include per-class group counts. This is an input-integrity safeguard, not a dataset-admission or model-performance claim.
- **M7-E3 — Encrypted-flow drift:** a synthetic-only, payload-free KSWIN experiment exercises the existing flow-summary features, warm-up and family-wise alpha correction. A separate CESNET-QUIC22 XS reader is rights-gated and requires a pre-existing cache; no real cache has been evaluated. Drift signals can now be serialized as typed `FlowDriftObservation` SOC context and published to `wire.drift`. They are not alerts: drift-only input cannot create an incident, drift does not change escalation/dismissal criteria, and SARIF renders it as an informational note. The dataset licence remains unresolved; APP service labels and drift are not malicious-traffic ground truth.
- **M8 — End-to-End SOC Demo:** an eight-case synthetic metadata runner remains in local/CI regression coverage. The hosted API now starts the same deterministic fixtures in read-only mode so the dashboard can be inspected. Synthetic policy integration does not demonstrate real-world detection accuracy.
- **Experimental status:** M4 fixed synthetic runtime fixtures, M6 synthetic mechanism results, M7-E3 synthetic distribution-drift smoke test (plus a not-yet-run, rights-gated cached-QUIC22 reader), and M8 synthetic policy-integration results only. No public-dataset training, real-model benchmark, malicious-traffic performance claim, arbitrary malicious-package isolation claim, or production detection result is claimed.

## Zero-purchase development strategy

The project must remain buildable without purchasing cloud compute or software:
- GitHub Actions runs short CPU tests and static Compose validation.
- SQLite and a transactional outbox provide local ingestion persistence; Redpanda is an optional local broker. An operator-invoked online SQLite backup/restore CLI is available; it does not add automatic or off-host backup. Synthetic fixtures remain only for regression/ablation tests.
- Colab/Kaggle free notebook sessions may be used for bounded model experiments when free resources are available. No continuous service is hosted there.
- The multi-container lab is opt-in. It is not started automatically in CI and must not be installed on the current laptop while storage is constrained.
- No paid VM, hosted database, managed queue, or paid GPU is a project dependency.

## Public deployment target

The repository includes a Render Blueprint for a **free, read-only research demo** with synthetic walkthrough data, and both services are live:
- **Dashboard:** [Chain2Wire-SOC](https://chain2wire-soc-dashboard-y299.onrender.com)
- **API:** [Health check](https://chain2wire-soc-api-y299.onrender.com/healthz) · [Read-only incident feed](https://chain2wire-soc-api-y299.onrender.com/api/v1/incidents) · [Flow-drift context](https://chain2wire-soc-api-y299.onrender.com/api/v1/telemetry/flow-drift?limit=50)
- **Dashboard analysis:** [Provenance graph](https://chain2wire-soc-dashboard-y299.onrender.com/provenance) · [Verification lab](https://chain2wire-soc-dashboard-y299.onrender.com/verification) · [Model telemetry](https://chain2wire-soc-dashboard-y299.onrender.com/telemetry)
- FastAPI Swagger/OpenAPI endpoints are intentionally disabled in hosted read-only mode; API reference and operational notes are maintained in the repository.
- The hosted SOC API has SOC_DEMO_MODE=true and SOC_READ_ONLY=true: it seeds deterministic synthetic incidents but blocks public mutations. The separate local ingestion service is not exposed by the Render Blueprint. The dashboard /ingest UI is disabled on Render and requires a configured local/self-hosted ingestion URL.
- Next.js dashboard calls the API's public HTTPS URL server-side. Both services are Free in Singapore; Render Free web services cannot receive private-network traffic, so hostport-to-hostport routing is not used.
- Services deploy after GitHub checks pass; the Blueprint has `autoSync=false`, so infrastructure changes require manual review. Keep usage within included Free quotas; do not add a payment method, paid add-on, or upgrade.
- All SOC write endpoints are disabled in hosted demo mode; no re-triage control is exposed in the dashboard.
- SQLite lives on ephemeral `/tmp` storage and is not a durable evidence store. No live telemetry is ingested by the hosted deployment; it is not production monitoring.
- No hosted database, message broker, model checkpoint, external LLM/API key, dataset acquisition, or paid resource is provisioned.
- The hosted verifier confirmed 7 GET endpoints with HTTP 200 and 4 negative write probes with HTTP 405. The report is archived at `research/evidence/render-live-verification-2026-12-10.json`.

Deployment and verification details are in [docs/deployment/RENDER_RESEARCH_DEMO.md](docs/deployment/RENDER_RESEARCH_DEMO.md).

## Configurable detection rules

A constrained Sigma YAML subset can be imported, versioned, enabled or disabled, and evaluated against normalized Windows security telemetry. Matches are context-only and do not create incidents or trigger response. The pinned public SigmaHQ reference workflow checks real rule syntax compatibility; it is not a labeled attack corpus or detection benchmark. See docs/detection/SIGMA_RULES.md for supported syntax and limits.

## Threat intelligence

The local SOC can sync the live public CISA Known Exploited Vulnerabilities (KEV) JSON catalog with `python -m services.soc.sync_kev`. The catalog has no API key requirement and its data is CC0 1.0; the synchronizer validates the full feed and SHA-256 before atomically replacing the last-known-good snapshot in the SOC SQLite/SQLCipher store. Search it in the dashboard under **Threat intelligence**. KEV matches are vulnerability context only, not IOCs, proof of an affected asset, incidents, or detector ground truth. See [threat-intelligence source handling](docs/security/THREAT_INTEL_SOURCES.md).

The local SOC can also import Datadog Security Labs' pinned npm/PyPI malicious-package manifests with `python -m services.soc.malicious_package_feed`. This fetches only two bounded JSON manifests (never malware archives), records the source commit and SHA-256 values, and adds exact-version context to local SBOM assessment. A `null` source entry means malicious intent across versions; an exact-version list marks only those versions as compromised. Missing entries are inconclusive, not benign. This positive-only, GuardDog-selected source is **not** an approved model-training or performance-evaluation dataset. See [malicious package intelligence](docs/security/MALICIOUS_PACKAGE_INTEL.md).
## Service observability

Both APIs expose bounded-cardinality Prometheus metrics at `/metrics` for local development. The SOC and ingestion APIs also emit privacy-safe JSON access logs and a generated `X-Request-ID`; raw Uvicorn access lines are disabled on those services. See [the metrics and request-logging runbook](docs/operations/SERVICE_METRICS.md); non-loopback scraping requires a separate bearer token and the hosted read-only SOC demo disables metrics by default.

## API access controls and rate limits

Local SOC data-returning endpoints require `SOC_API_READ_TOKEN` (falling back to `SOC_API_TOKEN`) when accessed remotely. Write operations continue to require `SOC_API_TOKEN`; `sandbox_verdict` ingestion also requires the separate `SOC_VERIFIER_TOKEN` via `X-Chain2Wire-Verifier-Token` (otherwise loopback-only); ingestion event detail and outbox status require `INGEST_API_TOKEN`. The Render API explicitly opts into public reads while remaining read-only and synthetically seeded. Both FastAPI services apply bounded per-peer-IP write rate limits. See [API access controls and rate limits](docs/security/API_ACCESS_AND_RATE_LIMITS.md) for environment variables, proxy credential handling and limitations.

## SQLite backup and recovery

See [the database encryption and backup/restore runbook](docs/operations/SQLITE_BACKUP_RESTORE.md) for SQLCipher-backed local evidence stores, separate out-of-band 256-bit keys, safe plaintext migration, encrypted snapshots, integrity checks and restore commands. The full local Compose lab requires encryption keys and fails closed without them. The Render `/tmp` database remains ephemeral and is not a real-evidence destination.

## Current development environment

Researcher-provided system: Windows 11, 16 GB RAM, Intel Core i5-1135G7, Intel Iris Xe integrated graphics, and Docker Desktop not installed. Latest PowerShell reading supplied on 2026-12-09 showed approximately 11.83 GiB free on C:. The 14.97 GB hidden volume labelled Image is GPT type Recovery and is not project storage. Do not assign, format, resize, or use it; do not modify DELLSUPPORT or WINRETOOLS. Dedicated GPU VRAM/CUDA capability is not assumed.

The separate 14.97 GB volume labelled `Image` is a hidden Windows Recovery partition. It is not project storage and must not be assigned, formatted, resized, or used. Do not modify `DELLSUPPORT` or `WINRETOOLS`.

Do not download datasets, container images, or large model weights to the laptop. Do not install Docker Desktop until adequate storage is available and the disk-space discrepancy is reconciled.

## CPU/mock quickstart

Requires Python 3.11 or later. These commands run without Docker, CUDA, Redpanda, Neo4j, or internet-facing services.

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,service]"
python -m pytest -q
python -m lab.chain2wire_bench.validate
```

Run the local ingestion API on loopback only:

```powershell
uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

The API exposes `/healthz`, `/api/v1/events`, `/api/v1/ingest/formats`, `/api/v1/ingest`, `/api/v1/telemetry/events`, `/api/v1/events/{event_id}`, and outbox status/flush endpoints. Multi-format import accepts bounded UTF-8 request bodies with X-Source-Format, X-Source-Name and optional JSON X-Field-Mapping headers; the dashboard forwards raw file bytes through a same-origin streaming upload route. Non-loopback writes require INGEST_API_TOKEN; the SOC write API separately requires SOC_API_TOKEN and the relay sends it as a bearer credential. Sandbox-verdict records require the additional SOC_VERIFIER_TOKEN header; the general relay never carries this credential. The full-lab Compose profile now fails during configuration unless distinct random ingestion, SOC write, SOC read and SQLCipher database secrets are supplied in the untracked `.env` file. The relay uses the SOC write token only inside the isolated Compose network and explicitly opts into HTTP there; never reuse those local values remotely. Set the separate SOC_VERIFIER_TOKEN whenever a non-loopback trusted verifier submits verdict records. GitHub webhook HMAC uses INGEST_WEBHOOK_SECRET. The Compose profile has no built-in API bearer token; required random credentials must be supplied in `.env`. GitHub webhook intake at `/webhooks/github` is disabled until an `INGEST_WEBHOOK_SECRET` is configured; it verifies GitHub's HMAC-SHA256 signature and does not store the raw webhook body.

## M1 lab options

The Compose profiles are opt-in:
- `full-lab`: Redpanda, Neo4j, Anvil, ingestion API, SOC API and the new internal SOC relay. To start only the relay path, name `redpanda ingestion-api soc-api soc-relay` explicitly in `docker compose up`; the optional heavy lab services will then stay stopped.
- `zeek-offline`: Zeek reads an explicitly supplied PCAP file; this is offline analysis, not live host capture.

To generate the tiny synthetic DNS PCAP, install the optional Scapy dependency with `python -m pip install -e ".[lab]"` and run `python -m lab.chain2wire_bench.generate_pcap`. The generated PCAP is ignored by Git. All example IPs are documentation ranges; no real traffic is sent.

The current laptop is not the target for the full container stack. The Compose files are configuration artefacts until a suitable no-cost execution slot is available. Do not run `make up` locally on this machine.

See [M1 implementation notes](docs/m1/IMPLEMENTATION.md) and [local/cloud execution strategy](docs/phase0/LOCAL_DEV_AND_CLOUD_EXECUTION.md).

## Documentation map

- `docs/phase0/SRS.md` — requirements and acceptance criteria.
- `docs/phase0/ARCHITECTURE_AND_API.md` — system components and event contracts.
- `docs/phase0/DATASET_PROTOCOL.md` — dataset governance and leakage prevention.
- `docs/phase0/THREAT_MODEL.md` — trust boundaries and sandbox requirements.
- `docs/phase0/TEST_PLAN.md` — testing strategy.
- `docs/phase0/RESEARCH_METHODOLOGY.md` — hypotheses, baselines, metrics, and ablations.
- `docs/phase0/DECISIONS.md` — architecture decision records.
- `docs/research/` — append-only research and experiment records.
- `docs/m8/IMPLEMENTATION.md` — reproducible SOC demonstration and interpretation boundaries.
- `docs/review/CRITICAL_REVIEW_AND_ACCEPTANCE_GATES.md` — traceability for all 250 engineering/research examiner questions and project acceptance gates.
- `docs/integration/INGESTION_TO_SOC_RELAY.md` — local broker-to-SOC relay contract, retry/quarantine semantics and limitations.

## M2 code graph work

The optional Tree-sitter graph extractor supports JavaScript/TypeScript, Python, and Solidity. The graph IR has separate syntax, symbol, call, and hook node types; the optional PyG scorer uses relation-specific R-GCN and GATv2. The API exposes `/analyze/code`; `/score/code` remains unavailable until a trained model checkpoint exists. Static sink rules are candidates, not vulnerability labels.

Main includes PR #114's opt-in `persist_candidates=true` path from `/analyze/code` into the SOC's typed `/api/v1/code-candidates/batch` endpoint. It stores source-free candidate metadata and hashes behind a dedicated `SOC_CANDIDATE_WRITE_TOKEN`; candidate reads require the separate SOC read token. Candidates remain context-only (`verified=false`, `model_scored=false`, no `alert_id`) and do not alter correlation or triage. PR #116 later merged a token-gated, private read-only `/code-candidates` inventory page. Render has the dashboard UI/read variable names configured, but the SOC write path remains disabled there. See [the integration design, access boundary and verification matrix](docs/m2/STATIC_CODE_CANDIDATE_INTEGRATION.md).

Install only the lightweight parser/API extras for CPU work:

```powershell
python -m pip install -e ".[dev,graph,service]"
python -m pytest -q
uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8003
```

See [M2 implementation notes](docs/m2/IMPLEMENTATION.md). The graph API is loopback-only unless `GRAPH_API_TOKEN` is configured; any remote exposure also requires HTTPS termination at a trusted proxy. Its source-analysis routes have streamed request-body limits, privacy-safe request logging and bounded per-process mutation rate limiting. PyTorch/PyG and QLoRA dependencies are optional and must not be installed on the laptop; training is deferred until labeled data is approved and free GPU capacity is available.

## M3 encrypted-flow and TTA work

M3 adds metadata-only classic-PCAP extraction, deterministic packet windows, a causal TCN + session-context GraphSAGE detector, optional River KSWIN drift monitoring, and gated feature/TENT adaptation. Multi-window scoring builds one host graph across a shared session group; overlapping windows do not inflate unique-flow counts. UDP/443 is not automatically called QUIC; TCP/443 is not automatically called DoH. Both scoring endpoints fail closed until a trained checkpoint exists.

See [M3 implementation notes](docs/m3/IMPLEMENTATION.md) for extraction, dataset validation, API and training commands, limitations, and acceptance criteria. The CPU path requires no GPU, Docker, or paid service. PyTorch/PyG and River remain optional.

## Safety boundary

All attack fixtures are synthetic or explicitly authorized. M1 fixtures contain event metadata only; they do not execute package hooks, perform exploit attempts, or generate command-and-control traffic. Dynamic analysis is deferred until the dedicated sandbox controls and security tests exist.

## Development principles

1. Evidence before claims: every milestone requires tests and artifacts.
2. Reproducibility: record commit SHA, config, seed, dataset hashes, and environment.
3. Fail closed: unknown, timed-out, and harness-error states are not benign verdicts.
4. Data integrity: preserve source labels, licensing, and dataset provenance.
5. Resource awareness: CPU/mock mode is a first-class path, not a degraded fallback.


## M4 deterministic verification

M4 adds a fixed-fixture Docker worker with preinstalled strace, non-root execution, read-only root filesystem, bounded tmpfs/CPU/memory/PIDs/time, no host mounts or Docker socket, and a private internal-only HTTP sinkhole. The verifier distinguishes connection attempts, successful connections, and independently confirmed HTTP bytes. A successful connect() alone is not exfiltration.

The Foundry fixture pair demonstrates a reentrant withdrawal against a vulnerable vault and a patched checks-effects-interactions vault. The Python verifier reads the owner-balance invariant before/after and maps failures/timeouts to non-benign verdicts.

Read [M4 implementation notes](docs/m4/IMPLEMENTATION.md). The real Docker and Foundry workflows are manual-only to prevent unexpected Actions usage. No arbitrary malware or third-party package archive is executed; containers are not treated as a VM isolation boundary.

## M5 provenance and dialectical SOC

M5 adds an SQLite-backed CPU/mock incident store, explicit provenance correlation, deterministic Investigator → Challenger → Judge triage, and SARIF 2.1.0 export. It uses shared PR, commit, build, container, event, alert, and evidence identifiers. Scenario membership alone never creates a provenance edge.

The three triage roles are structured deterministic policy agents, not separate trained LLMs. Optional LangGraph executes the same node sequence without an external LLM API; the default CPU path runs without LangGraph or credentials. The policy escalates only when explicit code-to-flow provenance and a positive verifier result explicitly linked to that alert chain agree. Unlinked sandbox results remain audit evidence and force human review. Dismissal requires explicitly linked NO_EXPLOIT results and low detector scores; otherwise it requests human review. The confidence constants are uncalibrated policy values, not probabilities.

See [M5 implementation notes](docs/m5/IMPLEMENTATION.md). Neo4j, LLM providers, Shuffle, and public hosting remain optional and are not required for the CPU/mock path. No triage-accuracy or false-positive reduction result is claimed.


## Deployment and research-paper workspace

The Render read-only research demo configuration is documented in [the deployment guide](docs/deployment/RENDER_RESEARCH_DEMO.md) and the [hosted demo walkthrough](docs/operations/HOSTED_DEMO_OPERATIONS.md). The live deployment logs confirm API startup, but an external HTTP verification from the current execution environment remains unavailable; do not overstate that as a passed public smoke test.

The research workspace is being reconciled in [research/refresh-2026-12-14](https://github.com/Shrulex/chain2wire-soc/tree/research/refresh-2026-12-14) against current main. It contains a 20-paper IEEE literature map, CrossHound/ProfMal/MalPacDetector comparisons, a paper-to-experiment map, rights register, candidate-dataset audits and a pre-registered evaluation protocol. The [current research status](docs/research/RESEARCH_STATUS_2026-12-14.md), [baseline gap reconciliation](docs/research/BASELINE_RESEARCH_GAP_RECONCILIATION_2026-12-14.md) and [first-review/viva guide](docs/research/FIRST_REVIEW_AND_VIVA_GUIDE.md) distinguish merged engineering evidence from synthetic results and unconfirmed empirical hypotheses. Restricted publisher papers remain linked; no PDF binary is included without verified redistribution rights.
\n## M6 dashboard and synthetic ablations

M6 adds a local Next.js incident dashboard backed by the existing SQLite SOC API, plus a deterministic CPU-only synthetic ablation runner. The UI shows incident dispositions, cross-layer provenance, typed code/flow/sandbox evidence, the Investigator/Challenger/Judge reasoning, and SARIF export. The three M6 fixture experiments compare provenance matching, triage policies, and gated feature TTA. See [M6 implementation notes](docs/m6/IMPLEMENTATION.md).

The dashboard is a loopback-only research interface; it is not authenticated for public deployment. The synthetic ablation outputs are implementation-validation data, not real-world SOC benchmark results. No false-positive reduction or generalization claim is made.



### M6 synthetic validation snapshot

The initial CPU-only synthetic M6 run (16 versioned scenarios, seed 42) produced:
- E1 explicit provenance precision/recall/F1 1.000/1.000/1.000 versus scenario-only grouping 0.875/1.000/0.933.
- E2 disposition accuracy 0.500 for score-only, 0.625 for cross-layer without verifier, and 1.000 for the full deterministic triad on the fixture oracle labels.
- E3 controlled synthetic drift benign FPR 1.000 frozen versus 0.000 with gated TTA; attack recall remained 1.000 in both cases.

These are synthetic implementation/branch-coverage measurements only, not public-dataset or operational SOC performance. Exact fixture hash, confusion matrices, runner version and CI reference are in [the M6 result record](docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md).


## M7 research evaluation tooling

The M7 branch adds a dependency-light evaluator for approved binary benchmark predictions. It validates dataset admission metadata, unique sample IDs, group-disjoint train/validation/test splits, finite scores, validation-only threshold selection at a target recall, held-out test metrics, and group-level bootstrap intervals.

It also adds a local importer for SmartBugs Curated that maps upstream vulnerable source-line annotations to the most specific overlapping Tree-sitter nodes. This is an exploratory weakly supervised localization task: unannotated nodes are not verified secure examples, and each source contract retains its original license. Dataset contents and derived graphs are not committed.

See:
- [M7 evaluation protocol](docs/research/M7_EVALUATION_PROTOCOL.md)
- [SmartBugs source and label audit](docs/research/SMARTBUGS_CURATED_PROTOCOL.md)
- [M7 research log](docs/research/M7_RESEARCH_LOG.md)
- [Dataset manifest](docs/research/DATASET_MANIFEST.md)
- [Engineering and research evidence ledger](docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-11.md)
- [Experiment log](docs/research/EXPERIMENT_LOG.md)
- [Failure and contradiction register](docs/research/FAILURE_ANALYSIS.md)

The generic M7 binary benchmark admission gate remains separate from the CAM-LDS and THEIA baseline experiments reported in the current research status. No Chain2Wire graph/GNN checkpoint is trained and the central provenance/deterministic-verification hypothesis remains untested. M7 tooling still requires a rights-cleared, independently reviewed dataset admitted for that specific task.

### M7 benchmark implementation

The generic benchmark evaluator is `eval/benchmark.py`. It binds predictions to the exact dataset JSONL SHA-256, rejects group leakage and unreviewed manifests, selects a threshold on validation only, and computes held-out test metrics with group-level bootstrap intervals.

The CGT eThor reentrancy/SWC-107 subset was quarantined after its own paper reported 166 problematic/incorrect classifications for this weakness category; it is not an approved training set. Its label audit is documented in [CGT Evaluation Protocol](docs/research/CGT_EVALUATION_PROTOCOL.md). ReentrancyStudy-Data is under investigation but not approved. SmartBugs Curated remains a separate weakly supervised localization candidate. See [M7 Evaluation Protocol](docs/research/M7_EVALUATION_PROTOCOL.md) and [M7 Research Log](docs/research/M7_RESEARCH_LOG.md).

No raw public dataset, graph artifacts or trained model checkpoints are committed. Source contracts retain original per-file licenses. Aggregate CAM-LDS and THEIA baseline results are documented separately; no Chain2Wire graph-model effectiveness claim is made.


## P2 — Version-aware SBOM vulnerability context

A local SBOM assessment route and dashboard page accept CycloneDX JSON 1.4–1.6 and SPDX JSON 2.2–2.3 with versioned Package URLs. The uploaded inventory is parsed in memory and is not stored. A separate operator consent checkbox is required before package identities/versions are sent to the free public OSV API; OSV version matching is used rather than locally approximated semver rules. Matching CVE aliases are compared against the already-imported local CISA KEV snapshot. Results are analyst context only and do not create incidents or trigger response. See [SBOM assessment boundaries](docs/security/SBOM_VULNERABILITY_CONTEXT.md).


## P2 — Global evidence reference graph

The provenance workspace now reads a bounded snapshot of all stored typed evidence records, including imported security telemetry that is not part of an incident. It creates record-to-reference edges only for exact shared PR, commit, build, container and evidence-reference values. Scenario IDs, timestamps, shared hosts and IPs are not treated as causal links. The graph is an inspectable lineage view, not a trained graph-anomaly detector. See docs/architecture/GLOBAL_EVIDENCE_REFERENCE_GRAPH.md.


## P2 — Signed source provenance

The Sigstore source-provenance workflow creates a reproducible archive of a main-branch commit and an in-toto Statement v1 with the SLSA provenance v1 predicate. It checks that the statement binds the exact archive SHA-256 and Git commit. A keyless Cosign signing job is available through a manual workflow dispatch and is gated by explicit consent because publishing to public Sigstore Rekor exposes repository, commit and workflow metadata. Normal main pushes create only a private preparation artifact. See docs/security/SIGSTORE_SOURCE_PROVENANCE.md.


## Research dataset — OpenSSF Malicious Packages

The research pipeline admits a pinned Apache-2.0 OSV metadata snapshot from OpenSSF Malicious Packages. It hashes source reports, excludes withdrawn and range-only/ambiguous reports, and supports exact ecosystem/name/version matching against CycloneDX/SPDX SBOMs. A match is an analyst-review candidate only: the SBOM does not prove whether a package came from a public or private registry. The source is positive-only and includes upstream report labels, not independently adjudicated ground truth. See docs/research/OPENSSF_MALICIOUS_PACKAGES_DATASET.md. The successful CI admission run retains packages.jsonl, manifest.json and source-hashes.json as a 30-day artifact. For local SOC use, first run python -m services.soc.openssf_package_feed --check-only, then import the verified artifact into a persistent SQLCipher-configured local database with the documented command. The local SBOM API attaches exact-version OpenSSF report context without sending the SBOM to OpenSSF, creating incidents or treating missing entries as benign. Render remains read-only and its database ephemeral.

## Local Redpanda transport security

The optional full-lab broker uses mutual TLS on both Kafka listeners and separate client identities for ingestion, relay, one-shot ACL bootstrap and runtime verification. Topic/group ACLs restrict ingestion to writing source topics and the relay to reading source topics plus publishing quarantine metadata. Export KAFKA_CERT_GID=$(id -g) and generate the short-lived local certificates before starting Compose with bash scripts/generate_local_kafka_pki.sh; generated private keys use mode 0640, are readable only by their owner and the host primary group, live under .local-secrets/, and are excluded from Git. Remote plaintext Kafka bootstrap addresses fail closed in the shared client configuration. The Redpanda node configuration is staged by an isolated one-shot initializer so the broker runs without added capabilities. The Admin API is loopback-only and protected-mode constrained for this disposable lab; it is not separately authenticated and any process inside the broker's network namespace remains trusted. See the Redpanda mTLS/ACL runbook at docs/security/REDPANDA_MTLS_AND_ACLS.md and the relay integration contract at docs/integration/INGESTION_TO_SOC_RELAY.md. This remains a single-node test broker, not a highly available production cluster.

## SQLite concurrency and idempotency

The ingestion event/outbox store and SOC evidence store use explicit SQLite write transactions for their idempotency check-and-insert paths. The SOC record store now acquires a write reservation before checking record IDs, so independent database connections return a deterministic duplicate or typed conflict instead of racing into an unhandled uniqueness error. A 12-connection regression suite covers identical and conflicting writes against both stores. This verifies correctness under a bounded same-host connection race, not throughput, multi-host distributed writes, high availability or an SLA. See docs/operations/SQLITE_CONCURRENCY_AND_IDEMPOTENCY.md. The Render demo database remains ephemeral and is not a durable evidence destination.

Sigma rule matches also preserve rule-author-supplied MITRE ATT&CK tactic tags and parse attack.t#### / attack.t####.### technique tags into official technique links. The dashboard explicitly marks them as rule metadata, not event-inferred or confirmed adversary behavior. See docs/detection/SIGMA_RULES.md.

The live Redpanda relay runtime verifier also fault-injects a single SOC API stop/start: it verifies the relay retries the exact Kafka message while the committed source offset remains exactly unchanged, then persists the message exactly once and advances the offset only after the API returns. This is a single-node controlled recovery test, not HA or an availability SLA. See the outage/recovery section in docs/integration/INGESTION_TO_SOC_RELAY.md.


## Evidence-store backup and restore

Both evidence stores have separate local backup/verification/restore commands because they use different SQLCipher keys and schemas. The SOC database uses its SOC backup CLI; the ingestion event/outbox database uses python -m services.ingestion.backup and the separate EVENT_DATABASE_ENCRYPTION_KEY. Both paths have integrity and restore tests. Backups remain manually triggered; scheduling, off-site replication, retention/rotation, alerts and managed key custody are not provided. Never use the Render demo's ephemeral storage as a backup or evidence destination. See docs/operations/SQLITE_BACKUP_RESTORE.md.

The same request ID is returned through the Next.js SOC and ingestion API proxies only when it is a valid backend-minted 32-character hexadecimal value; browser-supplied request IDs are discarded before either upstream request.

## 12 December 2026 release state

Main `3bf432f35f7ec20ff9e87af7e1879c1b6263cdac` includes merged PR #114, the opt-in static-code-candidate evidence bridge. Pre-merge exact-head CI passed 525 tests with 11 optional skips and one warning; both dependency audits, live Redpanda relay, public telemetry input, CISA KEV, malicious-package feed and OpenSSF dataset admission passed. The merge-triggered main workflows also completed successfully: CPU/application CI [48981878728](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878728), dependency audit [48981878820](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878820), live Redpanda relay [48981878754](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878754), public telemetry [48981878830](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878830), CISA KEV [48981878738](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878738), malicious-package feed [48981878683](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878683), OpenSSF admission [48981878823](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878823), and Sigstore provenance preparation [48981878978](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878978). The optional public Rekor signing step was skipped by design; no public signature publication is claimed.

PR #114 connects local Tree-sitter/static sink candidates to typed SOC evidence via an opt-in publisher. Candidate records contain bounded provenance and hashes, not source snippets; use a separate `SOC_CANDIDATE_WRITE_TOKEN`, and keep the graph API loopback-only unless a separate `GRAPH_API_TOKEN` is configured. Static candidates remain `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, and cannot carry an `alert_id` or independently create an incident. The real loopback HTTP integration test verifies publisher-to-SOC SQLite persistence, private read-back and idempotent retry. The graph-analysis service is not hosted on Render and this feature is not enabled in the public demo.

PR #110 adds streamed ASGI request-body limits to the SOC and ingestion APIs and a 1 KiB limit to the dashboard rule-toggle proxy. PR #112 rejects missing, opaque, mismatched or non-same-origin browser requests before reading/forwarding telemetry, SBOM and Sigma-rule POSTs. These are bounded request and CSRF controls, not a distributed WAF, user identity system or RBAC.

The Render API and dashboard deployment records both report `live` on exact main commit `3bf432f`: API deployment `dep-dcel3ftbedkc73buk38g` and dashboard deployment `dep-dcel3ftbedkc73buk3d0`. Both are one-instance Free web services in Singapore. The public demo remains empty/read-only and SQLite storage is ephemeral. Direct external HTTP probes were inaccessible from this execution environment; deployment status is verified from Render deploy records, not a fresh public response test.

These engineering checks do not create a trained public detector, a balanced benchmark, a fully orchestrated live code/flow/model/verifier pipeline, durable cloud evidence storage, VM-grade arbitrary-code isolation, or executed firewall/quarantine actions. No real-world precision/recall/FPR claim is made. See docs/review/CRITICAL_REVIEW_AND_ACCEPTANCE_GATES.md and docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-12.md.

## 12 December 2026 — verifier credential and CI maintenance update

Main `701ec4faf6b55dd50aa0cd3cd125cba0466320a5` includes PR #106's dedicated verifier-result ingestion credential and PR #107's Setup Node v7 migration. `sandbox_verdict` writes require both the general SOC write credential and a separate `SOC_VERIFIER_TOKEN`; if the verifier token is unset, remote verdict submissions fail closed and only loopback/local test clients are allowed. The ordinary relay does not receive this token. PR #106's exact-head CPU/application, dependency, relay, CISA, malicious-package and OpenSSF admission checks passed. PR #107's exact-head CPU CI and dependency audits passed.

The token split is not a signed attestation or proof of trusted execution. It narrows which clients may submit verdicts; a compromised verifier token can still forge verdicts. See [API access control](docs/security/API_ACCESS_AND_RATE_LIMITS.md) and [the threat model](docs/phase0/THREAT_MODEL.md).


## Current repository state — 16 December 2026

- **Main:** `4d1d2c1b1f2cdfe242e0393f6ac9e9c1d3ed0eae`. PRs #181–#206 extend the earlier DEMO/LIVE, DB/RLS, worker recovery, OpTC governance, and calibration work.
- **Persistent LIVE revocation:** migration `0004_live_token_revocations` stores namespaced SHA-256 fingerprints; Admin-only revocation is transactionally audited and protected routes fail closed if PostgreSQL revocation state is unavailable. PR #183 verified persistence after PostgreSQL/API restart.
- **Encrypted PostgreSQL backup:** PRs #184/#186/#189/#190 provide age-encrypted-by-default backup, SHA-256 verification, real age crypto, wrong-key rejection and a PostgreSQL scratch restore. This remains same-host/ephemeral acceptance, not off-host DR/PITR.
- **Encrypted LIVE object snapshot:** PR #191 snapshots currently visible canonical LIVE raw/evidence SHA-256 objects through age encryption, verifies bytes/manifest before writes, and restores additively. It does not retain S3 version history, recover keys already hidden by delete markers, back up Kafka offsets/secrets/PKI/config, or provision off-host transfer.
- **Worker recovery:** both LIVE and shared DEMO/SOC workers fail-stop if rewind of a failed Kafka offset fails. PR #172 verifies MinIO replay; #195 verifies single-node Redpanda stop/restart replay; #197 tests idempotent replay after a simulated commit-ack timeout (fake-consumer unit injection); #200 tests graceful second-member join/leave; #203 tests an ungraceful SIGKILL member departure after consuming without commit; #205 pauses each worker, holds two distinct accepted bursts, then verifies exact-once durable drain after unpause without container restart. PRs #203/#205 passed exact-head CPU, dependency and full DEMO/LIVE Compose workflows. These tests do not establish multi-broker HA, repeated rebalance churn, arbitrary partition-revocation safety or sustained-load SLOs.
- **CI credential handling:** PR #204 registers ephemeral dashboard smoke tokens with the Actions log masker before exporting them to later steps; the run log confirmed generated random token values were redacted.
- **Dataset admission:** PR #206 upgrades generic benchmark/training manifests to schema 2.0.0 with a matching licence review, allowed-use scope, HTTPS evidence reference and SHA-256 syntax; label provenance requires two distinct reviewers, explicit positive/negative/unknown semantics, named agreement metric, and predeclared threshold. Training requires explicit training permission. The validator does not independently verify legal rights, reviewer identity or remote evidence bytes. No candidate dataset has passed admission.
- **Detection research:** no balanced independently label-audited dataset or trained Chain2Wire checkpoint is admitted. Synthetic M4/M6/M8 results are mechanism/ablation plumbing, not real-world performance. No precision/recall/FPR/AUROC claim.
- **OpTC:** corrected Version 1.0 remains the preferred H1 candidate but is unadmitted; no archive downloaded, Custom Dataset Terms accepted, or ground-truth mapping established.
- **Render:** existing API/dashboard remain a read-only synthetic showcase on Free services, not the new interactive DEMO or LIVE endpoint.
- **Security/operations:** no production SLA, HA, compliance certification, VM-grade arbitrary-code isolation or autonomous remediation is claimed. Hosted LIVE remains NO-GO under the zero-purchase charter.

The SOC and ingestion APIs now enforce outer request-body limits before parsing/storage. The default mutation-body limit is 1 MiB, with explicit route overrides for telemetry imports (10 MiB), SBOM assessment (2 MiB), Sigma YAML imports (16 KiB), GitHub webhooks (1 MiB), and dashboard rule-toggle JSON (1 KiB). Both declared Content-Length and chunked bodies are counted; see [API access and rate limits](docs/security/API_ACCESS_AND_RATE_LIMITS.md#request-body-size-limits).


Dashboard POST proxies for telemetry ingestion, SBOM assessment and Sigma rule administration now reject missing, opaque, mismatched or cross-origin browser requests before reading or forwarding request bodies. The API bearer tokens remain a separate authorization control; this origin check is not RBAC. See [the dashboard CSRF/origin boundary](docs/security/API_ACCESS_AND_RATE_LIMITS.md#dashboard-csrf--origin-boundary).

## Unified DEMO and LIVE runtimes — merged

PR #146 is merged to `main`. The repository now contains one shared typed SOC processing engine with two explicitly isolated runtime modes:

- `SOC_MODE=demo`: interactive examiner stack using separate DEMO Postgres schema/runtime role, MinIO buckets/prefixes, Redpanda topics/ACLs/mTLS identities, inert scenario simulator at Dashboard `/demo-lab`, CLI `python -m services.soc.demo_cli`, and epoch-fenced DEMO-only reset.
- `SOC_MODE=live`: separate LIVE ingestion API and continuous worker, Postgres/S3 evidence path, tenant-bound JWT/RBAC, LIVE dashboard at `/live`, analyst case workflow and guarded DRY_RUN SOAR planning. The production-style profile uses a trusted external identity issuer; no user directory or token-issuing service is bundled.

Use [LIVE and DEMO operations](docs/live/OPERATIONS.md), [the operator manual](docs/USER_OPERATOR_MANUAL.md), [production-readiness gates](docs/live/PRODUCTION_READINESS.md), and [SOAR/evaluation/sandbox boundaries](docs/live/SOAR_EVALUATION_AND_SANDBOX.md).

**Status:** main `4d1d2c1b1f2cdfe242e0393f6ac9e9c1d3ed0eae` additionally verifies abrupt consumer-member loss and bounded backlog drain in DEMO/LIVE, plus evidence-backed schema-v2 dataset review. These are controlled single-host CI/lab validations; off-host DR, multi-broker HA, repeated rebalance churn, production IdP lifecycle, independent security review and real-world detection evaluation remain unproven. Existing Render Free services remain the legacy read-only synthetic showcase; Production LIVE remains NO-GO.


## LIVE late-context correlation — 22 December 2026

PR #230 adds a bounded Zeek `conn.log` JSONL/TSV import path, typed pull-request/build/Zeek context ingestion, and a LIVE dashboard workflow for attaching late evidence to an existing incident. The shared engine now re-analyzes scenarios when context arrives, preserves the original incident ID, stores contextual associations separately from causal provenance edges, and exposes matched/ambiguous network context in the incident API and dashboard.

A regression in the LIVE alert persistence SQL was also corrected: the alert deduplication `ON CONFLICT` target now matches the partial unique-index predicate. The dual-runtime acceptance harness exercises code+flow alert creation, late build context, Suricata telemetry, Zeek correlation, evidence retrieval and service restart recovery. Endpoint/time associations are explicitly non-causal.

Implementation and operations details: [LIVE dashboard workflow](docs/live/OPERATIONS.md#live-dashboard-workflow--zeek-and-late-arriving-context), [operator manual](docs/USER_OPERATOR_MANUAL.md), [LIVE production-readiness gates](docs/live/PRODUCTION_READINESS.md).

The complete DEMO+LIVE Compose acceptance passed on commit `72a9d12713bb3f635b7085d30e49aef4539370e5` ([run 51085905695](https://github.com/Shrulex/chain2wire-soc/actions/runs/51085905695)). It includes incident/evidence durability across a full service restart, encrypted backup/restore, RLS and tenant, S3-prefix and Kafka-ACL isolation. The hosted Render Free services remain the legacy read-only synthetic showcase. They are not a deployed LIVE data plane; do not send real telemetry or expect hosted mutations. Full LIVE ingestion remains an isolated local/private Compose profile under the zero-purchase constraint.


## Latest LIVE lab acceptance (27 December 2026)

PR #324 retested the 600-second LIVE mixed-load profile after moving blocking ingestion work off the ASGI event loop. Exact-head run [#52078862711](https://github.com/Shrulex/chain2wire-soc/actions/runs/52078862711) recorded 9,600 accepted writes, zero drops, zero failed requests, zero retries, 1,951 reads, p95 22.758 ms and p99 128.839 ms; the worker restarted during burst and all writes persisted exactly once. This is single-host CI evidence, not production certification. The release gate requires all 15 workflows to pass on one exact main SHA.


Closeout reconciliation: see [PR #388](https://github.com/Shrulex/chain2wire-soc/pull/388) for the live validation-baseline ledger and the exact research/Track C evidence boundary.
