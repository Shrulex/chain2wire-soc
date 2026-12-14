# Chain2Wire-SOC — first-review and viva preparation

**Aligned to application main:** 4cb6b3fcc254bd1adbe3474c351145d9e10d4e34  
**Purpose:** a defensible first-review narrative covering problem, solution, design, real scenarios, literature, comparison, methodology, implementation and limitations. It separates implemented software from unverified research claims.

## 1. Problem statement

Security investigations receive evidence from disconnected systems: source-code and package scanners, CI/build metadata, runtime/network sensors, smart-contract tools, vulnerability feeds and SOC alert queues. These systems use different identifiers and schemas. Analysts must determine whether records belong to the same attack chain, whether the evidence is sufficient to escalate, and whether a test outcome actually supports a security conclusion.

Three problems motivate this work:

1. **False correlation:** matching only by timestamp, IP address or scenario can link unrelated code, build and network activity, particularly with NAT, clock skew, address reuse and incomplete telemetry.
2. **Unverified decisions:** a high model score or persuasive LLM narrative is not proof of behavior. A timeout or harness failure must not be interpreted as a clean result.
3. **Fragmented evidence:** scanner findings, provenance, verifier output and analyst decisions may be stored separately, making an investigation hard to reproduce or audit.

**Problem statement:** design and evaluate an evidence-centred SOC framework that preserves provenance across code/build/runtime/network evidence, correlates records using explicit identity or evidence references, and uses deterministic verification as an input to explainable SOC disposition.

## 2. Research question and objectives

**Primary research question:** Does explicit, auditable cross-source provenance correlation combined with independently measured deterministic verification improve multi-stage attack investigation and SOC disposition compared with isolated detectors, endpoint/time-window matching and text-only alert triage?

Objectives:
- Define typed, versioned evidence records for code, build, container, flow, drift and verifier outputs.
- Preserve immutable identifiers, hashes and provenance references across ingestion and storage.
- Compare exact identity/evidence joins with weaker endpoint/time correlation, measuring both false links and missed links.
- Keep statistical/ML candidates, threat-intelligence context and deterministic verifier outcomes semantically distinct.
- Require evidence completeness and conservative policy before a disposition; abstain or request human review when evidence is incomplete or contradictory.
- Provide reproducible operator views, case workflow, audit history and exportable evidence.
- Evaluate each subsystem with data that genuinely supports its task, after source rights and label quality are screened.

## 3. Proposed solution

Chain2Wire-SOC is a unified research platform, not a single malware classifier. One shared typed SOC engine supports two deliberately isolated modes:

- **Interactive DEMO (SOC_MODE=demo):** local examiner environment. It generates inert synthetic scenarios, sends typed records through the broker/worker path, shows processing stages and supports a DEMO-only epoch-fenced reset.
- **LIVE (SOC_MODE=live):** separate local integration/research lab for authorised telemetry. It uses separate credentials, PostgreSQL, S3-compatible evidence storage, Kafka transport, worker, JWT/RBAC and case workflow. It is not the public Render showcase and is not approved for production traffic.

Common pipeline:

1. **Ingest and validate:** typed schemas, source adapters, request limits and authentication boundaries reject malformed or unauthorised data.
2. **Normalise:** map supported telemetry into canonical records while preserving timestamps, hashes and source identities; never invent missing provenance.
3. **Persist and transport:** idempotent storage and mode-scoped broker topics/workers preserve the tested delivery/retry semantics.
4. **Extract evidence:** code/package parsers and flow adapters generate bounded candidates/context; a candidate is not automatically a vulnerability.
5. **Verify deterministically:** repository-owned Docker/strace and Foundry fixtures return typed outcomes such as exploit observed, no exploit observed in this test, harness error, timeout or inconclusive.
6. **Correlate provenance:** create edges only from explicit shared identifiers or exact evidence references; temporal proximity is context, not causal proof.
7. **Investigate and challenge:** Investigator proposes a hypothesis; Challenger checks missing, contradictory or unsupported links; Judge applies deterministic policy and abstains when evidence is incomplete.
8. **Store and present:** persist evidence, incident/case state and audit history; dashboard presents the evidence trail and exports.

