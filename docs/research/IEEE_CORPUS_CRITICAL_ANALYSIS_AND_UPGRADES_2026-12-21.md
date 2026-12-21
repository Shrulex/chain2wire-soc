# IEEE Literature Review and Research-Driven Upgrades
**Review date:** 21 December 2026

## Executive summary

The supplied IEEE corpus spans provenance-based intrusion detection, temporal and graph learning, host/network correlation, network IDS and concept drift, SIEM alert consolidation, explainability, SOAR, and software-supply-chain security. Exact duplicate copies were identified and were not counted as independent evidence.

The strongest conclusion is not that Chain2Wire-SOC needs another AI model. It needs to preserve the distinction between (1) deterministic evidence lineage, (2) weaker contextual associations, and (3) model/rule observations. That distinction is essential to avoid presenting temporal proximity or a high anomaly score as proof of causality or maliciousness.

This review weights papers by methodological clarity, relevance, reproducibility, dataset/label quality, and limitations. Reported metrics from different tasks and datasets are not directly comparable.

## 1. Highest-value research findings

### 1.1 Provenance-based detection and attack reconstruction

**KAIROS (IEEE S&P 2024)** identifies four dimensions for practical provenance IDS: scope, attack agnosticity, timeliness, and attack reconstruction. Its key insight is that events that look benign in isolation may be suspicious when their spatial and temporal dependencies are considered. This supports Chain2Wire's evidence-graph architecture and the goal of concise incident narratives rather than isolated anomaly scores.

**FLASH (IEEE S&P 2024)** argues that provenance systems lose important information when they neglect semantic attributes such as process names, command-line arguments, file paths, and IP addresses, or fail to preserve temporal and causal ordering. The transferable lesson is to preserve typed, bounded, normalized event semantics and use them in analyst-facing explanations. It is not a reason to send unbounded raw logs into a GNN.

**Ppin (IEEE TDSC 2026)** abstracts local behavioural patterns and correlates anomalous patterns over time through causal dependencies to produce concise alerts. This supports explaining why evidence belongs in an incident, rather than merely displaying a list of nodes or model scores.

**CROSSHOUND (IEEE TIFS 2026)** is the most directly aligned multi-source paper. It combines host and network anomaly signals and reconstructs suspicious attack paths using a Steiner-tree approximation. It reports strong OpTC results, but its LANL results are substantially weaker in precision (reported precision 0.33, recall 0.90, F1 0.49), demonstrating how abstract telemetry and extreme imbalance affect results. Its robustness analysis is particularly useful: timestamp perturbation, missing records, port reuse, and spatial ambiguity affect correlation quality and reconstruction cost. The paper reports that increasing port-reuse multiplicity from 1 to 40 raises reconstruction time from 15 seconds to 593 seconds while precision falls from 0.95 to 0.91. Correlation ambiguity is therefore both a research and operational concern.

**GapTracer (accepted IEEE TDSC 2026)** identifies RPC obfuscation as a blind spot in provenance graphs. It uses backward temporal inference to generate suspicious candidates, followed by forward behavioural analysis to verify likely malicious activity. It reports 98.97% precision and 96.17% recall on its constructed RPC-source tracing dataset, but acknowledges a fixed 0.1-second time-window limitation and environment-specific assumptions. The useful design pattern is broad candidate generation followed by stricter behavioural verification. Its reported scores must not be transferred to Chain2Wire.

**NAHID**, **PGAid**, and **ProvICS** add supporting ideas around node-level host detection, analyst interpretation of provenance alerts, and provenance in industrial-control environments. Their domain assumptions require validation before reuse.

**Critical conclusion:** temporal proximity must not become a causal provenance edge. A time-and-endpoint match should be represented as a contextual association, including ambiguity and timestamp quality. Only exact lineage identifiers or evidence bindings should create deterministic provenance edges.

### 1.2 Temporal graph evaluation and leakage

**Are Temporal Graph Based Intrusion Detection Results Trustworthy? (IEEE 2026)** is one of the most important methodological papers in the archive. It warns that node identity leakage, temporal concentration of attacks, and dataset construction can inflate temporal-graph IDS performance. Evaluation must audit graph identity, split lineage, chronology, and label provenance before accepting high accuracy.

