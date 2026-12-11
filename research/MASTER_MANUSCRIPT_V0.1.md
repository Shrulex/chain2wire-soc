# Cross-Layer Provenance and Deterministic Evidence Verification for Software-Supply-Chain Security Operations

**Working master manuscript — Version 0.1 — 11 December 2026**

**Authors:** To be completed after author-contribution and affiliation confirmation.  
**Target venue:** Not selected.  
**Submission status:** Not submitted.  
**Evidence status:** Architecture and implementation report with synthetic mechanism evaluation. This is not yet a validated real-world detection study.

> **Scope and claim control.** This manuscript reports the Chain2Wire-SOC prototype as it exists in the repository and the experiments for which machine-readable evidence is available. The public datasets discussed are candidates only; none has passed admission. No public model checkpoint has been trained. The 2,400-pair correlation study and 16-scenario triage ablation use researcher-authored synthetic oracle fixtures. They test mechanisms and failure modes, not operational SOC accuracy, generalisation, analyst productivity, or the claim that the system improves real-world attack detection. Every number below is labelled by its evidence class.

## Abstract

Security operations for software supply chains increasingly span source repositories, build systems, package execution, network telemetry, and deterministic verification. Existing detectors often analyse one layer at a time, while a SOC investigation must decide whether alerts from different layers describe the same activity and whether an automated response is justified. A false causal link can be as damaging as a missed alert: it may attach an unrelated network flow or sandbox result to a code finding and produce an unsupported incident disposition. This paper presents Chain2Wire-SOC, a modular evidence-gated architecture that represents source, build, runtime-flow, and verifier observations as typed records; correlates records using explicit provenance references; stores an auditable incident graph; and applies a deterministic Investigator–Challenger–Judge policy before an alert is escalated, dismissed, or sent for human review. The system also includes code-graph and encrypted-flow model foundations, metadata-only flow-drift observations, Docker/strace package fixtures, a local-EVM verifier, a Kafka-to-SOC relay, a read-only web dashboard, and SARIF export. The learned components are intentionally not described as trained detectors because no external training corpus has been admitted.

We evaluate two distinct mechanisms with synthetic oracle fixtures. A correlation stress experiment generates 2,400 linked and unrelated record pairs across 24 conditions, including NAT rewriting, clock skew, delayed telemetry, missing lineage, weak-identifier collision, and reused build/container identifiers. In this designed matrix, strict build/container conflict-aware matching obtains precision 1.000 and recall 0.750, while a weak PR/commit fallback raises recall to 0.917 with a false-link rate of 0.167. The current broad any-identifier OR policy has a false-link rate of 0.500 on the same fixture. A separate 16-scenario triage fixture records 1.000 agreement with its synthetic disposition oracle for the full policy, compared with 0.500 for a score-threshold baseline and 0.625 for cross-layer scores without verification; the full policy sends 50% of this intentionally ambiguous fixture to human review. These results reveal design trade-offs, not population estimates. Fixed Docker/strace and Foundry controls also distinguish connection attempts, successful sinkhole connections, transferred bytes, and a controlled reentrancy invariant failure. We conclude that typed provenance and deterministic verification provide a testable basis for evidence-disciplined triage, while producer authentication, live broker integration, adversarial isolation, external-data evaluation, and statistical validation remain open requirements.

**Index Terms—** software supply-chain security, provenance graphs, SOC automation, evidence correlation, deterministic verification, encrypted traffic metadata, smart contracts, graph learning, reproducibility.

---

## 1. Introduction

Software supply-chain incidents rarely respect the boundaries between security products. A suspicious package update may be observed by source analysis before a build; a build runner may later execute the package; a host or network sensor may observe outbound communication; and a sandbox may provide an independent observation about whether a controlled exploit condition occurred. The events are produced by different systems, use different schemas, arrive at different times, and may expose different identifiers. A security analyst must decide whether these observations belong to one incident, whether the apparent sequence is causal, and whether the evidence justifies containment.

Three technical problems follow.

First, **cross-layer association is not the same as causality**. A common repository, commit, IP address, five-tuple, scenario identifier, or nearby timestamp can be useful context, but these fields do not all have equal evidential strength. A commit can be built more than once; a container identifier can be reused or observed in a different namespace; a network tuple can recur; and telemetry clocks can drift. A broad “any field matches” policy can improve apparent recall while introducing false links. Provenance-based intrusion detection research has studied graph construction, behavioural relations, and attack-path reconstruction [1]–[4], [25]–[29]. CrossHound, for example, is a close architectural comparator for multi-source provenance correlation and investigation [1]. Chain2Wire-SOC focuses on a different engineering boundary: distinguishing source-lineage evidence from execution-lineage and verifier bindings, rather than treating every matching identifier as equivalent proof.

Second, **detector scores are not independent verification**. Static package analysis, dynamic analysis, encrypted-flow analysis, and graph learning provide useful signals, but none alone proves that a suspected action occurred. Package-analysis research combines static and dynamic evidence [5]–[10]; encrypted-flow studies model traffic without relying on application payload visibility [11]–[16]; smart-contract work combines source, opcode, graph, and rule-based analysis [17]–[22]. These results motivate heterogeneous evidence, but their predictions remain constrained by their labels, environments, and split methodology. In a SOC pipeline, a high anomaly score is not equivalent to an exploit proof, while a sandbox timeout is not evidence of benign behaviour.

Third, **the disposition policy must be fail-safe and auditable**. A false escalation can trigger unnecessary containment; a false dismissal can suppress a real incident. A public research demonstration also has a different trust boundary from an enterprise deployment. The hosted Chain2Wire-SOC demo therefore exposes only seeded synthetic records and read-only endpoints. It does not accept production telemetry or initiate containment. The architecture uses an explicit human-review state for incomplete, contradictory, orphaned, or inconclusive evidence.

This work presents Chain2Wire-SOC as an evidence pipeline rather than a monolithic end-to-end trained classifier. Its purpose is to test whether typed cross-layer provenance, deterministic verification, and explicit abstention can make SOC decisions more defensible. The central research question is:

**Does provenance-conditioned fusion of code-graph evidence, privacy-preserving runtime/flow observations, and independently measured deterministic verification improve multi-stage software-supply-chain and DeFi threat triage compared with isolated detectors and score-only or text-only decision policies?**

That question remains falsifiable and unresolved. The contribution of the current version is an implemented architecture, a reproducible synthetic comparison of association policies, a controlled verifier demonstration, and an explicit research protocol for the external-data work still required.

### 1.1 Contributions

The current prototype makes the following engineering and research contributions.

1. **A typed cross-layer evidence model.** It represents code alerts, encrypted-flow alerts, flow-drift observations, sandbox verdicts, provenance edges, and SOC decisions as separate records. The API and dashboard preserve typed relation labels for source lineage, execution lineage, evidence references, and verifier bindings.
2. **An evidence-gated deterministic triage policy.** Investigator, Challenger, and Judge functions inventory evidence, identify unsupported associations, challenge missing or contradictory verifier information, and choose among escalation, dismissal, or human review. They are deterministic structured-evidence functions, not independent language models.
3. **A comparison of provenance-link policies.** A 2,400-pair synthetic stress protocol compares broad identifier matching, strict conflict-aware build/container matching, weak-identifier fallback, tuple-only and tuple-plus-time baselines, and deliberately unsafe negative controls.
4. **A controlled deterministic verification path.** Fixed Docker/strace and local-EVM fixtures demonstrate how connection attempts, accepted connections, transferred bytes, and a reentrancy invariant result can be distinguished. The fixtures do not establish secure isolation of arbitrary hostile programs.
5. **An end-to-end research demonstrator.** FastAPI, SQLite evidence storage, a Next.js dashboard, a typed Kafka relay, and SARIF export provide a reproducible application path. The public Render services are configured as Free, read-only synthetic demonstrations.
6. **An explicit evidence and dataset-admission boundary.** Repository tests, synthetic results, paper-reported evidence, external dataset measurements, live-system checks, and human-reviewed labels are tracked separately.

### 1.2 Scope

The initial implementation targets software-package and smart-contract risk with cross-layer host/network context. It is not a universal intrusion-detection system and does not claim coverage of all MITRE ATT&CK techniques, malware families, network protocols, or smart-contract weaknesses. The first public implementation is a synthetic read-only demonstration. The research branch contains the method, literature, and experiment evidence; it is deliberately separated from the deployed application branch.

## 2. Background and Related Work

### 2.1 Provenance-based intrusion detection