Investigator–Challenger–Judge are roles in an evidence-policy workflow, not three independently trained models or calibrated probability estimators.

## 4. Architecture and isolation

| Boundary | DEMO | LIVE |
|---|---|---|
| Purpose | Inert examiner scenarios | Authorised integration telemetry |
| Credentials | DEMO-scoped read/operator/reset/verifier tokens | LIVE JWT/RBAC and separate service credentials |
| Database | DEMO runtime role/schema with fixed-tenant RLS | LIVE runtime role/schema with fixed-tenant RLS |
| Object storage | DEMO buckets/prefixes | LIVE raw/evidence buckets and tenant prefixes |
| Broker | DEMO topics and principals/ACLs | LIVE topics and principals/ACLs |
| Reset | Epoch-fenced DEMO-only reset | No DEMO reset route/control |
| Response | Simulator only | DRY_RUN SOAR planning only; no executing containment |

Compose tests verify selected boundaries with disposable resources. They do not constitute a penetration test of every service and deployment boundary.

## 5. Real-life scenarios

### Scenario A — compromised package in a CI release

A package version contains a suspicious lifecycle script. The source parser records static sink/lifecycle candidates; CI provenance identifies commit/build/container; authorised runtime telemetry reports a connection or file event. The SOC does not join the records merely because they occurred close together: an explicit package/build/commit/evidence reference is required. The current fixed-fixture verifier cannot safely execute that arbitrary package. An analyst sees the candidate, linked evidence and missing references and decides whether to investigate.

### Scenario B — suspicious encrypted network activity

A flow sensor reports unusual destination or interaction patterns, and a drift detector reports a distribution change. Drift is context, not a maliciousness label. If the flow has an exact reference to a build/container or incident identity, it may attach to that investigation. Otherwise it remains unlinked context; timestamp proximity alone cannot prove causality.

### Scenario C — smart-contract risk before deployment

Static analysis flags a reentrancy candidate and associates it with a source/build. A deterministic Foundry test demonstrates an invariant violation in a controlled fixture. The outcome applies only to that invariant/harness. Compile errors and timeouts are inconclusive, not benign verdicts. Real contract-security claims require source rights, independently audited labels and exploit-level ground truth.

### Scenario D — incomplete or contradictory evidence

A flow has no trusted commit/build identifier, a verifier times out, or source telemetry disagrees with a static candidate. Chain2Wire preserves the orphan/inconclusive state and routes it to human review rather than forcing a malicious or benign classification.

## 6. Why this approach may be better — and what must be proved

Potential advantages, stated as hypotheses:
- Exact, auditable provenance links may prevent unsupported joins that endpoint/time-only matching can make.
- Deterministic verification may distinguish a static candidate from an observed exploit or invariant violation.
- Evidence graphs and case/audit history may make decisions reproducible and reviewable.
- Conservative abstention may avoid converting missing evidence, timeouts or harness errors into false benign conclusions.

Trade-offs:
- Exact identifiers may be missing, stale or incorrectly propagated, reducing link recall.
- Fixed verifiers cover only their tested harness.
- Static parsers miss obfuscation and dynamic behaviors.
- Drift alarms may generate noise.
- Strict family/time splits may reduce headline scores while better approximating future deployment.

The method is not proven superior until fair baselines, independent held-out labels, uncertainty intervals and failure cases are reported.

## 7. Literature synthesis and comparison

The overall comparator is **CrossHound** (IEEE TIFS 2026), which correlates host/network provenance and reconstructs attack paths. The proposed comparison is exact identity/evidence-reference joins versus endpoint-plus-time matching, measuring both false-link precision and evidence-link recall. CrossHound's reported metrics belong to its authors and OpTC/LANL evaluation; Chain2Wire has not reproduced them.

