# Chain2Wire-SOC Critical Examiner Review and Acceptance Gates

**Revision:** 1.3  
**Audit date:** 12 December 2026  
**Applies to:** application, research, dataset/evaluation, documentation, dashboard, integration, deployment and publication tracks  
**Source frameworks:**  
- *Critical Examiner & Engineering Review Guide* — 120 questions (midway Q1–Q60; post-completion Q61–Q120).
- *Critical Examiner & Research Review Guide* — 130 questions (midway Q1–Q65; post-completion Q66–Q130).

This document operationalises both question sets. It is a living acceptance framework, not a claim that every capability is already complete. Every examiner question must be answered from current repository state and evidence. A missing capability must be labelled as a gap, limitation, or out-of-scope item—not disguised by polished wording.

## Current evidence addendum — 22 December 2026

**Current main:** `61d2e717d618400d1cd6b2ff2096bb7e3df8e8af` (PR #225 and #226 merged). The exact-current-main [dual-runtime Compose run #51070395982](https://github.com/Shrulex/chain2wire-soc/actions/runs/51070395982) passed both LIVE and interactive DEMO jobs. LIVE covered JWT ingestion, durable worker persistence, encrypted S3/PostgreSQL backup and restore, fixed-tenant RLS/runtime grants, dashboard integration and S3/Kafka isolation. DEMO covered the simulator/broker/worker path, dashboard, tenant/runtime boundaries and reset. Both profiles checked loopback-only published ports and destroyed ephemeral test resources. Render Free API and dashboard deployments of `61d2e717` report live, but the hosted application remains a read-only synthetic showcase; the interactive profiles are local Compose targets.

PR #226 adds analyst-only endpoint/time context associations and opt-in strict chronological benchmark split validation. The associations are deliberately not causal provenance edges and do not alter the final disposition. The chronological audit requires timezone-aware timestamps and strict train-before-validation-before-test separation when enabled. Neither change admits a dataset or supplies model-performance evidence.

**Current research and production boundary:** no balanced independently label-audited public dataset is admitted for training or predictive evaluation; no public-data model is trained; no real-world detection precision, recall, FPR, AUROC or latency is claimed. LIVE remains **NO-GO for production** pending independent security review, real external identity-provider acceptance, multi-broker HA, off-host restore/key-custody exercises, hostile-code microVM isolation, and sustained-load/SLO validation. See [LIVE production readiness](../live/PRODUCTION_READINESS.md), [the operator manual](../USER_OPERATOR_MANUAL.md), and [the execution audit plan](../EXECUTION_VALIDATION_AUDIT_PLAN.md).

This addendum supplements the 12 December examiner framework; older audit notes below retain their original historical dates and must not be mistaken for current-main evidence.


---

## 1. The quick reality check

Before adding a feature, choosing a dataset, claiming a result, changing deployment, or writing a paper section, answer these questions:

1. **Problem and user:** What exact security decision is being improved, and who makes that decision?
2. **Input-to-output path:** Can one identifiable input be followed through ingestion, parsing, features/graph, verification, correlation, SOC disposition, stored evidence and dashboard/SARIF output?
3. **Trust boundary:** Which inputs are untrusted, what privileges are required, and what happens if a parser, model, worker, API or host is compromised?
4. **Evidence quality:** Is the assertion supported by code, a test, an independently labelled dataset, a live observation, a paper, or only a synthetic fixture?
5. **Data integrity:** Are labels, source rights, checksums, deduplication, group leakage, chronology, base rate and exclusions documented?
6. **Scientific comparison:** Is there a simple baseline, a fair split, an appropriate metric, an ablation and a failure analysis?
7. **Failure behavior:** What happens with malformed input, missing telemetry, contradictory evidence, timeouts, drift, service restart, overload or an unknown schema?
8. **Reproducibility:** Can another person reproduce the exact result from a clean checkout using pinned inputs, a command, a seed and recorded versions?
9. **Operational reality:** What are the latency, resource, persistence, access-control, retention, cost and recovery limits—and which have actually been measured?
10. **Honest conclusion:** What can the system demonstrate today, what remains unproven, and what would falsify the central hypothesis?

A feature is not accepted merely because it compiles or has a passing happy-path test. Its boundary, negative cases, observability, reproducibility and failure semantics must also be considered.

## 2. Project scope that examiners must hear consistently

**Intended research problem:** cross-layer correlation and evidence-backed SOC investigation for software-supply-chain and DeFi threats. The system brings together code/package/contract evidence, privacy-preserving runtime or encrypted-flow context, deterministic verification, provenance, and structured investigation.

**Operating model:** an out-of-band, event-driven research system. The project is not an inline firewall, a general-purpose EDR, or an autonomous production containment system. The current public Render application is a read-only synthetic demonstration. It does not accept real customer telemetry, arbitrary packages, credentials, PCAP uploads or production contracts.

**Core components in the repository:**
- Ingestion and telemetry: `services/ingestion/` (typed event API, Zeek adapter, SQLite/outbox and optional Kafka-compatible publishing).
- Code/package graph analysis: `services/graph_ml/` (Tree-sitter/Slither adapters, typed graph representation, model/training interfaces).
- Flow and drift analysis: `services/wire_ml/` (PCAP/feature paths, flow models and drift observations).
- Deterministic verification: `services/sandbox/` and `lab/sandbox/`, plus local Foundry fixtures under `lab/solidity/`.
- SOC evidence, correlation, triage and SARIF: `services/soc/`.
- Shared contracts: `shared/schemas.py`.
- User interface: `dashboard/`.
- Evaluation: `eval/`; tests: `tests/`.
- Architecture and threat model: `docs/phase0/ARCHITECTURE_AND_API.md`, `docs/phase0/THREAT_MODEL.md`.

**Decision semantics:** Investigator/Challenger/Judge is an evidence-policy workflow; it must not be described as three independently trained LLM agents. A confidence or policy weight is not a calibrated probability unless calibration has been measured. Distribution drift is context, not a maliciousness verdict. A sandbox timeout, harness error or inconclusive result is not a clean result. Temporal proximity or scenario co-occurrence alone does not establish causality. Explicit provenance and evidence references are required.

## 3. Audit vocabulary and evidence rules

Use one status for every question or acceptance item:

| Status | Meaning |
|---|---|
| **VERIFIED** | Implemented and directly exercised by a reproducible test or observed live check; evidence link and commit are recorded. |
| **IMPLEMENTED / NOT VERIFIED** | Code or configuration exists, but the required end-to-end, adversarial, performance or clean-environment test has not been completed. |
| **SYNTHETIC ONLY** | Demonstrated on generated fixtures or controlled test cases; no real-world/generalisation claim is permitted. |
| **RESEARCH PROPOSAL** | Hypothesis, design or intended method exists; implementation/result is not yet established. |
| **BLOCKED** | A required dataset, licence, credential, environment, test or external approval is missing. |
| **NOT IN SCOPE** | Explicitly excluded by the threat model or project boundary, with residual risk documented. |
| **NOT MEASURED** | No instrumented value exists. Do not replace it with an estimate presented as a result. |

### Evidence classes

- **R — Repository:** source code, schemas, tests, CI logs, PRs and commits.
- **S — Synthetic mechanism:** generated fixtures, oracle cases, synthetic traffic, seeded scenarios and synthetic ablations.
- **D — Dataset:** a pinned release, source licence/rights review, label policy, hashes, lineage and split manifests.
- **P — Prior publication:** results and methods attributed to a cited paper, never presented as Chain2Wire results.
- **L — Live service:** deployed commit, observed HTTP request/response, service/deploy IDs, logs and a saved verifier report.
- **H — Human review:** manually adjudicated labels, licence decisions, analyst studies, security review and approvals.

Every paper or viva claim must identify its supporting evidence class. R/S/P evidence must not be relabelled as D/L/H. A workflow passing does not establish an untested security property.

### Required answer format

For any examiner question, answer in this order:

1. **Direct answer** — one or two clear sentences.
2. **Current status** — one of the statuses above.
3. **Implementation location** — exact module, API, schema or configuration.
4. **Evidence** — test name, CI run, artifact/hash, service check, dataset record or citation.
5. **Boundary / failure mode** — what has not been proved or what causes abstention.
6. **Next action** — the smallest test, code change or review required to move the status forward.

## 4. Baseline reality check — 11 December 2026 (after PR #80)

This is a dated evidence snapshot. Later commits and deployment changes supersede it; re-check the exact commit and workflow run before quoting it as current.

- Main is at commit `e0f1e90ca9d00ae39ce8c14e278402ac58a535ee`. PR #78 added bounded SQLite-backed server-side telemetry search and pagination; PR #79 added a global, bounded bipartite provenance-reference graph; PR #80 added source-archive SLSA provenance generation and local verification with optional keyless Sigstore signing.
- On exact main commit `e0f1e90`, Chain2Wire-SOC CI #304, Dependency Security Audit #100, Live Relay Runtime Smoke #43 and Live CISA KEV compatibility #16 succeeded. The Sigstore source-provenance push workflow #1 failed in its local verifier step because the workflow invoked a script inside `eval/` as a file, leaving the repository package unavailable for import. PR #82 is open to change both CLI invocations to `python -m eval.*`; do not report the Sigstore push path as verified until the repaired workflow passes.
- PR #79's graph links typed evidence records only through explicit shared references such as PR, commit, build, container and evidence references. It does not infer links from scenario membership, timestamps, hostname/IP coincidence or event category. It is a deterministic read-only evidence lineage view—not a GNN or causal attack-path reconstruction. The graph is bounded and reports truncation.
- PR #80's preparation workflow generates an unsigned source archive and in-toto/SLSA provenance statement; optional signing/public Rekor publication requires a manual workflow dispatch boolean that defaults to false. Public publication discloses repository identity, commit, workflow and run metadata. The attestation covers that archive and declared workflow only; it is not SLSA L3, a signed OCI image, deployment attestation or proof of source safety.
- The repository includes SBOM parsing for CycloneDX 1.4–1.6 and SPDX 2.2–2.3; public OSV queries require explicit opt-in; local CISA KEV matches are context only. PR #81 is developing a pinned Datadog npm/PyPI manifest importer and local SBOM cross-check; it is not part of main until merged and verified. Even after integration, this positive-only, GuardDog-selected source is not a balanced training/evaluation dataset.
- No public dataset has passed the full rights, independent-label, source-provenance, deduplication and group-disjoint split gate for primary model training/evaluation. No public-dataset model checkpoint or real-world detection-performance result is established.
- The zero-purchase constraint remains standing: no paid VM, GPU, database, managed queue, paid API, card, paid trial, or resource likely to incur charges may be added. Use only free resources and document their limitations.
- The public Render configuration is a free, read-only research demo. The repository documents ephemeral `/tmp` storage, no live telemetry ingestion, no durable evidence retention and no production monitoring claim. Verify the exact deployed commit and live health independently before claiming a newly merged main commit is deployed.
- Synthetic provenance stress testing previously covered 2,400 pairs across 24 conditions. In that synthetic setup, strict matching had zero false links with 0.750 recall; weak fallback had 0.917 recall with a 0.167 false-link rate. These are mechanism results from synthetic inputs, not SOC detection metrics.
- The M4 sandbox uses repository-owned synthetic fixtures. It is not a hardened VM/microVM boundary and is not approved for arbitrary malware, third-party package archives, hostile tenant code, production assets or secrets.
- The GNN/flow model code, synthetic drift harness and deterministic SOC policy must not be presented as a trained, calibrated, independently benchmarked integrated detector until dataset admission, training, leakage-resistant comparison, uncertainty analysis and evaluation gates are passed.

## 5. Engineering question traceability — 120-question guide

The ranges below cover every question in the engineering guide. Before a milestone is called complete, review each question in the relevant range and attach the exact evidence or record why it is blocked/out of scope.

| Questions | Examiner lens | Primary evidence locations | Initial reality/status and required closure |
|---|---|---|---|
| **E01–E15** | Threat vectors, placement, privileges, compromise, telemetry protection, encryption, false-positive impact, DFD/STRIDE, validation, existing tools | `docs/phase0/THREAT_MODEL.md`; `docs/phase0/ARCHITECTURE_AND_API.md`; `services/sandbox/`; `services/soc/` | **PARTIAL.** Trust boundaries, untrusted inputs, abuse cases and sandbox constraints are documented. Add explicit ATT&CK/CWE/CAPEC coverage for in-scope scenarios; privilege matrix; STRIDE DFD; telemetry privacy/retention model; bypass/failure analysis; and a documented comparison with Suricata/Zeek/Sigma/YARA/Wazuh/Falco. This system is not an inline blocker. |
| **E16–E30** | Telemetry-to-feature pipeline, windows, loss of forensic context, clock skew, base rate, benign anomalies, external enrichment, artifact versioning, spikes, explainability and feedback | `services/ingestion/`; `services/wire_ml/`; `services/graph_ml/dataset.py`; `eval/benchmark.py`; `docs/research/DATASET_MANIFEST.md` | **PARTIAL / BLOCKED.** Typed parsing, feature extraction and drift components exist, and malformed-input tests exist. Public-data admission/training is blocked; production base rate, loss tolerance, drift resilience, 10x–50x throughput, model explanation latency and analyst feedback poisoning controls are not measured. Add parser-loss accounting and raw-evidence-to-score trace examples. |
| **E31–E45** | Software architecture, modularity, configuration, errors, concurrency, memory, schemas, tests, dependencies, logs, developer setup and API security | `services/`; `shared/schemas.py`; `pyproject.toml`; `tests/`; `.github/workflows/ci.yml`; `README.md` | **PARTIAL.** Package boundaries, Pydantic contracts, tests and full-stack read-only HTTP smoke tests exist. Still audit dependency pinning/SBOM/CVEs, structured log correlation, memory/concurrency under load, setup time on a clean machine, authentication/rate limiting, SSRF/CORS and pagination. Record test coverage rather than inferring it from test count. |
| **E46–E60** | End-to-end topology, brokers, container hardening, buffering, persistence, CI/CD, serving, observability, model rollout, clean-machine tests, frontend scale and integration risk | `docker-compose.yml`; `services/ingestion/`; `services/soc/`; `render.yaml`; `.github/workflows/`; `eval/verify_render_demo.py` | **PARTIAL.** Compose profiles, SQLite outbox, optional Kafka-compatible transport, CI and a deployed read-only API/dashboard are present. Compose validation is not proof that the full broker→worker→SOC→UI path has run under load. Add a repeatable full-lab integration run, failure/backpressure tests, persistent-state/recovery tests and service metrics before making operational claims. |
| **E61–E75** | Real attack traffic, evasion, own-app security audit, time-to-detect, analyst evidence, false alarms, incident grouping, mitigation safety, secrets, encryption gaps, DoS, tool comparison and residual risk | `docs/phase0/THREAT_MODEL.md`; `services/sandbox/`; `services/soc/`; `eval/`; `docs/sandbox/` | **SYNTHETIC ONLY / NOT VERIFIED.** Controlled fixtures test selected behaviors. There is no 24-hour benign replay, live red-team test, measured time-to-detect, enterprise false-alarm rate or validated autonomous mitigation. The hosted app is read-only. Complete application security testing and adversarial tests before any pilot/security-effectiveness claim. |
| **E76–E90** | Offline/live feature parity, packet loss, concept drift, safe updates, thresholding, enrichment fallbacks, explainability, benign anomalies and DS/security integration | `services/wire_ml/`; `services/graph_ml/`; `eval/run_traffic_drift_experiment.py`; `eval/benchmark.py`; `docs/research/M7_EVALUATION_PROTOCOL.md` | **RESEARCH PROPOSAL / SYNTHETIC ONLY.** Drift mechanism tests are synthetic and drift is context-only. There is no admitted public benchmark, frozen trained checkpoint, live/offline parity report, loss-degradation curve, calibrated threshold or measured explanation latency. Keep inference fail-closed until a licensed dataset and frozen evaluation protocol exist. |
| **E91–E105** | Maintainability, coverage, soak/load tests, p50/p95/p99, dependency restart behavior, DB indexing, input bounds, graceful shutdown, API spec, security scans and deterministic debugging | `tests/`; `shared/schemas.py`; `services/`; `dashboard/`; `.github/workflows/ci.yml` | **PARTIAL.** Broad unit/contract/integration tests and typed API contracts exist. Coverage, stage latency percentiles, multi-hour leak checks, load tests, security scanner results, database behavior at 100k+ records and full incident replay determinism remain to be measured and recorded. |
| **E106–E120** | Cold-start from clone, cross-platform, sustained load, health/metrics, backup/retention, secure CI, image hardening, rollback, SIEM formats, cost, multitenancy, hot reload, manuals and blockers | `README.md`; `docs/deployment/RENDER_RESEARCH_DEMO.md`; `render.yaml`; `docker-compose.yml`; `.github/workflows/` | **PARTIAL / DEMO ONLY.** A clean CI environment runs the read-only API and production dashboard together, and the two Free Render services are live. The hosted demo has ephemeral persistence, sleep/cold start and no production identity/access model. Sustained traffic, multi-tenant isolation, backup/restore, formal rollback, full SIEM integration, 24/7 cost and full sysadmin runbooks are not demonstrated. |

## 6. Research question traceability — 130-question guide

The research guide's ranges below cover all 130 questions. A paper section is not accepted as evidence for an implementation claim; use the correct evidence class.

| Questions | Research lens | Primary evidence locations | Initial reality/status and required closure |
|---|---|---|---|
| **R01–R10** | Problem, user, threat model, falsifiable RQs, novelty, delta, assumptions, scope, venue, compute/time | `docs/phase0/THREAT_MODEL.md`; `docs/phase0/RESEARCH_METHODOLOGY.md`; research branch `method/RESEARCH_QUESTIONS_AND_HYPOTHESES.md`, `method/IMPLEMENTATION_RESEARCH_LINKAGE.md` | **PARTIAL.** The central question and falsifiable hypotheses are documented. Validate novelty against CrossHound and other close work; distinguish explicit-ID linkage from tuple/time proximity as a hypothesis to test. Keep the scope bounded to an achievable, rights-cleared, CPU/free-resource study. |
| **R11–R17** | SOTA, trade-offs, failure of prior methods, cross-domain transfer, duplicate claims and theory | Research branch `literature/IEEE_BASE_PAPER_SHORTLIST.md`, `literature/EXPANDED_RELATED_WORK_MATRIX.md`, `literature/CROSSHOUND_CRITICAL_REVIEW.md`, `literature/CHAIN2WIRE_29_REFERENCES.bib` | **PARTIAL.** A five-paper IEEE shortlist and 29-reference related-work matrix exist; CrossHound is the overall architectural base and PROFMAL is the package-graph method comparator. Full-text review, citation chaining, metadata verification, licence/access notes and venue-specific scholarly positioning remain open. The review is not a PRISMA systematic review. |
| **R18–R31** | Dataset currency, ground truth, label noise, base rate, leakage, chronological/group splits, representativeness, malformed data, synthetic artifacts, rights and cross-dataset validation | `docs/research/DATASET_MANIFEST.md`; research branch `DATASET_ADMISSION_REGISTER.md`; dataset audit notes under `docs/research/` and `research/literature/` | **BLOCKED for public benchmark claims.** Candidate datasets have been audited, but no primary corpus is admitted or trained. Keep each candidate quarantined until exact release/hash, source rights, label semantics, provenance, duplicates/lineage and group-disjoint chronology are reviewed. Never call tool-voted, filename-derived or weak-negative labels verified ground truth. |
| **R32–R40** | Feature meaning, shortcut leakage, adversarial manipulability, train-only preprocessing, extraction cost, truncation, unseen fields and temporal alignment | `services/wire_ml/features.py`; `services/wire_ml/pcap.py`; `services/graph_ml/extractor.py`; `services/graph_ml/dataset.py`; tests | **IMPLEMENTED / NOT VERIFIED.** Feature/model interfaces and data-integrity checks exist. Complete a feature card for every feature, shortcut and counterfactual audit, missing-field policy, train-only fit proof, extraction resource profile and same-input parity test before production-model claims. |
| **R41–R51** | Model-family fit, simple baselines, complexity justification, misuse of ML concepts, cost-sensitive objectives, tuning, anomaly handling, LLM risks and model failure modes | `services/graph_ml/model.py`; `services/graph_ml/train_contract_gnn.py`; `services/wire_ml/model.py`; `services/wire_ml/train.py`; research branch `method/EXPERIMENT_PLAN.md` | **RESEARCH PROPOSAL / BLOCKED.** Model architectures and training code exist, but the dataset gate prevents a public-data trained model/result. Run simple baselines first; freeze group/time splits and validation threshold; only retain a complex model if it beats a fair baseline enough to justify cost and complexity. No zero-day claim without open-set/unseen-family evaluation. |
| **R52–R60** | Raw-input trace, implemented vs stubbed components, bottlenecks, reproducibility, silent bugs, streaming vs batch, parser failure, end-to-end product and milestones | `docs/phase0/ARCHITECTURE_AND_API.md`; `docs/phase0/TEST_PLAN.md`; `services/ingestion/`; `services/soc/`; `eval/run_soc_demo.py`; `tests/` | **PARTIAL.** Typed component contracts and a synthetic SOC path are testable. Produce one complete evidence trace for each supported input family and an explicit component-by-component built/mock/not-wired table. Full live sensor-to-incident integration and bottleneck profiling are not yet established by the read-only demo. |
| **R61–R65** | Suitable metrics, error categories, naive baseline, failed-hypothesis contingency and next experiments | Research branch `method/CORRELATION_STRESS_PROTOCOL.md`, `method/EXPERIMENT_PLAN.md`, `evidence/`; `eval/benchmark.py`; `docs/research/FAILURE_ANALYSIS.md` | **SYNTHETIC ONLY.** The synthetic provenance stress experiment supplies mechanism evidence and a useful negative-control comparison. It is not a real attack dataset or detector benchmark. Next, admit rights-cleared data and run pre-registered baselines/ablations; retain negative or inconclusive results. |
| **R66–R74** | Raw uncurated input to decision, latency/throughput/SLA, resource footprint, malformed inputs, analyst output, operational false alarms, infrastructure integration and shadow-mode risks | `eval/verify_render_demo.py`; `services/ingestion/`; `services/soc/`; `dashboard/`; research branch live-evidence reports | **DEMO ONLY / NOT MEASURED.** The live read-only synthetic demo proves selected HTTP/API/dashboard routes and mutation rejection. It does not prove continuous ingestion, sustained throughput, an SLA, real false-alarm rate, EDR/SIEM integration or production shadow-mode readiness. |
| **R75–R85** | Fair baselines, same splits/hardware, multi-seed statistics, significance, chronology, cross-dataset generalisation, low-FPR metrics, per-class results, calibration and overfit checks | `eval/benchmark.py`; `eval/run_ablations.py`; research branch `method/EXPERIMENT_PLAN.md` | **BLOCKED until data/model evaluation.** Generic evaluator and synthetic ablation machinery exist. No measured public-dataset classifier result, multi-seed distribution, significance test, calibration result or cross-dataset result exists. Do not report paper-derived metrics as reproduced results. |
| **R86–R94** | Component ablation, module utility, sensitivity, explanation, shortcut dependence, counterfactuals, analyst comprehensibility and worst-case errors | `eval/run_ablations.py`; `docs/research/results/`; research branch `method/CORRELATION_STRESS_PROTOCOL.md` | **PARTIAL / SYNTHETIC ONLY.** M6 synthetic ablations and evidence-policy comparisons are available. Complete component ablations on approved data, sensitivity/counterfactual tests, explanation audits and a structured review of high-confidence false positives/negatives. Remove or justify any module that adds complexity without measured benefit. |
| **R95–R103** | Adaptive evasion, domain-valid perturbations, robustness loss, poisoning/backdoors, model extraction, drift, safe retraining, OOD abstention and AI pipeline security | `docs/phase0/THREAT_MODEL.md`; `services/wire_ml/drift.py`; `services/wire_ml/tta.py`; `services/sandbox/`; model APIs/tests | **PARTIAL / NOT VERIFIED.** Threats and some drift/abstention boundaries are documented. There is no comprehensive adaptive adversarial, poisoning, extraction or long-horizon drift evaluation. Keep uncertain or contradictory results on human review; do not imply a poisoning-safe continuous-learning loop exists. |
| **R104–R111** | Strengths, weaknesses, breakdown conditions, trade-offs, retrospective, future work and calibrated conclusion | `docs/research/FAILURE_ANALYSIS.md`; research branch `method/CLAIM_EVIDENCE_LEDGER.md`; `docs/phase0/THREAT_MODEL.md` | **PARTIAL.** Failure analysis and a claim/evidence ledger exist. Update them after every material experiment; make the conclusion match the narrowest verified evidence and explicitly state failure conditions, trade-offs and residual risks. |
| **R112–R122** | Claim-to-result traceability, threat-model consistency, figures, replication record, artifact evaluation, references, ethics/dual-use, reviewer criticism, rebuttal experiments, objective style and authorship/rights | Research branch `MANUSCRIPT_STATUS_2026-12-10.md`, `MANUSCRIPT_SUBMISSION_STRATEGY.md`, `REPRODUCIBILITY_LOG.md`, `figures/`, `literature/` | **WORKING DRAFT / NOT SUBMISSION-READY.** A 21-page single-column master manuscript and 29-reference library are recorded. The venue is not final; full-text review and citation chaining remain incomplete; datasets are not admitted; final author/ethics/rights declarations and venue formatting are outstanding. A page count does not guarantee venue compliance. |
| **R123–R130** | First-principles algorithm explanation, failure case, changed assumptions, metric choice, critical code, enterprise comparison, authorship/contribution and scientific takeaway | `docs/phase0/ARCHITECTURE_AND_API.md`; `docs/phase0/RESEARCH_METHODOLOGY.md`; model/evaluation code; research claim ledger | **PREPARATION REQUIRED.** The architecture and evidence record provide source material. Build a viva pack from the final tested code: annotated critical paths, one successful and one failed trace, metric rationale, model intuition, system limitations, reused-vs-authored components and the final scientific takeaway. Do not prepare answers that outrun measured evidence. |

## 7. Current highest-priority gaps

These are the work items that most improve both project quality and the ability to answer the examiner questions.

### P0 — Evidence path and truthful system boundary
1. Produce reproducible end-to-end traces that show exactly which inputs are supported, which components actually run, what creates a provenance edge, and how an incident is rendered/exported.
2. Add a built / stubbed / optional / not-wired component inventory. Separate the read-only deployed demo from the local/CI integration and from any future live ingestion configuration.
3. Map supported attack scenarios to explicit ATT&CK techniques, CWEs and observable evidence. Define what the system detects, what it only contextualises, and what it does not detect.
4. Preserve fail-safe triage semantics: no automatic dismissal on timeout/harness error/inconclusive evidence; no escalation from drift alone; no causality from timestamps/scenario identity alone.

### P0 — Dataset admission before performance claims
1. Select one manageable, rights-cleared primary task and one secondary validation task; do not acquire a large dataset until the licence, sample unit, label meaning and practical compute path are approved.
2. Pin immutable release IDs and SHA-256 hashes; maintain source-level licence and label decisions.
3. Audit duplicates, near-duplicates, repository/campaign/family/session lineage and mixed-label groups. Split groups before training and preserve chronology where appropriate.
4. Freeze a baseline-first evaluation protocol, validation-only threshold selection and group-bootstrap uncertainty. Keep synthetic stress results in a separate table from real-data results.

### P0 — Verification and application security
1. Keep the current M4 fixture scope narrow. Add an explicit residual-risk and hostile-input boundary to the operator-facing documentation.
2. Validate parsers and APIs with malformed, oversized, truncated and conflicting inputs; measure resource use and bound CPU, memory, process count and wall time.
3. Run dependency/security checks and API abuse tests; record exact tools, versions, findings and unresolved exceptions.
4. Do not enable arbitrary uploaded code execution, public telemetry ingestion, automated blocking or production credentials in the public demo.

### P1 — Full-stack engineering and operations
1. Exercise the ingestion API → durable outbox → optional broker → consumer/adapters → SOC evidence store → dashboard path with a clean, repeatable test environment.
2. Test broker outage, database restart, duplicate delivery, queue growth, SIGTERM, full disk, malformed events and retry/dead-letter behavior.
3. Measure per-stage p50/p95/p99 latency, throughput, memory and storage on a declared CPU-only environment. State the test workload and run length.
4. Audit authentication, rate limiting, CORS, pagination, secret exposure, logs, health/readiness, backups and rollback. Keep production readiness separate from a student research demo.

### P1 — Model validity and robustness
1. Do not train on a candidate dataset until its admission gate passes.
2. Compare simple interpretable baselines before heterogeneous GNNs or complex sequence models.
3. Evaluate group-disjoint and chronological holdouts, per-class metrics, low-FPR operating points, calibration, confidence intervals and model size/runtime.
4. Test missing telemetry, packet loss, unseen families, schema drift, benign maintenance/scanner activity, counterfactual perturbations and adversarially valid transformations.
5. Keep TTA and drift observations disabled from automatic SOC dispositions unless an independently justified experiment demonstrates a safe role.

### P1 — Research and publication quality
1. Complete source-level reading of the five primary IEEE options and closest related work; record each method, assumptions, data, split, metrics, limitations and reuse rights.
2. Maintain a claim-to-table/figure/evidence ledger and one reproducible command per paper result.
3. Select an actual target venue before template conversion. Check its current aims, page limit, reference style, artifact policy, fees and open-access requirements. Do not submit to a venue with an unbudgeted mandatory fee.
4. State negative results and validity threats. Do not manufacture screenshots, dataset statistics, performance improvements or reference details.

### P2 — Demonstration and viva
1. Create a deterministic demo script with a clean-start command, inputs, expected event IDs, expected incident/disposition, evidence IDs, dashboard route and SARIF output.
2. Prepare one failure walkthrough: a missing or conflicting provenance link, an inconclusive verifier, a drift-only observation or a malformed event.
3. Prepare a concise explanation of each architecture and ML choice, including alternatives rejected, limitations, code ownership and exact evidence.

## 7A. Explicit end-to-end integration audit (12 December 2026)

This section supersedes the 11 December audit. It reflects the merged main-branch work through PR #90 and the completed PR #89 validation. It separates the now-verified source-event relay path from the still-incomplete detector-to-incident pipeline.

| Pipeline segment | What exists on main | Reality/status |
|---|---|---|
| Multi-format input and normalization | \`services/ingestion/normalization.py\` and the ingestion API accept bounded JSON/JSONL, OCSF JSON, GELF JSON, CSV/TSV, Zeek JSONL/TSV, CEF, RFC5424 syslog, Windows Security Event/generic XML, and metadata-only PCAP/PCAPNG flow summaries. A single gzip wrapper is supported with a decompressed-size ceiling. | **IMPLEMENTED / TESTED** for the supported formats and stated limits. A pinned upstream Zeek PCAP-derived reference and Microsoft's documented Event XML are compatibility inputs, not labeled attack datasets. Unknown formats are rejected with explicit errors, not silently coerced. |
| Ingestion persistence and idempotency | \`services/ingestion/storage.py\` commits source events and outbox rows transactionally. Request/file hashes and stable event identities support repeat-upload deduplication. The SOC and ingestion stores serialize the check-and-insert path so independent SQLite connections return a duplicate or conflict rather than racing into an unhandled uniqueness error. | **VERIFIED** for the tested same-host multi-connection concurrency contract. This is not a throughput, distributed-write, or high-availability benchmark. |
| Evidence confidentiality and recovery | The full local lab can require SQLCipher with separate SOC and ingestion keys. Explicit one-way plaintext migration and integrity-checked online backup/restore commands exist. The backup remains operator-invoked. | **IMPLEMENTED / TESTED** for encrypted files, key validation, migration, backup and restore. No managed key vault, automatic off-host backup or database replication exists. |
| Event publication | The ingestion API writes to its SQLite outbox and publishes to Kafka-compatible topics through \`services/ingestion/publisher.py\`. Failed publication remains pending for retry. | **IMPLEMENTED / TESTED**. The outbox is local SQLite; multi-host producer coordination and high-volume soak behavior are not established. |
| Broker authentication and authorization | Local/CI Redpanda uses mutual TLS on Kafka listeners, distinct service identities and least-privilege topic/group ACLs. Remote PLAINTEXT Kafka connections are rejected by the shared client helper. | **VERIFIED** for the single-node local/CI configuration. The self-signed PKI is disposable; certificate lifecycle, revocation, multi-broker security and production Admin API hardening remain incomplete. |
| Broker consumption and SOC relay | \`services/soc/relay.py\` consumes the supported topics, validates payloads against typed SOC models, posts accepted records to the SOC API, and uses a metadata-only quarantine topic for permanent poison messages. Offsets are acknowledged only after durable SOC persistence or successful quarantine publication. The delivery model is at-least-once; idempotent SOC storage protects duplicate delivery. | **VERIFIED** by the live Redpanda runtime workflow, including duplicate replay, source-offset checks, schema-invalid quarantine and a controlled SOC API stop/start. It is not exactly-once processing, multi-node resilience or an availability SLA. |
| Real-input path through the relay | The live runtime workflow imports a pinned Zeek conn.log record derived from the official documentation trace through the production normalizer, ingestion/outbox, authenticated mTLS producer, Redpanda, relay and SOC record store. | **VERIFIED** for this one reference record and its preserved connection metadata. It is parser/transport integration evidence, not a representative network dataset or malicious-traffic detection result. |
| SOC API failure and recovery | The runtime verifier stops the SOC API after a known offset has committed, publishes a valid event, verifies retry of the exact topic/partition/offset without advancing the committed offset, restarts the API, checks one persisted record, and verifies the offset advances only after persistence. | **VERIFIED** for one controlled single-node CI stop/start scenario (PR #90). Broker failure, multi-replica failover, disk corruption, queue saturation and quarantine-publication failure are not covered by this live fault injection. |
| Raw event → Sigma → SOC evidence | Normalized security_telemetry events are evaluated against enabled constrained Sigma rules. A derived sigma_rule_match record carries the exact source event ID, rule ID/version/SHA-256 and matched selections; it enters the durable outbox on security.sigma.matches, is consumed by the mTLS/ACL relay, and can be linked only to the exact source event ID. SOC-only Sigma signals remain human-review cases and are exported to SARIF as context-only notes. | **IMPLEMENTED / NOT VERIFIED** on this feature branch until its full CI and live Redpanda runtime test pass. Unit tests cover outbox/idempotency, relay schema, exact links, read API and human-review disposition. The full mTLS broker test must still pass on the exact PR head. |
| Drift observation → SOC | \`services/wire_ml/soc_adapter.py\` converts drift observations into typed context. Drift remains informational and cannot create an incident on its own. | **ADAPTER IMPLEMENTED / TESTED**. No maliciousness label or escalation decision is inferred from drift alone. |
| Provenance graph | \`services/soc/evidence_graph.py\` constructs a bounded bipartite record-to-reference graph over stored typed evidence, with edges only for exact shared identifiers such as PR, commit, build, container and evidence references. | **IMPLEMENTED / TESTED** as an inspectable lineage view. It is not a graph anomaly model, causal attack-path reconstruction engine or trained GNN result. |
| Correlation, triage and SARIF | \`services/soc/correlator.py\` applies explicit evidence/provenance rules; the Investigator/Challenger/Judge stages are deterministic policy roles; SARIF export is available. Raw source-only inputs do not create incidents. | **IMPLEMENTED / TESTED** on controlled cases. Correlation and triage are explicit stages, not an automatically orchestrated detector-to-incident pipeline. The roles are not three independently trained LLM agents. |
| Threat intelligence and configurable rules | Local CISA KEV sync, Datadog npm/PyPI package manifests, the pinned OpenSSF malicious-package metadata corpus, OSV version lookup for SBOMs, and a constrained Sigma rule evaluator are present. Sigma-authored ATT&CK tags are displayed as rule metadata. | **IMPLEMENTED / TESTED** as analyst context. CISA KEV is not an IOC feed; OpenSSF and Datadog are positive-only package references; Sigma matches/tags are not independently observed attacker behavior. None automatically creates an incident or response. |
| SOC search and dashboard | Server-side telemetry search/filtering/pagination, SBOM assessment, rule pages, provenance graph and full-stack read-only HTTP smoke tests are present. The Next.js server-side proxy keeps SOC credentials out of the browser. | **VERIFIED** for the tested API/dashboard paths. This is an operator/research interface, not an enterprise SIEM workbench or multi-tenant product. |
| API access control and abuse limits | SOC read and write credentials are separate; ingestion event detail/outbox reads require the ingestion token; only the explicitly configured read-only research demo can allow public SOC reads. Both FastAPI services use a bounded per-process, direct-peer-IP token bucket for mutations. | **IMPLEMENTED / TESTED**. Default is 120 writes/minute, burst 30, up to 4,096 client buckets. This is not distributed rate limiting, RBAC, WAF/DDoS protection, per-user identity or a secret manager. |
| Render deployment | API and dashboard are one-instance **Free** services in Singapore. Both deployed main commit `813c6d699e699f16ce2d0d6e54347ddae35149cf` on 12 December 2026; Render recorded both deployments as `live`. API remains `SOC_READ_ONLY=true`, `SOC_DEMO_MODE=false`, and `SOC_PUBLIC_READ_ONLY=true`. | **DEPLOYED / LIMITED**. Historical read-only route smoke [#48852408296](https://github.com/Shrulex/chain2wire-soc/actions/runs/48852408296) passed 25/25 on the prior `acaa820` baseline. The new `813c6d6` release was checked for successful Render deploy events, but a fresh external HTTP/header probe could not be completed from this execution environment. `/tmp` SQLite remains ephemeral; this is not a production evidence store or live telemetry destination. |

### What this means for a viva answer

Do not say “raw events automatically flow through Kafka, graph/flow models, sandbox verification and SOC triage.” The accurate answer is:

> Chain2Wire has a verified, typed, multi-format ingestion boundary and a live local/CI path from ingestion/outbox through an mTLS-protected Redpanda broker and SOC relay into the evidence store. The relay validates records, handles duplicates and poison messages, commits offsets only after persistence/quarantine, and has passed one controlled SOC API outage/recovery test. Separately, the project has code-graph, flow, sandbox-verification, provenance, triage and dashboard components. The full automatic detector-to-incident orchestration is not yet wired, and the learned flow/GNN models have no admitted production checkpoint. The public Render environment remains an empty, read-only research demonstration.

### Current data and research boundary

- The pinned OpenSSF Malicious Packages metadata snapshot is admitted for exact package/version matching and local SBOM analyst context. The pinned Apache-2.0 source commit is \`b7738a9544e02a354cbd39309daf27e27903f38c\`; the curated JSONL digest is \`192ce6509f18611a34c5c8b9b7453ed91cc22f181be559a64e9847bbd2088916\`. The admission run examined 243,043 source reports, admitted 36,452 reports covering 77,857 package-version observations across 36,451 distinct packages, and excluded 362 withdrawn reports.
- OpenSSF labels are upstream reported-malicious metadata, not independently re-adjudicated ground truth. The feed is positive-only and contains no validated benign examples. It cannot estimate precision, recall, F1, false-positive rate or ROC-AUC.
- Datadog's pinned npm/PyPI manifests are another positive-only local analyst-context source; original package code/archives are not downloaded or executed.
- CISA KEV is a vulnerability catalogue, and OSV lookup results are version-specific vulnerability context. Neither proves a deployed asset is affected.
- The official Zeek trace-derived conn.log record and Microsoft's published Event XML example validate parsing compatibility only; neither is a labeled attack corpus.
- No primary, balanced, independently label-audited network or smart-contract dataset is admitted for model training/evaluation. No public GNN/flow checkpoint or real-world detector performance result is claimed.

### Remaining integration and production work

1. Wire the detector outputs into a governed evidence pipeline with model/version, source hash, verifier result and uncertainty preserved. Until an approved checkpoint and dataset exist, model output remains unavailable.
2. Add queue-lag/backpressure/throughput and concurrent-producer benchmarks, plus broker failure/rebalance and quarantine-publication-failure fault injection. The current test is single-node, bounded and at-least-once.
3. Establish a durable evidence-storage target, scheduled off-host encrypted backups, restore drills and key rotation. Render's ephemeral database is not suitable.
4. Decide whether an independently operated authenticated API gateway/TLS identity, RBAC and a distributed rate limiter are in scope for any remote deployment.
5. Keep the M4 worker limited to its five repository-owned fixtures. A full hostile-code sandbox requires a separate hardened VM/microVM or external isolated-runner decision; the current shared-kernel container is not approved for arbitrary malware.
6. Admit a rights-cleared dataset with valid positive and benign labels, group/chronological splits and independent review before training, calibration or reporting ML metrics.
7. Complete independent research appraisal, baselines, ablations, uncertainty, failure analysis and paper claim/evidence mapping before publication.

**Go/no-go:** **GO** for controlled research/demo operation and reproducible engineering evaluation within the documented limits. **NO-GO** for production SOC/XDR deployment, autonomous response, arbitrary hostile-code execution, HA, or any claim of real-world detection accuracy.

## 8. Release and publication gates

A release or paper result must not pass the following gates by implication:

| Gate | Pass condition |
|---|---|
| **G0 — Scope** | User, target security decision, deployment position, in/out-of-scope assets and threat model are explicit and consistent. |
| **G1 — Data rights and labels** | Immutable source, hashes, licence/rights decision, label policy, unit of analysis, exclusions and lineage manifest are reviewed. |
| **G2 — Data integrity** | Duplicate/near-duplicate, group leakage, temporal leakage, missingness, parser failure and label-quality checks pass with reports. |
| **G3 — Functional integration** | At least one supported input is traced through every claimed component to evidence-backed output on a clean environment. |
| **G4 — Security boundary** | Input limits, trust boundaries, privileges, sandbox residual risks, API abuse and failure semantics are tested and documented. |
| **G5 — Evaluation** | Baselines, validation-only tuning, held-out test, appropriate metrics, uncertainty, per-class outcomes and failures are reported. |
| **G6 — Ablation/robustness** | Claimed components have measured incremental value; failure/evasion/drift limits are tested to the extent of the claim. |
| **G7 — Operations** | Latency, throughput, resources, persistence, restart/backpressure, observability, access control and recovery are measured or explicitly declared out of scope. |
| **G8 — Reproducibility** | Commit, environment, dataset/model hashes, seed, commands, artifacts and deviations are sufficient for independent rerun. |
| **G9 — Publication** | Every abstract/introduction/conclusion claim maps to a result or evidence; venue, citations, ethics, rights, authorship and fees are checked. |
| **G10 — Viva readiness** | A fresh reviewer can inspect the code, repeat the demo, reproduce a failure and receive consistent answers about limitations. |

**No gate is passed by prose alone.** A gate may be marked not applicable only with a written scope rationale and residual-risk note.

## 9. Work-selection rule for all future tracks

When choosing between backend, frontend, research, paper, tests, sandbox, datasets or deployment, prioritise the task with the greatest effect on (a) correctness/security, (b) missing evidence, (c) cross-layer integration, (d) scientific validity, and (e) demonstrability—subject to the zero-purchase constraint.

Parallel work is appropriate when tracks do not create conflicting assumptions. Keep the application branch, research branch and deployment state clearly separated. Do not merge research-only changes into the deployed application merely to make a paper artifact appear complete. Do not trigger a Render resource change without checking the exact plan and ensuring it cannot introduce a charge.

Every material change should update:
- the question/status entry affected here;
- the claim/evidence ledger;
- the relevant test/experiment protocol;
- the reproducibility log and artifact hashes;
- user/operator documentation if behavior or safety boundary changes.

## 10. Examiner readiness rule

The project is examiner-ready only when a reviewer can ask any of the 250 questions and receive one of three defensible outcomes:

- **Evidence-backed answer:** direct answer, implementation path and reproducible evidence.
- **Honest limitation:** precise statement of what is not implemented or not proven, why, and what test would establish it.
- **Explicit scope exclusion:** documented reason the feature is not part of this system, plus residual risk.

The goal is not to claim that every conceivable enterprise SOC capability exists. The goal is to build a coherent, technically defensible research system whose implemented behavior, scientific findings, limitations and future work can all withstand direct questioning.

## 11 December 2026 — Multi-connection SQLite idempotency verification

The SOC evidence store's record-ID lookup and insert are now enclosed in BEGIN IMMEDIATE / COMMIT / ROLLBACK. This closes the gap between a per-instance RLock and independent API processes opening separate database connections: the write reservation is acquired before checking whether a record ID already exists. Identical replays return the existing-record result; different payloads for the same ID raise RecordConflictError.

The new tests/test_sqlite_concurrency.py uses 12 independent store instances connected to one SQLite file and barrier-synchronized writes to test:
- identical and conflicting event-ID submissions against the ingestion event/outbox store;
- identical and conflicting record-ID submissions against the SOC evidence store;
- exactly one persisted record and one outbox row for each ingestion event ID.

These tests demonstrate same-host multi-connection idempotency behavior only. They are not a throughput benchmark, multi-host write test, HA/replication validation, or evidence of distributed multi-writer SQLite support. SQLite remains a single-node embedded store; Render's ephemeral deployment database is not suitable for genuine evidence.

## 12 December 2026 — Evidence-led claim reconciliation

The current engineering and research claims are indexed in docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-12.md. It separates verified engineering paths, fixed-fixture M4 checks, synthetic M6 mechanism metrics, positive-only threat-intelligence context and still-unapproved M7 research datasets. A merged feature or green CI run proves only the exact paths exercised by its tests; it must not be promoted into an ML performance, production detection, high-availability or arbitrary-malware-safety claim.

Use the ledger together with docs/research/FAILURE_ANALYSIS.md, docs/research/EXPERIMENT_LOG.md and docs/research/DATASET_MANIFEST.md when preparing the examiner response. The M7 public ML benchmark remains blocked by dataset license/label admission and the absence of a reviewed balanced attack corpus; the OpenSSF/Datadog positive-only package feeds are analyst context only.


## 12 December 2026 — Sigma-derived evidence relay integration (P1)

This section supersedes only the raw-event/Sigma portion of the earlier dated baseline; it does not imply that all detector pipelines are orchestrated.

- The constrained Sigma evaluator is invoked during normalized Windows security-telemetry ingestion. A match is persisted in the ingestion database and represented as a typed sigma_rule_match derived event.
- The derived event uses a deterministic ID derived from source event ID, rule ID and rule version. It records the rule content SHA-256, matched selections, rule-authored ATT&CK tags, and the exact source_event_id. The source event and the derived event each have durable outbox intent; they publish to separate topics.
- The new security.sigma.matches topic is created by the existing local Redpanda ACL bootstrap. The ingestion principal can write it; the relay can read it; the runtime-test identity can read/write it for an end-to-end test. No application service receives the admin principal.
- The relay validates the event using SigmaRuleMatchEvent and stores it as a distinct SOC record type. The SOC read endpoint and Rules dashboard distinguish locally persisted matches from records actually received downstream.
- Correlation links the derived match to the normalized source event only by exact event ID; event/scenario timestamps, hostnames, and shared scenario scope do not establish that edge. The bounded global evidence graph represents the event-ID relation explicitly.
- A Sigma-only case must produce NEEDS_HUMAN. Sigma is not independent proof of malicious behavior; it cannot auto-block, auto-dismiss or trigger a response. SARIF emits a note with context-only flags.
- Still not wired: the code-graph model scorer, encrypted-flow detector/scorer and deterministic sandbox are not automatically scheduled from each raw PR/build/telemetry record by a unified production orchestrator. Their standalone APIs/fixtures exist, but a missing model, verifier or required evidence stays unavailable/inconclusive—never benign.
- Evidence boundary: a passing unit or runtime fixture proves the relevant event transport, schema and policy contract only. The runtime Sigma transport record is a controlled fixture, not a labelled attack, benchmark sample or detection-accuracy result. No ML performance claim is supported by this integration.

## 12 December 2026 — post-Sigma, privacy logging and deployment reconciliation

This addendum supersedes earlier deployment commit references and the earlier P1 raw-telemetry/Sigma baseline. It does not change the production-readiness or research-performance gates.

### Merged engineering changes

- **PR #98 — Sigma match events into SOC evidence** (`26f6e8bb73778bf9702c7a080979b472e5860b7d`): typed match events are derived from validated, stored telemetry plus pinned rule identity/digest; durable outbox and separate Redpanda topic; mTLS/ACL relay; SOC evidence store/read API/dashboard; exact source-event reference; `NEEDS_HUMAN` for Sigma-only cases; SARIF context-only. Exact PR-head CPU/application, dashboard build/full-stack, dependency, Redpanda runtime and public-input compatibility workflows passed, including CISA KEV and OpenSSF compatibility/admission.
- **PR #99 — privacy-safe request correlation** (`22b764992b2e544900cbf6fce081b2d70f33b146`): generated 32-hex request IDs and structured route-template logs; no raw path/query/headers/cookies/client IP/body/auth token/exception message; dashboard server proxies strip client IDs and forward only valid backend IDs. Exact PR-head validation passed eight workflow groups, including OpenSSF admission.
- **PR #101 — in-process Uvicorn access-log suppression** (`813c6d699e699f16ce2d0d6e54347ddae35149cf`): `SafeRequestLoggingMiddleware` disables `uvicorn.access` during construction, covering an existing Render dashboard-level start-command override that does not follow `render.yaml`. Added a regression test. Exact PR head passed CPU/application CI and both dependency audits.

### Current main and deployment evidence

- Current code main: `701ec4faf6b55dd50aa0cd3cd125cba0466320a5` (PR #103).
- Post-merge main workflows: CPU/application CI [48936053440](https://github.com/Shrulex/chain2wire-soc/actions/runs/48936053440), live Redpanda relay runtime [48936053416](https://github.com/Shrulex/chain2wire-soc/actions/runs/48936053416), dependency audit [48936053388](https://github.com/Shrulex/chain2wire-soc/actions/runs/48936053388) all completed successfully. Sigstore provenance preparation [48936053434](https://github.com/Shrulex/chain2wire-soc/actions/runs/48936053434) succeeded; public signing was skipped because the opt-in publishing input was not enabled.
- Render dashboard deployment `dep-dcedltvb9u1s73cgf88g` and API deployment `dep-dcedltvb9u1s73cgf84g` both completed with status `live` on the same commit.
- Both Render services remain one-instance Free services in Singapore. No plan, billing or payment setting was modified.
- The API's dashboard-level start command still omits `--no-access-log`; the in-process guard exists specifically so middleware construction suppresses the raw Uvicorn access logger despite that override. Logs queried after the new deployment showed no post-start request-log records to inspect. The code and deployment are verified, but an externally initiated response-header test was not available from this execution environment.

### Claims still not supported

- No end-to-end automatic orchestration of code-graph scoring, encrypted-flow scoring and deterministic sandbox verification from each incoming PR/build/telemetry record.
- No trained public GNN/TCN/GraphSAGE checkpoint, admitted balanced attack/benign dataset, or real-world ML detection metric.
- No arbitrary malware/package isolation claim; M4 remains fixed-fixture-only.
- No durable evidence guarantee for Render; its SQLite path is ephemeral.
- Request-correlation logs are operational telemetry, not tamper-evident audit records, and are not exported to an external SIEM.

**Acceptance status:** the merged application and Free read-only demonstration are valid for controlled research/demo operation within these documented limits. They are not production SOC/XDR deployment approval.

For the current post-PR-103 state, use `docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-12.md`; the 11 December ledger is retained as a historical snapshot.

## 12 December 2026 — verifier-binding completeness (PR #103)

PR #103 merged as `701ec4faf6b55dd50aa0cd3cd125cba0466320a5`.

- The SOC evidence inventory now tracks all code/flow detector alert IDs separately from alert IDs explicitly referenced by deterministic verifier-result edges.
- Automatic `ESCALATE_BLOCK` and `DISMISS_FP` are gated on every detector alert in the incident being explicitly bound to deterministic verifier evidence, all relevant verifier outcomes being deterministic and consistent, no orphan verdicts, and no Challenger objection.
- If any detector alert is unbound, or verification is partial, contradictory, inconclusive or orphaned, adjudication remains `NEEDS_HUMAN`.
- Added positive/negative regression cases for a second code or flow alert that lacks a verifier binding. Updated M8/M6 synthetic fixtures and API test fixtures to represent the explicit code-event and flow-alert references.
- PR #103 exact-head CPU/application CI passed **493 tests, 11 skipped**. The skips are optional ML/LangGraph imports and the separately gated Foundry/Docker integration tests. Python and dashboard dependency audits and live CISA compatibility passed.
- Post-merge main CPU/application CI [48937538200](https://github.com/Shrulex/chain2wire-soc/actions/runs/48937538200), live Redpanda runtime [48937538166](https://github.com/Shrulex/chain2wire-soc/actions/runs/48937538166), dependency audit [48937538156](https://github.com/Shrulex/chain2wire-soc/actions/runs/48937538156), and CISA compatibility [48937538219](https://github.com/Shrulex/chain2wire-soc/actions/runs/48937538219) all passed. Sigstore preparation [48937538173](https://github.com/Shrulex/chain2wire-soc/actions/runs/48937538173) passed; signing was skipped because the opt-in publishing input remained disabled.
- Render API deployment `dep-dcedtkfb9u1s73cgn86g` and dashboard deployment `dep-dcedtkfb9u1s73cgn830` both reached `live` on commit `71cab95`. Both are still one-instance Free services in Singapore.
- Post-start API logs in the queried window contained only platform boot banners; the request-log stream was empty. This is consistent with the Uvicorn raw access logger guard, but a fresh external request/response-header probe could not be completed. Do not claim the request ID header has been externally checked on this release.

**Semantic boundary:** a verifier binding proves explicit identity-reference coverage, not independent behavioral validation of each alert, cryptographic authenticity or causal certainty. `ESCALATE_BLOCK` remains an adjudicated SOC disposition label; this code path does not itself execute a firewall, quarantine or isolation action.

## 12 December 2026 — verifier-result credential boundary and CI action refresh

**Current main:** `701ec4faf6b55dd50aa0cd3cd125cba0466320a5`.

### PR #106 — dedicated verifier-result ingestion credential

`POST /api/v1/records` accepts several typed record kinds. A `SandboxVerdict` can affect deterministic triage, so it now has a separate privilege boundary:
- Ordinary writes still require the general SOC write credential.
- `record_type=sandbox_verdict` additionally requires `X-Chain2Wire-Verifier-Token` matching `SOC_VERIFIER_TOKEN` with constant-time comparison.
- If the verifier token is unset/blank, only loopback/local test clients can submit verdicts; remote peers fail closed with HTTP 503.
- General telemetry and Sigma event ingestion remain on the existing credential; the SOC relay does not receive or forward the verifier secret.
- Exact PR-head CPU/application, Python/dashboard dependency, live Redpanda, CISA, malicious-package and OpenSSF admission checks passed.

This is credential separation, not cryptographic attestation. A holder of the verifier token can still forge results; the token does not prove which binary executed, that isolation held, or that a verdict is behaviourally correct.

### PR #107 — Setup Node v7

Upgraded `actions/setup-node@v4` to `@v7` in both main CI and dependency-security audit workflows. Exact PR-head CPU/application and dependency audit checks passed. Together with PR #105, Checkout, Setup Python, Upload Artifact and Setup Node now use v7.

### Current limits unchanged

- The public Render demo is read-only; no verifier token was added to Render.
- Render SQLite remains ephemeral, not a durable production evidence store.
- No arbitrary package code is executed; M4 remains fixed-fixture verification only.
- No independently-labelled public benchmark or trained detector performance claim has been added.


## Current-state reconciliation — 12 December 2026 (main `3043135`)

This addendum supersedes older references to the active main commit and Render deployment in this review. Historical snapshots above are retained for traceability.

### Current verified evidence

- Main commit: `3043135f8e8d4dff65b5e88388580ee44ed892ad`.
- PR #108 merged the verifier-credential and Actions v7 documentation reconciliation; PR #109 merged dashboard patch updates to Next.js `16.5.1`, React `19.3.1`, and React DOM `19.3.1`.
- Exact-main CPU/application CI `48941910864`, dependency-security audit `48941910826`, live Redpanda relay runtime smoke `48941910978`, and Sigstore provenance preparation `48941910872` all completed successfully. Sigstore public signing is opt-in and is not claimed as published.
- Render API deploy `dep-dceeklclaeos738pu44g` and dashboard deploy `dep-dceekldf07gc73cvua00` are both recorded as `live` on `3043135`. Each service remains one-instance Free in Singapore. Public external HTTP probing was unavailable during this check; do not equate Render's deployment state with an independent live endpoint/request-ID/header test.
- Research PR #100 remains a separate draft. It includes the five-paper IEEE shortlist, experiment map, candidate dataset screen and lawful-PDF-access register. The research branch is not merged into production.

### Acceptance status not changed by this release

- **VERIFIED (bounded):** tested CPU/application CI, dependency audit, the named single-node live Redpanda relay smoke, and successful Render deployment records for the exact main commit.
- **IMPLEMENTED / NOT VERIFIED:** an externally originated HTTP response/request-ID round trip against both live Render URLs in this execution environment.
- **SYNTHETIC ONLY:** M4 fixed-fixture verifier integration, M6/M8 fixture experiments, and any associated detection-policy mechanism results.
- **BLOCKED:** M7 public benchmark training/evaluation until a balanced, independently label-audited, rights-cleared dataset and leakage-safe split are admitted.
- **NOT IN SCOPE / NOT PROVIDED:** VM-grade arbitrary hostile-code isolation, durable hosted SQLite evidence retention on Render, multi-replica/distributed rate limiting, tamper-evident audit retention, automatic firewall/quarantine execution, and a fully orchestrated live code/flow/model/verifier pipeline.

### Dependency review

The Next.js/React patch set is consolidated and merged. The remaining open major-version changes (TypeScript, Transformers, tree-sitter language pack, kafka-python constraint range, and Node type definitions) are not accepted solely because an automated dependency PR exists; each requires exact-head compatibility tests and dependency-security review before merge.

### Mandatory operating constraints

No paid tier, payment method, billing action, additional Render resource, paid API, hardware purchase or laptop installation was introduced. Render stays Free; the public demo remains empty/read-only. Do not place customer evidence, verifier secrets or untrusted package code in the hosted demo.


## Current-state reconciliation — PRs #110 and #112 (12 December 2026)

This addendum supersedes earlier active-main snapshots above; previous entries remain historical evidence.

### Current main and verified checks

- Main: bb12b3b6a5dbfa2f6dfe6c6f7a754d6d0515150d.
- PR #110: bounded ASGI body limits on SOC and ingestion write routes, preserved route-specific upload caps, and a separate 1 KiB dashboard rule-toggle cap. Nine middleware tests cover declared length, chunked bodies, malformed/duplicate/very long length headers and path normalization.
- PR #112: strict Origin/Fetch Metadata verification before dashboard POST routes read or forward telemetry import, SBOM analysis, Sigma rule import and rule enable/disable. The hosted triage POST remains 405.
- Exact PR-head evidence: PR #110 and PR #112 each passed 504 CPU/application tests with 11 skipped; both included dashboard production build/full-stack local smoke. PR #112's origin regression step passed before dashboard build.
- Exact post-merge main checks: CPU/application CI 48944297649, dependency audits 48944297635, live Redpanda relay 48944297656, CISA KEV compatibility 48944297762, and Sigstore preparation 48944297772 are successful. Sigstore public signing was skipped by policy and is not claimed as published.

### Security acceptance

- VERIFIED (bounded): request body byte caps on API and dashboard routes; same-origin Origin/Fetch Metadata guard on the named credentialed POST proxies; exact-main CPU, dependency, relay and catalog checks.
- NOT PROVIDED: distributed WAF/rate quotas, DDoS protection, identity/RBAC, tenant isolation, multi-replica state coordination or tamper-evident audit retention.
- CSRF caveat: the origin guard verifies the browser-origin boundary. It is not an authorization decision; backend bearer-token checks remain required.
- Public demo: Render remains read-only and empty; no ingestion API is provisioned. This does not validate a writable public deployment.

### Deployment state

Both Render services remain one-instance Free in Singapore. Both main bb12b3b deployments are now recorded live: API deploy dep-dcef16p5efls738otgng and dashboard deploy dep-dcef16p5efls738otgrg, both one-instance Free services in Singapore. GitHub-hosted public verification run 48944727215 passed 22 checks, including four read-only backend mutation probes returning 405 and five dashboard CSRF rejection probes returning 403. It did not send valid mutations.

### Scientific and architecture acceptance limits remain unchanged

- M7 public training/evaluation remains blocked on a rights-cleared, independently label-audited balanced dataset with leakage-safe grouping and immutable hashes.
- OpenSSF/Datadog positive-only malicious-package corpora are SBOM investigation context, not balanced detection ground truth.
- Fixed fixtures and synthetic M6/M8 ablations verify branches/mechanisms only; they do not establish real-world detection accuracy or false-positive reduction.
- The evidence graph is exact-reference correlation, not causal attack-path reconstruction or a trained graph anomaly model.
- M4 fixed fixtures are not VM-grade arbitrary hostile-code isolation; untrusted packages are never executed.
- No fully orchestrated live code/flow/model/verifier pipeline or automatic containment action is claimed.
- Render SQLite under /tmp is ephemeral and unsuitable for irreplaceable/customer evidence retention.


### Final Render public verification (12 December 2026)

GitHub-hosted Actions v7 smoke run [48944821034](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944821034) passed 22/22 checks after both Free Render services deployed main bb12b3b. Four API mutation probes returned 405, and five dashboard CSRF probes returned 403. The verifier sent no valid mutation. The result and artifact digests are recorded in docs/deployment/RENDER_RESEARCH_DEMO.md and docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-12.md.


## Static code candidate evidence bridge — PR validation pending

The `feature/static-code-candidate-evidence` branch adds an opt-in connection from the existing local parser/rule sink-candidate path to typed SOC records. The design stores bounded metadata and SHA-256 digests without persisting source snippets, uses a dedicated candidate-write credential, makes candidate reads private, and inserts each batch atomically. Candidates remain `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, and cannot carry an alert ID or independently create a correlated incident. The evidence graph may display exact provenance references, but this is not causal reconstruction or graph anomaly detection.

**Current status:** IMPLEMENTED / NOT VERIFIED until the exact pull-request head passes CPU/application and dependency-security CI and the bounded publisher-to-SOC interaction is exercised. This branch is not merged, not deployed, and not enabled in the public Render read-only demo. No detection-performance or exploitability claim follows from these engineering changes.


### Graph-analysis API exposure boundary — PR #114 validation pending

The local graph-analysis API receives source text, so its trust boundary is separate from the SOC writer. The implementation branch makes `/analyze/code` and `/score/code` loopback-only when `GRAPH_API_TOKEN` is unset and requires a bearer token on remote requests when configured. It applies streamed body caps (16 MiB for source endpoints, 1 MiB default elsewhere), privacy-safe request logging and the shared bounded per-process mutation limiter. Remote use still requires HTTPS termination at a trusted proxy, and the token must remain configured behind any proxy even when the local proxy hop appears as loopback. This is not a WAF, distributed quota, sandbox or protection against parser vulnerabilities. Exact-head CI is required before marking the change verified.



## Current-state reconciliation — main e5a0c72 (12 December 2026)

This addendum supersedes the earlier active-main and deployment snapshots above. Older commit IDs and checks remain historical records, not the current release state.

### Main branch and production verification

- Current main at review time: `e5a0c72d522393d9f042eeafb353900450a98ae4`.
- Exact-main push workflows passed: CPU/application CI [48945144427](https://github.com/Shrulex/chain2wire-soc/actions/runs/48945144427), dependency audit [48945144462](https://github.com/Shrulex/chain2wire-soc/actions/runs/48945144462), live Redpanda relay [48945144421](https://github.com/Shrulex/chain2wire-soc/actions/runs/48945144421), CISA KEV compatibility [48945144424](https://github.com/Shrulex/chain2wire-soc/actions/runs/48945144424), and Sigstore provenance preparation [48945144445](https://github.com/Shrulex/chain2wire-soc/actions/runs/48945144445). Public Rekor signing remains opt-in and is not claimed as published.
- PR #110 body-size limits and PR #112 dashboard same-origin/Fetch Metadata guards remain in main. These are bounded request protections, not user identity, RBAC, a distributed WAF or DDoS protection.
- Render API and dashboard deployment records both report `live` on exact commit `e5a0c72`. Both remain one-instance Free web services in Singapore. The public demo is empty/read-only and its SQLite store is ephemeral. This check is based on Render deploy records; no fresh external HTTP request/response probe was completed in this execution.

### Current candidate evidence integration review — PR #114

The separate `feature/static-code-candidate-evidence` branch adds an opt-in link from local Tree-sitter/static sink candidates to typed SOC candidate records. It is designed to store bounded provenance and hashes only, use a dedicated candidate-write credential and private read path, reject remote graph API analysis without `GRAPH_API_TOKEN`, and use bounded HTTP bodies, privacy-safe logs, and process-local rate limiting. Candidate records are fixed to `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, and no `alert_id`; they cannot independently create a correlated incident or alter triage. The candidate ID includes PR/commit/build/container identity, source and extractor versions, source/evidence hashes, graph/node/rule/sink identity.

At this snapshot, the latest PR #114 head has passed CPU/application tests, both dependency audits, live Redpanda relay smoke, public telemetry compatibility, CISA KEV compatibility and malicious-package feed compatibility. The exact-head OpenSSF dataset-admission workflow is still pending, so the change is not yet marked merge-ready or deployed. A new loopback HTTP integration test starts the real SOC ASGI app under Uvicorn and sends graph publisher requests across a TCP socket, then validates SQLite read-back, exact-retry idempotency, distinct build identity and source-free summaries. This is a local integration regression, not an externally deployed Render graph-to-SOC integration. The graph service is not added to Render or public Compose exposure.

### Evidence and remaining acceptance gaps

- OpenSSF and Datadog malicious-package feeds remain positive-only SBOM analyst context. They do not provide benign controls or valid classifier precision/recall/F1/FPR estimates.
- Static parser candidates are not vulnerability labels; no trained graph scorer or ML classifier performance is claimed.
- Exact-reference graph edges are not causal attack-path reconstruction. M4 remains fixed-fixture verification, not VM-grade arbitrary-code isolation; untrusted third-party packages are not executed.
- The research branch remains isolated and draft. No balanced, independently adjudicated, rights-cleared public benchmark or leakage-safe split has been admitted for model-performance evaluation.
- No fully orchestrated live code/flow/model/verifier pipeline, durable hosted evidence retention, tamper-evident audit ledger or actual firewall/quarantine action is claimed.

### Cost and data-handling boundary

No payment method, billing setting, paid tier, paid API, paid hardware, extra Render resource or local laptop installation was introduced. Keep the public Render demo empty/read-only; do not send private incident evidence, verifier secrets or untrusted package source to it.



## Current-state reconciliation — merged PR #114 (12 December 2026)

This section supersedes the earlier PR #114 pending/validation snapshots and release state at e5a0c72.

### Main and exact merge verification

- Current main: `3bf432f35f7ec20ff9e87af7e1879c1b6263cdac`; PR #114 is merged.
- Exact pre-merge PR #114 head `75f70f1`: CPU/application suite 525 passed, 11 skipped, one warning; dependency audits, live Redpanda relay, public telemetry, CISA KEV, malicious-package compatibility and OpenSSF admission all passed.
- Exact post-merge main workflows all passed: CPU/application CI [48981878728](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878728), dependency audit [48981878820](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878820), live Redpanda relay [48981878754](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878754), public telemetry [48981878830](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878830), CISA KEV [48981878738](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878738), malicious-package feed [48981878683](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878683), OpenSSF admission [48981878823](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878823), and Sigstore preparation [48981878978](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878978). Public Rekor signing remains opt-in; the signing step was skipped by design.
- Render API deployment `dep-dcel3ftbedkc73buk38g` and dashboard deployment `dep-dcel3ftbedkc73buk3d0` both report `live` on `3bf432f`, one-instance Free web services in Singapore. Direct external HTTP probes were inaccessible from this environment; this is deploy-record verification only.

### PR #114 accepted implementation and limitations

PR #114 adds the opt-in, source-free static candidate evidence bridge; dedicated SOC candidate credentials and private reads; a separate graph API authentication boundary; request-body bounds, privacy-safe logs and per-process rate limiting; deterministic provenance-aware IDs; and a real local loopback HTTP integration test. Candidates remain context only (`static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, no `alert_id`) and cannot independently create or dispose of incidents.

The graph-analysis service is local-only and is not provisioned on Render. The public Render API has not been given a candidate write token and remains read-only and empty. The local integration test does not establish hosted graph-to-SOC E2E or public endpoint availability.

### Dataset and research boundary

OpenSSF admission passed against upstream commit `b7738a9544e02a354cbd39309daf27e27903f38c`: 243,043 reports examined; 36,452 admitted; 77,857 package-version positive observations; 36,451 distinct packages; 362 withdrawn reports excluded. Curated-record SHA-256: `192ce6509f18611a34c5c8b9b7453ed91cc22f181be559a64e9847bbd2088916`. This is positive-only SBOM analyst context, not benign ground truth or a model-performance benchmark.

PR #100 remains a separate draft research branch, synchronized with main and containing literature/methodology documentation only. It screens 20 IEEE works; no balanced, independently adjudicated, rights-cleared benchmark has been admitted. No trained GNN, empirical detector-performance result, causal attack-path reconstruction, arbitrary-hostile-code sandbox, durable hosted evidence retention, tamper-evident audit ledger or actual firewall/quarantine action is claimed.

No billing, paid services, payment methods, local laptop installations or additional Render resources were introduced.


## Current release reconciliation — PR #116 (12 December 2026)

- Main commit: `c9c5020e9806806ca6068c29b1f41a865d34b03b`; PR #116 merged.
- Exact PR #116 head `1437bf860942eb8b1531780cd602a8322987d420` passed the CPU/application suite (525 passed, 11 skipped), dashboard production build, authorized and disabled full-stack smoke, both dependency audits and CISA compatibility before merge. The post-merge main CPU/application, dependency, Redpanda, CISA and Sigstore-preparation workflow groups are green.
- The private candidate inventory is read-only and requires separate `SOC_CANDIDATES_UI_TOKEN` and `SOC_API_READ_TOKEN`; no browser storage or public bundle exposure is used. Runtime validation refuses records that do not remain source-free, context-only, unverified, unscored and without alert IDs.
- Render API and dashboard deployments both report live on `c9c5020` on the existing Free services. Public Render has no configured candidate access credentials, so its candidate API is disabled with HTTP 503 by design. Direct external response testing was not available from this environment; deploy-record verification only.
- PR #100 remains a separate draft research branch. The 20-paper IEEE screen and dataset protocol do not constitute a trained benchmark or empirical detection result.