**Leakage-Aware IDS Evaluation under Unseen Attacks and Cross-Dataset Shift (IEEE IAICT 2026)** compares same-dataset, unseen-attack, and cross-dataset testing. It reports strong in-domain results, but plain XGBoost recall falls to zero in one cross-dataset direction and F1 is only 0.0446 in the reverse direction. Anomaly-assisted fusion restores recall but at low precision (for example, 0.2622 precision and 0.9844 recall in CIC-to-UNSW). The central finding is that recovering recall under shift can produce an unacceptable false-positive burden.

The cross-dataset CNN/LSTM, generalization-aware ML, and semantic-discovery papers reinforce the need for transfer evaluation. Their results depend on feature alignment, preprocessing, split construction, and attack-family mapping; they are supporting evidence, not a basis for choosing one architecture.

**Critical conclusion:** Chain2Wire's group-disjoint benchmark and manifest checks are a strong base. Chronological evaluation should also be explicit and testable. In-domain, unseen-family, and cross-dataset results must be reported separately. Do not pool incompatible labels or create synthetic cross-layer ground truth by joining unrelated corpora.

### 1.3 Concept drift, adaptation, and uncertainty

**A Comprehensive Survey on Concept-Drift-Resilient NIDS (IEEE Access 2026)** surveys 50 network datasets and finds that only a small subset meaningfully represents drift. It reports that drift-specific metrics are rarely used: only seven surveyed works report drift-specific measurements. It distinguishes feature/virtual drift from real concept drift, and sudden, gradual, and recurrent transitions. It also highlights rapid labelling costs, retraining overhead, memory/replay, catastrophic forgetting, and latency.

This supports Chain2Wire's separation between drift observations and attack alerts. Drift is not an attack verdict, and a model should not adapt simply because a drift detector fires. Gated test-time adaptation should require trusted benign feedback, bounded updates, auditable model versions, and rollback.

The Bayesian uncertainty and adversarial robustness papers support exposing uncertainty and out-of-distribution conditions rather than reducing trust to one unqualified probability. Structured logging should record model version, feature version, adaptation decision, update reason, and rejection reason.

### 1.4 SIEM alert correlation and operational reduction

**SIEM–IDS Fusion in Splunk: DBSCAN-Based De-duplication of Suricata Alerts and Zeek Telemetry (2026)** combines deterministic grouping, Zeek enrichment, DBSCAN de-duplication, and analyst-facing incident objects. It reports a reduction from 1,729,794 raw Suricata alerts to 338 incident objects. Crucially, this is an operational consolidation result, not proof of 338 attacks or improved precision/recall. The paper explicitly says manually labelled incident outcomes and analyst studies are needed to claim detection improvement or triage-time savings.

**New Types of Alert Correlation for SIEM**, **MCM-CASR**, and **Machine Learning-Based Alert Correlation** explore event dependencies, semantic similarity, NER, and multi-class alert relationships. Their common lesson is that grouping should preserve context and explain why events were associated. Semantic similarity can generate candidates, but must not override exact identifiers or create false causal certainty.

**Critical conclusion:** report raw events, deterministic groups, contextual associations, and analyst-facing incidents separately. Any alert-reduction claim must state what was reduced and whether incident labels or analyst outcomes exist.

### 1.5 Explainability and rare classes

The temporal graph–tabular SOC and explainable feature-selection papers motivate explanations that expose which fields, graph relations, or behaviour patterns contributed to an alert. SHAP values or an LLM-generated explanation are not proof that an alert is correct. Explanations must be tied to model/rule version and input evidence, distinguishing observed facts from hypotheses.

**Stable Rare-Class-Aware Feature Selection** is an important caution: compact feature selection does not automatically improve rare-class performance. Its reported comparison shows that the proposed selector did not outperform its full-feature class-balanced LightGBM reference on macro-F1 or rare-class F1. Feature reduction must therefore be compared against a full-feature baseline and reported per class.

### 1.6 SOAR and software supply-chain security

**IRP2API (IEEE SANER 2023)** studies mapping incident-response plans to tool APIs, highlighting the complexity of selecting correct APIs and maintaining mappings as tools evolve. This supports typed, versioned, policy-checked response actions rather than unconstrained LLM-generated API calls.

**SoK: A Defense-Oriented Evaluation of Software Supply Chain Security (EuroS&P 2026)** argues that supply-chain defences are fragmented and should be evaluated across the lifecycle and for interoperability. **ARGO-SLSA** and workflow-provenance papers support build provenance, artifact attestations, and runtime policy enforcement. **ESPR** explores package provenance and registry trust. These ideas are relevant to Chain2Wire's SBOM and build-lineage features, but blockchain or registry changes should not be added merely because they appear in the literature.