Package-analysis comparators:
- **ProfMal:** static and dynamic package-behavior graphs.
- **DySec:** eBPF runtime/install behavior.
- **MalPacDetector:** LLM-generated features for npm package detection.
- **MalGuard:** static rule plus LLM reasoning.
- **HERCULE:** inter-package program analysis for Python package malware.

Encrypted-flow comparator: **HyperVision** motivates interaction graphs over encrypted traffic. Chain2Wire has flow parsing and synthetic drift mechanisms, not a trained malicious-flow model.

SOC/provenance comparators: **Alert2Vec, Ppin, TUMBLER, SheepHunter and Pegasus** study alert or provenance graphs.

Smart-contract comparators: **ContractScanner, VulDet, SmartCFG, HF-Sec, UCGVulDetector, VulCrosser and LLM-assisted dual-view research** inform graph, bytecode and semantic analysis.

The repository shortlist contains 20 IEEE DOI-linked works. It is a focused screen, not a PRISMA systematic review or novelty proof. Metrics reported by these papers are not Chain2Wire results. Restricted publisher PDFs are linked instead of mirrored unless exact redistribution rights are verified.

## 8. Research hypotheses and evaluation plan

| Hypothesis | Baselines | Primary metrics |
|---|---|---|
| H1: explicit provenance edges reduce false joins | Endpoint tuple + time window; weak-ID fallback; exact evidence refs | Edge precision/recall, false-link rate, orphan rate, path accuracy, coverage |
| H2: verifier-gated I-C-J improves triage | Score-only, text-only, rules-only, no-verifier | False escalation/dismissal, disposition, abstention, human-review rate, evidence completeness, latency |
| H3: static + runtime package evidence adds value | Metadata-only, static-only, runtime-only, combined | PR-AUC, recall at fixed FPR, family-disjoint F1, coverage/abstention |
| H4: flow-interaction structure adds value | Flow-only logistic/tree baseline vs interaction graph | PR-AUC, per-class recall, false alarms, temporal generalisation, latency |
| H5: verifier-backed contract candidates improve disposition | Static rule, graph candidate, Foundry test, combined | Class-wise PR-AUC, exploit confirmation, false positives, timeout/inconclusive rate |

Keep evaluation tracks separate unless a dataset genuinely joins the relevant sources and provides independent incident labels. Split by host/session/trace, package family/version/maintainer, contract/source/proxy lineage or incident. Use chronological holdout, tune thresholds on validation only, report group-level uncertainty and preserve raw held-out predictions plus split/config/code hashes.

## 9. Dataset status and admissibility

No balanced, independently label-audited dataset is admitted for performance claims.

- OpenSSF/Datadog are positive-only context, not balanced ground truth.
- DIVE has eight tool-voted vulnerability labels and no verified-safe class; a model can estimate agreement with those labels, not true vulnerability detection.
- SmartBugs is vulnerable-line localization, not a balanced safe/vulnerable classification corpus; source-file rights remain unreviewed.
- OpTC is the strongest cross-layer candidate but requires exact file pinning and audited event-to-red-team-ground-truth joins.
- LANL is unlabelled and supports ingestion/identity-coverage only.
- ASE NPM, MalwareBench, Mendeley V2 and CESNET remain gated by rights, label or lineage limitations.

The dataset manifest and candidate screen record the detailed acquisition, source-rights and label decisions. No public model or Chain2Wire real-world detection metric is claimed.

## 10. Implemented engineering and evidence

- PR #146 merged the shared engine and dual-mode runtime. Exact-head CPU CI: 652 passed, 11 skipped, one warning; all eight configured workflows passed.
- PR #155 merged fixed-tenant PostgreSQL RLS, restricted runtime grants and LIVE scratch-restore/restart acceptance.
- PR #158 merged DEMO RLS/reset-grant and dedicated reset-token runtime acceptance.
- PR #159 merged LIVE in-cluster object-store backup/restore acceptance; exact-head CPU CI: 690 passed, 11 skipped, one warning; dependency audit and both Compose integrations passed.
- M4 fixed synthetic Docker/strace and Foundry workflows validate only their named fixtures. M6 synthetic ablations validate selected policy mechanics only.

