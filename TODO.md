# Chain2Wire-SOC — Live execution and release tracker

**Tracker baseline:** `197128b2e9f9bff670a29caa44ae54d32d87f34d` (prior main snapshot before PR #296; final merged SHA and 15-workflow matrix are recorded in the v1.0.0-rc.3 GitHub Release).
**Previous baseline reconciled:** prior tracker and release references were reconciled to this exact main snapshot.
**Main evidence snapshot:** `197128b2e9f9bff670a29caa44ae54d32d87f34d`; published prerelease [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2). The current follow-up PR adds a Kubernetes LIVE workload template and schema gate; after merge, its 15-workflow exact-main matrix and new release candidate supersede this baseline.
**Policy:** zero-purchase; open-source tooling; public datasets and reproducible GitHub Actions/local environments only. No paid accounts, payment methods, or synthetic-to-real claims.
**Evidence rule:** a checkbox is complete only when implementation, reproducible execution, artifacts, and exact commit/run evidence exist. A green workflow does not imply that its research or operational claim is proven.

## Current final-main acceptance snapshot — 25 December 2026

- [x] **Exact-main CI matrix:** all 13 required push workflows passed on the baseline SHA `197128b2e9f9bff670a29caa44ae54d32d87f34d`; 30/30 commit check-run records succeeded. Zero open PRs observed.
- [x] **Published release candidate:** [v1.0.0-rc.2](https://github.com/Shrulex/chain2wire-soc/releases/tag/v1.0.0-rc.2). This is an engineering/research lab prerelease, not a production release.
- [x] **Final report/manuscript/presentation/tracker reconciled** to the exact-main snapshot and current experiment outputs. The manuscript remains for supervisor review and is not peer-reviewed/camera-ready.
- [x] **Durable quarantine controller:** SQLite persistence, audit records, separate pending/committed/rejected/rolled-back states, process-restart rehydration, bounded pending queue and authorized rollback are implemented and unit-tested. The live API still needs a production JWT/role/tenant authorization adapter.
- [ ] **R1 direct cross-layer provenance-versus-tabular attack/benign ablation:** flow-edge GNN evidence exists, but not the requested cross-layer provenance graph comparison; CESNET lacks attack labels.
- [ ] **R2 independent verifier ground truth:** only four non-independent mechanism rows exist; independent adjudication and enough distinct execution groups are still absent.
- [ ] **R3 Judge collapse and calibrated review:** PR-candidate run [#51657365655](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365655) applied the predeclared forward/reverse order-stability gate and validation Wilson lower-bound >=0.70 (at least 10 stable rows). All four folds failed calibration, so 166/166 test rows were sent to human review. The raw Judge still selected Access Control 162/166; reverse-order diagnostic macro-F1 .1147 remains below TF-IDF .2815. Operationally fail-closed; underlying class collapse not fixed.
- [ ] **R4 adaptation quarantine:** PR-candidate run [#51657365672](https://github.com/Shrulex/chain2wire-soc/actions/runs/51657365672) verified 9,820 forced-drift attack attempts: confidence-only accepted 100 malicious updates; durable quarantine committed zero unreviewed updates, bounded pending at 256, rejected 5,184 overflow attempts and rollback cleared all candidates. Frozen/quarantined detector recall 2.2912%, FPR 1.3384%, F1 .0421 (no lift). LIVE JWT/role/tenant reviewer endpoint and independent attack-family validation remain open.
- [x] **Self-hostable Compose LIVE, local TLS, Keycloak OIDC test profile, Prometheus/Grafana files, encrypted backup scripts/runbooks:** committed and CI-tested within the stated lab scope.
- [x] **Kubernetes LIVE workload reference and static validation:** PR #296 includes API/worker/dashboard, one-shot migration Job, TLS ingress, NetworkPolicies, PDB/HPA, restricted pods and strict schema/config validation. Candidate run #51724372270 passed Kustomize render, kubeconform, Prometheus config/rules and Grafana JSON. [ ] Live cluster apply and external-service acceptance remain untested.
- [ ] **External production controls:** independently administered off-site bucket/versioning/retention, offline key custody, multi-host broker/DB failover, production DNS/public CA/IdP secrets, browser E2E, independent pentest and operator sign-off.
- [ ] **Research submission acceptance:** external human review/adjudication, independent data rights/labels and paper/supervisor sign-off remain necessary.

### Exact-main workflow matrix

| Gate | Run |
|---|---:|
| Core CI | [#51644718051](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718051) |
| CISA KEV | [#51644718025](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718025) |
| Security audit | [#51644718170](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718170) |
| Dual-runtime DEMO/LIVE | [#51644718096](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718096) |
| GraphSAGE/CESNET | [#51644718020](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718020) |
| TTA | [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016) |
| Bastet ICJ | [#51644718092](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718092) |
| Three-broker HA | [#51644718056](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718056) |
| Encrypted backup/restore | [#51644718042](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718042) |
| Clean clone | [#51644718037](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718037) |
| Local TLS | [#51644718149](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718149) |
| Keycloak OIDC | [#51644718027](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718027) |
| Verifier ablation | [#51644718022](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718022) |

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
- [ ] **R4 — Causal online TTA/drift and poisoning resistance (partially complete; remains open).** Exact-current-main [#51644718016](https://github.com/Shrulex/chain2wire-soc/actions/runs/51644718016), artifact `17792770305`, ZIP SHA-256 `74d907020553c0a69f81a0c58f0ffa6d0ac7554f1fc6ca13f4789026aebc207f`. Three KSWIN seeds: frozen and pseudo-gated detection identical (recall 2.2912%, FPR 1.3384%, F1 .0421); group-bootstrap 95% FPR 1.1592–1.4874%, recall 0–2.8697%. Causal classifier alert delay median 234.93s/p95 955.57s across 12 attack captures. Confidence-only forced-drift accepted 100/9,820 attack updates; trusted-feedback accepted zero. **Remaining:** independent attack-family benchmark, production JWT/role/tenant reviewer adapter, live adaptation service integration and end-to-end alert delivery validation.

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
- [ ] Wire a real JWT/role/tenant reviewer authentication adapter into a deployed LIVE adaptation endpoint; the current wrapper accepts a pre-validated reviewer authorization result and is not itself an identity provider.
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
- [x] R4 SQLite quarantine persistence, restart rehydration, bounded capacity, adversarial pseudo-label replay and authorized rollback tested; no detection lift and no deployed reviewer JWT/role/tenant adapter.
- [x] Kubernetes manifests, Kustomize rendering, strict schema validation, Prometheus configuration/rules and Grafana JSON validated in CI; no live cluster has been provisioned or applied.
- [ ] Exact post-merge-main 15-workflow matrix, zero open PRs and immutable v1.0.0-rc.3 release are still required before calling the lab release complete.
