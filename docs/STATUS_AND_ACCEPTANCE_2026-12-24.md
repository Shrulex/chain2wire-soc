# Chain2Wire-SOC — Status and acceptance report

**Date:** 24 December 2026  
**Merged main baseline:** `319c11758ec781ccc3a15f850c2b360be645c96d` (PR #283).  
**Current release-candidate PR:** [#290](https://github.com/Shrulex/chain2wire-soc/pull/290), candidate commit `a89044e8b659eb7f2a9750141323398cdf8f4ca5` at the time this report was authored. Its workflows are still being evaluated; update this report after the exact candidate-head run set completes.  
**Repository:** https://github.com/Shrulex/chain2wire-soc

## Executive assessment

Chain2Wire-SOC has a substantial dual-runtime SOC implementation and repeatable lab/CI acceptance. PR #282's integrated DEMO and LIVE jobs both passed in run #51554282256 before merge. PR #283 merged the temporal GraphSAGE/CESNET calibration work. Mainline CI, security audit and R1 evaluation passed on main `319c11758ec781ccc3a15f850c2b360be645c96d` in runs #51563850083, #51563850145 and #51563850050.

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

- PR #290 adds a ten-minute mixed-workload LIVE benchmark with write bursts, concurrent reads, worker restart and acknowledged-write backlog-drain verification.
- PR #290 adds sustained three-broker Redpanda traffic through single-broker loss, quorum loss and recovery, with measured recovery and acknowledged backlog drain.
- Encrypted PostgreSQL backup/restore, S3-compatible encrypted object publication, SHA-256 validation, age key-custody/rotation guidance and offsite runbook are present. CI/Moto/cross-runner restore does not prove a separately administered offsite failure domain.
- PR #290 adds dataset-manifest structural validation and a clean-clone workflow that records exact commit, git fsck, test output, resolved package inventory and manifest digest.
- The public Render surface remains synthetic/read-only; it is not the LIVE data plane.
- The current candidate's CI, security, dual-runtime, GNN, TTA, Bastet, HA, backup/restore and clean-clone workflows must all pass on the exact same head before merge. After merge, repeat the final-main sweep and record the exact main SHA and run IDs.

## External boundaries

1. **Independent research ground truth:** a qualified human reviewer must adjudicate a distinct execution corpus for R2; no code-generated fixture label can substitute.
2. **Independent cross-domain attack labels:** a public dataset with attack labels and compatible cross-layer provenance semantics is required to estimate R1 attack recall and test the central provenance-vs-tabular claim.
3. **External backup custody:** separately administered destination, offline key custody, retention/delete protection and repeated host-loss restore drills require operator infrastructure/credentials and independent custody.
4. **Production security/identity:** deployment-specific OIDC issuer/audience/JWKS, TLS domain/certificate and secrets custody, plus an independent penetration review require operator/third-party action.
5. **Multi-host resilience:** current Compose/CI tests run on a single hosted runner and cannot establish multi-host or multi-zone fault tolerance.

## Release decision

A research/lab tag may identify the exact reproducible candidate after all self-hostable CI gates pass and all open PRs are closed. Such a tag must retain the adverse R1/R3/R4 results and R2 blocker. It must not be described as production-ready or as proof of the central research hypothesis. Production LIVE remains **NO-GO**.