**Critical conclusion:** containment and destructive actions must remain behind explicit policy, least privilege, audit, and human approval. Demo and live modes must remain isolated. SBOM presence is not proof of package safety; absence of a threat-intelligence match is not a benign label.

## 2. Research-to-project gap assessment

| Requirement | Existing Chain2Wire foundation | Remaining work |
|---|---|---|
| Deterministic lineage | Explicit PR/commit/build/container/evidence references | Preserve as the only causal edge class |
| Multi-source context | Code, flow, Sigma, security telemetry, Zeek | Add non-causal endpoint/time associations with ambiguity |
| Attack reconstruction | Incident evidence graph and dialectical triage | Add bounded path summaries after graph identity and edge semantics are validated |
| Semantic telemetry | Normalized process, host, user, endpoint, and protocol fields | Retain useful fields in summaries while minimizing raw payload exposure |
| Drift handling | Drift observations and gated TTA contracts | Add drift-delay, false-drift, recovery, poisoning, and rollback tests |
| Leakage control | Group-disjoint splits, manifests, label review, hash binding, validation threshold, group bootstrap | Add chronological and unseen-family/cross-dataset protocols |
| Rare classes | PR-AUC, FPR, balanced accuracy, calibration, family slices | Add macro/per-class summaries; do not rely on accuracy |
| Alert consolidation | Provenance and incident triage | Measure de-duplication separately from detection |
| Explainability | Evidence references and multi-agent hypotheses | Persist model/rule versions and separate facts, hypotheses, uncertainty |
| SOAR safety | DRY_RUN and explicit response contracts | Keep human approval and policy validation as release gates |
| Dataset admission | Dataset manifests and audits | Do not treat positive-only, synthetic, unlabelled, or weakly labelled data as binary ground truth |

## 3. Changes implemented on this research branch

Branch: research/ieee-corpus-review-2026-12-21

### 3.1 Non-causal endpoint/time association

Added a typed ContextualAssociation contract and a matcher for SecurityTelemetryEvent and ZeekConnectionEvent.

- Requires complete source/destination IP and port tuple plus compatible transport.
- Requires source-quality timestamps; ingest-time and assumed timestamps are not treated as source event time.
- Uses a bounded configurable time window (default 5 seconds; maximum 300 seconds).
- Normalizes QUIC to UDP for transport matching.
- Emits matched only when exactly one Zeek candidate exists.
- Emits ambiguous when multiple candidates exist and selects no target.
- Does not create CorrelationEdge objects and does not alter deterministic provenance semantics.
- Adds dashboard types and an incident-detail section labelled NON-CAUSAL.

This is a conservative first implementation. NAT, asymmetric telemetry, clock-skew estimation, richer endpoint identity, and large candidate-set performance remain open. It must not be used as a detector verdict.

### 3.2 Chronological benchmark gate

Added validate_chronological_splits to the benchmark evaluator. It is opt-in through manifest evaluation_protocol.temporal_order_required=true. When enabled, every prediction row must carry a timezone-aware timestamp and the evaluator requires:

- max(train) < min(validation)
- max(validation) < min(test)

The benchmark output records the audit and split time bounds. Existing datasets remain compatible unless they opt in.

### 3.3 Tests added

Added tests for endpoint/time matching, source timestamp quality, ambiguous port reuse, incomplete endpoint tuples, bounded windows, chronological split acceptance/rejection, timezone-aware timestamps, and manifest-controlled chronological reporting.

**Important:** these changes are not yet validated until CI runs on this branch.

## 4. Roadmap

### P0 — correctness and evidence integrity
1. Run Python tests, dashboard lint/typecheck/build, and complete CI on this branch.
2. Add schema compatibility and serialization tests for contextual associations.
3. Verify contextual associations never enter deterministic provenance scoring or the Judge's automated disposition.
4. Test clock skew, NAT, reversed direction, duplicate retransmissions, missing timestamps, and high-volume candidate sets.
5. Report per-class/macro metrics, PR-AUC, calibration, false-positive burden, and human-review rate on eligible benchmarks.

### P1 — research-quality evaluation
1. Use strict chronological and group-disjoint splits where timestamps and identity semantics support them.
2. Add leave-one-attack-family-out and cross-dataset evaluation as separate tracks.
3. Add drift metrics: detection delay, false drift alarms, post-drift performance, recovery time, update count, rollback count, and poisoning resistance.
4. Evaluate contextual association precision and coverage against a separately audited mapping set. Do not use scenario IDs as an unexamined proxy for real cross-source identity.
5. Run ablations: provenance only; context only; provenance plus context; graph model; rule-only; human review. Measure analyst workload only through a defined analyst protocol.

