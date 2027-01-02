# Chain2Wire-SOC — final project status and verdict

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



## Current evidence snapshot — 2 January 2027

## A. Repository engineering and release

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


**Release:** RC.7 remains the latest release and points to `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, not current main. Its annotated tag is unsigned (GitHub verification `false`) and GitHub reports `immutable=false`. RC.8 was not published. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed the mandatory workflow gate and found all 17 exact-main push runs successful, but returned **WAITING** because PR #388 remained open; publication was skipped. The release script also requires all 15 named mandatory workflows successful, all exact-main push workflows complete without failure, and zero open PRs.

**Research:** R1 is NOT_ADMITTED pending the publisher crosswalk and independent source review. R2 is NOT_EVALUATED pending independent execution groups, two blinded reviewers, third-party adjudication and custodian attestation. R3 remains negative (TF-IDF ahead of text-only LLM and ICJ; Judge coverage 0% and human review 100% in the prior frozen evaluation); the exact-main Bastet run #53199098722 completed successfully: calibrated ICJ abstained on 166/166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000), versus TF-IDF Macro-F1 0.28155 and text-only Qwen 0.08953. This is a vulnerability-taxonomy benchmark, not SOC incident-triage ground truth. R4 remains negative; exact-main TTA run #53199098633 passed and its downloaded artifact ZIP SHA-256 verified as 61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae. M6 synthetic run #53199098719 passed; its ZIP and embedded manifest/results hashes were verified, but they remain repository-authored synthetic mechanism evidence. GraphSAGE run #53199098856 completed successfully; its artifact and all 15 checkpoint hashes were verified. Matched-feature and ablation results are seed-sensitive and establish no stable graph advantage.

**Production:** LIVE remains **NO-GO**. C1, C2, C3, C5 and C6 are BLOCKED_EXTERNAL; C4 is PARTIAL/BLOCKED_EXTERNAL. None is closed by local CI, templates, a public synthetic demo or an automated check.

## B. Research and academic validation

- R1/R2 remain externally blocked and are not admitted/evaluated.
- R3 and R4 negative results remain in the manuscript; no ICJ superiority or TTA improvement claim is supported.
- GraphSAGE exact-main run [#53199098856](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098856) completed; all 15 checkpoint hashes match the report manifest. Matched baselines and feature-family ablations remain seed-sensitive, with no stable graph advantage.
- M5/M6 are deterministic synthetic mechanism tests, not independent real-world accuracy/FPR evidence.
- The central cross-layer provenance hypothesis has **not been demonstrated**.

## C. Production acceptance

**NO-GO.** C1 independent security assessment — BLOCKED; C2 identity/infrastructure governance — BLOCKED; C3 separately administered DR/key custody and measured RPO/RTO — BLOCKED; C4 monitoring/alert delivery/SLO/on-call — PARTIAL/BLOCKED; C5 authenticated LIVE browser acceptance — BLOCKED; C6 independent operator sign-off — BLOCKED.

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


**Release:** RC.7 remains the latest release and points to `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, not current main. Its annotated tag is unsigned (GitHub verification `false`) and GitHub reports `immutable=false`. RC.8 was not published. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed the mandatory workflow gate and found all 17 exact-main push runs successful, but returned **WAITING** because PR #388 remained open; publication was skipped. The release script also requires all 15 named mandatory workflows successful, all exact-main push workflows complete without failure, and zero open PRs.

**Research:** R1 is NOT_ADMITTED pending the publisher crosswalk and independent source review. R2 is NOT_EVALUATED pending independent execution groups, two blinded reviewers, third-party adjudication and custodian attestation. R3 remains negative (TF-IDF ahead of text-only LLM and ICJ; Judge coverage 0% and human review 100% in the prior frozen evaluation); the exact-main Bastet run #53199098722 completed successfully: calibrated ICJ abstained on 166/166 held-out examples (0% coverage, 100% human review, all-example Macro-F1 0.000), versus TF-IDF Macro-F1 0.28155 and text-only Qwen 0.08953. This is a vulnerability-taxonomy benchmark, not SOC incident-triage ground truth. R4 remains negative; exact-main TTA run #53199098633 passed and its downloaded artifact ZIP SHA-256 verified as 61214f27774297dce86fbdac3762b41617ef1a06373362ac8e96b7fa03fd5fae. M6 synthetic run #53199098719 passed; its ZIP and embedded manifest/results hashes were verified, but they remain repository-authored synthetic mechanism evidence. GraphSAGE run #53199098856 completed successfully and all 15 checkpoint hashes were verified; matched-feature comparisons remain seed-sensitive and show no stable graph advantage.

