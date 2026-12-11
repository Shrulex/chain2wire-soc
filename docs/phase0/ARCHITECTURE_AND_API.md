# Architecture and API Contract

**Status:** Phase 0 baseline; M1 implementation in progress  
**Version:** 0.1.0

## 1. Architecture

The system is an event-driven pipeline with six logical modules:

A. **Ingestion, telemetry, and lab plane** — GitHub PR metadata, controlled build scenarios, Zeek and normalized external security telemetry, Redpanda-compatible event transport, and reproducible regression fixtures.

B. **Code-graph slicing** — Tree-sitter and Slither extraction; AST/CFG/DFG and install-hook relations; heterogeneous graph scoring (R-GCN/GATv2); evidence-bearing code slices.

C. **Encrypted-flow analysis** — packet/flow feature extraction; 1D-TCN sequence encoder and GraphSAGE topology encoder; KS drift monitor and carefully gated test-time adaptation.

D. **Deterministic verification** — package hook execution with strace in a hardened disposable worker; Solidity PoC verification using Foundry/Anvil and explicit state invariants.

E. **Provenance and dialectical SOC** — graph-backed correlation; Investigator, isolated Challenger, Judge; append-only investigation ledger.

F. **Response, evaluation, and UI** — SARIF, optional Shuffle integration, dashboard, benchmark runner, and ablations.

## 2. Central evidence path

`PullRequest / Commit → Package or Contract → CodeSliceAlert → BuildScenario / Container → EncryptedFlowAlert → SandboxVerdict → IncidentDecision`

A link must be established by recorded identifiers or explicit evidence. Temporal proximity alone is insufficient to claim causality. Each provenance edge stores its source event IDs and linkage rationale.

## 3. Shared event envelope and M1 ingestion models

Every event carries:
- `event_id`: unique identifier; deterministic for Zeek connection records and GitHub delivery retries.
- `schema_version`: currently locked to `0.1.0`.
- `scenario_id`: benchmark or replay scenario.
- `timestamp`: timezone-aware timestamp.
- `evidence_refs`: stable references to raw or derived evidence.
- `pr_id`, `commit_sha`, `build_id`, `container_id`, and `alert_id` when applicable.
- `source`: typed layer/source enum.

M1 adds three discriminated event models:
- `PullRequestEvent`: PR number, repository, action, head SHA, and base SHA.
- `BuildScenarioEvent`: repository/commit/build/container identifiers, package manager, and controlled scenario kind.
- `ZeekConnectionEvent`: Zeek UID, source/destination IPs and ports, transport, application protocol, connection duration, byte/packet counts, and connection state.

These models are carried by a Pydantic discriminated union named `IngestionEvent`. Extra fields are forbidden; unsupported schema versions are rejected.

## 4. Ingestion API and event routing

The FastAPI service exposes:
- `GET /healthz` — process and SQLite health plus outbox depth.
- `POST /api/v1/events` — typed internal ingestion endpoint; non-loopback writes require `INGEST_API_TOKEN` (separate from webhook HMAC).
- `POST /webhooks/github` — GitHub pull-request webhook; disabled unless `INGEST_WEBHOOK_SECRET` is configured; validates `X-Hub-Signature-256` with HMAC-SHA256 before parsing only PR metadata.
- `GET /api/v1/events/{event_id}` — retrieve the canonical stored JSON event.
- `GET /api/v1/outbox/status` and `POST /api/v1/outbox/flush` — inspect and retry pending event delivery.

SQLite is the default durable store. Event insert and outbox insert are transactional. Replaying the same `event_id` with the same canonical payload is idempotent; reusing the ID with a different payload returns a conflict. The optional Kafka publisher sends with the stable event ID as its message key.

Topic mapping:
- `PullRequestEvent` → `pr.events`
- `BuildScenarioEvent` → `build.events`
- `ZeekConnectionEvent` → `zeek.flows`

A missing Redpanda configuration does not discard events; they remain in the SQLite outbox and API responses show `not_configured`.

## 5. Protocol distinctions and Zeek limits

Transport and application protocol are independent fields:
- `transport_protocol`: TCP, QUIC, UDP, or UNKNOWN.
- `application_protocol`: DoH, HTTP/3, HTTP/2, HTTPS, DNS, or UNKNOWN.

Do not encode DoH and QUIC as mutually exclusive values in one protocol field. DoH may use HTTP/2 or HTTP/3; HTTP/3 uses QUIC.

The M1 Zeek adapter consumes JSON `conn.log` records. A Zeek `service=dns` is mapped to DNS, not DoH. Port 443 alone is not sufficient to infer DoH or HTTP/3. Connection logs do not provide packet-size and inter-arrival-time sequences; a separate packet-level extractor must produce these for M3.