System-level provenance represents relationships among processes, files, users, and network activity, supporting attack investigation beyond isolated alerts. Prior work studies scalable provenance collection, graph representation learning, semantic enhancement, multi-granularity detection, and attack-path reconstruction [1]–[4], [25]–[28]. FLASH uses provenance graph representation learning for intrusion detection [2], while MPKAN and PORTIA explore semantic and multi-granularity representations [3], [4]. Paradise addresses real-time and distributed provenance-based intrusion detection [25]; Ppin studies behaviour-pattern mining over provenance graphs [26]. Surveys describe the wider design space and its limitations [27], [28].

CrossHound is the closest overall architectural comparator in the current literature review. It correlates multiple provenance sources for APT detection and investigation and reconstructs attack paths [1]. Its tuple/time-based matching is a useful baseline for the Chain2Wire problem, but the identifier semantics differ. A source commit can establish that two records relate to the same source lineage; it does not independently establish that the same binary or runtime execution produced a network flow. Chain2Wire therefore records relation type and keeps ambiguous associations in a review state rather than promoting temporal proximity to causality. This is a proposed evidence discipline, not yet a production trust guarantee: the deployed correlator still retains its backward-compatible broad explicit-key OR rule, and the relation taxonomy labels the type of match without authenticating the producer.

Reproducibility is a further concern. Abrar et al. examine reproducibility of provenance-based intrusion detection using deep learning [29]. This motivates recording source revisions, exact data hashes, group definitions, split procedures, metric definitions, and experiment artifacts. A high score without these details is not independently useful.

### 2.2 Software supply-chain and malicious-package analysis

Package detectors combine static source or dependency analysis with dynamic execution evidence. ProfMal studies synergy between static and dynamic analysis for malicious npm package detection [5]. HERCULE applies program analysis to Python package supply-chain malware [6], while DySec studies dynamic package analysis using runtime instrumentation [7]. One Detector Fits All explores robustness across package and enterprise settings [8]. Other work investigates LLM-based package-update detection and rule/LLM dual validation [9], [10], while IntelGuard connects expert reasoning with LLM detection [24].

These works motivate the Chain2Wire code-side graph and execution evidence, but their target units and labels are not interchangeable. A malicious package release, a package family, a function, a process execution, and a SOC incident are different units. Dataset splits must therefore group package versions, repository lineage, source clones, and related samples. A package detector's false-positive rate cannot be directly compared with an incident-disposition rate. Language-model classification may help explain or prioritise evidence, but text agreement is not a stable provenance relation or a deterministic exploit result. The current Chain2Wire triage pipeline avoids claiming that its deterministic Investigator/Challenger/Judge stages are LLM agents.

### 2.3 Encrypted-flow analysis and concept drift

Encryption limits payload inspection, motivating models that use flow timing, sizes, directions, protocol metadata, and relationships among sessions. HyperVision studies flow-interaction graphs for unknown encrypted malicious traffic [11]; related graph-based work studies encrypted-flow classification [12]. Cross-dataset generalisation and concept drift are central validity concerns in network intrusion detection [13]–[16]. A model may learn collection-specific properties or benign traffic changes rather than an attacker behaviour.

Chain2Wire uses payload-free flow summaries and keeps drift observations as context. A drift signal means that a feature distribution changed; it does not mean that an attack occurred. The system therefore prevents drift-only input from creating an incident or changing an automatic disposition. The current KSWIN experiment uses synthetic drift and injected shift signals. It does not estimate real-world detection delay or false-positive rates. CESNET-QUIC22 is a candidate for chronological protocol/drift evaluation, but its data-use rights and a maliciousness label source remain unresolved. An application/protocol label must not be treated as an attack label.

### 2.4 Smart-contract analysis and deterministic verification

Smart-contract security research includes surveys, source/opcode feature fusion, graph-based vulnerability localisation, and comparative analysis of deep-learning approaches [17]–[22]. These works motivate a contract-side graph representation, but the unit of analysis and the quality of ground truth matter. A tool-voted vulnerability label is not automatically a verified exploit. A source-code finding can identify a risky path without proving that an invariant is violated under a concrete execution.

Chain2Wire adds a deterministic local-EVM verification path for a narrow set of controlled exploit claims. The current Foundry evidence covers one vulnerable reentrancy fixture and one patched control. It is not a general smart-contract verification framework and does not establish coverage across vulnerability families. DIVE and other contract corpora remain candidates pending immutable version, per-file source rights, label audits, and leakage grouping.

### 2.5 SOC triage and language-model assistance

SOC alert classification and prioritisation with LLMs has been studied alongside concerns about reliability and limits [23]. Knowledge-driven package analysis also combines expert reasoning with LLM detection [24]. Chain2Wire takes a conservative approach in the current prototype: the triage functions are deterministic code operating on typed records and verifier states. This makes outputs reproducible and avoids model/API dependency in the core. It also limits what can be claimed: the system has no LLM reasoning result, no human analyst study, and no evidence that it reduces analyst time.

### 2.6 Research gap and positioning

The literature offers strong components for provenance graphs, package detection, encrypted-flow analysis, smart-contract analysis, and SOC prioritisation. The proposed gap is not that these components are individually absent from prior work. It is the **operational and empirical treatment of evidence relationships across source/build/runtime/verifier layers**, with an explicit distinction between source lineage, execution lineage, and verifier binding, and with a conservative disposition policy that abstains when the evidence chain is incomplete.

This claim must be qualified. The present implementation has a relation taxonomy and a separate trust-aware classifier prototype, but it does not yet authenticate event producers or cryptographically bind all evidence references. The 2,400-pair experiment is synthetic. The manuscript therefore positions the contribution as an architecture and controlled mechanism study, not as proof of state-of-the-art detection superiority.

## 3. Problem Formulation

### 3.1 Event model

Let each observation be a typed record:

\[
r_i = (id_i, type_i, time_i, source_i, attributes_i, evidence_i)
\]

where the record identity is unique within the store, type identifies the event schema, time is an observation timestamp, source identifies the producer, attributes contain typed provenance and detector features, and evidence contains references to supporting artifacts. The current record families include:

- source/code alerts with repository, commit, file, language, sink, score, and evidence references;
- encrypted-flow alerts with transport/application protocol labels, a flow feature reference, anomaly score, and optional provenance identifiers;
- flow-drift observations with distribution-change metadata;
- sandbox verdicts with verifier type, verdict, execution metadata, byte-transfer metadata, and evidence references;
- provenance edges and deterministic triage decisions.

The model deliberately keeps a drift observation separate from an alert. It also keeps a sandbox verdict separate from a detector score.

### 3.2 Relation semantics

A relation between records must state what the matched evidence means. The current schema supports four relation types:

- **Source lineage:** a source-level relation such as a shared repository or commit. It identifies common source context but does not establish which build or execution produced a later observation.
- **Execution lineage:** a relationship between a build/container/execution identity and an observation. It is stronger than source context only when the producer's identity namespace and lifecycle are trustworthy.
- **Evidence reference:** two records refer to the same evidence object. This is useful only when the reference is stable, immutable, collision-resistant, and issued within a trustworthy namespace.
- **Verifier binding:** a sandbox or deterministic verifier result is explicitly attached to an alert in the candidate incident chain.

The optional relation type is descriptive. The deployed API preserves the legacy explicit-match relation and existing OR matching behaviour for compatibility. It does not yet decide whether a matching producer is trusted. An independent experimental policy evaluates stricter semantics.

For two records \(r_i\) and \(r_j\), the current broad explicit-key comparator is:

\[
L_{OR}(i,j) = \bigvee_{k \in K} [k(r_i)=k(r_j) \land k(r_i)\ne\varnothing]
\]

where \(K\) contains PR, commit, build, container, and evidence-reference fields as applicable. This maximises opportunities to associate records, but a single shared weak or reused identifier can create a false edge.

A stricter experimental rule requires a shared build/container identifier or exact evidence reference and rejects known strong-identifier conflicts. A weaker fallback permits shared PR/commit identifiers only when stronger execution metadata is absent. These alternatives are measured in Section 8; they are not silently substituted into the production correlator.

### 3.3 Evidence-gated disposition

The SOC policy returns one of three states:

- **ESCALATE_BLOCK:** the incident has a cross-layer code-to-flow edge, a positively verified exploit result bound to that chain, deterministic verifier evidence, no contradictory or orphaned result, and no unresolved Challenger finding.
- **DISMISS_FP:** every relevant linked verifier result is NO_EXPLOIT, present detector scores are below conservative dismissal thresholds, there are no orphaned or contradictory results, and no unresolved challenge remains.
- **NEEDS_HUMAN:** evidence is missing, ambiguous, conflicting, orphaned, inconclusive, timed out, or insufficiently linked.

This policy intentionally favours abstention over unsupported automation. The numeric confidence fields are policy weights, not calibrated probabilities. The project has not performed a calibration study.

