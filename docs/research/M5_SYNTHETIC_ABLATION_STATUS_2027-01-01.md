# M5 synthetic ablation status and research boundary — 1 January 2027

## Verdict

**M5 implementation and synthetic mechanism coverage exist; a valid independent M5 research evaluation does not.** The existing M6 synthetic ablation runner exercises provenance matching, deterministic policy triage and gated TTA on repository-owned fixtures. The M4 deterministic-verification workflow exercises Foundry/strace mechanisms. These are implementation/regression evidence, not independent incident detection or analyst-study results.

## Exact PR-head rerun — 1 January 2027

The new CPU-only workflow ran on PR #383 head d126a6ff129f3ce1b7a3741cecf04f7609dd2b9a and passed: [workflow #53173337699](https://github.com/Shrulex/chain2wire-soc/actions/runs/53173337699). Artifact [#18415377153](https://github.com/Shrulex/chain2wire-soc/actions/runs/53173337699/artifacts/18415377153), ZIP SHA-256 85fe5c87b13c00189028a222d407f335fa04c42836a0ad0f139408a319a571ea.

- Fixture: m6-soc-synthetic-v2, 16 scenarios.
- Fixture SHA-256: a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e.
- Runner: m6-synthetic-ablation-runner-0.2.0, seed 42.
- Explicit identifier precision/recall/F1: 1.000 / 1.000 / 1.000.
- Scenario-only precision/recall/F1: 0.875 / 1.000 / 0.933.
- Score-only triage accuracy: 0.500.
- Cross-layer/no-verifier triage accuracy: 0.625.
- Full Investigator/Challenger/Judge fixture accuracy: 1.000; human-review rate: 0.500.
- Synthetic TTA frozen benign FPR: 1.000; adapted benign FPR: 0.000; frozen/adapted attack recall: 1.000 / 1.000; trusted benign updates: 40.

These figures are deliberately recorded only as fixture-specific deterministic outputs. The synthetic fixture's ground_truth_disposition and link truth are repository-authored scenario labels; the rows are not independent source cases. The 1.000 triad accuracy therefore does not establish external accuracy, false-positive reduction or analyst usefulness. The run is a reproducibility/implementation check and not a confirmatory experiment.

## Latest PR-head rerun — 1 January 2027

The updated workflow also passed on PR #383 head `40f606e9da87b0fe90c4f7715c42ba52716e9d56`: [workflow #53174204222](https://github.com/Shrulex/chain2wire-soc/actions/runs/53174204222), artifact [#18415317316](https://github.com/Shrulex/chain2wire-soc/actions/runs/53174204222/artifacts/18415317316), ZIP SHA-256 `e4afc376b33e4957bbb716dc0b7a5a7e4c05e2530cef6a678e85907ee05ffe43`. The fixture hash and all printed metrics exactly reproduce the prior PR-head run above. This confirms deterministic repeatability on the updated documentation/workflow branch; it does not change the scientific limitations.

## What is implemented

- Typed evidence records and explicit-key provenance correlation.
- Investigator → Challenger → Judge deterministic policy path.
- Unknown, timeout, harness-error, inconclusive and contradictory evidence route to human review rather than being silently treated as benign.
- SQLite idempotency and conflict detection.
- SARIF 2.1.0 export.
- Optional LangGraph execution of the same deterministic node functions; no hosted LLM or separate learned agents are claimed.
- Synthetic ablation runner `eval/run_ablations.py`, with fixed fixture hash, seed and per-scenario outputs.
- M4 Foundry/strace controlled execution ablation and raw-evidence-derived labels, with circularity explicitly documented.
- Existing CPU, API, integration and optional LangGraph parity tests.

## What can legitimately be reported now

The checked-in M6 synthetic results in `results/M6_SYNTHETIC_ABLATIONS_SEED42.md` are mechanism-test outcomes for the exact fixture and seed recorded there. They may support statements about code-path behavior and deterministic reproducibility only. They must not be described as public-data performance, independent ground-truth accuracy, real SOC false-positive reduction, analyst usefulness or proof of the central hypothesis.

The four-case M4 deterministic-verification experiment reuses two Foundry and two package base executions. Its verifier-only perfect score is circular because the raw execution oracle is derived from the same underlying executions. It did not show incremental lift from adding verification to provenance in that fixture.

## Required controlled M5 ablation

Use the same case rows and evidence for all arms:

1. **A0 — isolated detector:** maximum code/flow score with the frozen policy threshold.
2. **A1 — explicit provenance:** A0 plus only explicit PR/commit/build/container/evidence-reference links.
3. **A2 — provenance + deterministic verification:** A1 plus only linked, determinate verifier evidence.
4. **A3 — full Investigator/Challenger/Judge:** full policy with explicit abstention and human-review disposition.

Record, for every case, source group, evidence hash, edge types, missing-key state, verifier status, policy version, predicted disposition and human-review flag. Report per-case outputs and a confusion matrix only when labels are independent and admitted. On synthetic fixtures, report branch coverage, policy invariants, determinism, and expected-versus-actual dispositions; do not call these accuracy metrics for the world.

### Required ablations

- Remove explicit commit/PR edges while retaining execution/evidence edges.
- Remove build/container edges while retaining source/evidence edges.
- Remove verifier bindings while retaining provenance.
- Remove Challenger contradiction/unknown checks only as a diagnostic comparison; do not weaken production policy.
- Compare full triad against the same nodes executed directly and via LangGraph; this is orchestration parity, not agent intelligence.
- Report per-edge-type contributions and failure cases; do not pool repeated rows from one fixture as independent groups.