### P2 — advanced detection and reconstruction
1. Investigate Ppin-style behaviour-pattern abstraction only after a suitable provenance dataset is admitted.
2. Investigate GapTracer-style backward candidate generation followed by forward behavioural verification, explicitly modelling event coverage and clock-skew assumptions.
3. Investigate bounded suspicious-subgraph reconstruction inspired by CROSSHOUND. Measure graph size, node limit, runtime, memory, precision, recall, and attack-step coverage.
4. Add uncertainty and out-of-distribution state to incident evidence without allowing an LLM to invent evidence.
5. Add richer temporal graph learning only after the temporal identity leakage audit passes.

## 5. Dataset and claims policy

- **OpTC:** promising provenance candidate, but archive size, corrected/original lineage, licensing, event-to-ground-truth mapping, and exact file hashes must be audited before training/evaluation.
- **LANL:** useful for background ingestion and identity-join coverage; unlabelled or attack-unknown records are not automatically benign.
- **CESNET-QUIC22:** useful for encrypted-flow background and drift study, but not malicious-flow ground truth without an independent attack-label source.
- **SmartBugs Wild and package feeds:** static or positive-only package data must not be treated as fully adjudicated binary malicious/benign labels.
- Do not combine unrelated package, traffic, and contract corpora into a synthetic cross-layer benchmark without auditable identity links and independent incident-level labels.
- Every benchmark claim must state dataset version, license, label semantics, split unit, chronology, model/source commit, feature version, threshold-selection policy, uncertainty intervals, and limitations.

## 6. Paper prioritization

### Tier A — directly actionable, strongest relevance
- KAIROS — whole-system provenance, temporal evolution, attack reconstruction.
- FLASH — semantic and temporal provenance representation.
- CROSSHOUND — host/network integration, path reconstruction, ambiguity robustness.
- Ppin — behaviour-pattern abstraction and concise causal narratives.
- GapTracer — RPC obfuscation and backward/forward source tracing.
- Are Temporal Graph Based IDS Results Trustworthy? — graph identity leakage and temporal evaluation validity.
- Leakage-Aware IDS Evaluation — unseen-attack and cross-dataset robustness.
- Concept-Drift-Resilient NIDS Survey — drift scarcity and evaluation metrics.
- SIEM–IDS Fusion in Splunk — alert consolidation and claim boundaries.
- SoK: Defense-Oriented Evaluation of Software Supply Chain Security — lifecycle coverage and interoperability.
- IRP2API — safe mapping of incident plans to tool APIs.

### Tier B — useful supporting evidence
NAHID; PGAid; Graph-Based Anomaly APT Detection via Threat Intelligence; Stable Rare-Class-Aware Feature Selection; Bayesian Neural Network Uncertainty Estimation; Operationalizing Adversarial ML Robustness Through Structured Logging; New Types of Alert Correlation for SIEM; MCM-CASR; Machine Learning-Based Alert Correlation; ARGO-SLSA; ESPR; ProvICS; ResTN; Cross-Dataset Semantic Discovery; Dynamic Security Automation for Containerized and Serverless Cloud Environments.

### Tier C — exploratory / lower weight
The remaining conventional NIDS classifiers, feature-selection, federated-learning, IoT, healthcare, industrial, and conceptual SOAR papers provide background or candidate methods. They should not drive architecture changes without task-aligned datasets, reproducible baselines, and independent evaluation. Their scores are not comparable across different datasets, label schemes, and split protocols.

## 7. Final critical assessment

Chain2Wire-SOC already has a stronger research-oriented foundation than a conventional student IDS demo: deterministic evidence lineage, graph and flow ML components, drift observations, gated adaptation, dataset manifests, group-aware evaluation, model/rule evidence, and safe response boundaries. The main risk is not missing another neural architecture. It is overclaiming what correlations, datasets, and benchmark scores establish.

The highest-value contribution is a disciplined architecture in which causal lineage is explicit and reproducible; contextual matches remain visibly non-causal and ambiguity-aware; detector scores are not confused with ground truth; unknown labels remain unknown; chronology and group identity are part of evaluation; cross-dataset and unseen-attack robustness are reported separately; and SOAR remains policy-constrained and auditable.

**Release posture:** changes are on a separate branch and must pass CI and review before merge. No production detection, autonomous containment, or real-world accuracy claim follows from the paper review or contextual matcher.