**Production:** LIVE remains **NO-GO**. C1, C2, C3, C5 and C6 are BLOCKED_EXTERNAL; C4 is PARTIAL/BLOCKED_EXTERNAL. None is closed by local CI, templates, a public synthetic demo or an automated check.

## Previous evidence snapshot — 31 December 2026, 04:02 UTC (superseded)

**Main SHA at this evidence snapshot:** `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`.
**Latest published prerelease:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7). Its annotated tag object `93ce571d352bfba5ab1efea069d11b327679f56d` targets `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. The tag target remains unchanged; the GitHub release API reports `immutable=false` and the annotated tag is unsigned (`verified=false`). The release-tag script refuses to move an existing tag to a different target, but GitHub-enforced immutable release protection is not enabled.
**Exact-main validation:** 15/15 mandatory workflows succeeded on exact main SHA `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`. All 15 workflows completed successfully on this SHA; this is CI evidence, not production acceptance.

| Workflow | Exact-main run | Final conclusion |
|---|---:|---|
| Chain2Wire-SOC CI | [#52828356764](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356764) | success |
| Live CISA KEV feed compatibility | [#52828356886](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356886) | success |
| Chain2Wire-SOC Dependency Security Audit | [#52828356810](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356810) | success |
| Dual-runtime Compose integration | [#52828357108](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828357108) | success |
| TQH-C2 held-out flow interaction GraphSAGE evaluation | [#52828356828](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356828) | success |
| TQH-C2 held-out encrypted-flow TTA evaluation | [#52828356775](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775) | success |
| Bastet real-data text-only vs ICJ triage evaluation | [#52828356720](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356720) | success |
| Three-broker Redpanda HA and failover acceptance | [#52828356820](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356820) | success |
| Off-host encrypted PostgreSQL backup and cross-runner restore | [#52828356736](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356736) | success |
| Clean-clone release reproducibility | [#52828356903](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356903) | success |
| Local LIVE TLS reverse-proxy acceptance | [#52828356928](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356928) | success |
| Keycloak OIDC identity lifecycle and RBAC integration | [#52828357003](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828357003) | success |
| Deterministic verification provenance ablation | [#52828357005](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828357005) | success |
| Kubernetes LIVE manifest validation | [#52828356781](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356781) | success |
| Chain2Wire-SOC optional GNN model tests | [#52828356693](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356693) | success |

### Research findings and limits

- **R1 — PARTIAL; dataset NOT_ADMITTED.** Latest paired-policy audit [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182) finds 2,623 conservative unique candidates (2,619 Zeek plus four Azure process) and 28,910 UTC-normalized candidates with 5,144 ambiguous rows. All conservative candidates are shared; UTC adds 26,287 Suricata EVE candidates. UTC-only links remain sensitivity-only pending publisher timestamp-semantics confirmation and independent review. The review packet contains 100 candidate, 100 ambiguous and 100 unresolved tasks per reviewer in separate 300-row files; independent reviewer decisions and publisher/custodian attestation remain missing. The paired graph/tabular experiment has not run. No event-level FPR, specificity, precision or detection lift is claimed. See [R1 timestamp-policy comparison and review handoff](research/R1_TIMESTAMP_SEMANTICS_SENSITIVITY_2026-12-30.md).
- **R2 — BLOCKED_EXTERNAL / NOT_EVALUATED.** The four-case verifier corpus reuses two Forge and two package executions, with runtime-derived labels. It is a mechanism test, not independent ground truth. The scorer now uses a class-stratified paired group bootstrap and fails closed below 10 independent test groups per class; 20+ per class and a prospective power analysis are the confirmatory target. Separate reviewer templates and public-corpus screening are complete. Independent execution groups, non-circular label evidence, blinded reviewer submissions, adjudication and custodian attestation remain outstanding.
- **R3 — NEGATIVE_RESULT_VERIFIED.** On 166 findings / 42 repository groups, TF-IDF Macro-F1 0.2815467 (group-bootstrap 95% CI 0.2290640–0.3392886), text-only Qwen 0.0895319 (0.0484094–0.1299752), calibrated ICJ 0.0000000 (0–0), 0% coverage and 100% human review. The exact-main Bastet run [#52828356720](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356720) retained the same ordering. Paired 20,000-replicate repository-group bootstrap: ICJ−TF-IDF delta −0.2797343 (95% CI −0.3387454 to −0.2313217); ICJ−Qwen delta −0.0907843 (−0.1370974 to −0.04982799). No resample favored ICJ.
- **R4 — NEGATIVE_RESULT_VERIFIED.** Exact-main TTA run [#52828356775](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356775) found no detection lift. Forced-drift confidence-only self-training accepted 100 malicious updates; durable quarantine staged 256, committed zero and cleared all pending candidates after authorized rollback; trusted-feedback accepted zero. TTA remains disabled from scorer use. See [R4 revalidation](research/R4_TTA_REVALIDATION_2026-12-30.md).
- **Graph transfer:** GraphSAGE has not demonstrated a general advantage over the edge-logistic baseline on the evaluated benign drift cohort.

**Production LIVE remains NO-GO.** Independent security assessment, external identity/infrastructure governance, separate-host/multi-zone disaster recovery and key custody, authenticated LIVE browser acceptance, monitoring/SLO ownership, incident response and independent operator sign-off remain external gates.

**Completion verdict:** repository-side Track B protocols, code, statistical analysis, lineage audit, reviewer handoff files, dataset screening and paper/report/presentation updates are complete or submitted for exact-head CI. Scientific Track B is not fully complete because R1/R2 independent external evidence is absent. The central cross-layer provenance hypothesis is not established. RC.7 is a lab/research prerelease, not production certification.

---

## Current evidence snapshot — 31 December 2026, 05:10 UTC

**Main SHA:** `629016eeb27cebeddae4916008fe7c790fa48839` (PR #377 merge). All 15 push-triggered workflows were queued on this exact SHA at this documentation snapshot; see the run list in README and the machine-readable ledger. No exact-main success conclusion is asserted yet.

**Release:** RC.7 still targets `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. GitHub reports `immutable=false`, and the tag is unsigned. No new release has been published.