### 3.4 Research objectives

The research is organised around five questions:

- **RQ1 — Evidence linkage:** Does explicit and conflict-aware provenance linking improve link precision and auditability compared with tuple/time matching and scenario grouping, and what coverage is lost?
- **RQ2 — Runtime corroboration:** Does an independently linked deterministic verifier reduce unsupported escalation or dismissal compared with score-only and no-verifier policies?
- **RQ3 — Privacy-preserving flow context:** Does payload-free encrypted-flow metadata provide incremental value when linked to code/build provenance, without treating protocol or drift labels as maliciousness?
- **RQ4 — Contract verification:** Can a graph/sink alert combined with a local EVM invariant provide stronger evidence than a static graph score for a defined contract exploit?
- **RQ5 — Operational fit:** What are the latency, resource, coverage, and human-review trade-offs under CPU-only and zero-purchase constraints?

The hypotheses are falsifiable. H1 is refuted if strict provenance rules do not reduce false links on independently labelled cases or if the recall reduction is operationally unacceptable. H2 is refuted if verifier gating does not reduce unsupported dispositions or if it merely shifts all cases to human review. H3–H5 require external or independently labelled data and have not yet been evaluated.

## 4. Threat Model and Security Objectives

### 4.1 Assets

The system is intended to protect the integrity and traceability of source, build, flow, and verifier records; provenance edges and the distinction between source and execution lineage; incident decisions and supporting evidence; dataset manifests, labels, split definitions, and model artifacts; analyst-facing summaries and SARIF output; and service credentials or future telemetry containing private information.

### 4.2 Adversary and capabilities

The threat model includes a malicious package publisher, a compromised dependency, an attacker influencing a build or runtime environment, and an attacker attempting to manipulate the SOC evidence path. Depending on deployment, an adversary may publish a malicious package or update; exploit a build runner or compromise a runtime host; create repeated or conflicting identifier values; delay, reorder, omit, or inject events through a compromised producer; cause network telemetry to be incomplete because of encryption, loss, NAT, clock skew, or sensor gaps; trigger parser errors, oversized input, event floods, or resource exhaustion; attempt to poison analyst feedback or training data; submit a forged or orphaned verifier result; or probe the public read-only dashboard and API for information exposure.

The current work does not assume that all event producers are trusted. Producer authentication and key management remain open design gates. The project also does not assume that a timestamp proves causality or that a container ID is globally unique.

### 4.3 Trust boundaries

The primary boundaries are external source/build/network producers into ingestion; broker into relay; relay into API; API into SQLite; verifier process into evidence store; and API into public dashboard. Each boundary should enforce typed validation, bounded payload sizes, and explicit error semantics. The hosted public demo contains only fixed synthetic records and exposes read-only routes. It is not approved for customer logs, production alerts, credentials, personal data, or source code.

### 4.4 Security objectives

The system aims to preserve original evidence references and producer metadata; reject malformed or schema-invalid records at ingestion boundaries; prevent scenario IDs and timestamps alone from becoming causal edges; prevent an orphaned sandbox verdict from influencing automated disposition; require deterministic verification for automatic escalation; require low detector scores and linked NO_EXPLOIT evidence for automatic dismissal; preserve timeouts, harness errors, inconclusive results, and contradictions as human-review cases; avoid retaining encrypted payload bytes in the flow-analysis path; keep the public demonstration read-only; and make unverified capabilities and deployment limitations visible to the operator.

### 4.5 Out of scope

The current prototype does not provide inline network blocking, endpoint prevention, general-purpose malware detonation, arbitrary-code sandbox isolation certification, production EDR integration, enterprise authentication/SSO, multi-tenancy, 24/7 availability, or a fully trained cross-modal detector. It does not claim that a Docker or unit test proves container-escape resistance. It does not claim that a flow-drift event is malicious. These omissions are material residual risks.

## 5. Chain2Wire-SOC Architecture

### 5.1 Architecture overview

The architecture separates observation, association, verification, decision, and presentation. The pipeline is:

~~~mermaid
flowchart LR
  A[Source and PR events] --> I[Typed ingestion]
  B[Build and container events] --> I
  C[Zeek / encrypted-flow metadata] --> I
  D[Optional drift observations] --> I
  I --> R[Optional Kafka relay]
  R --> S[SQLite evidence store]
  I --> S
  S --> G[Provenance correlator]
  S --> V[Deterministic verifier evidence]
  G --> T[Investigator]
  V --> T
  T --> C2[Challenger]
  C2 --> J[Judge]
  J --> O[Incident record and SARIF]
  O --> API[Read-only research API]
  API --> UI[Next.js SOC dashboard]
~~~

The optional broker/relay is local and opt-in. The current Render deployment does not provision Kafka, Redpanda, Postgres, Redis, a model server, a worker, or the Docker/Foundry lab.

### 5.2 Ingestion and validation

The API accepts typed records through Pydantic-backed request models. Records are stored idempotently in SQLite and conflicting duplicate identities are surfaced rather than silently overwritten. The Zeek and flow adapters preserve metadata needed for later association. The Kafka-to-SOC relay, merged in PR #48, validates messages against the corresponding record schema and forwards accepted records to the SOC evidence API. It commits a source offset only after durable API handling or successful bounded metadata-only quarantine. It does not create an incident or make a triage decision itself.

The relay is designed for at-least-once delivery. Duplicate delivery is therefore expected and must be handled by the idempotent store. Poison messages are quarantined with metadata rather than raw payload content. A live Redpanda v26.3.2 runtime smoke passed in dedicated ephemeral CI runs #10 and #11. Four typed events were persisted; duplicate replay was idempotent; source offsets advanced after durable handling and metadata-only quarantine; raw source records created no incident. This verifies the synthetic local broker-to-relay contract only; production-scale throughput, multi-node resilience, and live SOC outage/recovery remain untested.

### 5.3 Evidence store and provenance graph

SQLite stores records, incident associations, and decisions. The store supports idempotent ingestion and conflict detection. The correlator constructs candidate incidents and explicit provenance edges. The edge relation taxonomy distinguishes source lineage, execution lineage, evidence references, and verifier bindings. A record can participate in an incident without establishing that every other record in the incident is causally connected; the Investigator inspects actual cross-layer edges rather than relying solely on co-occurrence.

The production policy preserves existing broad explicit-key matching for backward compatibility. The research branch compares alternatives and records the trade-off. A later production revision should only replace the current rule after producer namespaces, ID lifecycle, trust guarantees, and false-link cost have been specified and tested.

### 5.4 Code and package analysis

The code-analysis subsystem contains Tree-sitter-based source extraction, static-analysis adapters, code-slice alert schemas, and a heterogeneous graph-model training path. The system can represent source functions, calls, dependencies, sinks, and package context. The graph model is an implementation foundation, not a trained or validated detector in the current evidence record. No public malicious-package corpus has passed the dataset-admission gate and no production checkpoint exists.

Package-side experimentation should start with one ecosystem and one clearly defined label task. It must group versions, repository lineage, shared code, and near-duplicates before splitting. It must report coverage exclusions, including packages that cannot be safely or reproducibly analysed. Arbitrary hostile packages must not be run in the current M4 fixture environment as a substitute for a separately reviewed isolation boundary.

### 5.5 Encrypted-flow and drift analysis

The network path extracts metadata from encrypted flows without retaining application payloads. Features may include packet/flow size summaries, direction, timing, protocol family, and session interaction context. Graph-learning and temporal model foundations exist, but no approved external traffic corpus or trained model checkpoint is available.

KSWIN and gated test-time adaptation are used as drift/adaptation mechanisms. A drift observation is explicitly represented as context. It is not an attack alert and cannot independently create an incident, change a disposition, or justify dismissal. The current drift experiment uses controlled synthetic shifts; it does not estimate real-world detection delay or false-positive rates.

### 5.6 Deterministic package and contract verification

The package verifier uses fixed synthetic fixtures in an ephemeral Linux runner. Its network sinkhole records attempted connections, successfully accepted connections, and transferred bytes separately. A connection attempt or a successful connection without transfer does not automatically satisfy the positive-exploit predicate. The fixed suite includes benign, external-connect-attempt, sinkhole-connect-only, sinkhole-upload, and timeout cases.

The contract verifier uses Foundry and a local EVM to test a narrow invariant. The current controlled fixtures include a vulnerable reentrancy vault and a patched control. The verifier reports whether the invariant was violated under the specified test. It is not a formal proof of contract safety and is not evaluated over a broad contract corpus.

