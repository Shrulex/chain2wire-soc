# M5 synthetic ablation status and research boundary — 1 January 2027

## Verdict

**M5 implementation and synthetic mechanism coverage exist; a valid independent M5 research evaluation does not.** The existing M6 synthetic ablation runner exercises provenance matching, deterministic policy triage and gated TTA on repository-owned fixtures. The M4 deterministic-verification workflow exercises Foundry/strace mechanisms. These are implementation/regression evidence, not independent incident detection or analyst-study results.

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

## Current-main execution status

Exact-main workflow runs on the 1 January 2027 main commit are the authoritative evidence. The CI matrix is recorded in the autonomous ledger and the release gate. Workflow completion, artifacts and hashes must be checked before adding new metrics. Do not copy prior-run numbers into a new snapshot without confirming the exact run head SHA.

## Conclusion

M5 is implemented as a deterministic, testable evidence policy pipeline and has synthetic mechanism coverage. M5's scientific effectiveness, analyst utility and generalization remain unproven. The central hypothesis — cross-layer provenance plus deterministic verification improves detection/investigation over isolated detectors — remains open.