Engineering tests are not detection metrics. The public Render service remains a read-only synthetic showcase. LIVE is not deployed for production traffic.

## 11. Limitations and risk

- No independent multi-source labelled dataset validates the central hypothesis.
- Dataset labels may be weak, source families duplicated, time leakage present, or rights incomplete.
- GNN/TCN/TTA components are not validated production models; no trained checkpoint is available.
- M4 is a fixed-fixture shared-kernel container, not a hardened VM/microVM. Do not execute genuine malware or arbitrary third-party packages.
- External IdP production wiring, off-host/PITR disaster recovery, abrupt-outage/backpressure tests, full cross-mode penetration testing and independent security review remain open.
- LIVE is not production deployed; no SLA, HA, compliance certification or autonomous response is claimed.

## 12. First-review slide order

1. Title and project domain.
2. Industry problem and fragmented evidence sources.
3. Problem statement and threat model.
4. Research gap: false cross-source correlation and unverifiable triage.
5. Research question and H1–H5.
6. Related work: CrossHound plus key IEEE comparators.
7. Proposed shared-engine architecture.
8. DEMO versus LIVE isolation boundaries.
9. End-to-end ingest-to-decision workflow.
10. Deterministic verifier and I-C-J semantics.
11. Dataset governance and research methodology.
12. Baselines, metrics and ablations.
13. Implemented functionality and exact validation evidence.
14. Limitations, threats to validity and NO-GO boundaries.
15. Milestones and expected research contribution.

## 13. Viva questions and concise answers

**Q1. What exactly is the research problem?**  
Cross-source evidence is fragmented and can be incorrectly linked or over-interpreted. The project tests whether explicit provenance references and deterministic verification improve the precision and auditability of multi-stage SOC decisions compared with weaker correlation and text-only triage.

**Q2. What is novel compared with CrossHound?**  
Novelty is not established yet. The testable contribution is to compare exact identity/evidence-reference joins and deterministic verification against endpoint/time matching and text-only/score baselines, measuring false links and lost coverage. Independent data must support any superiority claim.

**Q3. Why not correlate using timestamp alone?**  
Clock skew, NAT, address/port reuse, delayed telemetry and unrelated concurrent activity can create false edges. Time is useful context, not proof of causality.

**Q4. Why use deterministic verification when ML is present?**  
ML can identify candidates; a deterministic verifier tests a specific invariant or fixture. Its outcome applies only to the tested environment. Timeouts and harness errors remain inconclusive.

**Q5. Are Investigator, Challenger and Judge three trained LLM agents?**  
No. They are roles in an evidence-policy workflow. Model/LLM output is a supporting hypothesis; a deterministic policy checks required evidence and verifier semantics.

**Q6. Does drift indicate malicious traffic?**  
No. Drift indicates a distribution change and remains context. It cannot alone create a malicious verdict.

**Q7. What does DIVE prove?**  
DIVE provides eight tool-consensus labels and joined feature tables, but no verified-safe class. A zero means no tool finding, not proven safety. A model can explore agreement with DIVE labels, not ground-truth detection accuracy.

**Q8. Why is SmartBugs not a binary safe/vulnerable dataset?**  
It contains vulnerable contracts with source-line annotations, not a balanced reviewed population of safe and vulnerable contracts. Unannotated nodes are not verified safe, and source licences remain unreviewed.

**Q9. What is the strongest cross-layer dataset candidate?**  
A bounded OpTC slice, because it contains endpoint and network telemetry plus red-team ground-truth material. It is not admitted until files are pinned, checksummed and mapped event-by-event to ground truth.

**Q10. Which metrics will you report?**  
For provenance: edge precision/recall, false-link/orphan rates, path accuracy and coverage. For triage: false escalations/dismissals, abstention, review rate and evidence completeness. For ML: PR-AUC, per-class recall, recall at fixed FPR and group-bootstrap intervals.