A verifier result only influences automatic disposition when it is explicitly linked to an alert that participates in the cross-layer evidence chain. Orphaned, contradictory, timed-out, or inconclusive results are retained as evidence but cannot justify automatic escalation or dismissal.

### 5.7 Investigator, Challenger, and Judge

The triage workflow is deterministic and consists of three functions:

- **Investigator:** builds an evidence inventory, identifies cross-layer edges, collects explicitly linked verifier results, distinguishes linked from unlinked sandbox evidence, and forms a structured hypothesis.
- **Challenger:** identifies missing explicit links, absent or non-deterministic verification, orphaned verdicts, contradictory PASS_EXPLOIT/NO_EXPLOIT results, and detector/verifier conflicts. Drift is described as context only.
- **Judge:** applies conservative policy conditions. A positive exploit result is not enough if it is orphaned or contradictory; a NO_EXPLOIT result is not enough for dismissal if alert scores remain high or a challenge is unresolved. Other cases require human review.

The optional LangGraph wrapper invokes the same functions. It does not introduce separate LLMs, independent reasoning models, or nondeterministic cloud calls. The confidence values are provisional policy outputs, not probabilities.

### 5.8 Dashboard, API, and output

The FastAPI service exposes incident, evidence, verification, provenance, drift, and SARIF routes. The Next.js dashboard presents an incident overview, incident detail, provenance edges, verifier records, and payload-free drift context. The deployed research demo uses fixed synthetic data, a read-only configuration, ephemeral SQLite, and public HTTPS between the dashboard's server-side route handler and the API. It does not accept live telemetry or permit record ingestion, correlation, or triage mutation. Mutation probes returned HTTP 405 in the recorded hosted verification.

SARIF 2.1.0 export gives a machine-readable security-output path. This is an interoperability feature; the current deployment does not yet provide a production SIEM/SOAR connector, Syslog/CEF stream, STIX/TAXII exchange, or authenticated webhook integration.

## 6. Implementation and Deployment

### 6.1 Software components

The implementation is organised into typed Python packages and a separate Next.js dashboard. FastAPI provides the API boundary; Pydantic schemas define record contracts; SQLite provides the current evidence store; Tree-sitter and analysis adapters support source extraction; PyTorch/PyG are optional model dependencies; Foundry supports the local-EVM verifier; Docker/strace are used in fixed package fixtures; and Kafka-compatible interfaces support optional broker ingestion. The core SOC decision path does not require a paid LLM API.

Dependencies are separated so CPU contract tests can run without installing heavyweight optional model stacks. CI reports optional skips explicitly. The main branch contains a production dashboard build and a loopback integration test that starts the actual FastAPI and Next.js processes together.

### 6.2 CI and evidence classes

The project distinguishes unit and contract tests; synthetic mechanism experiments; Docker/strace fixture execution; Foundry local-EVM fixture execution; local full-stack HTTP tests; live Render deployment/health logs; external public-route smoke tests; and external-dataset or human-reviewed results. These classes are not interchangeable. A passing unit test does not demonstrate a live broker connection; a live health check does not demonstrate model accuracy; a seeded demo does not demonstrate real incident detection.

### 6.3 Dependency security and maintenance

PR #50 added a repository-native, no-subscription security baseline. The main-branch dependency-security workflow installs the project runtime/test set (`[dev,graph,drift,service]`), runs `pip-audit --local --skip-editable`, runs Bandit over first-party Python directories at high severity and high confidence, and resolves the dashboard npm dependency tree before running `npm audit --audit-level=high`. Weekly Dependabot updates are configured for pip, npm, and GitHub Actions.

