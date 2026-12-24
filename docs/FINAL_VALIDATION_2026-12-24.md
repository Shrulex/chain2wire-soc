# Chain2Wire-SOC — 24 December 2026 validation addendum

**Initial validation baseline:** `f3efbc820f1a38b8dc90a0345a736e6b06bcfb11` (PR #261). **Latest closeout baseline:** `75cdf3f5f87f20b4eba73f35ff88cfc4dc460865` (24 December 2026). The final closeout section at the end supersedes the earlier remaining-work list.  
**Repository:** https://github.com/Shrulex/chain2wire-soc

## Integrated validation

The exact PR-head CI run [#51494750919](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750919) completed successfully. Its CPU/application job reports **887 passed, 17 skipped, 0 failed**. The job also executed the synthetic M8 SOC demo, current M6 v2 ablation runner, Compose configuration validation, dashboard mutation-origin security checks, Next.js production build and local read-only API/dashboard HTTP acceptance.

The separate [dependency security audit #51494750995](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750995) completed successfully. Both Python dependency/Bandit and dashboard dependency audit jobs passed. The CI artifact upload and dependent download/digest round-trip jobs passed. The real `age` CLI encryption/decryption and wrong-key rejection job passed.

These checks ran on the PR head SHA `0153bf8fd8e14ac4b0c35e071c1dd9978126cd82`, which was merged as `f3efbc820f1a38b8dc90a0345a736e6b06bcfb11`. The merge SHA was verified as the current `main` head. PR #262 is the documentation change that publishes this addendum; it is listed in the current repository state below.

## M6 v2 synthetic ablation — fresh execution

The CPU CI job executed:

```bash
python -m eval.run_ablations --output-dir artifacts/ablations/m6 --seed 42
```

Execution identity:
- Fixture: `m6-soc-synthetic-v2` (16 scenarios)
- Fixture SHA-256: `a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e`
- Runner: `m6-synthetic-ablation-runner-0.2.0`
- Seed: 42
- CI run: [#51494750919](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750919)
- Artifact: [m6-synthetic-ablation-results](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750919/artifacts)

### E1 — provenance matching

| Comparator | Precision | Recall | F1 |
|---|---:|---:|---:|
| Explicit identifier matching | 1.000 | 1.000 | 1.000 |
| Scenario-only grouping | 0.875 | 1.000 | 0.933 |

The fixture deliberately includes unrelated code/flow pairs. Scenario-only grouping therefore produces false links, while explicit identifier matching does not in this fixture. This is a deterministic comparator test, not a statistical estimate of real-world provenance-link accuracy.

### E2 — dialectical triage

| Comparator | Accuracy | Human-review rate |
|---|---:|---:|
| Detector-score threshold only | 0.500 | 0.000 |
| Cross-layer scores without verifier | 0.625 | 0.125 |
| Investigator–Challenger–Judge policy | 1.000 | 0.500 |

The full policy matched all 16 oracle dispositions in the constructed fixture, while sending half of the cases to human review. The 16 cases are hand-constructed synthetic scenarios; the 100% result must not be represented as operational triage accuracy, analyst productivity, or a human-subject study.

### E3 — gated feature TTA

| Metric | Frozen normalization | Gated feature TTA |
|---|---:|---:|
| Benign false-positive rate | 1.000 (40/40) | 0.000 (0/40) |
| Attack recall | 1.000 (10/10) | 1.000 (10/10) |

The runner accepted 40 synthetic trusted-benign updates and rejected 10 synthetic untrusted attack updates. The benign-confirmation flag and drift signal are injected by the test harness. This does not measure independent analyst confirmation quality, KSWIN detection, detection delay, real encrypted-flow performance, or production false-positive reduction.

## What the new evidence establishes

1. M6 v2 is now executed in CI rather than merely described in tests; the run prints fixture identity, exact digest, runner version, seed and measured synthetic outputs.
2. Regression tests validate all 16 fixture rows, complete confusion-matrix accounting, per-scenario output schema, and expected TTA accepted/rejected update counts.
3. The research results document explicitly separates historical v1 metrics from v2; the v1 table is not relabelled as v2.
4. The application CI, artifact integrity path, real age crypto test, Python/Bandit audit and dashboard dependency audit passed together on the same PR head.

## What remains unproven

These synthetic results do **not** prove the central research hypothesis. The hypothesis that cross-layer provenance plus deterministic verification improves detection and reduces false-positive SOC decisions against isolated detectors and text-only triage remains open.

Still required for a defensible research claim:
- a trained and reproducibly evaluated graph/GNN detector on a label-audited dataset;
- a controlled deterministic-verification ablation using genuine verification outcomes rather than fixture oracle labels;
- a controlled multi-agent triage comparison against text-only and non-agent baselines;
- chronological/session-disjoint drift and TTA evaluation using independent labels;
- a suitable benign benchmark for general false-positive/specificity claims, where its label protocol supports those claims;
- uncertainty intervals, multi-seed robustness and explicit leakage review.

CAM-LDS remains an attack-only technique-classification benchmark. THEIA results remain deterministic process-novelty baselines under their specific REAPr T3 label protocol. Neither is a trained Chain2Wire provenance/GNN result.

## Runtime and deployment status

The controlled DEMO/LIVE Compose acceptance and public Render read-only showcase evidence remain as recorded in [the 23 December status report](STATUS_AND_ACCEPTANCE_2026-12-23.md). The Render showcase is synthetic and read-only; it is not the interactive LIVE data plane and must not receive real telemetry.

**Academic/lab demonstration:** supported by the recorded integration and CI evidence.  
**Production LIVE:** **NO-GO**. Off-host host-loss restore, multi-broker high availability, external identity lifecycle, independent penetration/security review, production load/SLO evidence and real-data detector effectiveness remain unproven. No paid infrastructure was introduced.

## Current repository state

- PR #261: merged — https://github.com/Shrulex/chain2wire-soc/pull/261
- Merge commit: `f3efbc820f1a38b8dc90a0345a736e6b06bcfb11`
- Main CI: [#51494750919](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750919) — success
- Dependency security audit: [#51494750995](https://github.com/Shrulex/chain2wire-soc/actions/runs/51494750995) — success
- Open PRs at report time: none


---

## Final closeout update — 24 December 2026

**Latest merged main:** `75cdf3f5f87f20b4eba73f35ff88cfc4dc460865`. PRs #270, #273, #277, #278 and #279 have merged; no open PRs were present at the time this closeout snapshot was taken.

### Newly merged engineering and validation

| Area | Merge / evidence | Result |
|---|---|---|
| Three-broker Redpanda HA | PR #273, merge `b598b12fd0619d6c71167ad8ace63d1c641c4960`; [run #51514210669](https://github.com/Shrulex/chain2wire-soc/actions/runs/51514210669), artifact SHA-256 `ed592fcf73438136a567eac42562fa3165a494abcda38ca1e4d04701096cbd60` | RF=3, broker loss, ISR/quorum, leader/replica convergence and recovery passed on one Docker host |
| Raw-evidence verifier mechanism ablation | PR #277, merge `8ccbcf17a67d2cfdd77a611b8a9176bde73dbf35`; [run #51535467476](https://github.com/Shrulex/chain2wire-soc/actions/runs/51535467476), artifact SHA-256 `a30995087b6538380ca1aa517cc382bd280e14973b3c8656c136d661a61a833d` | Four controlled rows; hand-authored labels removed; circular oracle and small independent group count remain |
| Encrypted offsite publisher + cross-runner restore | PR #278, merge `aac3c59581317ee0c41c36aa1c142d17262c6dc9`; [run #51537846232](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537846232), artifact SHA-256 `dc65ecde7eeba4da6c7c3e5d3fe616bef84f18ff1d0ad786c1a81ea0b6a3f49a` | S3 API emulator versioning/SSE/read-back and separate-runner restore passed; not an independent production storage account |
| Keycloak OIDC lifecycle/RBAC | PR #270, merge `75cdf3f5f87f20b4eba73f35ff88cfc4dc460865`; [run #51537655257](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537655257), artifact SHA-256 `bd6799a56f7c88603cd02f37dcfe25a6fff674af3002666babe3b69a0c6d0a18` | PostgreSQL-backed local Keycloak profile and lifecycle tests passed |
| Dual-runtime acceptance after OIDC integration | [run #51537655295](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537655295) | LIVE and DEMO jobs passed; artifacts retained |
| Three-seed GraphSAGE + independent benign/TTA | PR #279, merge `e182a03256ed01cb9090712b322e4ee396ed91ab`; [run #51537768128](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537768128), artifact SHA-256 `b0771328e6dcb4f0a6888ee95fd8a5576ad5a4b756305579ffcbaf6e7f59ac1f` | TQH profile-D scores high; external CESNET GNN FPR 78.90%, edge-logistic 8.01%; three-seed TTA no FPR improvement |
| Attack-side TTA timing/poisoning diagnostic | [run #51537768090](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537768090), artifact SHA-256 `3073083ac11ce77fdd2d87cfac00788f1a7fa83843f3dea9854d3ba04e39cf03` | 11/12 attack captures with post-onset KSWIN signal; median 746.86 s, p95 3,529.94 s; 3 of 23 accepted pseudo-label updates were later-labelled attacks |

### Updated research conclusions

- **R1:** scoped trained GraphSAGE flow-edge evaluation completed. It is not a cross-layer provenance GNN; external CESNET transfer is poor.
- **R2:** raw-execution mechanism harness completed, but the verifier-only score is circular. Independent oracle, more independent execution groups and a defensible grouped uncertainty estimate remain open.
- **R3:** real-data Bastet ICJ taxonomy comparison completed; no ICJ lift. It is not incident-level SOC triage and lacks row-level reviewer identities.
- **R4:** independent CESNET benign benchmark and three-seed TTA completed; adaptation did not improve FPR. Attack-side TQH replay shows poor recall and accepted malicious pseudo-labels. The KSWIN timing metric is retrospective distribution-shift timing, not classifier alert latency.

### Production boundary

The requested zero-purchase code/configuration/test work for offsite backup publication, three-broker HA, OIDC lifecycle/RBAC, security scanning and bounded load testing is implemented and has reproducible CI evidence. **LIVE production remains NO-GO** pending independent offsite storage/host-loss restore, multi-host broker fault domains, production IdP provisioning and secret custody, independent penetration testing, and sustained multi-host capacity/SLO evidence.

The central research hypothesis remains unproven. It requires an independently adjudicated real SOC incident dataset and an independent deterministic-verification oracle. Do not present the scoped benchmark results as proof of cross-layer provenance lift or false-positive reduction.