The `zeek-offline` Compose profile analyses an explicit PCAP. It does not perform live host capture and does not depend on a hard-coded interface such as docker0.

## 6. M1 lab and execution modes

- **Local CPU path:** FastAPI + SQLite event store/outbox and bounded real-telemetry normalizers. Synthetic fixtures remain only for regression/ablation tests. It needs no Docker, CUDA, Redpanda, Neo4j, Anvil, or paid service.
- **Optional full-lab profile:** Redpanda, Neo4j, Anvil, and ingestion API. Services bind host ports to loopback and do not mount the Docker socket.
- **Optional Zeek offline profile:** pinned Zeek image reads a supplied PCAP read-only and writes JSON logs to the ignored artefact directory.

The current laptop is not the execution target for the full container stack. Compose configuration may be validated in CI without pulling images or starting containers. Do not mistake configuration validation for a live integration test.

## 7. Later module contracts

- `CodeSliceAlert`: repository, commit, file, language, sink, score, slice, and graph artefact reference.
- `EncryptedFlowAlert`: source/destination, protocol axes, flow features, drift result, and model version.
- `SandboxVerdict`: typed verdict, harness version, timeout, syscall evidence, and invariant results.
- `DialecticalDecision`: linked alert IDs, investigator hypothesis, challenger rebuttal, evidence IDs, judge verdict, and confidence.

## 8. Verification verdict semantics

- `PASS_EXPLOIT`: controlled exploit test passed and the specified security invariant was demonstrably violated.
- `NO_EXPLOIT`: harness executed correctly and did not reproduce the claimed exploit.
- `HARNESS_ERROR`: setup, compilation, instrumentation, or harness failure prevents a valid security conclusion.
- `TIMEOUT`: execution exceeded its declared deadline.
- `INCONCLUSIVE`: evidence is insufficient or ambiguous.

A successful process exit code alone is not proof of exploitability. Package verification must distinguish attempted syscalls, successful connections, and confirmed transfer to a controlled sinkhole.

## 9. API boundaries after M1

Planned services expose versioned JSON APIs:
- graph-ml: score code and return a CodeSliceAlert;
- wire-ml: score flow windows and return an EncryptedFlowAlert;
- sandboxes: verify package and Solidity scenarios and return SandboxVerdict;
- soc-orchestrator: create and retrieve incident decisions;
- dashboard: read-only incident and evidence views.

No service may invent local variants of shared event fields.

## 10. Known unsafe or incorrect starter patterns to remove

- Do not mount `/var/run/docker.sock` into a sandbox or untrusted service.
- Do not install strace at runtime inside a `--network=none` container; bake it into a pinned worker image.
- Do not infer exploitability from any observed `connect()` or `.env` open call.
- Do not use a homogeneous GNN as if it were heterogeneous AST/CFG/DFG message passing.
- Do not treat a placeholder ablation manifest as an experiment.
- Do not hard-code `docker0` as the only capture interface.
- Do not make `make down` delete persistent data; volume deletion remains a separate explicit command.


## 11. M2 code-graph service contract

The code graph service is implemented under `services/graph_ml`:
- `POST /analyze/code` builds a Tree-sitter graph and reports conservative sink candidates without model scores.
- `POST /score/code` requires an explicitly configured trained heterogeneous GNN checkpoint and returns the shared `CodeSliceAlert` contract. No heuristic fallback is allowed for `gnn_score`.
- `GET /healthz` reports whether a checkpoint is loaded.

Graph node types are `syntax`, `symbol`, `call`, and `hook`. Edge stores distinguish AST containment, sequential CFG approximations, data-dependency approximations, calls/targets, install-hook relations, and optional Slither SSA relations. The PyG adapter preserves these as typed `HeteroData` stores. The model applies R-GCN over typed relation IDs and relation-specific GATv2 layers.

The current Tree-sitter CFG/DFG relations are explicitly approximate and do not replace compiler-grade control-flow, alias, or interprocedural analysis. Slither SSA enrichment is optional and has not yet been run against a real compiler fixture. No trained model checkpoint exists yet.


## 12. M3 encrypted-flow contract

M3 extracts only packet timestamps, IPs, ports, transport metadata, and packet lengths from supported classic-PCAP Ethernet IPv4/IPv6 TCP/UDP captures. It never stores or decodes application payload bytes. PCAP-NG, unsupported link types, and fragmented packets are explicitly excluded from this initial parser.

Each flow window carries sequence channels (signed packet-size log, inter-arrival log, direction), a padding mask, summary features, and explicit annotations. Transport protocol and application protocol remain independent. A UDP/443 tuple alone does not mean QUIC; TCP/443 alone does not mean DoH.

The optional model fuses a causal TCN packet-sequence encoder with GraphSAGE host-interaction embeddings. River KSWIN monitors selected summary features. The optional TENT adapter updates only BatchNorm affine parameters and requires drift, low anomaly score, and analyst-confirmed benign feedback; non-finite updates roll back.