**Merged PRs:** #375 and #377. The matched-feature study is included in [TQH-C2 report](research/TQH_C2_MATCHED_FEATURE_BASELINES_2026-12-31.md).

**R1/R2:** still NOT_ADMITTED / BLOCKED_EXTERNAL; source-line crosswalk, independent execution groups, blinded decisions and custodian attestation remain unavailable.

**R3/R4:** negative results preserved. ICJ coverage remains zero with 100% human review. TTA remains no-lift and disabled in LIVE scoring.

**Track C:** C1, C2, C3, C5 and C6 blocked externally; C4 partial. See [external acceptance index](live/TRACK_C_EXTERNAL_HANDOFF_INDEX.md), [security assessor handoff](live/SECURITY_ASSESSMENT_HANDOFF.md) and [monitoring/incident-response runbook](live/INCIDENT_RESPONSE_AND_MONITORING_RUNBOOK.md).

**Production LIVE: NO-GO.** No independent assessor, operator-controlled identity/infrastructure, separate off-site recovery/key custodian, production monitoring receiver/SLO, authenticated LIVE environment or independent operator sign-off has been provided.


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


## RC.7 audit baseline — historical, superseded for current research status

The following fields preserve the exact release-gate snapshot bound to the existing RC.7 tag target. They are retained to keep the machine-readable audit ledger and historical release evidence consistent; they are **not** the current main SHA or the latest R1 sensitivity result.

**Audited main SHA:** `9cb2db493f14fdb93ff1a53d33a380693114c9b9`  
**Repository visibility:** public  
**Latest release:** [v1.0.0-rc.7](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.7)  
**15/15 workflows successful, 0 failed, 0 in progress** on the exact RC.7 tag target SHA.

Historical research labels at that snapshot:
- R1 — adapter verified; paired experiment BLOCKED_EXTERNAL.
- R2 — BLOCKED_EXTERNAL.
- R3 — NEGATIVE_RESULT_VERIFIED.
- R4 — NEGATIVE_RESULT_VERIFIED.
- Production LIVE remains **NO-GO**.
- `tta_adapted=false`.
- IOC audit: 2,152 IOC_POSITIVE, 685 non-literal UNKNOWN, 4 blank UNKNOWN and 78 Parquet UNKNOWN.
- No event-level detector metric, FPR or lift is claimed.

The current Track B findings above supersede this older R1 summary with the strict 2,619-candidate result and the separately reported timestamp-policy sensitivity analysis. Neither audit admits R1, and R2 remains blocked by missing independent execution groups and adjudication.