**Q11. Why group-disjoint and chronological splits?**  
Random row splits can put near-duplicate packages, contracts, hosts or sessions in train and test, inflating scores. Group/time splits better approximate future deployment.

**Q12. What does DEMO mode do?**  
It provides repeatable inert scenarios through the broker/worker/evidence path. It is isolated from LIVE and uses an epoch-fenced DEMO-only reset.

**Q13. Is LIVE production-ready?**  
No. It is a controlled integration lab. Off-host DR, production IdP acceptance, broader adversarial testing, abrupt-outage/backpressure tests, independent review and real-data validation remain open.

**Q14. Can it execute arbitrary malicious npm packages?**  
No. Package analysis is static and bounded; M4 uses fixed repository-owned fixtures in a shared-kernel container. Arbitrary hostile execution requires a separately designed VM/microVM or isolated worker with independent review.

**Q15. What happens if evidence is missing or the verifier times out?**  
The record remains incomplete/inconclusive and goes to human review. Missing evidence, timeout and harness errors must not be labelled benign.

**Q16. What is actually finished?**  
The merged dual-runtime architecture, core services, local Compose profiles, dashboard/case paths, selected database/object-store isolation and recovery acceptance, fixed-fixture verifier and detailed research/evaluation protocol. Empirical detection validation, production deployment and full security/recovery certification are not finished.

**Q17. What is the next research step?**  
A bounded OpTC feasibility audit: pin a small complete set of endpoint/network files, verify SHA-256, inspect errata and map events to ground-truth attack steps. If the mapping cannot be audited, document that result and pursue separately valid subsystem studies.

## 14. Presentation rule

For every statement, label it as implemented, tested on synthetic fixtures, tested on ephemeral integration infrastructure, measured on an admitted dataset, or proposed/unverified. Do not present external paper metrics or synthetic fixture accuracy as Chain2Wire results.


## 15. Latest worker reliability evidence

PR #161 is merged. On exact head `66d421887c474d5c8daabae258b52e641d988fa9`, CPU/contract CI, dependency audit and the full [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285) passed. The integration verifies that both DEMO and LIVE workers retain their Kafka source offset when PostgreSQL is unavailable and replay after recovery. LIVE additionally proves duplicate upload idempotency by asserting one event remains for the same raw SHA-256. The implementation corrects the workers to use kafka-python's synchronous commit API and its `TopicPartition` seek contract.

For the review, describe this as **tested PostgreSQL dependency outage/replay acceptance on disposable Compose infrastructure**, not as full disaster recovery or HA. Broker/object-store fault injection, worker termination, sustained backpressure, independent off-host/PITR restore and production operation remain open.


## Additional viva points: dataset governance

**What did the OpTC feasibility audit establish?**  
It verified the official public release metadata and errata, not the underlying telemetry labels. The release has endpoint eCAR, network BRO and eCAR-BRO FLOW-START records carrying `bro-id`. It also has incomplete `short` subsets and documented duplicate-process, missing-hash, acuity and path-format defects. The ground-truth PDF has not yet been mapped to file-level event IDs, so OpTC is a candidate, not an admitted dataset.

**Why are DIVE labels still called weak labels?**  
The paper aggregates multiple tool outputs using a Power-based voting method and post-hoc validation, which improves traceability, but they are still tool-derived labels rather than independently confirmed exploits and verified-safe controls. Report agreement with that label-generation process and preserve the individual tool outputs.

**What is the licence boundary for DIVE?**  
The dataset is CC BY 4.0; the DIVE framework software is CC BY-NC 4.0; the paper itself has a separate CC BY-NC-ND 4.0 licence. Cite and reuse each asset under its own terms.



## DIVE label/licence clarification for viva

DIVE's labels are generated with Power-based voting across multiple tools followed by post-hoc validation. This is better documented than a single scanner flag but remains tool-derived, not independently exploit-confirmed ground truth. A model would measure agreement with that label process. The dataset's CC BY 4.0 licence does not apply to the separate framework code (CC BY-NC 4.0) or the Scientific Data article (CC BY-NC-ND 4.0).