M3 exposes /analyze/window, single-window /score/window, and session-batch /score/windows. The batch endpoint requires all windows to share one non-empty group_id and scenario_id, then builds a shared host graph across the included unique flows. A single-window request is only a two-endpoint context. Both scoring routes require a trained checkpoint and fail closed when it is absent. No flow score or adaptation result is manufactured when a checkpoint/feedback signal is absent.


## 13. M4 deterministic-verification interfaces

M4 implements fixed-scenario verification adapters under services/sandbox:

- DockerPackageVerifier accepts only a fixed fixture enum and executes a repository-owned prebuilt worker image. It does not accept arbitrary shell commands, uploaded archives, host mount paths, or Docker image overrides from event data.
- The worker runs non-root with a read-only root filesystem, bounded tmpfs, CPU/memory/PID/time/file limits, dropped capabilities except SYS_PTRACE for tracing its own child, and no host mount or Docker socket.
- Default network is none. Sinkhole fixtures use a Docker internal network containing only the controlled HTTP receiver; there are no published ports or public egress routes.
- The controller records attempted connect() syscalls from strace, successful connect() results, and sinkhole-reported request bytes independently.
- FoundryVerifier runs fixed test names in a local Foundry EVM; no remote RPC or transaction broadcast is accepted. The owner-balance invariant is read before/after the synthetic reentrancy fixture.
- Both adapters return the shared SandboxVerdict; timeout, harness error, and incomplete evidence never become NO_EXPLOIT.

These container fixtures are not a VM boundary and are not approved for arbitrary real malware. Actual Docker and Foundry integration runs are manual-only on ephemeral hosted CI workers under the no-purchase policy. See docs/m4/IMPLEMENTATION.md.

## 14. M5 provenance and dialectical SOC contracts

The M5 CPU/mock implementation stores validated typed records in SQLite and builds incident edges only from explicit shared identifiers or exact evidence references. Supported match keys are `pr_id`, `commit_sha`, `build_id`, `container_id`, exact shared evidence references, and SandboxVerdict links through matching `event_id` / `alert_id`. `scenario_id` scopes records but never creates an edge by itself. Temporal proximity is never used as a causal link.

The SOC API accepts `pull_request`, `build_scenario`, `zeek_connection`, `security_telemetry`, `code_alert`, `flow_alert`, `flow_drift_observation`, and `sandbox_verdict` records. It exposes record ingestion, scenario correlation, incident retrieval, triage, and SARIF 2.1.0 export. Identical record IDs/content are idempotent; reuse of the same ID with different content returns a conflict.

The triage graph consists of deterministic structured-evidence Investigator, Challenger, and Judge nodes. The optional LangGraph StateGraph invokes the same functions; no LLM provider or key is required. The judge emits `ESCALATE_BLOCK` only when explicit cross-layer provenance and positive deterministic verification agree; `DISMISS_FP` requires only `NO_EXPLOIT` results and all present detector scores below the provisional threshold; all ambiguity routes to `NEEDS_HUMAN`. Confidence constants are policy weights, not calibrated probabilities.

M3 flow alert and M2 code alert APIs accept and preserve the provenance fields so those edges can be constructed from producer evidence. See `docs/m5/IMPLEMENTATION.md` for policy details and limitations.

## 15. M6 dashboard and evaluation interfaces

The dashboard is a separate Next.js application under `dashboard/`. Same-origin API handlers proxy incident list/detail, triage, and SARIF requests to the SOC service. The incident detail API exposes type-specific bounded evidence summaries and saved decisions; the list response includes a nullable decision field. The UI does not connect directly to SQLite or reimplement triage policy.

The SOC dashboard defaults to a loopback backend `http://127.0.0.1:8004` and must remain local unless an authenticated, authorized deployment boundary is added. See `docs/m6/IMPLEMENTATION.md`.

The CPU-only ablation entry point is `python -m eval.run_ablations --seed 42`. It records fixture version/hash, seed, runner version, raw scenario decisions and metrics for explicit provenance correlation, dialectical triage, and trusted-benign gated feature adaptation.



## 9. External security telemetry normalization and ingestion

The local ingestion API now exposes GET /api/v1/ingest/formats and POST
/api/v1/ingest. Supported input types are:

- JSON document (object or array), JSONL and OCSF JSON.
- CSV (comma or detected semicolon delimiter) and TSV with headers.
- Zeek JSONL and Zeek TSV, including #separator, #fields, #types and the
  Zeek unset-field marker.
- Common Event Format (CEF) with bounded key/value extension parsing.
- RFC5424 syslog. RFC3164/BSD syslog is not currently accepted.