## Graph comparison

The current TQH-C2 GraphSAGE experiment is a flow-interaction graph study on a benign encrypted-flow/drift cohort. It does not contain the cross-layer PR/build/container graph required by the thesis. The R1 SynthChain graph/tabular comparison remains unrun because source-line linkage and independent review are incomplete. No graph superiority claim is supported.

A proper paired graph-vs-tabular comparison must use:
- identical events, features, source coverage, labels and group-disjoint splits;
- explicit edge ablations (process-parent, flow UID, file/hash, source reference, build/container/commit);
- matched tabular baselines with the same edge-derived fields available as tabular features;
- scenario/source-group paired resampling, not event-row bootstrap;
- unknown labels excluded and listed, never converted to benign;
- an independent cohort and frozen test predictions.

## Exact-main execution — 2 January 2027

**Exact main SHA:** `f6291ba61df6ed425c2aadc775af8619a3ddc73f`  
**Workflow:** [Deterministic synthetic SOC ablations #53186899696](https://github.com/Shrulex/chain2wire-soc/actions/runs/53186899696) — passed.  
**Artifact:** [deterministic-synthetic-soc-ablations #18420296895](https://github.com/Shrulex/chain2wire-soc/actions/runs/53186899696/artifacts/18420296895).  
**Artifact ZIP digest:** `sha256:4309a39824b37c3d291a9d994a8a5230842ef17a86081c720800aef90ef61400`.  
**Artifact manifest:** results SHA-256 `36e953bc3263f3ec41eb438cbc7bac4852204091812ec64aae363be20199d255`; summary SHA-256 `48615fa6423736d565cabea52fb3f13c69008630d687a88441d986554f88a5b0`.

The exact-main artifact reproduced the v2 fixture metrics: explicit identifier precision/recall/F1 1.000/1.000/1.000 (14 TP, 0 FP, 0 FN, 2 TN); scenario-only F1 0.933 (2 false links); score-only triage accuracy 0.500; cross-layer without verifier 0.625; full triad 1.000 with 50% human-review routing; synthetic TTA frozen/adapted benign FPR 1.000/0.000 and attack recall 1.000/1.000. The 16 scenario rows are repository-authored and not independent groups. This remains deterministic mechanism/regression evidence, not confirmatory M5 accuracy, operational FPR reduction or analyst utility.

The exact-main artifact confirms reproducibility of the checked-in v2 fixture and runner. It does not close M5-E1–E4 as independent research evaluations, nor R1/R2.

## Current-main execution status

Exact-main workflow runs on the 1 January 2027 main commit are the authoritative evidence. The CI matrix is recorded in the autonomous ledger and the release gate. Workflow completion, artifacts and hashes must be checked before adding new metrics. Do not copy prior-run numbers into a new snapshot without confirming the exact run head SHA.

## Conclusion

M5 is implemented as a deterministic, testable evidence policy pipeline and has synthetic mechanism coverage. M5's scientific effectiveness, analyst utility and generalization remain unproven. The central hypothesis — cross-layer provenance plus deterministic verification improves detection/investigation over isolated detectors — remains open.


## Second exact-main reproducibility run — 2 January 2027

- Main SHA: `b5b215f02df3486af704369d40ba4e5261da12ab`.
- Workflow: [#53190235218](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218), success.
- Artifact: [#18421891267](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218/artifacts/18421891267), ZIP digest `sha256:06852fcaad5a161bf9ca1c16b282fb622891beb8e4d7ecb74932bf373d402a07`.
- Fixture hash, results SHA-256 and summary SHA-256 exactly match the 1 January exact-main run: fixture `a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e`, results `36e953bc3263f3ec41eb438cbc7bac4852204091812ec64aae363be20199d255`, summary `48615fa6423736d565cabea52fb3f13c69008630d687a88441d986554f88a5b0`.
- Interpretation unchanged: exact fixture/runner reproducibility, not independent labels, public-data efficacy, analyst utility or central-hypothesis evidence.


## 2 January 2027 live-main artifact verification

- **Main SHA:** `ec02b28eb751a10737966e71e48b36063e408dd2`.
- **Workflow:** [Deterministic synthetic SOC ablations #53199098719](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719), success at the snapshot.
- **Artifact:** [#18424139982](https://github.com/Shrulex/chain2wire-soc/actions/runs/53199098719/artifacts/18424139982); downloaded ZIP SHA-256 `3034bc57485fb2e97bcab0e0a620f724cd26ae205062dbe7dba0b6b3b05b9337`, matching the GitHub artifact digest.
- **Manifest:** its `git_sha` is `ec02b28eb751a10737966e71e48b36063e408dd2`; fixture SHA-256 `a838da1fab7582fb642d7f52155c871a8d6233e2c653625e6a7a852664af782e`; results SHA-256 `36e953bc3263f3ec41eb438cbc7bac4852204091812ec64aae363be20199d255`; summary SHA-256 `48615fa6423736d565cabea52fb3f13c69008630d687a88441d986554f88a5b0`.
- **Interpretation:** same repository-authored 16-scenario synthetic fixture, seed 42, runner 0.2.0. Hashes verify artifact integrity and repeatable outputs only. They do not constitute independent group labels, human analyst assessment, public-data accuracy or real-world false-positive reduction.
