# Chain2Wire-SOC — Status and acceptance report

**Date:** 24 December 2026  
**Merged main baseline:** `2c3306ff45a23d5cc01751be6aba9859e92fcaa9` (PR #284).  
**Consolidated release candidate:** PR #292, head `da22f4d163d385397b7d45282bd7f6da3cf1e62f` (`release/final-rc-2026-12-24-v2`). All 13 exact-head workflow runs completed successfully: core CI #51578936640, security #51578936457, DEMO/LIVE #51578937027, GNN #51578936445, TTA #51578936487, Bastet #51578936609, verifier #51578936603, HA #51578937045, backup #51578936535, clean-clone #51578936444, TLS #51578936614, OIDC #51578936442 and KEV compatibility #51578936550.  
**Repository:** https://github.com/Shrulex/chain2wire-soc

## Executive assessment

Chain2Wire-SOC has a substantial dual-runtime SOC implementation and repeatable lab/CI acceptance. PR #282's integrated DEMO and LIVE jobs both passed in run #51554282256 before merge. PR #283 merged the temporal GraphSAGE/CESNET calibration work. Mainline CI and security audit passed on main `2c3306ff45a23d5cc01751be6aba9859e92fcaa9` in runs #51567570081 and #51567570096; the current-main Bastet rerun #51567570135 is in progress.

PR #292's exact-head acceptance also measured a 10-minute mixed workload (9,600 writes, 1,928 reads, zero dropped iterations or failed requests, p95 46.99 ms / p99 169.24 ms) with all writes persisted after a worker restart; three-broker HA recovered in 6.39 seconds and drained 900 acknowledged records in 2.24 seconds with no missing or duplicate IDs. These are single-host CI lab measurements.

The project is suitable for a controlled academic/lab demonstration with its documented limits. It is **not production-certified**, and the central cross-layer provenance plus deterministic-verification hypothesis is **not proven**. R2 still requires independent adjudication; R1/R3/R4 have important limitations and adverse findings.

## Research gates

| Gate | Evidence | Conclusion |
|---|---|---|
| R1 — GraphSAGE / benign domain shift | [#51558946660](https://github.com/Shrulex/chain2wire-soc/actions/runs/51558946660), artifact SHA-256 `d5a6050c1e62a3d59d509ae494e7d5edc7143618be9e581cefaa3dbe6e0a7481` | Frozen GraphSAGE CESNET benign FPR 78.8984%; validation-only W44–W46 threshold calibration gave 4.8193% on untouched W47 vs 4.8143% edge logistic. No attack labels; graph is flow-interaction, not cross-layer provenance. R1 partial. |
| R2 — Deterministic verifier ablation | [R2 admission gate](research/R2_GROUND_TRUTH_ADMISSION_GATE.md) | Four rows reuse two Forge and two package executions; runtime-derived labels are circular. Independent human-adjudicated labels and a distinct execution corpus are missing. R2 blocked. |
| R3 — Bastet ICJ | [#51565320648](https://github.com/Shrulex/chain2wire-soc/actions/runs/51565320648), artifact #17760660159, SHA-256 `af0509981ee2b37a3937c4d90ec421b78a98056f36194306d777a9bc6dec4de8` | Four-fold repo-disjoint split, 33 rows/9 repos. Macro-F1: TF-IDF .3624, text-only LLM .1133, ICJ .0370. Judge predicted Access Control 32/33; reverse-order diagnostic .1139 with 18.18% review. Negative result; taxonomy task, not SOC incident triage. |
| R4 — Causal TTA / poisoning | [#51561906477](https://github.com/Shrulex/chain2wire-soc/actions/runs/51561906477), artifact #17758800378 | Causal classifier-alert delay median 234.93 s, p95 955.57 s. Frozen and pseudo-label-gated recall/FPR unchanged at 2.291%/1.338%. Confidence-only gate admitted malicious updates; no TTA lift. |

Full class-wise metrics/confusion matrices and limitations are in the [R3 report](research/R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md); TTA details are in the [R4 report](research/R4_CAUSAL_TTA_AND_POISONING_RESULTS_2026-12-24.md).

## Operational and release gates

- The release candidate adds a ten-minute mixed-workload LIVE benchmark with write bursts, concurrent reads, worker restart and acknowledged-write backlog-drain verification.
- The release candidate adds sustained three-broker Redpanda traffic through single-broker loss, quorum loss and recovery, with measured recovery and acknowledged backlog drain.
- Encrypted PostgreSQL backup/restore, S3-compatible encrypted object publication, SHA-256 validation, age key-custody/rotation guidance and offsite runbook are present. CI/Moto/cross-runner restore does not prove a separately administered offsite failure domain.
- The release candidate adds dataset-manifest structural validation and a clean-clone workflow that records exact commit, git fsck, test output, resolved package inventory and manifest digest.
- The dataset-manifest audit on the clean clone passed structural checks for 27 rows (6 admitted), but does not independently download/re-hash all external archives or establish third-party rights. The public Render surface remains synthetic/read-only; it is not the LIVE data plane.
- The current candidate's CI, security, dual-runtime, GNN, TTA, Bastet, HA, backup/restore, clean-clone and TLS workflows passed on exact PR head `da22f4d163d385397b7d45282bd7f6da3cf1e62f`. After merge, repeat the final-main sweep and record the exact main SHA and run IDs.

## External boundaries

1. **Independent research ground truth:** a qualified human reviewer must adjudicate a distinct execution corpus for R2; no code-generated fixture label can substitute.
2. **Independent cross-domain attack labels:** a public dataset with attack labels and compatible cross-layer provenance semantics is required to estimate R1 attack recall and test the central provenance-vs-tabular claim.
3. **External backup custody:** separately administered destination, offline key custody, retention/delete protection and repeated host-loss restore drills require operator infrastructure/credentials and independent custody.
4. **Production security/identity:** deployment-specific OIDC issuer/audience/JWKS, TLS domain/certificate and secrets custody, plus an independent penetration review require operator/third-party action.
5. **Multi-host resilience:** current Compose/CI tests run on a single hosted runner and cannot establish multi-host or multi-zone fault tolerance.

## Release decision

A research/lab tag may identify the exact reproducible candidate after all self-hostable CI gates pass and all open PRs are closed. Such a tag must retain the adverse R1/R3/R4 results and R2 blocker. It must not be described as production-ready or as proof of the central research hypothesis. Production LIVE remains **NO-GO**.


### Self-hosted TLS addition

The release candidate now includes a loopback-only Caddy TLS reverse proxy, internal development CA export/verification scripts, separate dashboard/API routes, secure response headers, a disposable TLS smoke topology and a runbook. It does not provide a public certificate or production IdP/DNS configuration. The exact-head TLS workflow must pass before merge.