The auto mode detects formats by content signature/header, including OCSF class_uid envelopes and JSON arrays containing OCSF events. OCSF input validates required Base Event fields class_uid, category_uid, activity_id, severity_id, time and metadata; it does not claim full event-class-specific schema validation. OCSF time is treated as UTC epoch milliseconds according to the current base-event schema. OCSF severity labels are mapped to the project's 0-10 display scale, with an explicit ordinal mapping for severity_id when the text label is absent. A caller may
supply X-Source-Format, X-Source-Name, and optional JSON X-Field-Mapping.
Mapping keys must be canonical field names; values are source-field paths
(including dotted paths). The canonical record covers timestamp,
category/action, severity/outcome, host/user/process, executable, command
line, network endpoints/protocol and bounded message/attributes.

Limits: 10 MiB per upload, 256 KiB per record, 5,000 records, 40 unknown
attributes and 12 KiB of serialized attributes. Binary formats, XML, PCAP,
arbitrary documents, compressed archives, Windows EVTX, cloud vendor APIs,
and live syslog sockets are not accepted by this HTTP importer. PCAP must be
converted offline to Zeek logs before ingestion. CSV requires a header row.

Missing timestamps are assigned ingestion time and marked ingest_time;
timezone-naive values are interpreted as UTC and marked assumed_utc. Invalid
rows are returned as record-level errors while valid rows in the same batch
are kept; mixed batches return HTTP 207. Repeated upload of the same source
name and bytes has stable batch/event identity. Identical records within a
batch receive distinct deterministic event IDs by row ordinal.

The normalizer stores canonical metadata, a canonical-record SHA-256 and
bounded redacted attributes. It does not persist raw input lines. Nested
sensitive-key attributes, including OCSF raw_data, are omitted and common inline bearer/password/token
patterns are redacted. This is minimization, not a guarantee of complete secret
or PII discovery; users must avoid uploading credentials and legally
restricted data. Source IPs, hostnames, usernames and command lines may still
be personal or sensitive data and require access controls and retention
governance.

The security_telemetry event is routed to security.telemetry, accepted by
the typed SOC record registry, and exposed via
GET /api/v1/telemetry/events. General security telemetry is context only:
the correlator still requires explicit linked code or flow alerts before it
can create an incident. Raw logs, a drift signal or an unfamiliar event type
must not automatically become an attack verdict.

The importer requires INGEST_API_TOKEN for non-loopback requests. If it is
not configured, only loopback callers are allowed. GitHub webhook HMAC
credentials remain separate. The Render Blueprint does not deploy this
ingestion service; public hosted writes remain blocked.


## 10. Dashboard import and telemetry search

The dashboard provides an /ingest workspace and a searchable /telemetry feed. The browser sends raw file bytes to a same-origin Next.js route; that route streams and caps the request at 10 MiB before forwarding it to the local ingestion API. It validates format/mapping headers and sanitizes source labels. The bearer token is read from server-only INGEST_API_TOKEN, never from a NEXT_PUBLIC_* variable. The local development path uses the loopback ingestion service and the existing development-only Compose token.

The public Render services remain read-only and empty. Render does not receive an ingestion base URL or token, so /ingest returns HTTP 503 with a clear message there. Do not expose the local importer remotely without separate authentication, authorization, CSRF/rate-limit and deployment review.


## 11. External telemetry provenance enrichment (P2)

Normalized security telemetry may carry the shared event-envelope linkage
fields pr_id, commit_sha, build_id and container_id. The normalizer
recognizes common nested source paths such as github.pull_request.id,
pull_request.number, git.commit.id, commit.sha, build.id and container.id.
Vendor-specific or ambiguous paths must be mapped explicitly with
X-Field-Mapping; the generic field named sha is deliberately not treated as a
commit identifier.

The dashboard import form accepts an optional X-Scenario-ID (investigation
scope, maximum 128 characters). Use the same scope on related imports when
they need to be considered in the same correlation pass. Scope is not a
provenance key and does not create a graph edge.

The existing correlator remains authoritative: edges are created only when
two records share an exact PR, commit, build or container identifier, a
sandbox binding, or an exact evidence reference. No timestamp proximity,
hostname similarity, IP adjacency or scenario-only match is used. A
SecurityTelemetryEvent can be included as an evidence/context node when it
matches a code/flow alert, but it is never promoted to a detector alert.
Incident creation still requires at least one CodeSliceAlert or
EncryptedFlowAlert; telemetry plus build metadata alone cannot create an
incident or disposition.

Provenance identifiers are limited to 256 characters and control characters
are rejected. Invalid identifiers produce a row-level parse error instead of
silently creating a partial/incorrect edge. commit_sha is taken only from
explicitly named commit fields or an operator-supplied canonical mapping;
ambiguous generic sha fields are excluded.
