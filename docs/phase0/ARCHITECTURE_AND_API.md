# Architecture and API Contract

**Status:** Draft for Phase 0 freeze  
**Version:** 0.1.0

## 1. Architecture

The system is an event-driven pipeline with six logical modules:

A. **Ingestion, telemetry, and lab plane** — GitHub PR/commit events, controlled build scenarios, Zeek/packet telemetry, Redpanda-compatible event transport.

B. **Code-graph slicing** — Tree-sitter and Slither extraction; AST/CFG/DFG and install-hook relations; heterogeneous graph scoring (R-GCN/GATv2); evidence-bearing code slices.

C. **Encrypted-flow analysis** — packet/flow feature extraction; 1D-TCN sequence encoder and GraphSAGE topology encoder; KS drift monitor and carefully gated test-time adaptation.

D. **Deterministic verification** — package hook execution with strace in a hardened disposable worker; Solidity PoC verification using Foundry/Anvil and explicit state invariants.

E. **Provenance and dialectical SOC** — graph-backed correlation; Investigator, isolated Challenger, Judge; append-only investigation ledger.

F. **Response, evaluation, and UI** — SARIF, optional Shuffle integration, dashboard, benchmark runner, and ablations.

## 2. Central evidence path

`PullRequest / Commit → Package or Contract → CodeSliceAlert → BuildScenario / Container → EncryptedFlowAlert → SandboxVerdict → IncidentDecision`

A link must be established by recorded identifiers or explicit evidence. Temporal proximity alone is insufficient to claim causality. Each edge in the provenance graph must store its source event IDs and linkage rationale.

## 3. Shared event envelope

Every event type must include:
- `event_id`: globally unique event identifier.
- `schema_version`: explicit semantic version.
- `scenario_id`: benchmark scenario or replay identifier.
- `timestamp`: timezone-aware UTC timestamp.
- `evidence_refs`: list of stable references to raw or derived evidence.
- `pr_id`, `commit_sha`, `build_id`, `container_id`, and `alert_id` when applicable.
- `source`: typed layer/source enum.
- `correlation_keys`: optional explicit linkage fields, never free-form guessed associations.

Event payloads include:
- `CodeSliceAlert`: repository, commit, file, language, sink, score, slice, graph artifact reference.
- `EncryptedFlowAlert`: source/destination metadata, transport protocol, application protocol, flow features, drift result, model version.
- `SandboxVerdict`: sandbox type, typed verdict, harness version, exit status, timeout, syscall evidence, invariant results.
- `DialecticalDecision`: linked alert IDs, investigator hypothesis, challenger rebuttal, evidence list, judge verdict, confidence/calibration metadata.

## 4. Protocol distinctions

Transport protocol and application protocol are independent fields:
- `transport_protocol`: TCP, QUIC, or UNKNOWN.
- `application_protocol`: DoH, HTTP/3, HTTPS, DNS, or UNKNOWN.

Do not encode DoH and QUIC as mutually exclusive values in one protocol field. DoH may run over HTTP/2 or HTTP/3; HTTP/3 uses QUIC.

Zeek connection logs do not by themselves provide the complete packet-size and inter-arrival-time sequence required by the proposed traffic model. A packet-level extractor (for example, Scapy or tshark) must be evaluated and joined to Zeek flow metadata using stable flow keys.

## 5. Verification verdict semantics

- `PASS_EXPLOIT`: a controlled exploit test passed and the specified security invariant was demonstrably violated.
- `NO_EXPLOIT`: the test harness executed correctly and did not reproduce the claimed exploit under the declared scenario.
- `HARNESS_ERROR`: setup, compilation, instrumentation, or harness failure prevents a valid security conclusion.
- `TIMEOUT`: execution exceeded its declared deadline.
- `INCONCLUSIVE`: evidence is insufficient or ambiguous.

A successful test process exit code alone is not proof of exploitability. Solidity verification must assert an explicit before/after invariant. Package verification must distinguish attempted syscalls, successful connections, and confirmed data transfer to a controlled sinkhole.

## 6. API boundaries

Initial services expose versioned JSON APIs:
- ingestion: receive PR/commit and scenario events;
- graph-ml: score code and return a CodeSliceAlert;
- wire-ml: score flow windows and return an EncryptedFlowAlert;
- sandboxes: verify package and Solidity scenarios and return SandboxVerdict;
- soc-orchestrator: create and retrieve incident decisions;
- dashboard: read-only incident and evidence views.

Exact paths, request models, response models, authentication, and error codes must be frozen alongside `shared/schemas.py` before M1 implementation. No service may invent local variants of shared event fields.

## 7. Resource-aware topology

Two profiles are required:
- **cpu-mock:** schemas, API, deterministic fixtures, small local graph/flow models, and mock LLM; no GPU reservation and no large model download.
- **full-lab:** Docker services, telemetry, sandboxes, and optional model-serving components; activated only after sufficient disk and resource checks.

Neo4j/Redpanda/Ollama should not all be mandatory for the smallest local tests. NetworkX + SQLite and mock adapters are acceptable for early CPU development, provided the interfaces remain replaceable and limitations are reported.

## 8. Known unsafe or incorrect starter patterns to remove

- Do not mount `/var/run/docker.sock` into the sandbox service.
- Do not install strace at runtime inside a `--network=none` container; bake it into a pinned worker image.
- Do not infer exploitability from any observed `connect()` or `.env` open call.
- Do not use a single homogeneous GNN as if it were heterogeneous AST/CFG/DFG message passing.
- Do not treat a placeholder ablation manifest as an experiment.
- Do not hard-code `docker0` as the only capture interface.
- Do not make `make down` delete persistent data; destructive cleanup must be a separate explicit target.