The merged security change upgraded the test dependency floor to `pytest>=9.0.3,<10` and the build-system setuptools floor to `setuptools>=84.1.0,<85`, following advisories found by the first audit attempt. On main commit `3dd3c8b4fbead6bbe6986f995eb08102e94102c5`, the main CI [run #209](https://github.com/Shrulex/chain2wire-soc/actions/runs/48735272434) passed and the dependency-security [run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/48735272279) passed. The final Python audit reported no known vulnerabilities in the installed set; the Bandit scan passed; and npm audit reported zero high/critical vulnerabilities.

The scope is intentionally explicit. The security workflow does not install the optional heavyweight `gnn`, `llm`, `solidity`, or `soc` extras, so those optional dependency trees need separate installation and audit before a full environment-wide security claim. The dashboard still has no committed `package-lock.json`; the audit resolves a temporary lockfile in the runner. Dependabot PRs are reviewed individually and are not automatically merged. No paid scanner, subscription, external security SaaS, or billing-enabled service is used.

### 6.4 Hosted research demo

The application and dashboard are deployed as two Render Free web services in Singapore. The API uses read-only mode, demo mode, and an ephemeral SQLite path. The dashboard server-side route handlers call the API through its Render external HTTPS URL. The user confirmed that no payment method is attached to the Render workspace. No paid resources, databases, persistent disks, LLM services, or paid compute were added.

The API and dashboard are live on main commit 9f5f38fdac0f5377b4d427fb0bc915ee768adcbb. Render reports both services live on Free plans; API deploy dep-dcdqgvc9v7es73ade3j0 and dashboard deploy dep-dcdqgvc9v7es73ade3ng. Render logs show API /healthz responses returning HTTP 200. The last independent public-route verification remains the earlier 16/16 check from 10 December and has not been repeated after this deployment. The latest recorded independent public-route verifier passed 16/16 checks on 10 December, before the relay merge; it has not been rerun after the 11 December deployment. Both services may spin down when idle and the API's ephemeral database may reset on restart or redeploy. This is a cost-constrained demonstration, not production hosting.

## 7. Experimental Methodology

### 7.1 Experimental stages

The research programme separates five stages:

1. **Engineering acceptance:** typed ingestion, storage, API, dashboard, SARIF, mutation boundary, package/contract fixtures, and relay contracts.
2. **Synthetic provenance and triage mechanisms:** compare link policies and controlled decision ablations with researcher-authored oracle labels.
3. **Package/code model evaluation:** after one package dataset is admitted, train and evaluate static, graph, runtime, and fused baselines.
4. **Encrypted-flow evaluation:** after licence and label review, use session- and chronology-disjoint traffic, with drift separated from maliciousness.
5. **Smart-contract evaluation:** choose a narrow vulnerability family and use independently reviewed exploit proof, source hashes, compiler metadata, and family-disjoint splits.

Only Stage 1 and portions of Stage 2 have executable evidence in the current repository. Stages 3–5 remain blocked on data rights, label quality, execution safety, or training work.

### 7.2 Correlation stress protocol

The v0.3.0 protocol generates 100 synthetic groups, each with 24 conditions: 12 oracle-linked and 12 unrelated pairs, for 2,400 pairs total. It uses only RFC 5737 documentation IP ranges and no real hosts, payloads, packets, exploits, or malware. Conditions include shared PR/commit/build/container identifiers; NAT-rewritten tuples; clock skew and delayed telemetry; partial identifiers and missing lineage; build-only and container-only links; commit-only and PR-only weak links; exact evidence-reference matches; tuple reuse and endpoint reuse; shared weak identifiers across different builds; reused container identifiers with conflicting build context; evidence-reference matches that conflict with stronger identifiers; and scenario-only or timestamp-only negative controls.

The compared methods are the current broad explicit-identifier OR policy; strict build/container conflict-aware matching; strict matching with weak PR/commit fallback; tuple-only matching; tuple plus a 30-second time window; and scenario-only/timestamp-only negative controls. The 30-second window is a synthetic comparator parameter, not a reproduction of every prior system's configuration.

A separate three-state policy labels pairs VERIFIED_LINK, NEEDS_HUMAN, or NO_LINK. A review candidate is not added as a causal graph edge. The experiment uses a fixed seed of 42 and reports aggregate, per-condition, and pair-level metrics. It does not establish a population confidence interval or statistical significance.

### 7.3 Triage ablation fixture

The M6 SOC fixture contains 16 cases: four labelled attacks, four labelled benign cases, and eight intentionally ambiguous cases. It compares a score-threshold baseline; cross-layer score aggregation without the deterministic verifier gate; and the full Investigator/Challenger/Judge policy. The fixture includes linked and unlinked verifier outcomes, missing verification, contradictions, and ambiguous provenance. Ground truth is researcher-authored for each synthetic scenario. Because the fixture is small and deliberately constructed to exercise policy branches, the result is a mechanism test only. The planned expanded Stage 2 study still needs additional baseline variants, perturbations, repeated seeds where appropriate, and independently labelled evidence before publication claims about decision improvement.

### 7.4 Deterministic verification experiment

The Docker/strace experiment executes five repository-owned fixed fixtures on an ephemeral GitHub-hosted Linux runner: BENIGN, EXTERNAL_CONNECT_ATTEMPT, SINKHOLE_CONNECT_ONLY, SINKHOLE_UPLOAD, and TIMEOUT. The Foundry experiment executes a vulnerable and patched reentrancy vault fixture in a local EVM. These are positive/negative controls for verifier semantics. They are not samples from a malware or smart-contract population and do not certify arbitrary hostile-code isolation.

### 7.5 Dataset admission

No external corpus is admitted as of 11 December 2026. The dataset admission register separates tasks because no single candidate currently provides the complete source → build → runtime-flow → verifier chain with independently reviewed labels.

Candidate sources include DIVE for smart-contract security, Datadog's malicious software package repository for package-side analysis, CESNET-QUIC22 for benign encrypted-flow background and drift, and selected SmartBugs material for weakly supervised exploration. Each candidate remains blocked until immutable release identity, licensing, file/source rights, label semantics, checksums, leakage groups, and safe acquisition are reviewed. In particular, tool-voted labels are not manual ground truth; a contract not labelled vulnerable is not thereby proven secure; APP labels and drift observations are not maliciousness labels; source code in a repository with a dataset-level licence may still carry separate third-party rights; and SmartBugs Wild must not be treated as ground-truth malicious without independent audit.

The full dataset protocol requires source URL, release/commit, licence, verification status, SHA-256, label policy, feature version, group identity, and train/validation/test split semantics. Training is blocked if the dataset manifest is not explicitly approved and hash-bound to the exact data.

### 7.6 Metrics

For a binary link or detector task, precision, recall, F1, false-link rate, and missed-link rate are reported with confusion counts. The false-link rate is defined as FP/(FP+TN) over oracle-unrelated pairs in the synthetic correlation matrix. The missed-link rate is FN/(TP+FN) over oracle-linked pairs.

For triage, metrics include disposition accuracy, false escalations, false dismissals, human-review rate, and the full confusion matrix. For deterministic verification, the report records verdicts, attempted connections, accepted connections, transferred bytes, harness errors, timeouts, and contradictions. For model evaluation after dataset admission, the preregistered plan prioritises PR-AUC, macro-F1, recall at a fixed low FPR, per-class metrics, calibration, group-level uncertainty, training/inference time, and operational latency. Thresholds must be selected on validation data only and frozen before test evaluation.

## 8. Results

### 8.1 Synthetic cross-source correlation stress

The v0.3.0 experiment completed with 19/19 tests passing and produced 2,400 pairs, balanced between 1,200 oracle-linked and 1,200 unrelated pairs. The machine-readable record is research/evidence/correlation-triage-stress-2026-12-10-seed42.json; [research workflow run #12](https://github.com/Shrulex/chain2wire-soc/actions/runs/48599525566) uploaded artifact 16431365855 (SHA-256 03afda33b40057b87813cc95c126751ba02364384a77b616d3552ee1dd13d64f). Table 1 reports the observed result in this researcher-authored matrix.

**Table 1. Correlation policy results on the synthetic 2,400-pair matrix.**

| Policy | TP | FP | FN | TN | Precision | Recall | F1 | False-link rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Current explicit-ID OR | 1,100 | 600 | 100 | 600 | 0.647 | 0.917 | 0.759 | 0.500 |
| Strict build/container conflict-aware | 900 | 0 | 300 | 1,200 | 1.000 | 0.750 | 0.857 | 0.000 |
| Strict + weak PR/commit fallback | 1,100 | 200 | 100 | 1,000 | 0.846 | 0.917 | 0.880 | 0.167 |
| Tuple only | 1,000 | 500 | 200 | 700 | 0.667 | 0.833 | 0.741 | 0.417 |
| Tuple + 30-second window | 800 | 200 | 400 | 1,000 | 0.800 | 0.667 | 0.727 | 0.167 |
| Scenario-only negative control | 1,200 | 1,200 | 0 | 0 | 0.500 | 1.000 | 0.667 | 1.000 |
| Timestamp-only negative control | 1,000 | 900 | 200 | 300 | 0.526 | 0.833 | 0.645 | 0.750 |

The broad explicit-ID OR policy recalls 91.7% of linked synthetic pairs but also produces 600 false links among 1,200 unrelated pairs. The strict build/container comparator produces no false links in this designed matrix but misses 25% of linked pairs. The weak fallback recovers recall to 91.7% while reintroducing 200 false links. The F1 maximum in this fixture is 0.880 for the weak fallback; this does not imply that it is the safest operational policy, because the relative cost of false causal edges may be much higher than the cost of sending an association for review.

The result supports a three-state design rather than a single binary rule. Table 2 shows how the separate policy classified the same synthetic matrix.

**Table 2. Three-state disposition of synthetic provenance pairs.**

| Disposition | Pair count | Oracle-linked | Oracle-unrelated |
|---|---:|---:|---:|
| VERIFIED_LINK | 900 | 900 | 0 |
| NEEDS_HUMAN | 1,100 | 300 | 800 |
| NO_LINK | 400 | 0 | 400 |

All 900 VERIFIED_LINK pairs were oracle-linked in the designed matrix. However, the NEEDS_HUMAN state contains 800 oracle-unrelated pairs and 300 oracle-linked pairs. This is intentional: the policy preserves ambiguity rather than converting weak or conflicting matches into graph edges. These figures are not an estimate of analyst queue precision because the generator and labels were designed by the researchers.

The key failure modes are specific. The current OR rule false-links records when weak identifiers collide or when execution identifiers are reused. The strict rule misses commit-only, PR-only, and missing-lineage linked cases. Tuple matching suffers from NAT, repeated tuples, endpoint reuse, and timing assumptions. Scenario-only grouping is a deliberately unsafe negative control. A production policy must therefore authenticate producers, define identity namespaces and lifecycle, and report coverage losses before it changes the current correlator.

### 8.2 Synthetic triage ablation

The 16-scenario M6 fixture compares score-only, cross-layer scores without verifier, and the full deterministic policy. The saved report is docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md; [workflow run #69](https://github.com/Shrulex/chain2wire-soc/actions/runs/47489680610) records fixture SHA-256 bb156146a07d443cb68ceaf2c299750c9a14582d5d1cf746242031c4b078c8de and artifact ZIP SHA-256 55e8f8ab09a72b9a171f0adb941ec55f70f1ccf70e269582530cf43d246b7db3. Table 3 reports the saved synthetic result.

**Table 3. SOC disposition on the 16-scenario synthetic oracle fixture.**

| Policy | Accuracy | False escalations | False dismissals | Human-review rate |
|---|---:|---:|---:|---:|
| Score threshold only | 0.500 | 4 | 4 | 0.000 |
| Cross-layer scores without verifier | 0.625 | 3 | 3 | 0.125 |
| Full Investigator/Challenger/Judge | 1.000 | 0 | 0 | 0.500 |

The full policy agrees with the fixture's expected disposition for all 16 cases and sends eight of the 16 cases to human review. The score-only baseline makes four false escalations and four false dismissals, while score aggregation without verification makes three of each. These outcomes show that the implementation exercises the intended policy branches on the designed fixture. They do not demonstrate operational false-positive reduction. The fixture includes only four attack and four benign cases, and the oracle labels were authored alongside the test conditions; the perfect agreement is therefore not an independent test-set result. The next stage should expand challenge-specific ablations and perturbations, then use independently adjudicated evidence.

### 8.3 Additional M6 synthetic mechanism checks

M6-E1 compared explicit-identifier matching with scenario-only grouping on a 16-pair synthetic fixture containing 14 labelled cross-layer links and two unrelated code/flow pairs. Explicit matching produced 14 true positives, no false positives, no false negatives, and two true negatives (precision, recall, and F1 all 1.000). Scenario-only grouping produced 14 true positives and two false positives (precision 0.875, recall 1.000, F1 0.933). The result demonstrates that the explicit identifiers separate the two designed unrelated cases; 16 synthetic pairs are not a meaningful detector benchmark.

M6-E3 tested a gated feature test-time-adaptation mechanism on an injected-shift fixture. Frozen normalization flagged 40/40 benign examples (false-positive rate 1.000), while the gated adapter flagged 0/40 (false-positive rate 0.000); both retained 10/10 attack recall. The adapter accepted 40 trusted benign updates supplied by the fixture and rejected 10 untrusted attack updates. The shift was injected by the test harness and River KSWIN was not used to detect it. These figures therefore show behaviour of a synthetic update gate, not real concept-drift detection, generalisation, or operational false-positive reduction.

### 8.4 Fixed Docker/strace verification fixtures

The Docker/strace workflow [#21](https://github.com/Shrulex/chain2wire-soc/actions/runs/48554421499) passed 20 tests and exercised five repository-owned fixtures. The recorded artifact has SHA-256 587af40519850aa9a4add70db98fdf3a751d27689a711019b1c411e02cb75109. The observed cases were:

| Fixture | Attempted connection | Accepted connection | Bytes transferred | Verdict |
|---|---|---|---:|---|
| BENIGN | None | None | 0 | NO_EXPLOIT |
| EXTERNAL_CONNECT_ATTEMPT | Documentation-address attempt | None | 0 | NO_EXPLOIT |
| SINKHOLE_CONNECT_ONLY | Local sinkhole | Yes | 0 | NO_EXPLOIT |
| SINKHOLE_UPLOAD | Local sinkhole | Yes | 39 | PASS_EXPLOIT |
| TIMEOUT | None recorded | None | 0 | TIMEOUT |

The fixture differentiates an attempted connection from a successful connection and a positive byte transfer. The timeout remains a TIMEOUT, not a benign verdict. The 39-byte upload is a controlled synthetic transfer to a local sinkhole; it is not evidence of malware exfiltration in a real environment. The suite does not establish arbitrary hostile-code isolation, container-escape resistance, or production-grade sandbox hardening.

### 8.5 Foundry local-EVM verification

The Foundry workflow [#6](https://github.com/Shrulex/chain2wire-soc/actions/runs/48554343795) passed 10 tests across two controlled vault fixtures; the recorded artifact ZIP SHA-256 is 72e0d57777eb5fd22959ea4c22e1ef8e4b55d989ed05dc6cfe482a25e4a695ea. The vulnerable reentrancy vault violated the selected unauthorized-owner-balance invariant and returned PASS_EXPLOIT. The patched vault preserved the tested invariant and returned NO_EXPLOIT. The measured execution times in the recorded run were 517 ms and 51 ms respectively. These timings depend on the hosted runner and test harness; they are not general performance measurements. The experiment covers one controlled reentrancy pattern, not all reentrancy variants or smart-contract vulnerability classes.

### 8.6 Live synthetic Kafka-to-SOC runtime verification

The dedicated runtime workflow [run #10](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737032703) and its final repeat [run #11](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737386128) passed using Redpanda v26.3.2, the actual ingestion API, SOC API and relay containers, and fixed synthetic messages. The verifier observed four typed records stored in the SOC evidence database: a pull request, build scenario, Zeek connection and flow-drift observation. The drift observation remained context only, and the API reported zero incidents from those raw source records alone.

The test then re-published the same PR event directly to the broker. The SOC database retained exactly one record for that ID and the relay consumer group's committed offset advanced to 2 on the PR topic. A schema-invalid poison message was then published. The relay wrote a quarantine envelope containing the event ID, source topic/partition/offset, payload SHA-256, payload byte count and bounded failure reason, without copying the raw sentinel payload. Only after quarantine publication succeeded did the PR-topic offset advance to 3. The local test removed all containers and volumes after completion.

The runtime test exposed and fixed a real offset-commit defect: kafka-python 2.3.x requires an integer leader_epoch; passing None raised ValueError during OffsetCommit serialization. The relay now uses -1, Kafka's unknown-epoch sentinel, while retaining a two-field fallback for older supported versions. The same integration work updated the local Redpanda image from the end-of-life 24.2 line to v26.3.2, used dev-container mode and explicit Kafka/RPC addresses, corrected the Admin API health check, and fixed the shared service Dockerfile to copy all declared Python packages.

These results support the tested synthetic at-least-once delivery, duplicate idempotency, offset-commit and poison-message quarantine contract. They do not establish real incident detection, production-scale throughput, multi-node resilience, producer authentication, live SOC outage/recovery, or production broker operation. The broker remains local/CI only and is not deployed on Render.

### 8.7 End-to-end software and deployment checks

The post-merge main CI [run #202](https://github.com/Shrulex/chain2wire-soc/actions/runs/48730504392) on commit b3f4b76 passed 295 tests, with 11 optional tests skipped and one warning. The eight synthetic M8 cases passed, the Next.js production dashboard built, and CI started the real FastAPI and Next.js processes together to test the read-only route path over loopback HTTP. The hosted Render services were configured as Free web services and were both reported live on the same commit. Render logs show the API process starting and repeated /healthz responses returning HTTP 200, and the dashboard reporting Ready and live.

The latest recorded external public-route verifier before this deployment passed 16/16 checks on 10 December: public GET routes returned 200 and four mutation probes returned 405. It has not been rerun after the 11 December deployment. The hosted application continues to seed eight synthetic scenarios and seven incidents; it is not a live detector. These checks establish application and deployment behaviour, not real-world detection accuracy, multi-tenant security, or durable evidence retention.

### 8.8 No external-data model results

No external dataset is admitted, no public checkpoint is trained, and no end-to-end detector result is available. The code-graph GNN, encrypted-flow model, and TTA machinery are implementation foundations only. No PR-AUC, macro-F1, low-FPR recall, cross-dataset generalisation, calibration, concept-drift detection delay, or real attack recall can be reported for Chain2Wire-SOC at this stage. These metrics must remain blank rather than be inferred from synthetic mechanism tests or paper-reported results.

## 9. Discussion

### 9.1 Evidence quality over raw correlation coverage

Table 1 illustrates that a correlation policy cannot be selected by F1 alone without considering the consequences of a false causal link. In the synthetic matrix, strict build/container matching has perfect precision at the cost of 25% missed links. Weak fallback improves recall but creates false links. A human-review state provides a middle path: it retains potential relationships for analyst inspection without promoting them to verified edges. This supports the architecture's emphasis on typed relations and explicit uncertainty.

However, this conclusion is conditional on the synthetic case generator. The next external evaluation must establish whether producer identities are stable and authenticated, whether build/container fields are present consistently, and whether evidence references are immutable. If a production source can forge its own identifiers, a strict match can still be wrong. Identity equality is not equivalent to trusted attestation.

### 9.2 Deterministic verification and conservative dispositions

The package and EVM fixtures show that a verifier can expose concrete facts that a score cannot: an attempted connection, a successful sinkhole connection, bytes received by the sinkhole, or a tested invariant violation. This is valuable for evidence-backed triage because it constrains what the Judge may claim. Yet the current controlled cases are narrow. A real sandbox must withstand hostile parser inputs, system-call abuse, CPU/memory exhaustion, filesystem pressure, network escape attempts, kernel attack surface, and container-runtime misconfiguration. The current Docker fixtures are not such a security proof.

The triage pipeline should therefore remain conservative. An inconclusive verifier, orphaned result, or contradictory pair must remain a human-review case. The policy is designed to prevent unsupported decisions; it has not yet been evaluated with human analysts or production alert volumes.

### 9.3 AI/ML is a supporting subsystem, not a completed result

The project includes graph extraction, model interfaces, traffic feature pipelines, and guarded adaptation. This is not enough to claim a functioning trained AI detector. A model contribution becomes scientifically supportable only after dataset admission, leakage-aware splitting, baseline training, frozen thresholds, independent test evaluation, per-class analysis, calibration, and ablation. The architecture should remain modular so that a model can be replaced without changing provenance and verifier semantics.

A simple and strong baseline must be attempted before complex graph models. If a tuned tree-based model or deterministic rule performs comparably to a GNN, the simpler model may be preferable because of lower compute, easier audit, and reduced deployment risk. Cross-dataset evaluation is especially important for encrypted traffic because collection artifacts can dominate apparent accuracy [13], [14], [29].

### 9.4 Operational deployment trade-offs

The current Free hosted demonstration trades durable storage and continuous availability for a zero-purchase deployment. Render Free services may spin down when idle, and the API uses ephemeral SQLite storage that can reset on restart or redeploy. No production telemetry should be sent to this environment. A production SOC would require authentication, authorisation, durable storage, retention policy, backups, audit logging, multi-tenant isolation where appropriate, monitoring, rate limiting, and an incident-response plan.

The broker relay is not deployed to Render. It is an opt-in local/CI integration; its synthetic Redpanda v26.3.2 topic-to-SOC path has passed runtime smoke runs #10 and #11, including duplicate replay, committed offsets and metadata-only quarantine. A successful local broker test does not establish production broker availability or production telemetry ingestion. Similarly, the current public route check is read-only and synthetic; it does not validate the entire live production ingestion path.

### 9.5 What would change the conclusion

The central hypothesis would gain support only if the integrated method outperforms carefully aligned baselines on independently labelled data, with group-disjoint and chronological splits, and if the benefit remains after accounting for review rate, coverage, latency, and resource cost. It would be weakened or refuted if provenance edges do not improve linkage precision over a well-tuned tuple/time comparator; strict identity rules miss too many true links for practical investigation; verifier gating does not reduce unsupported decisions; gains disappear under group-disjoint or future-time testing; model scores are driven by dataset or collector artifacts; false positives per operational event volume remain too high; or resource/isolation costs outweigh measured benefit. A negative result would still be useful if the experiment is reproducible and the failure mechanisms are explained.

## 10. Limitations and Threats to Validity

### 10.1 Construct validity

The synthetic oracle labels represent controlled relationships, not the uncertain labels found in enterprise telemetry. The meaning of “same incident,” “same execution,” and “verified exploit” must be fixed before measuring any real system. The three-state labels also reflect a researcher-defined policy and do not substitute for analyst adjudication.

### 10.2 Internal validity

The synthetic generator, comparators, and labels are researcher-controlled. The 2,400 pairs cover multiple conditions but are not independent naturally occurring incidents. The 16-case triage fixture is small and deliberately separable. No formal significance test or population confidence interval is justified. Thresholds and policy rules are not learned from a held-out population.

### 10.3 External validity

No external dataset is admitted. The experiments do not establish performance across real networks, package ecosystems, contracts, cloud environments, endpoint fleets, or attack families. The hosted demonstration contains only seeded synthetic data. The 24-condition correlation matrix and the verifier fixtures are mechanism tests, not representative traffic.

### 10.4 Dataset and label validity

Candidate datasets may have weak labels, selection bias, clone leakage, unclear third-party source rights, collection-era bias, or no maliciousness label. The admission process must record the exact release, licence, source rights, hashes, label semantics, duplicates, family groups, and exclusions before training.

### 10.5 Implementation and operational validity

The Kafka relay has passed contract tests and a synthetic live Redpanda v26.3.2 broker runtime smoke (four topic types, idempotent replay, committed offsets and metadata-only quarantine) in an ephemeral runner. Live SOC outage/recovery, multi-node resilience, production-scale throughput and producer authentication remain unverified. Producer identity is not cryptographically authenticated by the current relation taxonomy. The sandbox fixtures do not establish arbitrary hostile-code isolation. The public demo is unauthenticated but read-only and synthetic; it is not suitable for production telemetry. The hosted services have ephemeral storage and free-tier availability constraints.

### 10.6 Conclusion validity

No real-world detection improvement, analyst-effort reduction, calibrated probability, zero-day detection, or universal attack coverage is claimed. The result tables report only the synthetic experiments described. Future performance claims require independently labelled data, appropriate statistical units, controlled baselines, uncertainty intervals, and reproducible artifacts.

## 11. Ethics, Privacy, and Dual-Use Considerations

The public demo uses synthetic metadata and blocks mutation routes. Flow analysis is designed to retain metadata rather than encrypted payloads. The research branch does not currently include external customer telemetry or private package samples. Dataset acquisition must respect source licences, third-party code licences, terms of use, privacy law, and institutional research requirements. A contract or package flagged by a tool must not be publicly accused without appropriate verification and responsible disclosure.

The system is dual-use: provenance correlation, package analysis, and sandbox verification can assist defenders, but they can also help an attacker understand monitoring boundaries. The project therefore avoids including working malware, destructive payloads, real credentials, or production exploit infrastructure in its public fixtures. Results should be published with sufficient methodology for reproduction without exposing private telemetry or providing an operational evasion playbook.

No formal human-subject study has been conducted. No analyst productivity or cognitive-load claim is made. Before a future analyst study, the protocol must define participant consent, data handling, workload, evaluation tasks, and institutional ethics requirements.

## 12. Reproducibility and Artifact Availability

The repository records source code, test fixtures, experiment protocols, exact machine-readable synthetic evidence, CI run identifiers, artifact hashes, dataset-admission policy, and a claim/evidence ledger. The primary synthetic correlation experiment is reproducible with the research-branch commands:

~~~bash
python -m unittest discover -s tests -p 'test_correlation_stress.py' -v
python -m eval.run_correlation_stress --seed 42 --replicates 100 --tuple-window-seconds 30 --output-dir artifacts/research/correlation
~~~

The current M6 synthetic ablations run with:

~~~bash
python -m eval.run_ablations --seed 42 --output-dir artifacts/ablations/m6
~~~

The repository should preserve the tested commit SHA and workflow run; Python and Node versions; fixture version and SHA-256; raw pair-level or per-scenario result files; metric definitions and denominator counts; optional-test skip reasons; all failed or inconclusive runs; dataset manifest and immutable archive hashes after admission; feature and model versions after training; and threshold-selection procedure and random seeds.

GitHub artifact retention is time-bounded; permanent replication should rely on content hashes and tracked source/manifests rather than an expiring CI artifact alone. The manuscript's quantitative claims must be regenerable from the recorded version or backed by an immutable released artifact.

## 13. Conclusion

Chain2Wire-SOC implements a modular evidence pipeline for associating source, build, encrypted-flow, and verifier observations and for applying a conservative deterministic SOC disposition policy. The prototype separates source lineage from execution and verifier relations, preserves inconclusive outcomes, prevents drift-only observations from becoming attack alerts, and provides a read-only dashboard with SARIF export. Controlled Docker/strace and Foundry fixtures demonstrate narrow verifier semantics. A synthetic correlation stress study exposes a clear precision/recall trade-off between broad identifier matching, strict conflict-aware matching, and weak fallback; a separate synthetic triage fixture exercises the full deterministic policy and its human-review outcome.

The evidence is not sufficient to conclude that cross-layer fusion improves real-world detection or reduces operational false positives. No external corpus is admitted, no public model is trained, producer identity is not yet authenticated, the broker runtime result is limited to synthetic local delivery/quarantine tests, and arbitrary-code isolation is not certified. The immediate research path is therefore to complete the producer trust contract, exercise the broker relay, admit one rights-cleared dataset for a narrowly scoped subsystem task, run leakage-aware baselines and ablations, and report failures and uncertainty. The central hypothesis remains open to confirmation or refutation.

---

## References

The numeric order below matches the scoped bibliography in the 29-reference BibTeX file. Publisher metadata, venue details, and full-text screening must be rechecked against the final target venue before submission. Cited papers' numerical results belong to their original experiments and are not reproduced as Chain2Wire-SOC results.

[1] J. Gui, Y. Zhou, X. Zhu, X. Li, X. Xu, C. Hua, and P. Du, “CrossHound: Multi-Source Provenance Correlation for Advanced Persistent Threat Detection and Investigation,” *IEEE Transactions on Information Forensics and Security*, vol. 21, pp. 8750–8765, 2026. doi: 10.1109/TIFS.2026.3734719.

[2] M. U. Rehman, H. Ahmadi, and W. U. Hassan, “FLASH: A Comprehensive Approach to Intrusion Detection via Provenance Graph Representation Learning,” in *Proc. IEEE Symposium on Security and Privacy*, 2024. doi: 10.1109/SP54263.2024.00139.

[3] Z. Wang, D. Du, Y. Qi, W. Yan, X. Yang, B. Jiang, and Z. Lu, “MPKAN: APT Attack Detection on Audit Logs via Graph Semantic Enhancement,” in *Proc. 28th Int. Conf. on Computer Supported Cooperative Work in Design*, 2025. doi: 10.1109/CSCWD64889.2025.11033314.

[4] Y. Ren, H. Chen, H. Wang, Y. Chen, Z. Zhou, C. Si, and Q. Liu, “PORTIA: A Multi-Granularity APT Detection Model Based on Provenance Graphs,” in *Proc. Int. Joint Conf. on Neural Networks*, pp. 5215–5223, 2025. doi: 10.1109/IJCNN64981.2025.11228350.

[5] Y. Huang, W. Zheng, S. Wu, B. Chen, Y. Lu, Z. Zhou, Y. Cao, X. Li, and X. Peng, “ProfMal: Detecting Malicious NPM Packages by the Synergy between Static and Dynamic Analysis,” in *Proc. 40th IEEE/ACM Int. Conf. on Automated Software Engineering*, pp. 419–431, 2025. doi: 10.1109/ASE63991.2025.00042.

[6] R. Shariffdeen, B. Hassanshahi, M. Mirchev, A. El Husseini, and A. Roychoudhury, “Detecting Python Malware in the Software Supply Chain with Program Analysis,” in *Proc. IEEE/ACM Int. Conf. on Software Engineering: Software Engineering in Practice*, 2025. doi: 10.1109/ICSE-SEIP66354.2025.00024.

[7] S. T. Mehedi, C. Islam, G. S. Ramachandran, and R. Jurdak, “DySec: A Machine Learning-Based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem,” *IEEE Transactions on Information Forensics and Security*, vol. 21, pp. 1316–1331, 2026. doi: 10.1109/TIFS.2026.3654388.

[8] B. Montaruli, L. Compagna, S. E. Ponta, and D. Balzarotti, “One Detector Fits All: Robust and Adaptive Detection of Malicious Packages from PyPI to Enterprises,” in *Proc. Annual Computer Security Applications Conf.*, pp. 550–565, 2025. doi: 10.1109/ACSAC67867.2025.00053.

[9] E. Wyss, D. Tassio, L. De Carli, and D. Davidson, “Evaluating LLM-Based Detection of Malicious Package Updates in npm,” in *Proc. Research in Attacks, Intrusions and Defenses*, pp. 678–692, 2025. doi: 10.1109/RAID67961.2025.00047.

[10] Z. Cai, Y. Cai, T. Leng, H. Zhou, X. Xie, Y. Sun, Y. Chai, and J. Qiu, “MalGuard: Malicious Package Detection Based on Dual Validation of Rule Scanning and Large Language Model,” in *Proc. 10th IEEE Int. Conf. on Data Science in Cyberspace*, pp. 287–294, 2025. doi: 10.1109/DSC67331.2025.00044.

[11] C. Fu, Q. Li, and K. Xu, “Flow Interaction Graph Analysis: Unknown Encrypted Malicious Traffic Detection,” *IEEE/ACM Transactions on Networking*, vol. 32, no. 4, pp. 2972–2987, 2024. doi: 10.1109/TNET.2024.3370851.

[12] T.-L. Huoh, Y. Luo, P. Li, and T. Zhang, “Flow-Based Encrypted Network Traffic Classification With Graph Neural Networks,” *IEEE Transactions on Network and Service Management*, vol. 20, no. 2, pp. 1224–1237, 2023. doi: 10.1109/TNSM.2022.3227500.

[13] M. Cantone, C. Marrocco, and A. Bria, “Machine Learning in Network Intrusion Detection: A Cross-Dataset Generalization Study,” *IEEE Access*, vol. 12, pp. 144489–144508, 2024. doi: 10.1109/ACCESS.2024.3472907.

[14] M. Komarchesqui et al., “A Comprehensive Survey on Concept-Drift-Resilient Network Intrusion Detection Systems,” *IEEE Access*, vol. 14, pp. 69689–69718, 2026. doi: 10.1109/ACCESS.2026.3691262.

[15] F. M. Anis, M. Alabdullatif, S. Aljbli, and M. Hammoudeh, “A Survey on the Applications of Deep Learning in Network Intrusion Detection Systems to Enhance Network Security,” *IEEE Access*, vol. 13, pp. 185357–185373, 2025. doi: 10.1109/ACCESS.2025.3624952.

[16] J. Yuan, Y. Yang, and M. Wang, “DSALSTM: A Concept Drift-Adaptive LSTM Framework for Real-Time Network Intrusion Detection,” in *Proc. 7th Int. Conf. on Frontier Technologies of Information and Computer*, pp. 23–29, 2025. doi: 10.1109/ICFTIC68075.2025.11324708.

[17] H. Zhu, L. Yang, L. Wang, and V. Sheng, “A Survey on Security Analysis Methods of Smart Contracts,” *IEEE Transactions on Services Computing*, vol. 17, no. 6, pp. 4522–4539, 2024. doi: 10.1109/TSC.2024.3463394.

[18] L. Duan, L. Yang, C. Liu, W. Ni, and W. Wang, “A New Smart Contract Anomaly Detection Method by Fusing Opcode and Source Code Features for Blockchain Services,” *IEEE Transactions on Network and Service Management*, vol. 20, no. 4, pp. 4354–4368, 2023. doi: 10.1109/TNSM.2023.3278311.

[19] B. Wang et al., “ContractScanner: Detecting and Localizing Vulnerabilities of Smart Contracts via Graph-Based Semantic Modeling of Source Code,” *IEEE Transactions on Network Science and Engineering*, vol. 13, pp. 4093–4106, 2026. doi: 10.1109/TNSE.2025.3583926.

[20] H. Liu, Y. Tong, S. Ji, and P. Zhang, “Smart Contract Reentrancy Vulnerability Localization Using Explainable Graph Neural Networks,” in *Proc. 49th IEEE Annual Computers, Software, and Applications Conf.*, pp. 1126–1135, 2025. doi: 10.1109/COMPSAC65507.2025.00145.

[21] T. E. Ajibola, O. T. Adeniran, and P. Taiwo, “SmartPattern: A Machine Learning Framework for Detecting Reentrancy Vulnerabilities in Blockchain Smart Contracts,” in *Proc. 59th Annual Conf. on Information Sciences and Systems*, pp. 1–6, 2025. doi: 10.1109/CISS64860.2025.10944738.

[22] M. Bresil, P. Prasad, M. S. Sayeed, and U. A. Bukar, “Deep Learning-Based Vulnerability Detection Solutions in Smart Contracts: A Comparative and Meta-Analysis of Existing Approaches,” *IEEE Access*, vol. 13, pp. 28894–28919, 2025. doi: 10.1109/ACCESS.2025.3532326.

[23] M. Rieger, A. Shah, A. Alam, and M. J. Hossain, “Possibilities and Limitations of Using Large Language Models for Alert Classification and Prioritisation in Security Operations Centers,” *Expert Systems with Applications*, vol. 331, Art. no. 133194, 2026. doi: 10.1016/j.eswa.2026.133194.

[24] W. Guo et al., “Bridging Expert Reasoning and LLM Detection: A Knowledge-Driven Framework for Malicious Packages,” in *Proc. ACM Web Conf.*, pp. 3554–3565, 2026. doi: 10.1145/3774904.3792083.

[25] Y. Wu et al., “Paradise: Real-Time, Generalized, and Distributed Provenance-Based Intrusion Detection,” *IEEE Transactions on Dependable and Secure Computing*, vol. 20, no. 2, pp. 1624–1640, 2023. doi: 10.1109/TDSC.2022.3160879.

[26] D. Liu et al., “Ppin: Anomaly-Based Intrusion Detection on Provenance Graph via Behavior Pattern Mining,” *IEEE Transactions on Dependable and Secure Computing*, vol. 23, no. 5, pp. 11084–11100, 2026. doi: 10.1109/TDSC.2026.3710034.

[27] S. Wang et al., “The Evolution of Provenance-Based Intrusion Detection Systems: A Review of Approaches, Limitations, and Future Directions,” *IEEE Network*, vol. 40, no. 5, pp. 193–200, 2026. doi: 10.1109/MNET.2026.3658071.

[28] Z. Li, Q. A. Chen, R. Yang, Y. Chen, and W. Ruan, “Threat Detection and Investigation with System-Level Provenance Graphs: A Survey,” *Computers & Security*, vol. 106, Art. no. 102282, 2021. doi: 10.1016/j.cose.2021.102282.

[29] T. Abrar et al., “On the Reproducibility of Provenance-Based Intrusion Detection that Uses Deep Learning,” in *Proc. 3rd ACM Conf. on Reproducibility and Replicability*, pp. 14–28, 2025. doi: 10.1145/3736731.3746140.

---

## Editorial and submission gates

1. Complete full-text critical reading and citation metadata checks for all 29 sources; the current dossier has mixed screening depth.
2. Verify the exact method and data-split details of the closest comparators, especially CrossHound and ProfMal, before stating a sharper novelty claim.
3. Complete the Stage 2 triage ablation with component-specific removals and adverse-case controls. Do not turn the 16-case fixture into a statistical claim.
4. Define authenticated producer identity, namespace, and lifecycle semantics; evaluate the current broad correlator against the strict and weak comparator policies before changing production behaviour.
5. Admit one rights-cleared dataset for a narrow subsystem task. Record release, hashes, licence, label policy, group IDs, exclusions, and chronological split rules.
6. Train and evaluate strong simple baselines before graph models; freeze thresholds on validation and report per-class performance, calibration, uncertainty, and resource cost.
7. Perform a separate adversarial isolation assessment before executing arbitrary third-party packages or claiming sandbox security.
8. Extend the passed local Redpanda runtime test with outage/recovery and multi-node resilience; repeat the public-route smoke after the latest deployment.
9. Select a target venue only after the result set and scientific contribution are stable. Verify the current template, page limit, fees, ethics requirements, AI-use disclosure, and data/code policy.
10. Obtain author, affiliation, contribution, conflict-of-interest, funding, and copyright approvals. No submission or fee is authorised by this draft.

**Current conclusion:** The manuscript is a transparent, evidence-bounded systems draft. It is not yet a completed empirical AI/ML paper and must not be submitted until the outstanding research and reproducibility gates are closed.
