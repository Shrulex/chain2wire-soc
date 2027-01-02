# Current verified engineering and research status — 2 January 2027

> **Live main SHA:** `ec02b28eb751a10737966e71e48b36063e408dd2` (PR #387 merge). **Exact-main push-workflow matrix:** 17/17 success, all bound to this SHA (15 mandatory release-gate workflows plus two additional push workflows). PR #388 remains the open documentation-only closeout; its pre-refresh head was `fb606f763f5f4879a29cfffd53031bce98a87b8a`, whose four applicable workflows passed. This documentation refresh requires new-head checks. No reviews or review threads were recorded. Rulesets returned empty; branch-protection API access returned HTTP 403, so required review/check settings are unverified.

**Release:** RC.7 remains latest and points to `9cb2db493f14fdb93ff1a53d33a380693114c9b9`; tag unsigned, GitHub `immutable=false`. No RC.8 exists. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed workflow gates but returned WAITING because PR #388 remained open; publication was skipped. RC.7 remains latest; RC.8 is not published.

## Current research addendum — 2 January 2027 (live exact-main audit)

- **R1:** NOT_ADMITTED. The publisher crosswalk request is prepared but not sent or answered. The timestamp policy's 2,623 conservative candidates and 28,910 UTC-normalized sensitivity candidates (5,144 ambiguous) are candidate links only. Exact source-native line mapping, timestamp semantics, source version and custodian attestation remain missing.
- **R2:** BLOCKED_EXTERNAL / NOT_ADMITTED. The four-case corpus is circular for accuracy. Independent malicious and benign groups, frozen source/label hashes, two separately blinded reviewers, third adjudicator and custodian attestation remain missing.
- **R3:** preserve the completed negative ordering: TF-IDF Macro-F1 0.28155, text-only Qwen 0.08953 and calibrated ICJ 0.000 with 0% coverage and 100% human review. The exact-main Bastet rerun [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) completed successfully. The calibrated ICJ gate failed all four folds and abstained on all 166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000); TF-IDF Macro-F1 was 0.28155 and text-only Qwen 0.08953. The paired repository-group bootstrap is negative for ICJ. This is not SOC incident-triage ground truth.
- **R4:** exact-main TTA run [#53199098633](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633), artifact [#18425029934](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098633/artifacts/18425029934), downloaded ZIP SHA-256 `61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae`. On 11,528 held-out flows, recall 2.2912%, FPR 1.3384%, precision 26.0116%, F1 0.0421. Frozen, pseudo-label-gated and quarantine-only scores remain identical. Forced-drift confidence-only self-training accepted 100 malicious updates from 9,820 attempts; durable quarantine staged 256 and committed zero, with zero pending after authorized rollback. No detection lift; TTA remains disabled in LIVE scoring.
- **GraphSAGE:** exact-main workflow [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) passed; artifact [#18426325640](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856/artifacts/18426325640), ZIP SHA-256 `2db60b5c4fb316769faebe2de2b79ec19a6e615479bcff35e301aeeae30bf136`. All 15 full/ablation checkpoints match report hashes. GraphSAGE seed F1 0.96524/0.96399/0.98816 versus matched logistic 0.97606 and HGB 0.95543. Paired 12-capture bootstrap favours logistic for seed 43, GraphSAGE for seed 44, and is inconclusive for seed 42; all HGB intervals cross zero. Feature-family ablations are seed-sensitive. No stable graph advantage. Testbed D shares the Merlin C2 family with train Testbed B and does not represent the cross-layer provenance graph.
- **M5/M6:** synthetic workflow [#53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719), ZIP SHA-256 `3034bc57485fb2e97bcab0e0a620f724cd26ae205062dbe7dba0b6b3b05b9337`. Manifest binds to SHA `ec02b28eb751a10737966e71e48b36063e408dd2`, fixture hash `a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e`, results hash `36e953bc3263f3ec41eb438cbc7bac4852204091812ec64aae363be20199d255`, summary hash `48615fa6423736d565cabea52fb3f13c69008630d687a88441d986554f88a5b0`. Synthetic implementation/mechanism evidence only, not independent labels or real-world FPR/accuracy.
- **PostgreSQL LIVE TTA quarantine control-plane:** PR #319 merged; exact-head PostgreSQL integration [#51993649144](https://github.com/Shrulex/chain2wire-soc/actions/runs/51993649144) passed, followed by main-push integration [#52066778928](https://github.com/Shrulex/chain2wire-soc/actions/runs/52066778928). It exercises the authenticated SocPrincipal, tenant/role gating, persisted drift/alert snapshot binding, distinct stager/reviewer, concurrency/stale-version handling, rollback, restart and hash-chain audit transaction. This is control-plane correctness evidence, not adaptation efficacy, and does not enable the TTA scorer.

**Research conclusion:** the central cross-layer provenance hypothesis has **not been demonstrated**. R1/R2 lack admitted independent evidence; R3/R4 are negative; graph comparisons are inconclusive; M5/M6 are synthetic mechanism checks. Do not claim false-positive reduction, ICJ superiority or TTA lift.

**Production boundary:** C1 independent security assessment, C2 operator identity/infrastructure governance, C3 independently administered DR/key custody and measured RPO/RTO, C5 authenticated production LIVE browser acceptance and C6 independent sign-off are BLOCKED_EXTERNAL; C4 monitoring/IR/SLO delivery is PARTIAL/BLOCKED_EXTERNAL. LIVE remains **NO-GO**.



## Historical RC.7 exact-main evidence snapshot — 31 December 2026

> **Historical evidence snapshot:** exact main SHA `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`. RC.7 remains pinned to `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. At the 20:02 UTC observation, 12/15 had passed. The remaining GraphSAGE #52828356828, Bastet #52828356720 and Dual-runtime Compose #52828357108 runs later completed successfully. All 15/15 workflows now pass on this exact SHA; the matrix is not external production acceptance.

## Exact-main engineering evidence

- Core CI, dependency security, clean-clone reproducibility, local TLS, Keycloak OIDC/RBAC, Kubernetes validation, CISA KEV compatibility, deterministic provenance ablation, optional GNN tests, encrypted PostgreSQL backup/restore, Redpanda HA/failover and TTA evaluation passed on the same SHA.
- The three previously outstanding runs subsequently completed successfully: [GraphSAGE #52828356828](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356828), [Bastet #52828356720](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356720) and [Dual-runtime Compose #52828357108](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828357108). The complete 15/15 matrix is successful on exact SHA `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`.
- The successful TLS workflow is local disposable-proxy acceptance, not public production TLS. Keycloak and backup/restore workflows are CI integration evidence, not proof of externally administered production services.

## Research findings

- **R1 — PARTIAL, NOT ADMITTED.** All 82,094 SynthChain step-event rows resolve to archive members. The latest paired-policy audit [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182) found 2,623 conservative unique candidates (2,619 SC4 Zeek plus four SC1 Azure process) and 28,910 UTC-normalized unique candidates with 5,144 ambiguous rows. All 2,623 conservative candidates are shared; UTC adds 26,287 Suricata EVE candidates. The UTC-only result remains sensitivity-only because the public archive omits the publisher parser and the timestamp assumption needs independent confirmation. Two blinded reviewer files each contain 100 candidate, 100 ambiguous and 100 unresolved tasks; their verdict columns are isolated. Independent decisions and publisher/custodian attestation remain outstanding. The paired graph/tabular detector experiment has not run; no event-level FPR, specificity, precision or detection-lift claim is made. See [R1 timestamp-policy comparison and review handoff](research/R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md).
- **R2 — NOT EVALUATED.** The existing four-case mechanism corpus reuses two Forge and two package executions, with labels derived from verifier evidence; it is circular for accuracy. The scorer now uses a class-stratified paired execution-group bootstrap and fails closed below 10 independent test groups per class (20+ and prospective power analysis targeted for confirmatory use). Separate reviewer templates are ready. A public-corpus screen found no drop-in independent runtime cohort: SmartBugs CGT and CVE Smart Contracts provide source-level claims, SCONE-bench and PoPoC are positive-only exploit corpora, and the 389-case Smart Contract Benchmark has only 17 safe cases and no per-case runtime manifests in the repository. Independent execution groups, non-circular label evidence, blinded reviewers, adjudication and custodian attestation are still missing.
- **R3 — NEGATIVE RESULT PRESERVED.** On 166 selected findings across 42 repository groups, TF-IDF Macro-F1 is 0.2815467, text-only Qwen 0.0895319, and calibrated ICJ 0.0000000 with 0% coverage and 100% human review. The exact-main Bastet run [#52828356720](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356720) retained the same ordering. Its paired 20,000-replicate repository-cluster bootstrap estimated ICJ−TF-IDF delta −0.2797343 (95% CI −0.3387454 to −0.2313217), ICJ−Qwen delta −0.0907843 (−0.1370974 to −0.04982799), and Qwen−TF-IDF delta −0.1889500 (−0.2545648 to −0.1244508); no resample favored ICJ. This is taxonomy classification, not end-to-end SOC triage.
- **R4 — NO DETECTION LIFT.** Latest exact-main TTA run [#52828356775](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775) found identical frozen/gated/quarantine-only detection metrics (recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421); forced-drift confidence-only self-training accepted 100 of 9,820 malicious update attempts; durable quarantine staged 256 and committed zero; trusted-feedback accepted zero. TTA remains disabled from scorer use. See [R4 revalidation](research/R4_TTA_REVALIDATION_2026-12-30.md).
- **Graph transfer — NO GENERAL ADVANTAGE.** GraphSAGE has not outperformed the edge-logistic baseline on the evaluated benign drift cohort. CESNET is benign background/chronological drift, not an attack-recall dataset.

## Engineering and production boundary

The research repository changes are separate from production certification. The exact-main 15/15 mandatory workflow matrix subsequently completed successfully on `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`; see the run links in the engineering evidence section above. This CI result does not establish external production acceptance. The existing RC.7 tag still resolves to `9cb2db493f14fdb93ff1a53d33a380693114c9b9` and is not evidence that later commits passed the release gate. GitHub release metadata currently reports `immutable=false`; the annotated tag verification is unsigned. The repository tag workflow refuses to move an existing tag, but GitHub-enforced immutable release protection is not enabled. Production LIVE remains **NO-GO** pending independent security assessment, identity/infrastructure governance, separate-host and multi-zone disaster recovery, external TLS/identity acceptance, monitoring/SLO ownership, incident-response readiness and independent operator sign-off.

**Research conclusion:** repository-side protocols, evaluation methods, code, analysis and paper/report/presentation reconciliation are substantially complete. The central cross-layer provenance hypothesis is **not established** because R1/R2 lack independent admitted ground truth. Do not convert unknown events to benign, force a positive result, or claim false-positive reduction.

---

## Historical engineering and research snapshots

The material below is retained as an audit trail for earlier commits and prereleases. It is superseded by the 30 December 2026 evidence snapshot above and must not be read as the current result.

**Merged main commit:** `4b35f0fb44e15bf63c1e3350287820254217b20d` (squash merge of PR #323; PR head `6ab6e57b45a30a52d2a22abcfbaf345744d8067b`). The PR head passed **14/14 check-runs across 8 workflows** before merge. The expanded LIVE mixed-load acceptance passed on that exact PR head.

- 600.001-second mixed workload; 9,599 accepted telemetry writes; 0 dropped iterations, 0 failed requests and 0 transient retries.
- 1,950 overview reads; 11,549 total HTTP requests; 100% k6 checks passed.
- p95 HTTP latency 20.856 ms; p99 45.149 ms; maximum 139.655 ms.
- Worker restarted during the burst at 300 seconds. All 9,599 acknowledged writes persisted exactly once; measured post-restart backlog drain was 0.0061 seconds.
- The workload used 300 unique short-lived per-VU JWTs and 150-VU ceilings for each of the two k6 scenarios. DEMO integration, LIVE auth/ingestion, S3 backup and restore, encrypted archive restore, PostgreSQL grants/RLS, dashboard/object-store/Kafka isolation, Keycloak OIDC/RBAC, three-broker Redpanda failover, clean-clone reproducibility, deterministic-verifier ablation, CISA KEV compatibility, security audits and CPU contract tests all passed.

**Evidence scope:** ephemeral, single-host GitHub Actions lab run. These figures are not production capacity, external TLS, multi-host HA, off-host disaster recovery, or production SLO certification. The main-branch post-merge 15-workflow release gate is tracked separately on the exact current main SHA; do not infer its completion from PR-head success.

**Research verdict remains unchanged:** SynthChain v4 archive acquisition and integrity are complete, but the dataset remains NOT_ADMITTED and R1 graph-versus-tabular efficacy is not established. R2 still requires independent execution groups and blinded human adjudication. R3 remains a negative ICJ result. R4 TTA showed no detection lift and remains disconnected from live scoring. Production remains NO-GO pending independent security, identity-governance, off-host DR/key-custody, multi-host failover and operator acceptance.

## Historical assessment — 27 December 2026 (superseded)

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

**Exact main commit:** `197128b2e9f9bff670a29caa44ae54d32d87f34d`  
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

- **R1 — scoped flow-interaction GNN, not cross-layer provenance proof.** TQH-C2 v1.2.5 (CC BY 4.0; DOI 10.5281/zenodo.23905375) [6,10] archives: `TQH-C2_features_v110.zip` SHA-256 `c68ab96cd429bf2b999be9d1b6467cf9860b7292e9fc3ead5e79680215723617`; `TQH-C2_features_D.zip` SHA-256 `5f1c6c26329f2d68079514b3cfc926931f4fcfe34284862b2681bf213d11a412`. Three-seed Testbed-D GraphSAGE AP was 0.9559–1.0000 and F1 0.9640–0.9934, but the independent CESNET-QUIC22 known-service benign cohort (80,013 target flows; DOI 10.5281/zenodo.7963302) produced 78.8984% frozen GraphSAGE FPR versus 8.0074% edge-logistic FPR. Validation-only W44–W46 calibration followed by untouched W47 reduced FPR to 4.8193% and 4.8143%, respectively; CESNET has no attack labels, so attack recall is not estimable. The task is a flow-interaction graph, not PR/build/container cross-layer provenance; a direct provenance-versus-tabular ablation remains unrun. Artifact digest for exact-main run #51644718020: `7d7718cd89d882107c93964ca4b14fa4a37c22ce03966c96c365c7d9f3eb59a6`.
- **R2 — mechanism test only; independent effectiveness gate open.** Exact-main run #51644718022 and artifact digest `34a2ececfad41704607cc22a69ce2f7b843fd6a6ca04ff1b43a3de77330dd7dc` reproduce four rows from two Forge and two package executions. Ground truth derives from the same raw runtime evidence consumed by the verifier; this is circular for independent accuracy. No independent execution-group count or grouped bootstrap interval is claimed. External human adjudication is still needed.
- **R3 — negative finding; collapse unresolved.** Exact-main run #51644718092; Bastet CSV SHA-256 `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`; 166 single-tag rows, 42 repository groups, four-fold repo-disjoint out-of-fold evaluation. Macro-F1: TF-IDF 0.2897 (group-bootstrap 95% CI 0.2195–0.3552), text-only LLM 0.0895 (0.0484–0.1300), ICJ 0.0566 (0.0313–0.0845). Judge predicted Access Control on 158/166 rows (95.18%); class collapse persists. Reverse-label-order diagnostic macro-F1 0.1049 and human-review rate 21.08% are sensitivity results, not a calibrated abstention policy. ICJ underperforms TF-IDF.
- **R4 — quarantine primitive implemented; detector and deployed adaptation remain unproven.** Exact-main run #51644718016; artifact digest `74d907020553c0a69f81a0c58f0ffa6d0ac7554f1fc6ca13f4789026aebc207f`. On 11,528 TQH-C2 Testbed-D flows (1,964 C2, 9,564 benign), frozen and confidence-gated TTA both had 2.2912% recall, 1.3384% FPR, 26.01% precision and F1 0.0421; grouped 95% intervals were recall 0–2.870% and FPR 1.159–1.487%. Median/p95 causal classifier-alert delay was 234.93/955.57 seconds. Confidence-only self-training accepted 8 malicious updates across three seeds and 100/9,820 in forced-drift replay; trusted-feedback gate accepted zero. The quarantine/rollback primitive exists, but authenticated reviewer identity, durable audit persistence, crash-safe transactions and live adaptation-plane integration remain open.

### Production deployment boundary

Compose LIVE, local TLS reverse proxy, Keycloak OIDC lifecycle tests, Prometheus/Grafana configs, encrypted backup publisher/restore scripts and operator runbooks exist. The verified LIVE Compose profile is explicitly single-host, one broker and local S3-compatible storage; it is not production HA or multi-tenant hosted service. PR #296 adds Kustomize-based Kubernetes LIVE reference manifests and schema validation; these have not been applied to a live cluster. No independently administered off-site bucket, Object Lock/retention, offline key custody, multi-host cluster, production DNS/public CA/IdP provisioning, browser E2E, independent penetration test or operator sign-off was executed. Production LIVE remains **NO-GO**.

## Abstract

Multi-stage CI/CD and software supply-chain attacks generate evidence across repository events, build systems, host telemetry and network activity. Isolated detectors and text-only triage can miss cross-layer relationships or overstate causality when evidence is incomplete or delayed. This paper presents Chain2Wire-SOC, a dual-mode security-operations pipeline designed to ingest, normalize, correlate and preserve multi-source evidence while distinguishing causal provenance from contextual association.

The implementation combines a Redpanda-backed event pipeline, typed evidence normalization, durable incident/evidence storage, investigator–challenger–judge triage, provenance/context association, and a read-only dashboard/API surface. Controlled DEMO and LIVE Compose acceptance verifies backlog recovery, consumer loss recovery, database/object-store recovery, JWT revocation persistence and content-addressed evidence links across restart. The public Render read-only showcase passed its repository-recorded 20/20 checks; this is showcase verification, not authenticated production LIVE acceptance.

Four additional evaluations are reported with explicit scope limits. On TQH-C2, three GraphSAGE seeds reach 0.9559–1.0000 AP and 0.9640–0.9882 F1 on a Testbed D profile holdout. Matched 29-feature tabular baselines reach F1 0.9761 (logistic) and 0.9554 (histogram gradient boosting); paired capture-group comparisons vary by seed and do not establish a stable GraphSAGE advantage. On an independent CESNET-QUIC22 known-service benign cohort, frozen GraphSAGE FPR is 78.90%; a separate predeclared temporal benign calibration yields 4.8193%, near matched edge-logistic 4.8143%, with overlapping uncertainty and no estimable attack recall [6,7,10]. A separate causal TQH-C2 replay (12 attack captures, 11,528 flows) found frozen and pseudo-label-gated classifier recall both 2.291% and FPR both 1.338%; median first post-onset alert delay was 234.93 seconds (p95 955.57 seconds). The ordinary pseudo-label gate accepted three attack updates; a separate forced-drift confidence-only replay accepted 100/9,820 malicious updates, while durable quarantine committed zero candidates after authorized rollback and trusted-feedback accepted zero. These are controlled replay results, not an independent attacker campaign or production latency. On the Bastet public vulnerability-finding taxonomy, Investigate–Challenge–Judge (ICJ) does not outperform text-only LLM or TF-IDF. A four-case Foundry/strace mechanism ablation derives labels from raw runtime evidence but is not independent ground truth and does not establish incremental verifier lift. R2 remains blocked pending independent adjudication of distinct execution groups. Together with CAM-LDS and THEIA baselines, these experiments establish reproducible, sometimes adverse findings—not evidence that the central provenance/GNN/verification thesis is proven. Production LIVE remains NO-GO.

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

### 4.1 CAM-LDS v2 [1,2]

CAM-LDS v2 is an attack-manifestation dataset. The filtered inventory contains 883 step samples across 34 scenario variants and 97 technique labels. The experiment uses 5-fold GroupKFold by scenario_variant to avoid variant leakage. Victim-host log text is used for the text view; attacker-host files and Wazuh files containing ATT&CK identifiers or known technique names are excluded. Consumed files are SHA-256 checked against the manifest. Structured source/file/byte features are L2-normalized; the combined text+structured vector is also row-normalized.

### 4.2 THEIA E3 / REAPr [3–5]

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

## 5.3 TQH-C2 flow-interaction GraphSAGE

TQH-C2 v1.2.5 (CC BY 4.0; DOI 10.5281/zenodo.23905375) was admitted for a narrow benign-versus-C2 flow-edge task. Three GraphSAGE seeds were trained on Testbeds A/B/C and evaluated once on 12 Testbed D captures. The first 20% of each capture formed chronological graph context; the later 80% were prediction targets. Reconnaissance labels were excluded rather than recoded as benign. Testbed D is a profile holdout, not an adversary-family holdout: the Merlin C2 family also appears in training Testbed B.

| Seed | AP | F1 | Precision | Recall | FPR |
|---:|---:|---:|---:|---:|---:|
| 42 | 0.9559 | 0.9652 | 0.9470 | 0.9842 | 0.0103 |
| 43 | 1.0000 | 0.9640 | 1.0000 | 0.9305 | 0.0000 |
| 44 | 1.0000 | 0.9934 | 1.0000 | 0.9869 | 0.0000 |

The edge-only logistic baseline (same flow-summary feature view, validation-selected threshold) achieved AP 0.2606, F1 0, recall 0 and FPR 0.0131 on this split. The within-dataset GraphSAGE result is strong, but the baseline's zero recall and shared C2 family constrain the claim.

## 5.4 Independent CESNET benign transfer and gated TTA

CESNET-QUIC22 (DOI 10.5281/zenodo.7963302) [7] supplied 80,013 target flows from 32 daily groups and 102 known application/service classes. Unknown/background classes were excluded. These are known-service benign observations, not maliciousness labels or analyst feedback.

| Model / policy | Benign FPR | Day-cluster bootstrap 95% |
|---|---:|---:|
| Frozen TQH-trained GraphSAGE | 78.90% | 77.59–79.90% |
| Frozen TQH-trained edge logistic | 8.007% | 7.815–8.223% |
| Edge logistic gated TTA, seed 42 | 8.219% | 7.991–8.451% |
| Edge logistic gated TTA, seed 43 | 8.249% | 8.023–8.465% |
| Edge logistic gated TTA, seed 44 | 8.186% | 7.976–8.412% |

The GNN's external benign transfer is poor. Gated TTA did not improve the edge-logistic benign FPR; point estimates were slightly worse and bootstrap intervals overlap. The adaptation gate used model pseudo-benign probability and drift signals, not CESNET service labels. Attack recall and poisoning cannot be measured on this benign-only cohort.

A separate TQH-C2 labelled attack TTA replay (11,528 held-out flows) had frozen recall 0.0229 and FPR 0.0134. Pseudo-label adaptation left threshold metrics unchanged, slightly reduced AP (0.3271 to 0.3231), and accepted 23 updates including three attack-labelled flows. This is a warning about pseudo-label contamination, not evidence of a safe adaptive detector.

## 5.5 Real-data ICJ taxonomy comparison

The Bastet public dataset [11] was evaluated as a vulnerability-finding taxonomy task, not SOC incident triage. The final four-fold StratifiedGroupKFold out-of-fold evaluation scored 166 selected single-tag rows exactly once across 42 repository groups. The CSV SHA-256 is `27d82eef3e432a19eb6c6da850020e87f7a83fb0f37cf33d7b894951450d4a1d`; it exposes 572 tagged rows but not the full 849 expert annotations described in the paper or row-level reviewer identity/status. The local Qwen2.5-0.5B-Instruct model was pinned to revision `7ae557604adf67be50417f59c2c2f167def9a775` for all three prompt-separated ICJ roles.

| Method | Accuracy | Macro-F1 | Group-bootstrap 95% macro-F1 CI | Coverage | Human-review rate |
|---|---:|---:|---:|---:|---:|
| TF-IDF + LinearSVC | 0.3133 | 0.2897 | 0.2195–0.3552 | 100.00% | 0.00% |
| Local LLM text-only | 0.1627 | 0.0895 | 0.0484–0.1300 | 98.19% | 1.81% |
| Local LLM ICJ | 0.1446 | 0.0566 | 0.0313–0.0845 | 95.78% | 4.22% |

The fixed Judge predicted Access Control on 158/166 rows (95.18%), Arithmetic once and abstained seven times. The ICJ model predicted no Accounting Error, DoS, Input Validation or Logic error cases. This 4.22% raw abstention is not a calibrated review policy. Reversing allowed-label order on identical inputs produced macro-F1 0.1049 and 21.08% review, but remained below TF-IDF and is a diagnostic only. ICJ underperformed both baselines and the Judge collapse remains unresolved. Full class-wise metrics and confusion matrices are in the linked R3 result report. The CSV is incomplete relative to the paper-reported annotation count; this is a negative finding, not evidence of multi-agent lift.

## 5.6 Deterministic-verification mechanism ablation

The M4-E2 controlled run no longer reads hand-authored attack booleans. It derives labels from raw Foundry invariant before/after output and sinkhole HTTP bytes, and records SHA-256 hashes of the raw evidence. Four scenario rows reuse two base Foundry executions and two package executions.

| Condition | Accuracy | F1 | Recall | FPR |
|---|---:|---:|---:|---:|
| Score only | 0.75 | 0.80 | 1.00 | 0.50 |
| Provenance + score | 0.75 | 0.667 | 0.50 | 0.00 |
| Verifier only | 1.00 | 1.00 | 1.00 | 0.00 |
| Provenance + verifier | 0.75 | 0.667 | 0.50 | 0.00 |

The verifier-only perfect result is circular: the runtime oracle is derived from the same underlying Foundry and sinkhole executions. The combined condition does not show incremental deterministic-verification lift in this four-row fixture. No group-bootstrap interval is reported because the rows reuse only two base Forge and two package executions; treating them as independent groups would be pseudo-replication. This is mechanism/integration evidence only, not an independent research ablation.

## 6. Discussion

The experiments demonstrate that dataset protocol and feature design matter. Group-disjoint CAM-LDS evaluation prevents scenario-variant leakage, while the normalized ablation shows no observed gain from the simple structured feature block. THEIA's executable-level allowlist is more selective than full-command novelty under the official T3 process protocol.

Neither result establishes the central hypothesis. The next experiment must compare isolated detectors, provenance-aware graph features/model, deterministic verification and multi-agent triage on a common leakage-controlled evaluation protocol. It must separate causal edges from contextual associations, report per-group variability and include benign negatives only where label semantics are defensible.

## 7. Limitations

1. A trained GraphSAGE flow-edge detector has a reproducible controlled TQH-C2 holdout result, but it fails to transfer to the independent CESNET benign cohort; this is not a cross-layer provenance GNN result.
2. The four-case deterministic-verification mechanism ablation uses runtime-derived labels but lacks independent ground truth, sufficient independent groups and a valid grouped uncertainty estimate.
3. The Bastet ICJ comparison is a small vulnerability-finding taxonomy task, not SOC incident triage, and shows no ICJ lift.
4. CAM-LDS is attack-only and cannot support benign FPR/specificity; CESNET supplies a known-service benign cohort but no attack labels.
5. THEIA negative labels are defensible only for active T3 process nodes under the audited protocol.
6. The tested Zeek/Suricata association is contextual and non-causal.
7. TTA replay, causal classifier-alert delay and forced-drift poisoning stress tests have been completed on the available TQH-C2 holdout; independent attack-family validation, trusted human-feedback integration and production end-to-end alert latency remain open.
8. Durable operator-owned offsite restore, multi-host broker failover, production IdP provisioning, independent penetration testing and production capacity/SLO evidence remain open.
9. The public Render deployment is read-only synthetic showcase hosting, not the LIVE data plane.

## 8. Conclusion

Chain2Wire-SOC provides a substantial integrated SOC pipeline with repeatable controlled-lab acceptance and a public read-only showcase. Two public-data baselines are now reproducible and reveal useful feature/protocol trade-offs. The results are preliminary and do not prove that the proposed provenance/GNN approach improves detection. Further independent provenance and deterministic-verification ablations, larger SOC incident triage benchmarks, attack-labelled TTA stress tests and production hardening are required before a definitive research conclusion or production claim.

## References

1. M. Landauer et al., “CAM-LDS: Cyber Attack Manifestations for Automatic Interpretation of System Logs and Security Alerts,” International Journal of Information Security, 2026. https://doi.org/10.1007/s10207-026-01318-x.
2. CAM-LDS v2 dataset. https://zenodo.org/records/18861762.
3. THEIA E3 dataset mirror. https://huggingface.co/datasets/alafage/darpa_tc_e3_theia.
4. Official THEIA/REAPr evaluation code. https://github.com/lorenzo9uerra/theseus.
5. THEIA/Theseus evaluation protocol. https://arxiv.org/abs/2608.01454.
6. D. Jeon and D. Park, “TQH-C2: An Encrypted Command-and-Control Traffic Dataset Across Protocols and Encryption Layers,” Zenodo, version 1.2.5 (2026), DOI: https://doi.org/10.5281/zenodo.23905375.
7. J. Luxemburk, K. Hynek, T. Čejka, A. Lukačovič, and P. Šiška, “CESNET-QUIC22: A large one-month QUIC network traffic dataset from backbone lines,” *Data in Brief*, vol. 46, art. 108888, 2023, DOI: https://doi.org/10.1016/j.dib.2023.108888.
8. Z. Tan, W. Guo, J. Luo, T. Brierley, J. Singer, and C. Anagnostopoulos, “An Empirical Study of Observability Limits in Advanced Software Supply Chain Attacks,” ACM Conference on Computer and Communications Security (CCS), 2026, DOI: https://doi.org/10.1145/3830454.3846623.
9. Z. Tan, W. Guo, J. Luo, T. Brierley, J. Singer, and C. Anagnostopoulos, *SynthChain-CCS26-AE: SynthChain public v4 artifact dataset*, Zenodo, record 23884315 (2026), DOI: https://doi.org/10.5281/zenodo.23884315. Dataset and component-level licence terms are described in the repository dataset manifest; do not assume the record licence overrides embedded component licences.
10. W. L. Hamilton, R. Ying, and J. Leskovec, “Inductive Representation Learning on Large Graphs,” *Advances in Neural Information Processing Systems 30* (NeurIPS 2017), arXiv:1706.02216.
11. W.-H. Hsu, W.-H. Wang, C.-Y. Liou, T.-R. Ke, and K. Toyoda, “Bastet: A Fine-Grained Expert-Labeled Dataset for DeFi Smart Contract Vulnerability Detection,” arXiv:2606.03387, 2026. https://doi.org/10.48550/arXiv.2606.03387. The local evaluation uses only the manifest-described subset and does not claim to have acquired or evaluated the full publication corpus.



### Chronological sensitivity analysis

To test sensitivity to the canonical T3 validation-before-training ordering, a separate strict chronological allowlist diagnostic trained on 10 April, validated on 11 April, and tested on 12–13 April 2018 (US/Eastern). Attack- and contaminated-labelled training processes were excluded from benign vocabulary construction. Executable novelty yielded TP=61, FP=104, FN=6, TN=77,388 (precision 36.97%, recall 91.04%, F1 52.59%, FPR 0.134%, MCC 0.580). Full-command novelty yielded TP=63, FP=7,412, FN=4, TN=70,080 (precision 0.843%, recall 94.03%, F1 1.67%, FPR 9.565%, MCC 0.084%). The strict and canonical outputs are not pooled. The apparent improvement over the canonical executable baseline is descriptive only: the training period and learned vocabulary differ, the test contains only 67 attack-labelled processes, and no multi-seed or confidence interval is available. The result remains a deterministic novelty baseline, not a graph/provenance model or evidence for the central hypothesis. See [workflow #51443043375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51443043375).


## 10. Updated R1–R4 evidence and claim boundary — 25 December 2026

Exact-current-main engineering baseline: `197128b2e9f9bff670a29caa44ae54d32d87f34d`, published prerelease [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2). All 13 required push-triggered workflows passed on that SHA. The next release candidate includes a Kubernetes manifest schema-validation workflow; the release workflow now requires all 15 gates to pass on the exact same main SHA. The immutable release body is the canonical source for the tag-target SHA and exact run matrix.

- **R1 (flow-interaction GNN):** exact-current-main run [#51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020), artifact `17792566431`. TQH-C2 v1.2.5 Testbed-D GraphSAGE AP 0.9559–1.0000/F1 0.9640–0.9934. Independent CESNET known-service benign FPR is 78.8984% GraphSAGE vs 8.0074% edge logistic; validation-only W44–W46 calibration then untouched W47 gives 4.8193% vs 4.8143%. CESNET has no attack labels. This is not the requested cross-layer provenance-versus-tabular ablation; R1 remains partial.
- **R2 (deterministic verifier):** exact-current-main run [#51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022), artifact `17792008446`. Four mechanism rows reuse two Forge and two package executions; labels share runtime evidence with the verifier. No independent accuracy or valid grouped uncertainty is supported. R2 remains open pending distinct execution groups and independent adjudication.
- **R3 (ICJ):** exact-current-main run [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092), artifact `17793555548`. Four-fold repo-disjoint Bastet OOF evaluation (166 rows/42 repositories): TF-IDF macro-F1 .2897 (95% group-bootstrap CI .2195–.3552), text-only LLM .0895 (.0484–.1300), ICJ .0566 (.0313–.0845). Judge predicts Access Control on 158/166 rows (95.18%). Reversed label-order sensitivity diagnostic macro-F1 .1049 and review 21.08% is not calibrated abstention. The class collapse persists and ICJ underperforms TF-IDF.
- **R4 (TTA):** exact-current-main run [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016), artifact `17792770305`. On 11,528 TQH-C2 flows, frozen and confidence-gated TTA both recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 .0421. Group-bootstrap 95% intervals: recall 0–2.870%, FPR 1.159–1.487%. Median/p95 causal classifier-alert delay 234.93/955.57 seconds. Confidence-only self-training accepted 8 malicious updates across three seeds and 100/9,820 forced-drift attack attempts; trusted-feedback accepted zero. The quarantine primitive is not yet integrated with authenticated reviewer identity, durable audit and crash-safe rollback in the live adaptation plane.

These are mixed and adverse findings. The central hypothesis—cross-layer provenance correlation plus deterministic verification improves multi-stage attack detection and reduces false-positive SOC decisions—remains **unproven**. No metric should be interpreted as an effect estimate for the central hypothesis.

### Reproducibility and release status

The exact-main snapshot passed core CI, dependency security, DEMO/LIVE integration, GraphSAGE, TTA, Bastet, verifier, three-broker single-host HA, encrypted backup/cross-runner restore, clean clone, local TLS, Keycloak OIDC and CISA KEV compatibility. PR #296 adds a Kustomize-based Kubernetes LIVE workload template, migration Job and schema validation; manifests are not yet deployed to a cluster. Production LIVE remains NO-GO pending independent off-site recovery, multi-host cluster acceptance, external identity/DNS/certificate provisioning, browser E2E, independent penetration review and operator sign-off. The research manuscript is not peer-reviewed or camera-ready.


Reproduction entry point: `git clone https://github.com/Shrulex/chain2wire-soc.git && cd chain2wire-soc && git checkout v1.0.0-rc.3 && python -m pip install -r requirements/ci-py311-linux.lock && pytest -q`. Use the release page for the immutable tag-target SHA and exact-main CI matrix. Dataset acquisition, checksum verification and experiment runners are separately documented in `docs/research/DATASET_MANIFEST.md` and the individual R1–R4 protocols/results. The general test suite is not a substitute for downloading and rerunning each full experiment.


## PR #296 follow-up evidence and limitations

The PR-candidate evidence is summarized in the final-year report addendum and R1–R4 result files. R3's validation-calibrated order-stability gate abstains on 166/166 held-out rows because no fold reaches the predeclared Wilson lower precision bound of 0.70; the reverse-order Judge diagnostic remains inferior to TF-IDF and the class collapse is not repaired. R4's durable SQLite quarantine commits no unreviewed pseudo-labels and its forced-drift rollback test leaves no pending/committed candidates, but detector recall/FPR are unchanged. Kubernetes LIVE manifests, Prometheus configuration/rules and Grafana JSON pass CI validation without a real cluster deployment. These are fail-closed and reproducibility improvements, not evidence that the central research hypothesis is proven.

The exact final merged SHA and 15 exact-main workflow links are published by the immutable v1.0.0-rc.3 GitHub Release. The release is a research/lab candidate only; external human adjudication and production acceptance remain open.


---

## Research status and evidence boundary — 26 December 2026

**Repository baseline at 27 December 2026:** PRs #317 (SynthChain IOC byte/line audit) and #319 (LIVE PostgreSQL TTA quarantine bound to persisted feature snapshots) are merged. PR #310's P0 request-boundary and zero-drop load acceptance is also merged. Use docs/FINAL_PROJECT_STATUS_AND_VERDICT.md for the current merge SHA, post-merge validation status and remaining gates.

### R1 — cross-layer provenance

**Status: partial; central graph-versus-tabular hypothesis not yet tested.**

The latest public SynthChain v4 release (Zenodo record 23884315) is integrity-verified. Its archive SHA-256 is `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`; the appendix SHA-256 is `c902ee217740b22fe269880f4a82540b52da8e3a4383777905eadcaa85daf526`. The archive contains 200 members and expands to 457,970,837 bytes.

The IOC manifest contains 3,223 raw references that deduplicate within files to 2,919 unique positive file-line records across seven scenarios (SC1 656; SC2 78; SC3 289; SC4 51; SC5 833; SC6 377; SC7 635). The separate event-step exports contain 82,094 rows in SC1, SC2 and SC4 only. Their source-file values are publisher-workstation absolute paths. A deterministic suffix audit mapped all 82,094 step-event rows to exactly one archive member (zero ambiguous/missing), but the step rows contain no portable source-line identifiers. File-level lineage is complete; direct source-row/IOC-line matching remains unproven.

The publisher's candidate-window reduction is a candidate-volume proxy, not detector accuracy. Its attack/benign labels are derived from scenario attack intervals; the false-positive helper assumes an independently supplied “pure benign” DataFrame and does not establish one. Unmatched events are unknown, not benign. The publisher's graph includes temporal adjacency, entity, flow-ID and IP-pair edges; it does not provide explicit PR/build/container provenance.

A leakage-aware, scenario-grouped positive-only protocol is recorded in [R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md](research/R1_SYNTHCHAIN_V4_BOUNDED_ABLATION_PROTOCOL.md). No Chain2Wire graph-versus-tabular experiment, valid FPR/specificity estimate or PR/build/container provenance lift is claimed. The v4 corpus can support a bounded runtime-telemetry reconstruction study, but cannot by itself prove the full cross-layer thesis.

### R2 — deterministic verification

**Status: open.** The current ablation reuses two Forge and two package execution groups, with labels derived from runtime evidence also consumed by the verifier. PR #302 merged an intake validator for protocol metadata, grouping and reviewer-separation declarations. It does not authenticate reviewer identity, adjudicate labels or create independent execution groups. Independent blinded human ground truth and a group-level comparative evaluation remain required.

### R3 — ICJ triage

**Status: negative result preserved.** On the repository-disjoint Bastet vulnerability-taxonomy benchmark, TF-IDF outperformed text-only LLM and ICJ. The Judge collapsed toward Access Control and was sensitive to prompt order. The calibrated fail-closed policy abstained on all 166 held-out findings and routed them to human review. Bastet is not a general SOC incident disposition dataset; these results do not support autonomous SOC triage or a claim of reduced analyst workload.

### R4 — test-time adaptation

**Status: no detection lift; safe control plane only.** Frozen and pseudo-label-gated TTA had identical held-out recall/FPR in the reported TQH-C2 experiment. Confidence-only self-training admitted malicious updates in poisoning replay; trusted-feedback quarantine prevented unreviewed commits. TTA remains disabled (`tta_adapted=false`) and disconnected from scoring until a real checkpoint, exact feature-order/normalization contract, compatible transform and independent attack-family efficacy study exist. PR #319 merges the PostgreSQL-backed LIVE TTA control plane with verified JWT/revocation and role/tenant checks, persisted same-scenario drift evidence, ordered feature-snapshot equality, distinct authenticated stager/reviewer subjects, rationale, transactional audit and rollback. This is a safety/control-plane result, not scorer integration or detection efficacy.

### Engineering acceptance and operational scope

PRs #301, #302, #303, #305, #310, #315, #317 and #319 are merged. PR #317's exact-head checks passed 11/11, including the bounded SynthChain acquisition/IOC line audit. PR #319's exact-head checks passed 13/13; PostgreSQL 17.6 passed 25/25, and DEMO/LIVE dual-runtime passed with 9,600 LIVE writes, zero drops/failures/retries, a worker restart during the burst and a 0.0075-second backlog drain. These are PR-head CI lab results, not external production acceptance.

The previous sustained-load run failed at 9,400 accepted writes with 200 dropped iterations. The required 9,500 accepted-write floor and zero-dropped-iteration gate have not been relaxed. Production LIVE remains no-go: single-host CI and same-stack restore do not establish independent off-site backup/key custody, separate-host disaster recovery, multi-host failover, external identity/DNS/certificates, independent penetration testing, authenticated LIVE browser acceptance or operator sign-off.

### Research conclusion

The project has not proven its central hypothesis. The scientifically defensible contribution at this point is a dual-runtime SOC lab platform, an auditable provenance-oriented evidence model, a deterministic verification workflow with its current label-independence limitation, and transparent negative findings for ICJ and TTA efficacy. A future R1 result must compare graph and tabular representations on identical evidence and scenario-group splits; a future R2 result must use independent execution groups and blinded human adjudication. No generalization or production-certification claim should exceed those evidence boundaries.


## Exact-main addendum — 2 January 2027

The current exact-main GraphSAGE workflow [#53190235071](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235071) is in progress after PR #386 restored the downstream checkpoint filename. The primary node-feature-family ablation stage from the previous main run is recorded in artifact [#18421361733](https://github.com/Shrulex/chain2wire-soc/actions/runs/53189280254/artifacts/18421361733). Its matched-feature results do not establish a stable graph advantage. The full cross-layer PR/build/container provenance hypothesis remains untested on an admitted independent cohort.

R1's publisher crosswalk request is prepared but not sent/answered. R2's independent reviewer/custodian handoff is prepared, but no independent execution groups, blinded verdicts or custodian attestation have been returned. The manuscript preserves these as blockers rather than filling the gaps with synthetic labels.

Production LIVE remains NO-GO pending C1–C6 external acceptance. No independent penetration test, operator-owned identity governance, separately administered DR/key custody, external monitoring/IR/SLO ownership, authenticated LIVE browser acceptance or independent operator sign-off is represented by repository CI.


## R3 exact-main replication — 2 January 2027

The exact-main Bastet/ICJ run [#53199098722](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722) completed successfully on `ec02b28eb751a10737966e71e48b36063e408dd2`. Artifact [#18426638122](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098722/artifacts/18426638122) has SHA-256 `8fc273fb64069bd62ad224ff0e45148cead46532b5111da38459f4fd8b61227a`. The available CC BY-NC 4.0 Bastet export has 572 tagged rows versus 849 annotations described in the paper; the evaluated set is 166 single-tag examples across 42 repository groups. A predeclared order-stability/selective-precision gate failed in all four folds and abstained on all 166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000). TF-IDF Macro-F1 was 0.28155 (group-bootstrap CI 0.22906–0.33929); text-only Qwen 0.08953 (0.04841–0.12998). In 20,000 paired repository-group bootstrap resamples, ICJ-minus-TF-IDF Δ was −0.27973 (95% CI −0.33875 to −0.23132); ICJ-minus-Qwen Δ was −0.09078 (−0.13710 to −0.04983). This is a negative vulnerability-taxonomy result, not SOC incident-triage ground truth.

The frozen gate required forward/reverse label-order agreement, at least 10 stable validation predictions per fold, and a 95% Wilson lower precision bound of 0.70. All four folds failed. Selective Macro-F1 is undefined because no predictions were accepted. The raw order-sensitive diagnostic must remain distinct from the final calibrated policy; do not present abstention as improved classifier utility. The available export lacks row-level reviewer identity/status and is not the complete paper-described annotation corpus.
