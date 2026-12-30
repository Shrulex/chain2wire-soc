# Chain2Wire-SOC — execution and release tracker

> **ARCHIVED HISTORICAL TRACKER — 27 December 2026.** This file is retained as an audit trail, not as the active completion checklist. Its RC.3/RC.4 release references and unchecked research/production tasks describe that earlier snapshot and are superseded by the [canonical final project status](docs/FINAL_PROJECT_STATUS_AND_VERDICT.md), [Track B research closeout](docs/research/TRACK_B_RESEARCH_COMPLETION_STATUS_2026-12-30.md), and [Track C production acceptance evidence](docs/live/TRACK_C_PRODUCTION_ACCEPTANCE_EVIDENCE_PACK.md). Do not use this historical file to infer current release or gate state.

**Assessment date:** 27 December 2026.  
**Tracker baseline:** `e536e4b4c4f1ca5b616506f16d21f60b51647164`.  
**Previous baseline reconciled:** `417b6b5f10d4bb021d9d71371b87e001aa024672` (published rc.3 target; historical baseline).  
**Latest merged application/research baseline:** `e536e4b4c4f1ca5b616506f16d21f60b51647164` (PR #324; includes PR #323 and the LIVE concurrency fix).  
**Previous main SHA before PR #323:** `c57a7ab8a2cd94743e02979d71e988cc4480fdd6`.  
**Latest published research/lab prerelease:** [v1.0.0-rc.3](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.3). The v1.0.0-rc.4 exact-main gate is pending; it may publish only after all 15 required workflows pass on the final main SHA and no PRs remain open.  
**PR #321:** superseded by PR #324 and closed without merge. **Final follow-up PR:** #324 (merged after exact-head acceptance; see merge evidence).  
**Canonical status:** [Final project status and verdict](docs/FINAL_PROJECT_STATUS_AND_VERDICT.md).  
**Policy:** zero-purchase, open-source tooling, public datasets and reproducible CI/lab only. A green workflow is not proof of a research hypothesis or production deployment. Never make synthetic-to-real claims.

## PR #323 acceptance evidence

## PR #323 merged — expanded LIVE acceptance passed (27 December 2026)

**Merged main commit:** `4b35f0fb44e15bf63c1e3350287820254217b20d` (squash merge of PR #323; PR head `6ab6e57b45a30a52d2a22abcfbaf345744d8067b`). The PR head passed **14/14 check-runs across 8 workflows** before merge. The expanded LIVE mixed-load acceptance passed on that exact PR head.

- 600.001-second mixed workload; 9,599 accepted telemetry writes; 0 dropped iterations, 0 failed requests and 0 transient retries.
- 1,950 overview reads; 11,549 total HTTP requests; 100% k6 checks passed.
- p95 HTTP latency 20.856 ms; p99 45.149 ms; maximum 139.655 ms.
- Worker restarted during the burst at 300 seconds. All 9,599 acknowledged writes persisted exactly once; measured post-restart backlog drain was 0.0061 seconds.
- The workload used 300 unique short-lived per-VU JWTs and 150-VU ceilings for each of the two k6 scenarios. DEMO integration, LIVE auth/ingestion, S3 backup and restore, encrypted archive restore, PostgreSQL grants/RLS, dashboard/object-store/Kafka isolation, Keycloak OIDC/RBAC, three-broker Redpanda failover, clean-clone reproducibility, deterministic-verifier ablation, CISA KEV compatibility, security audits and CPU contract tests all passed.

**Evidence scope:** ephemeral, single-host GitHub Actions lab run. These figures are not production capacity, external TLS, multi-host HA, off-host disaster recovery, or production SLO certification. The main-branch post-merge 15-workflow release gate is tracked separately on the exact current main SHA; do not infer its completion from PR-head success.

**Research verdict remains unchanged:** SynthChain v4 archive acquisition and integrity are complete, but the dataset remains NOT_ADMITTED and R1 graph-versus-tabular efficacy is not established. R2 still requires independent execution groups and blinded human adjudication. R3 remains a negative ICJ result. R4 TTA showed no detection lift and remains disconnected from live scoring. Production remains NO-GO pending independent security, identity-governance, off-host DR/key-custody, multi-host failover and operator acceptance.

## Current engineering acceptance

- [x] PR #301 public/read-only dashboard Chromium E2E; 4/4 browser tests. Authenticated LIVE browser acceptance remains separate.
- [x] PR #302 R2 reviewer-intake metadata/protocol validator. It does not authenticate reviewers or create independent ground truth.
- [x] PR #303 SynthChain candidate screening; dataset admission remains separate.
- [x] PR #305 Zeek/context boundary outcomes: clock skew, NAT mismatch, reversed direction as non-causal context and duplicate-row ambiguity.
- [x] PR #310 request-boundary and sustained-load acceptance: truncated JSON and oversized request rejected; 9,599 accepted writes persisted once, zero drops/failures, worker restart during burst.
- [x] PR #315 pinned SynthChain v1/v4 acquisition and bounded archive audit.
- [x] PR #317 raw-byte IOC source-line verification merged. Exact PR-head checks 11/11 passed; source-line audit artifact [#17929121158](https://github.com/Shrulex/chain2wire-soc/actions/runs/51991645834/artifacts/17929121158).
- [x] PR #319 authenticated PostgreSQL TTA quarantine bound to persisted same-scenario drift feature snapshots, exact ordered feature contract, separate stager/reviewer and append-only audit merged. Exact PR-head checks 13/13 passed; PostgreSQL 17.6 25/25; DEMO/LIVE dual-runtime passed.
- [ ] Post-merge main validation matrix must pass on the final documentation-reconciled SHA before publishing a new release. PR-head success is not a substitute for this gate.
- [ ] External production acceptance: off-site backup/key custody, separate-host restore and multi-host failover, external IdP/DNS/certificates, independent penetration test, authenticated LIVE browser acceptance, SLO/incident response and operator sign-off.

## Research gates — honest current findings

- [ ] **R1 — PARTIAL.** SynthChain audit verifies 2,919 unique positive IOC file-line references across seven scenarios/22 files: 2,841 text-line references; 78 binary Parquet references explicitly unsupported as text offsets; four blank text lines; 2,152 of 2,837 non-empty lines contain the literal indicator and 685 do not. All 82,094 event-step source-file paths map to archive members, but CSV exports have no raw-line IDs. Dataset remains NOT_ADMITTED. The seven-fold whole-scenario allocation is frozen in `docs/research/SYNTHCHAIN_V4_SCENARIO_SPLIT_MANIFEST.json`; the dataset adapter and graph-versus-tabular experiment remain open. No FPR/specificity without independent benign ground truth.
- [ ] **R2 — OPEN.** Current verifier mechanism rows reuse two Forge and two package executions, with runtime-derived labels. Obtain distinct execution groups and independent blinded human adjudication before effectiveness estimates.
- [ ] **R3 — NEGATIVE RESULT PRESERVED.** Bastet: 166 selected single-tag rows/42 repository groups. TF-IDF macro-F1 0.2815; text-only LLM 0.0895; ICJ abstained 166/166 under the predeclared precision gate. Judge chose Access Control 162/166; reversed-order diagnostic macro-F1 0.1147. 100% referral is not workload reduction. Preserve the negative result; any new policy needs separate validation and independent SOC incident test data.
- [ ] **R4 — SAFETY CONTROL PLANE MERGED; NO DETECTION LIFT.** Frozen and quarantined-without-review TTA both recall 2.2912%, FPR 1.3384%, precision 26.01%, F1 0.0421. PR #319 strengthens JWT/role/tenant controls, persisted evidence binding, exact feature snapshot/order, distinct reviewer, rationale, audit and rollback. Keep TTA opt-in and disconnected from scoring until trained checkpoint, feature/normalization contract and independent efficacy evaluation exist.

## Final engineering evidence — exact PR-head scope

- [x] PR #319 PostgreSQL 17.6 TTA integration: 25/25 tests ([run #51993649144](https://github.com/Shrulex/chain2wire-soc/actions/runs/51993649144)).
- [x] PR #319 dual-runtime: 600-second LIVE workload, 9,600 writes, 0 dropped iterations, 0 failed requests, 0 retries, worker restart during burst, backlog drain ~0.0075s, p95/p99 22.24/76.65 ms ([run #51993649096](https://github.com/Shrulex/chain2wire-soc/actions/runs/51993649096)). Single-host CI only, not production SLO/HA.
- [x] PR #319 core CI, clean clone, dependency/security, OIDC/RBAC, Chromium E2E, verifier, CISA KEV and held-out TTA checks passed on its exact head.
- [x] PR #317 exact-head acquisition/source-line checks, clean-clone, security and DEMO/LIVE checks passed.
- [ ] The final merged-main SHA still requires its own full required-workflow matrix after the last documentation changes.

## Final verdict

**NOT 100% COMPLETE.** Do not mark project 100% complete while R1/R2 research evidence or production acceptance remains open. P0 engineering PRs #317 and #319 are reviewed and merged; exact PR-head checks passed. R1 and R2 remain research blockers. R3 is a documented negative result. R4 improves update safety but has no detection lift. Production LIVE remains NO-GO until external operational and independent security gates pass. The latest published release is still rc.3; do not call rc.4 released until the final exact-main release gate completes.

---

## Historical execution log — older snapshots below are superseded by the current acceptance snapshot above

## Priority 1 — Integrated validation

- [x] **P1.1 — Earlier LIVE/DEMO integration run inspected.** [Run #51539457940](https://github.com/Shrulex/chain2wire-soc/actions/runs/51539457940), head `75cdf3f5f87f20b4eba73f35ff88cfc4dc460865`: both jobs succeeded. LIVE passed JWT ingestion, durable worker persistence, S3 backup/delete-marker restore, encrypted bucket snapshot/additive restore, runtime grants/RLS, dashboard/S3/Kafka isolation and controlled load checks. DEMO passed interactive worker pipeline, loopback ports, S3/Kafka isolation, runtime grants/RLS and teardown.
- [x] **P1.2 — Re-run integrated validation on merged main.** [Run #51541817734](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817734), head `8d057505e8d93f283440e1171abca78820c9303e`: DEMO and LIVE jobs both passed.
- [x] **P1.3 — Merged-main validation sweep.** PR #280 merge commit `8d057505e8d93f283440e1171abca78820c9303e` triggered 19 workflows; all 19 completed successfully: [CI #51541817682](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817682), [dual-runtime #51541817734](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817734), [security #51541817790](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817790), [OIDC #51541817784](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817784), [HA #51541817768](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817768), [GNN #51541817719](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817719), [TTA #51541817786](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817786), [ICJ #51541817767](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817767), [verifier #51541817841](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817841), and supporting public-data/compatibility workflows. All green means reproducible CI acceptance, not all scientific/production gates complete.
- [x] **P1.4 — Full dependency/security audit on PR #292 exact head.** [Run #51578936457](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936457), head `da22f4d163d385397b7d45282bd7f6da3cf1e62f`: Python dependency, secret/IaC configuration and dashboard dependency audit jobs all passed. Candidate core CI [#51578936640](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936640) also passed. Prior detailed Gitleaks/Trivy/Bandit/npm/SBOM evidence remains in #51512537090; final-main push rerun is still required after PR #292 merge.


- [x] **P1.5 — PR #282 dual-runtime gate closed and merged.** [Run #51554282256](https://github.com/Shrulex/chain2wire-soc/actions/runs/51554282256): DEMO and LIVE jobs both passed on PR head `5aec87c578c9c075545a1b6753ba5e41dd96e0f8`; PR #282 merged as `477cc0478c9fcc30a187b4f3b3a3e9470375a3dc`. PR #283 then merged R1 temporal calibration as current main `319c11758ec781ccc3a15f850c2b360be645c96d`. The final main SHA still requires its own full dual-runtime/security/CI sweep after all remaining PRs.

- [x] **P1.6 — PR #284 R3 implementation merged.** The exact-current-main four-fold R3 rerun [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092) scored 166 selected single-tag rows across 42 repository groups; artifact `17793555548`, ZIP SHA-256 `edf3321fe7367a1772f2132b0344f2dcee9a03da9d9daab1e69efb9d5f64d8f0`. ICJ macro-F1 .0566 (95% group-bootstrap CI .0313–.0845), text-only .0895, TF-IDF .2897; Judge Access Control 158/166. R3 remains partial: class collapse persists and abstention is not calibrated.

## Priority 2 — Central research thesis (R1–R4)

- [ ] **R1 — GraphSAGE/provenance generalization and feature-value ablation (partially complete; remains open).** Exact-current-main [#51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020), artifact `17792566431`, ZIP SHA-256 `7d7718cd89d882107c93964ca4b14fa4a37c22ce03966c96c365c7d9f3eb59a6`. Calibrate on CESNET W44–W46, test untouched W47. Frozen GraphSAGE FPR 78.8984%; calibrated GraphSAGE W47 FPR 4.8193%, versus 4.8143% edge logistic. CESNET has no attack labels and the flow-interaction graph is not cross-layer provenance. **Remaining:** independent labelled cross-domain attack cohort, attack recall/precision, direct cross-layer provenance-vs-tabular ablation.
- [ ] **R2 — Deterministic verifier ablation with independent groups and non-circular labels (external ground-truth gate; remains open).** Exact-current-main run [#51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022), artifact `17792008446`, ZIP SHA-256 `34a2ececfad41704607cc22a69ce2f7b843fd6a6ca04ff1b43a3de77330dd7dc`. The four rows reuse two Forge and two package executions; raw runtime-derived labels still share the verifier evidence path, so group-bootstrap intervals would be pseudo-replication. See [R2 ground-truth admission gate](docs/research/R2_GROUND_TRUTH_ADMISSION_GATE.md). Requires a genuinely distinct execution corpus and independent human-adjudicated labels before grouped uncertainty or a non-circular effectiveness claim.
- [ ] **R3 — ICJ real-data triage and review analysis (partially complete; remains open).** Exact-current-main four-fold `StratifiedGroupKFold` out-of-fold run [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092), artifact `17793555548`, ZIP SHA-256 `edf3321fe7367a1772f2132b0344f2dcee9a03da9d9daab1e69efb9d5f64d8f0`: 166 selected rows/42 repository groups, every row tested once. TF-IDF macro-F1 .2897 (95% group-bootstrap CI .2195–.3552), text-only .0895 (.0484–.1300), ICJ .0566 (.0313–.0845). Judge predicted Access Control 158/166 (95.18%); raw abstention 4.22% is not calibrated. Reversed-label-order diagnostic on identical inputs: macro-F1 .1049, review 21.08%, still below TF-IDF and diagnostic only. Full per-class P/R/F1 and four confusion matrices are in [R3 results](docs/research/R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md). **Remaining:** inspect the validation-calibrated stability gate result; independently adjudicated larger corpus with full annotation provenance; SOC incident labels rather than DeFi taxonomy. Keep the negative result.
- [ ] **R4 — Causal online TTA/drift and poisoning resistance (partially complete; remains open).** Exact-current-main [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016), artifact `17792770305`, ZIP SHA-256 `74d907020553c0a69f81a0c58f0ffa6d0ac7554f1fc6ca13f4789026aebc207f`. Three KSWIN seeds: frozen and pseudo-gated detection identical (recall 2.2912%, FPR 1.3384%, F1 .0421); group-bootstrap 95% FPR 1.1592–1.4874%, recall 0–2.8697%. Causal classifier alert delay median 234.93s/p95 955.57s across 12 attack captures. Confidence-only forced-drift accepted 100/9,820 attack updates; trusted-feedback accepted zero. **Remaining:** independent attack-family benchmark, trained checkpoint and exact feature/normalization contract, scorer integration and end-to-end alert-delivery efficacy. PR #319 has merged the PostgreSQL LIVE JWT/role/tenant reviewer control plane; this does not itself prove distinct humans unless the configured IdP guarantees one subject per person.

## Priority 3 — Operational readiness (zero-purchase scope)

- [x] **P3.1 — Sustained mixed-workload load/backpressure/recovery (single-host lab scope).** PR #292 exact-head dual-runtime [#51578937027](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578937027): 600.02 seconds, 9,600 writes, 1,928 overview reads, 11,528 HTTP requests, 19.21 req/s, zero dropped iterations, zero failed requests, 100% checks, p95 46.99 ms, p99 169.24 ms. Worker restarted at 300 seconds during burst; all 9,600 accepted writes persisted and worker backlog drain wait was 0.0083 seconds. One-host synthetic CI; not production capacity/SLO.
- [x] **P3.2 — Three-broker HA under sustained traffic (single-host lab scope).** PR #292 exact-head [#51578937045](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578937045): 300 records at 10 msg/s in each of healthy, one-broker-down and post-recovery phases; 900/900 acknowledged records recovered, zero missing/duplicate IDs, broker recovery 6.389 s and backlog drain 2.241 s. Quorum-loss timeout probe is reported separately as ambiguous. Three brokers share one Docker host; not multi-host/multi-AZ HA.
- [x] **P3.3 — Self-hostable backup/DR scripts, key custody and runbooks (CI scope).** PR #292 exact-head [#51578936535](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936535): encrypted PostgreSQL backup and cross-runner restore jobs passed. age key custody/rotation, offsite publication and restore runbooks are committed. **External boundary remains:** independently administered destination account/host, offline key custody, retention/Object Lock and repeated host-loss restore drills with measured RPO/RTO require operator infrastructure and human custody actions; Moto/GitHub artifacts are not durable offsite.
- [x] **P3.4 — OIDC lifecycle/RBAC integration tests.** [Current-head Keycloak OIDC run #51541817784](https://github.com/Shrulex/chain2wire-soc/actions/runs/51541817784) passed; PR #270 merged. Optional local Keycloak profile and lifecycle tests cover identity, role claims, JWKS and fail-closed behaviour.
- [x] **P3.5 — Self-hosted TLS/deployment configuration (local loopback scope).** PR #292 exact-head [#51578936614](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936614) passed local Caddy config, internal development CA, HTTPS route, upstream and security-header checks. **External boundary:** production DNS/public or enterprise CA, deployment OIDC issuer/audience/JWKS, production secret custody and alert-delivery sign-off require operator infrastructure/credentials.
- [x] **P3.6 — Automated security audit.** PR #292 exact-head [#51578936457](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936457) passed all three jobs: Python dependency audit, secret/IaC configuration audit and dashboard dependency audit.
- [ ] **P3.7 — Independent security and production sign-off.** No paid services. **External boundary:** third-party penetration certification, externally administered backup account and production operator acceptance cannot be claimed from CI.

## Priority 4 — Final release and submission

- [x] **P4.1 — Documentation reconciliation (candidate complete).** Report, manuscript, presentation, tracker, dataset manifest, architecture diagrams, key custody and benchmark protocol preserve negative findings and external boundaries. PR #295 documentation reconciliation is merged. The current follow-up branch adds Kubernetes deployment files and validation; merge SHA and the new exact-main matrix must be taken from the subsequent release body.
- [x] **P4.2 — Dataset manifest structural/source/license/hash/label audit.** PR #292 clean-clone run [#51578936444](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936444), artifact `17765730997` (ZIP SHA-256 `4248db9899065320706e28ebb4adeb3e36d6472809ab4e3593c688d48d9b6a46`): manifest audit passed 27 table rows and 6 admitted rows; each admitted row has declared source/licence/hash/evidence fields. It explicitly does not download/re-hash external archives or independently establish third-party rights; source-owner licence terms remain subject to their authoritative records.
- [x] **P4.3 — Architecture/data-flow diagrams.** `docs/architecture/CHAIN2WIRE_DATA_FLOW.md` contains logical event/evidence flow, DEMO/LIVE trust boundaries, evidence/triage lifecycle, backup/recovery flow and leakage-safe model-evaluation path. The diagrams explicitly distinguish contextual association from causal provenance and CI backup emulation from durable offsite recovery.
- [x] **P4.4 — Clean-clone reproducibility baseline.** Exact-current-main clean-clone [#51644718037](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718037) passed on `197128b2e9f9bff670a29caa44ae54d32d87f34d`; inspect artifact `17791079485` for suite output. The manifest audit remains structural and does not independently download/re-hash all external archives.
- [x] **P4.5 — Final-year report, paper and presentation.** Report, manuscript, presentation, tracker and R3 supplement now record the final-main 166-row/42-repository R3 out-of-fold metrics, class-wise precision/recall/F1, confusion matrices, group-bootstrap intervals, dataset CSV SHA-256 and exact workflow/artifact references. They preserve negative findings and do not claim the central hypothesis or production readiness. Scholarly/author review and the open independent research gates remain required.
- [x] **P4.6 — Final acceptance and research/lab release candidate.** Exact-main matrix passed on `197128b2e9f9bff670a29caa44ae54d32d87f34d`; zero open PRs were observed; immutable tag and published prerelease [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2) exist. PR #296 fixes release-note SHA rendering, advances to rc.3 and adds the 15th optional-GNN gate; merge and exact-main CI are pending. Research and production gates remain open.

## Evidence ledger — PR #292 exact candidate head (`da22f4d163d385397b7d45282bd7f6da3cf1e62f`)

| Gate | Run | Head | Result |
|---|---:|---|---|
| Core CI | [#51578936640](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936640) | candidate | Passed; clean-clone full suite 940 passed/15 skipped/1 warning |
| Dual-runtime DEMO + LIVE + 10-minute mixed load | [#51578937027](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578937027) | candidate | Both passed; 9,600 writes, 1,928 reads, zero drops/failures; p95 46.99 ms/p99 169.24 ms; all writes drained |
| Security audit | [#51578936457](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936457) | candidate | All 3 jobs passed |
| OIDC lifecycle | [#51578936442](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936442) | candidate | Passed |
| Redpanda HA | [#51578937045](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578937045) | candidate | Passed; 6.389 s recovery, 2.241 s drain, 900/900 acknowledged, no duplicate/missing IDs |
| GNN / CESNET benign calibration | [#51578936445](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936445) | candidate | Passed execution; calibrated benign FPR 4.8193%; attack recall not estimable; provenance ablation open |
| TTA / causal replay | [#51578936487](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936487) | candidate | Passed execution; no detection lift; 8 malicious pseudo-updates in ordinary seeds and 100/9,820 forced replay |
| Bastet ICJ | [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092) | exact current main | Passed execution; 166 rows/42 repo groups; ICJ macro-F1 .0566; Judge Access Control 158/166 |
| Verifier ablation | [#51578936603](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936603) | candidate | Passed mechanism execution; independent-group ground truth still missing |
| Encrypted backup/restore | [#51578936535](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936535) | candidate | Both jobs passed; not operator-owned offsite durability |
| Clean-clone + manifest audit | [#51578936444](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936444) | candidate | Passed 940/15/1; 27 manifest rows, 6 admitted; metadata-only audit |
| Local TLS reverse proxy | [#51578936614](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936614) | candidate | Passed local internal-CA HTTPS and header checks |
| CISA KEV compatibility | [#51578936550](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936550) | candidate | Passed |

**Release status:** PR #292 exact-head engineering, operations and reproducibility workflows are green. R1 direct cross-layer provenance/attack-label evidence, R2 independent human-adjudicated ground truth, R3 broader independently adjudicated source corpus, and R4 independent attack-family/online rollback evidence remain open. Production LIVE remains NO-GO. Do not mark project 100% complete; tag only a clearly labelled research/lab candidate if the exact-main release gate passes.


## Additional hardening — PR #293

- [x] Added `services/wire_ml/tta_quarantine.py`: candidate observations remain quarantined and cannot mutate the adaptation baseline; commit requires caller-validated reviewer authorization and explicit benign confirmation; rejection, duplicate/capacity handling, rollback and an audit trail are implemented.
- [x] Added unit tests for quarantine, unauthorized approval, negative review, commit, rollback, duplicate candidates and capacity exhaustion.
- [x] PR #293 merged as `fdbd027ed55fbe14de8db05d45285803d3c5b5b4`. PR-head core #51623071362, security #51623071408, optional GNN #51623071353 and clean-clone #51623071434 passed on `3f53c3467d851f25aee9c5333b1bc7bf05801f20`.
- [x] Implement durable SQLite quarantine, process-restart rehydration, authenticated-review contract, fail-closed candidate staging, and authorized rollback; integrate it into the TQH-C2 experiment and test restart/rollback/poisoning paths.
- [x] PR #319 — wire the PostgreSQL LIVE TTA control-plane endpoint to verified JWT/revocation, role/scope and tenant checks; require persisted same-scenario evidence, ordered feature-snapshot equality, distinct authenticated stager/reviewer subjects, rationale and transactional audit/rollback. This closes the application adapter implementation gate, not independent human attestation, scorer integration or efficacy.
- [x] PR #293 merge commit `fdbd027ed55fbe14de8db05d45285803d3c5b5b4` received push-triggered core CI #51623354560, security #51623354680, optional GNN #51623354482 and clean-clone #51623354515; all four completed successfully. PR #295 doc merge and exact-main 13-workflow matrix are complete; current follow-up PR adds the Kubernetes manifest schema gate.

## Release/production blockers remain explicit

- R1: independent attack-labelled cohort and direct cross-layer provenance-versus-tabular ablation unavailable.
- R2: independent reviewer-adjudicated labels and distinct runtime execution groups unavailable.
- R3: available Bastet corpus is small and Judge collapse persists; ICJ underperforms TF-IDF.
- R4: prior TTA replay shows no lift and pseudo-label poisoning; new quarantine primitive still needs deployment integration and independent attack-family validation.
- Production: actual separately administered offsite storage, offline key custody, multi-host broker/DB recovery, public/enterprise identity and certificate configuration, independent penetration review and operator sign-off require external resources/actions.


## Priority 4 — Final release and submission

- [ ] **P4.6 — Final acceptance and release tag.** Do not merge or tag until the current PR head has a complete green required-workflow matrix, the post-merge `main` SHA has the full exact-main matrix, the tracker and report identify that exact SHA, and no open pull requests or failed required workflows remain. This remains an engineering/lab release candidate; external research and production acceptance are separate.

- [x] **P4.7 — IEEE paper-by-paper traceability matrix (documentation authored; merge/CI pending).** `research/literature/IEEE_PAPER_TRACEABILITY_MATRIX.md` maps 21 IEEE papers to methods/assumptions, limitations, repository paths, audited code snapshot `197128b2e9f9bff670a29caa44ae54d32d87f34d`, related experiment artifacts where available, and explicit deviations. The matrix does not claim paper reproduction. Bibliographic metadata, publisher versions and third-party rights still require final human verification before submission.


## PR #296 evidence refresh — candidate branch

- [x] R1 scoped GraphSAGE/CESNET rerun and exact archive hashes recorded; direct cross-layer provenance ablation remains open.
- [x] R2 four-row verifier mechanism rerun reproduced; independent execution groups and non-circular adjudicated labels remain open.
- [x] R3 full 166-row four-fold evaluation includes class-wise metrics and confusion matrices; calibrated order-stability gate sends all rows to human review because validation precision is insufficient. The model collapse remains an effectiveness failure.
- [x] R4 SQLite quarantine persistence, restart rehydration, bounded capacity, adversarial pseudo-label replay and authorized rollback tested; no detection lift; PR #319 subsequently merged the PostgreSQL LIVE JWT/role/tenant control plane. The trained scorer and efficacy gate remain open.
- [x] Kubernetes manifests, Kustomize rendering, strict schema validation, Prometheus configuration/rules and Grafana JSON validated in CI; no live cluster has been provisioned or applied.
- [ ] Exact post-merge-main required-workflow matrix on the final documentation-reconciled SHA and immutable release-target verification remain required before publishing a new lab release. PR #323 is merged at `4b35f0fb44e15bf63c1e3350287820254217b20d`; its exact PR-head checks passed 14/14. The expanded LIVE benchmark is recorded above. The exact-main release gate remains separate.

<!-- rc.4-final-sweep: final exact-main evidence validation marker -->
