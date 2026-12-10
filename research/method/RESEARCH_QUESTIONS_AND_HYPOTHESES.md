# Research questions and hypotheses

**Status:** pre-registration draft; no real-data result exists.

## Proposed central research question

Does **provenance-conditioned fusion of code-graph evidence, privacy-preserving runtime/flow observations, and independently measured deterministic verification** improve multi-stage software-supply-chain/DeFi attack detection and reduce unsupported SOC dispositions compared with isolated detectors and text-only triage?

## Research questions

- **RQ1 — Evidence linkage:** Does explicit PR/commit/build/container/evidence-reference matching improve cross-layer link precision and auditability, and what coverage/recall trade-off does it create relative to tuple-plus-time-window matching (as used by CrossHound) and scenario-only grouping?
- **RQ2 — Runtime corroboration:** Does an independent deterministic verification gate reduce false escalation and false dismissal compared with code+flow score aggregation and text-only triage?
- **RQ3 — Privacy-preserving network context:** Does payload-free encrypted-flow context provide incremental utility when explicitly linked to pre-deployment code/build provenance, without turning drift or protocol class into an attack label?
- **RQ4 — Contract path:** Can graph/sink evidence plus local EVM invariant checking provide a parallel DeFi verification path under the same typed provenance/disposition model?
- **RQ5 — Resource and operational fit:** What is the accuracy/coverage/latency trade-off of the integrated pipeline under CPU-only, free-resource constraints?

## Falsifiable hypotheses

- **H1:** explicit provenance edges have higher precision and lower false-link rate than tuple/time-window and scenario-only grouping on oracle-labelled scenarios, while any reduction in link coverage is quantified.
- **H2:** the deterministic verification gate reduces false escalations and unsupported assertions relative to score-only or text-only triage, with a measurable trade-off in the proportion sent to human review.
- **H3:** linked code+flow evidence improves scenario-level detection over isolated code-only and flow-only signals on a held-out, provenance-labelled multi-stage scenario set.
- **H4:** a deterministic contract invariant result resolves an identified contract exploit claim more reliably than a static graph score alone.
- **H5:** payload-free encrypted-flow monitoring can preserve useful behavior-change evidence while avoiding payload retention; KSWIN drift alone does not classify threats.

H1/H2 can be validated initially on synthetic oracle fixtures, with CrossHound-style tuple/time-window matching included as an alternative/negative-control baseline. H3/H4 require a reviewed, independently labelled public or controlled corpus. H5 requires a chronological benign/attack-labelled traffic source for threat-detection claims; CESNET-QUIC22 alone is only a distribution-drift observation candidate and its data licence remains unresolved.

## Scope discipline

Chain2Wire-SOC is not one end-to-end trained multimodal model. It is a modular evidence pipeline with optional trained code and traffic models, deterministic sandbox contracts, explicit provenance graph, SOC policy, and dashboard. The paper must reflect the implementation actually evaluated.

The Investigator, Challenger and Judge are deterministic structured-evidence policy functions, not three independent language models. Optional LangGraph orchestration calls the same functions. No LLM API is required by the core.

## Primary outcome families

1. **Linkage correctness:** edge precision/recall, false causal links, orphan/ambiguous evidence rate.
2. **Disposition correctness:** confusion matrix across ESCALATE_BLOCK / NEEDS_HUMAN / DISMISS_FP, false escalations, false dismissals, human-review rate, unsupported-claim rate.
3. **Detector performance:** PR-AUC, macro-F1, precision/recall, FPR at frozen recall target, balanced accuracy, per-class group-level confidence intervals.
4. **Verification quality:** positive-control pass, negative-control non-exploit, harness error, timeout, inconclusive, contradiction rates; false benign classifications are unacceptable.
5. **Operational cost:** median/p95 processing time, CPU/memory, sandbox duration, artifact size, startup/cold-start and dashboard/API latency.

All metric definitions and denominators must be fixed before seeing the held-out test results.
