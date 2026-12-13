# Chain2Wire-SOC

> **Operator guide:** [Service user and operator manual](docs/USER_OPERATOR_MANUAL.md) explains the public read-only Render showcase, the isolated local interactive DEMO, the local LIVE lab, credentials, telemetry workflow and production limitations. The dashboard also includes an **Operator manual** page.


## Current release — 13 December 2026

The unified interactive DEMO/LIVE implementation merged to `main` in PR [#146](https://github.com/Shrulex/chain2wire-soc/pull/146), squash commit `0c9409bf3dcfe273fbf49011e593b3a506f90705`. Project charter and execution audit plan are in main from PR #145.

The merged codebase supports one shared typed SOC processing engine with separate `SOC_MODE=demo` and `SOC_MODE=live` runtime boundaries. DEMO has an inert scenario simulator and epoch-fenced DEMO-only reset. LIVE has a separate API/worker, PostgreSQL evidence store, S3-compatible raw/evidence buckets, Kafka transport, JWT/RBAC, case workflow and DRY_RUN-only SOAR planning. Each mode has separate environment configuration, database/schema, buckets, topics and operator paths.

### Exact-head validation

All eight configured GitHub Actions workflows passed on the exact PR #146 head `788a24dd3ddf51cb0131a98bf85db877ec972b4d`:
- [Application/CPU contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100249): **652 passed, 11 skipped, 1 warning**.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100222): success.
- [Live Relay Runtime Smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100219): success.
- [Real public telemetry input smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100204): success.
- [Live malicious package manifest compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100355): success.
- [Live CISA KEV feed compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100214): success.
- [OpenSSF malicious package dataset admission](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100277): success.
- [SmartBugs Curated parser preflight](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100255): success.

The CPU-job skips cover optional PyTorch/LangGraph and separate Docker/Foundry integration tests. The exact-head CI result is code/contract evidence; it does not prove full multi-container startup, browser acceptance, actual PostgreSQL role application, backup recovery, hostile-code isolation or real-world detection quality.

### Current operational boundary

The existing Render Free API/dashboard remain the older read-only synthetic showcase. The newly merged interactive DEMO and LIVE profiles are local Compose targets and have not been deployed to Render. LIVE is not hosted and must not receive real production traffic. The no-purchase constraint remains in force.

See [LIVE operations](docs/live/OPERATIONS.md), [production readiness](docs/live/PRODUCTION_READINESS.md), [the operator manual](docs/USER_OPERATOR_MANUAL.md), and [the execution/audit plan](docs/EXECUTION_VALIDATION_AUDIT_PLAN.md).

### Render deployment

Both existing services are one-instance Free web services in Singapore and report live:
- API: [https://chain2wire-soc-api-y299.onrender.com](https://chain2wire-soc-api-y299.onrender.com), deploy `dep-dcf3q76tlv9c73caaf9g` (live; deterministic M8 startup seeding enabled, read-only).
- Dashboard: [https://chain2wire-soc-dashboard-y299.onrender.com](https://chain2wire-soc-dashboard-y299.onrender.com), deploy `dep-dcf3t1dg1s2s739bugag` (live on main `1949371`).

The Render environment-variable **name** inventory includes `SOC_API_READ_TOKEN` on the API and dashboard and `SOC_CANDIDATES_UI_TOKEN` on the dashboard; secret values are not read or written in this repository. An authenticated public-browser session has not been independently verified from this environment.

**Hosted boundary:** the public SOC API is configured for deterministic synthetic M8 startup seeding while remaining read-only. The hosted sample contains eight scenarios, seven correlated incidents and one drift-only observation; all are fixtures, not live detections. Candidate writes remain disabled, the private candidate inventory may be empty, graph analysis and npm analysis remain local-only, and telemetry file ingestion through the dashboard proxy is disabled. Do not treat the hosted page as a live scanner, ingestion endpoint, or detection service.

### SmartBugs parser/localization evidence

The pinned SmartBugs Curated source snapshot (`230e649123477eff332742a59a1c7cc6dc286cab`) was checked out transiently on ephemeral GitHub runners and parsed twice successfully:
- **143/143** contracts imported; 0 skipped.
- **72,028** syntax nodes; **212** nodes mapped to upstream annotated vulnerable source lines.
- Deterministic contract groups: 100 train / 21 validation / 22 test; grouping is exact source SHA only and does not prevent clone/template/repository-family leakage.
- All 143 contract files lacked SPDX declarations. Their original per-file licences remain **UNREVIEWED**; `license_verified=false`.
- Only aggregate reports were retained; source checkout and graph JSONL were removed from the ephemeral runner.

This validates parser/import and weakly supervised line-localization coverage only. SmartBugs is not a balanced safe/vulnerable corpus, unannotated syntax nodes are not verified safe, and no model was trained or detection metric computed. It is not admitted for classifier training, FPR estimation or generic vulnerability-detection claims.

### Research and spend status

The research question compares explicit provenance/evidence-reference correlation plus deterministic verification against isolated detectors and text-only alert triage. The 20-paper IEEE shortlist and dataset/method protocol are documented under `research/`. The shortlist is not a systematic review or novelty proof; publisher/author PDFs are linked only where access is verified, and restricted PDFs are not mirrored.

No balanced independently label-audited public dataset has passed the admission gate. DIVE, OpTC, LANL, MalwareBench and the newer npm corpora remain unadmitted for model-performance claims. No public-dataset HeteroGNN checkpoint is trained, and no Chain2Wire real-world detection metric is claimed. Synthetic M4/M6/M8 scenarios remain mechanism/regression evidence only.

Both existing Render services remain on Free plans. No paid resources, billing activation, payment method, paid API/dataset or additional hardware was used.

**Cross-layer AI-assisted security operations for software supply-chain and DeFi threat detection.**

Chain2Wire-SOC investigates whether correlating pre-deployment code provenance with runtime encrypted-flow telemetry, then requiring deterministic verification before SOC disposition, can improve multi-stage attack detection and reduce false-positive triage.

## Research question

Does cross-layer provenance correlation combined with deterministic security verification (`forge test` and `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage?

## Project status

- **Phase 0:** architecture, threat model, schemas, dataset protocol, and CPU CI baseline established.
- **M1 — Lab & Telemetry:** typed PR/build/Zeek/drift ingestion, SQLite outbox, HMAC-verified GitHub webhooks, and the schema-validating Kafka-to-SOC relay are implemented. Versioned Sigma rule-match events are derived only from validated stored telemetry and a pinned rule version/digest, published through the durable outbox to security.sigma.matches, consumed by the mTLS/ACL Redpanda relay, and stored separately in SOC evidence. Each match links only to its exact source telemetry event; Sigma-only triage remains NEEDS_HUMAN and SARIF exports context only. PR #98 passed CPU/application CI, dashboard production build, full-stack HTTP smoke, dependency audit, live public-input compatibility, OpenSSF admission and live Redpanda mTLS/ACL runtime verification. A bounded normalizer accepts JSON/JSONL, OCSF JSON, GELF JSON, CSV/TSV, Zeek JSONL/TSV, CEF, RFC5424 syslog, Windows Event/generic XML and payload-free PCAP/PCAPNG IPv4/IPv6 flow summaries; supported uploads can use one bounded gzip wrapper (`.jsonl.gz`, `.ndjson.gz`, and `.pcap.gz`). XML rejects DTD/entity declarations; PCAP parsing has byte, packet and unique-flow limits and stores metadata only. Full limits and unsupported formats are documented in [the telemetry import contract](docs/integration/TELEMETRY_INPUTS.md). An optional investigation scope only groups rows; exact identifiers are still required for graph edges. The official Zeek trace-derived conn.log documentation record is used for parser integration tests only, not as a benchmark dataset. The latest Redpanda runtime smoke run [#40](https://github.com/Shrulex/chain2wire-soc/actions/runs/48825234035) passed on Redpanda v26.3.2: four typed source records persisted, duplicate delivery remained idempotent, offsets advanced after handling, and schema-invalid data was quarantined with metadata only. Raw PR/build/Zeek/drift events alone created zero incidents. Live Neo4j/Zeek sensor integration remains unverified.
- **M2 — Code Graph & QLoRA:** Tree-sitter heterogeneous graph extraction, static analysis adapters, graph model and QLoRA training foundations merged. No audited training corpus or trained checkpoint exists.
- **M3 — Encrypted Flow & TTA:** metadata-only PCAP extraction, flow features, TCN/session-context GraphSAGE training path, KSWIN integration and guarded TTA merged. No approved traffic corpus or trained checkpoint exists.
- **M4 — Deterministic Verification:** fixed synthetic Docker/strace package fixtures and Foundry local-EVM invariant verifier are now exercised on ephemeral GitHub-hosted Linux runners. The latest Docker integration run passed 20 tests across benign, denied-egress, sinkhole connect-only, sinkhole upload and timeout fixtures; the latest Foundry run passed 10 tests, including the vulnerable-vault `PASS_EXPLOIT` and patched-vault `NO_EXPLOIT` cases. See [M4 integration evidence](docs/sandbox/M4_INTEGRATION_RESULTS.md). This validates fixed fixtures, not arbitrary hostile-code isolation.
- **M5 — Provenance & Dialectical SOC:** SQLite evidence store, explicit cross-layer correlation, deterministic Investigator/Challenger/Judge policy, and SARIF export merged. External telemetry can join an incident as context only through exact PR/commit/build/container identifiers or shared evidence references; derived Sigma matches link by exact source_event_id. Sigma-only triage remains NEEDS_HUMAN and SARIF treats the match as a context-only note; this path is merged and live-relay verified in PR #98.
- **M6 — Dashboard & Synthetic Ablations:** the Next.js dashboard provides incident overview/detail, explicit-edge provenance, read-only verification records and flow/drift context. Synthetic scenarios remain regression/ablation inputs, not user telemetry or detection evidence. The hosted Render API is configured with synthetic startup seeding enabled and remains read-only.
- **M7 — Research Evaluation:** generic manifest-gated evaluator, SmartBugs Curated weak-localization importer, dataset-agnostic graph-level HeteroGNN head, group-isolated contract loader, and manifest-gated trainer merged to `main` on 2026-12-09 (PR #12). CPU CI passed 167 tests with 8 optional tests skipped on the validated PR head. No primary public dataset has passed license and label review; no public model has been trained.
- **M7-E1 dataset audit:** the pinned CVE Smart Contracts 2026-08-14 release has 491 selected CVE-linked contracts but only one SWC-107/Iuliano 1A1 Reentrancy case. The upstream says CVE claims are not independently verified, and third-party contract sources are excluded from its repository-wide CC BY 4.0 grant. It is not admitted as the primary Reentrancy benchmark; no archive/source files were downloaded. See `docs/research/CVE_SMART_CONTRACTS_DATASET_AUDIT.md`.
- **M7-E2 — Source-line localization:** SmartBugs Curated remains weakly supervised exploration only. Its importer now records each source file's SHA-256, size and SPDX declaration(s) in the graph JSONL and sidecar manifest. Missing or multiple declarations are flagged, and every file remains `UNREVIEWED` with `license_verified=false` until human per-file review. No source archive has been downloaded.
- **M7 evaluation integrity:** held-out predictions are now bound to the evaluated Git source commit, and the evaluator independently requires at least two distinct leakage groups per class in every split. Reports include per-class group counts. This is an input-integrity safeguard, not a dataset-admission or model-performance claim.
- **M7-E3 — Encrypted-flow drift:** a synthetic-only, payload-free KSWIN experiment exercises the existing flow-summary features, warm-up and family-wise alpha correction. A separate CESNET-QUIC22 XS reader is rights-gated and requires a pre-existing cache; no real cache has been evaluated. Drift signals can now be serialized as typed `FlowDriftObservation` SOC context and published to `wire.drift`. They are not alerts: drift-only input cannot create an incident, drift does not change escalation/dismissal criteria, and SARIF renders it as an informational note. The dataset licence remains unresolved; APP service labels and drift are not malicious-traffic ground truth.
- **M8 — End-to-End SOC Demo:** an eight-case synthetic metadata runner remains in local/CI regression coverage. The hosted API now starts the same deterministic fixtures in read-only mode so the dashboard can be inspected. Synthetic policy integration does not demonstrate real-world detection accuracy.
- **Experimental status:** M4 fixed synthetic runtime fixtures, M6 synthetic mechanism results, M7-E3 synthetic distribution-drift smoke test (plus a not-yet-run, rights-gated cached-QUIC22 reader), and M8 synthetic policy-integration results only. No public-dataset training, real-model benchmark, malicious-traffic performance claim, arbitrary malicious-package isolation claim, or production detection result is claimed.

## Zero-purchase development strategy

The project must remain buildable without purchasing cloud compute or software:
- GitHub Actions runs short CPU tests and static Compose validation.
- SQLite and a transactional outbox provide local ingestion persistence; Redpanda is an optional local broker. An operator-invoked online SQLite backup/restore CLI is available; it does not add automatic or off-host backup. Synthetic fixtures remain only for regression/ablation tests.
- Colab/Kaggle free notebook sessions may be used for bounded model experiments when free resources are available. No continuous service is hosted there.
- The multi-container lab is opt-in. It is not started automatically in CI and must not be installed on the current laptop while storage is constrained.
- No paid VM, hosted database, managed queue, or paid GPU is a project dependency.

## Public deployment target

The repository includes a Render Blueprint for a **free, read-only research demo** with synthetic walkthrough data, and both services are live:
- **Dashboard:** [Chain2Wire-SOC](https://chain2wire-soc-dashboard-y299.onrender.com)
- **API:** [Health check](https://chain2wire-soc-api-y299.onrender.com/healthz) · [Read-only incident feed](https://chain2wire-soc-api-y299.onrender.com/api/v1/incidents) · [Flow-drift context](https://chain2wire-soc-api-y299.onrender.com/api/v1/telemetry/flow-drift?limit=50)
- **Dashboard analysis:** [Provenance graph](https://chain2wire-soc-dashboard-y299.onrender.com/provenance) · [Verification lab](https://chain2wire-soc-dashboard-y299.onrender.com/verification) · [Model telemetry](https://chain2wire-soc-dashboard-y299.onrender.com/telemetry)
- FastAPI Swagger/OpenAPI endpoints are intentionally disabled in hosted read-only mode; API reference and operational notes are maintained in the repository.
- The hosted SOC API has SOC_DEMO_MODE=true and SOC_READ_ONLY=true: it seeds deterministic synthetic incidents but blocks public mutations. The separate local ingestion service is not exposed by the Render Blueprint. The dashboard /ingest UI is disabled on Render and requires a configured local/self-hosted ingestion URL.
- Next.js dashboard calls the API's public HTTPS URL server-side. Both services are Free in Singapore; Render Free web services cannot receive private-network traffic, so hostport-to-hostport routing is not used.
- Services deploy after GitHub checks pass; the Blueprint has `autoSync=false`, so infrastructure changes require manual review. Keep usage within included Free quotas; do not add a payment method, paid add-on, or upgrade.
- All SOC write endpoints are disabled in hosted demo mode; no re-triage control is exposed in the dashboard.
- SQLite lives on ephemeral `/tmp` storage and is not a durable evidence store. No live telemetry is ingested by the hosted deployment; it is not production monitoring.
- No hosted database, message broker, model checkpoint, external LLM/API key, dataset acquisition, or paid resource is provisioned.
- The hosted verifier confirmed 7 GET endpoints with HTTP 200 and 4 negative write probes with HTTP 405. The report is archived at `research/evidence/render-live-verification-2026-12-10.json`.

Deployment and verification details are in [docs/deployment/RENDER_RESEARCH_DEMO.md](docs/deployment/RENDER_RESEARCH_DEMO.md).

## Configurable detection rules

A constrained Sigma YAML subset can be imported, versioned, enabled or disabled, and evaluated against normalized Windows security telemetry. Matches are context-only and do not create incidents or trigger response. The pinned public SigmaHQ reference workflow checks real rule syntax compatibility; it is not a labeled attack corpus or detection benchmark. See docs/detection/SIGMA_RULES.md for supported syntax and limits.

## Threat intelligence

The local SOC can sync the live public CISA Known Exploited Vulnerabilities (KEV) JSON catalog with `python -m services.soc.sync_kev`. The catalog has no API key requirement and its data is CC0 1.0; the synchronizer validates the full feed and SHA-256 before atomically replacing the last-known-good snapshot in the SOC SQLite/SQLCipher store. Search it in the dashboard under **Threat intelligence**. KEV matches are vulnerability context only, not IOCs, proof of an affected asset, incidents, or detector ground truth. See [threat-intelligence source handling](docs/security/THREAT_INTEL_SOURCES.md).

The local SOC can also import Datadog Security Labs' pinned npm/PyPI malicious-package manifests with `python -m services.soc.malicious_package_feed`. This fetches only two bounded JSON manifests (never malware archives), records the source commit and SHA-256 values, and adds exact-version context to local SBOM assessment. A `null` source entry means malicious intent across versions; an exact-version list marks only those versions as compromised. Missing entries are inconclusive, not benign. This positive-only, GuardDog-selected source is **not** an approved model-training or performance-evaluation dataset. See [malicious package intelligence](docs/security/MALICIOUS_PACKAGE_INTEL.md).
## Service observability

Both APIs expose bounded-cardinality Prometheus metrics at `/metrics` for local development. The SOC and ingestion APIs also emit privacy-safe JSON access logs and a generated `X-Request-ID`; raw Uvicorn access lines are disabled on those services. See [the metrics and request-logging runbook](docs/operations/SERVICE_METRICS.md); non-loopback scraping requires a separate bearer token and the hosted read-only SOC demo disables metrics by default.

## API access controls and rate limits

Local SOC data-returning endpoints require `SOC_API_READ_TOKEN` (falling back to `SOC_API_TOKEN`) when accessed remotely. Write operations continue to require `SOC_API_TOKEN`; `sandbox_verdict` ingestion also requires the separate `SOC_VERIFIER_TOKEN` via `X-Chain2Wire-Verifier-Token` (otherwise loopback-only); ingestion event detail and outbox status require `INGEST_API_TOKEN`. The Render API explicitly opts into public reads while remaining read-only and synthetically seeded. Both FastAPI services apply bounded per-peer-IP write rate limits. See [API access controls and rate limits](docs/security/API_ACCESS_AND_RATE_LIMITS.md) for environment variables, proxy credential handling and limitations.

## SQLite backup and recovery

See [the database encryption and backup/restore runbook](docs/operations/SQLITE_BACKUP_RESTORE.md) for SQLCipher-backed local evidence stores, separate out-of-band 256-bit keys, safe plaintext migration, encrypted snapshots, integrity checks and restore commands. The full local Compose lab requires encryption keys and fails closed without them. The Render `/tmp` database remains ephemeral and is not a real-evidence destination.

## Current development environment

Researcher-provided system: Windows 11, 16 GB RAM, Intel Core i5-1135G7, Intel Iris Xe integrated graphics, and Docker Desktop not installed. Latest PowerShell reading supplied on 2026-12-09 showed approximately 11.83 GiB free on C:. The 14.97 GB hidden volume labelled Image is GPT type Recovery and is not project storage. Do not assign, format, resize, or use it; do not modify DELLSUPPORT or WINRETOOLS. Dedicated GPU VRAM/CUDA capability is not assumed.

The separate 14.97 GB volume labelled `Image` is a hidden Windows Recovery partition. It is not project storage and must not be assigned, formatted, resized, or used. Do not modify `DELLSUPPORT` or `WINRETOOLS`.

Do not download datasets, container images, or large model weights to the laptop. Do not install Docker Desktop until adequate storage is available and the disk-space discrepancy is reconciled.

## CPU/mock quickstart

Requires Python 3.11 or later. These commands run without Docker, CUDA, Redpanda, Neo4j, or internet-facing services.

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,service]"
python -m pytest -q
python -m lab.chain2wire_bench.validate
```

Run the local ingestion API on loopback only:

```powershell
uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

The API exposes `/healthz`, `/api/v1/events`, `/api/v1/ingest/formats`, `/api/v1/ingest`, `/api/v1/telemetry/events`, `/api/v1/events/{event_id}`, and outbox status/flush endpoints. Multi-format import accepts bounded UTF-8 request bodies with X-Source-Format, X-Source-Name and optional JSON X-Field-Mapping headers; the dashboard forwards raw file bytes through a same-origin streaming upload route. Non-loopback writes require INGEST_API_TOKEN; the SOC write API separately requires SOC_API_TOKEN and the relay sends it as a bearer credential. Sandbox-verdict records require the additional SOC_VERIFIER_TOKEN header; the general relay never carries this credential. The full-lab Compose profile now fails during configuration unless distinct random ingestion, SOC write, SOC read and SQLCipher database secrets are supplied in the untracked `.env` file. The relay uses the SOC write token only inside the isolated Compose network and explicitly opts into HTTP there; never reuse those local values remotely. Set the separate SOC_VERIFIER_TOKEN whenever a non-loopback trusted verifier submits verdict records. GitHub webhook HMAC uses INGEST_WEBHOOK_SECRET. The Compose profile has no built-in API bearer token; required random credentials must be supplied in `.env`. GitHub webhook intake at `/webhooks/github` is disabled until an `INGEST_WEBHOOK_SECRET` is configured; it verifies GitHub's HMAC-SHA256 signature and does not store the raw webhook body.

## M1 lab options

The Compose profiles are opt-in:
- `full-lab`: Redpanda, Neo4j, Anvil, ingestion API, SOC API and the new internal SOC relay. To start only the relay path, name `redpanda ingestion-api soc-api soc-relay` explicitly in `docker compose up`; the optional heavy lab services will then stay stopped.
- `zeek-offline`: Zeek reads an explicitly supplied PCAP file; this is offline analysis, not live host capture.

To generate the tiny synthetic DNS PCAP, install the optional Scapy dependency with `python -m pip install -e ".[lab]"` and run `python -m lab.chain2wire_bench.generate_pcap`. The generated PCAP is ignored by Git. All example IPs are documentation ranges; no real traffic is sent.

The current laptop is not the target for the full container stack. The Compose files are configuration artefacts until a suitable no-cost execution slot is available. Do not run `make up` locally on this machine.

See [M1 implementation notes](docs/m1/IMPLEMENTATION.md) and [local/cloud execution strategy](docs/phase0/LOCAL_DEV_AND_CLOUD_EXECUTION.md).

## Documentation map

- `docs/phase0/SRS.md` — requirements and acceptance criteria.
- `docs/phase0/ARCHITECTURE_AND_API.md` — system components and event contracts.
- `docs/phase0/DATASET_PROTOCOL.md` — dataset governance and leakage prevention.
- `docs/phase0/THREAT_MODEL.md` — trust boundaries and sandbox requirements.
- `docs/phase0/TEST_PLAN.md` — testing strategy.
- `docs/phase0/RESEARCH_METHODOLOGY.md` — hypotheses, baselines, metrics, and ablations.
- `docs/phase0/DECISIONS.md` — architecture decision records.
- `docs/research/` — append-only research and experiment records.
- `docs/m8/IMPLEMENTATION.md` — reproducible SOC demonstration and interpretation boundaries.
- `docs/review/CRITICAL_REVIEW_AND_ACCEPTANCE_GATES.md` — traceability for all 250 engineering/research examiner questions and project acceptance gates.
- `docs/integration/INGESTION_TO_SOC_RELAY.md` — local broker-to-SOC relay contract, retry/quarantine semantics and limitations.

## M2 code graph work

The optional Tree-sitter graph extractor supports JavaScript/TypeScript, Python, and Solidity. The graph IR has separate syntax, symbol, call, and hook node types; the optional PyG scorer uses relation-specific R-GCN and GATv2. The API exposes `/analyze/code`; `/score/code` remains unavailable until a trained model checkpoint exists. Static sink rules are candidates, not vulnerability labels.

Main includes PR #114's opt-in `persist_candidates=true` path from `/analyze/code` into the SOC's typed `/api/v1/code-candidates/batch` endpoint. It stores source-free candidate metadata and hashes behind a dedicated `SOC_CANDIDATE_WRITE_TOKEN`; candidate reads require the separate SOC read token. Candidates remain context-only (`verified=false`, `model_scored=false`, no `alert_id`) and do not alter correlation or triage. PR #116 later merged a token-gated, private read-only `/code-candidates` inventory page. Render has the dashboard UI/read variable names configured, but the SOC write path remains disabled there. See [the integration design, access boundary and verification matrix](docs/m2/STATIC_CODE_CANDIDATE_INTEGRATION.md).

Install only the lightweight parser/API extras for CPU work:

```powershell
python -m pip install -e ".[dev,graph,service]"
python -m pytest -q
uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8003
```

See [M2 implementation notes](docs/m2/IMPLEMENTATION.md). The graph API is loopback-only unless `GRAPH_API_TOKEN` is configured; any remote exposure also requires HTTPS termination at a trusted proxy. Its source-analysis routes have streamed request-body limits, privacy-safe request logging and bounded per-process mutation rate limiting. PyTorch/PyG and QLoRA dependencies are optional and must not be installed on the laptop; training is deferred until labeled data is approved and free GPU capacity is available.

## M3 encrypted-flow and TTA work

M3 adds metadata-only classic-PCAP extraction, deterministic packet windows, a causal TCN + session-context GraphSAGE detector, optional River KSWIN drift monitoring, and gated feature/TENT adaptation. Multi-window scoring builds one host graph across a shared session group; overlapping windows do not inflate unique-flow counts. UDP/443 is not automatically called QUIC; TCP/443 is not automatically called DoH. Both scoring endpoints fail closed until a trained checkpoint exists.

See [M3 implementation notes](docs/m3/IMPLEMENTATION.md) for extraction, dataset validation, API and training commands, limitations, and acceptance criteria. The CPU path requires no GPU, Docker, or paid service. PyTorch/PyG and River remain optional.

## Safety boundary

All attack fixtures are synthetic or explicitly authorized. M1 fixtures contain event metadata only; they do not execute package hooks, perform exploit attempts, or generate command-and-control traffic. Dynamic analysis is deferred until the dedicated sandbox controls and security tests exist.

## Development principles

1. Evidence before claims: every milestone requires tests and artifacts.
2. Reproducibility: record commit SHA, config, seed, dataset hashes, and environment.
3. Fail closed: unknown, timed-out, and harness-error states are not benign verdicts.
4. Data integrity: preserve source labels, licensing, and dataset provenance.
5. Resource awareness: CPU/mock mode is a first-class path, not a degraded fallback.


## M4 deterministic verification

M4 adds a fixed-fixture Docker worker with preinstalled strace, non-root execution, read-only root filesystem, bounded tmpfs/CPU/memory/PIDs/time, no host mounts or Docker socket, and a private internal-only HTTP sinkhole. The verifier distinguishes connection attempts, successful connections, and independently confirmed HTTP bytes. A successful connect() alone is not exfiltration.

The Foundry fixture pair demonstrates a reentrant withdrawal against a vulnerable vault and a patched checks-effects-interactions vault. The Python verifier reads the owner-balance invariant before/after and maps failures/timeouts to non-benign verdicts.

Read [M4 implementation notes](docs/m4/IMPLEMENTATION.md). The real Docker and Foundry workflows are manual-only to prevent unexpected Actions usage. No arbitrary malware or third-party package archive is executed; containers are not treated as a VM isolation boundary.

## M5 provenance and dialectical SOC

M5 adds an SQLite-backed CPU/mock incident store, explicit provenance correlation, deterministic Investigator → Challenger → Judge triage, and SARIF 2.1.0 export. It uses shared PR, commit, build, container, event, alert, and evidence identifiers. Scenario membership alone never creates a provenance edge.

The three triage roles are structured deterministic policy agents, not separate trained LLMs. Optional LangGraph executes the same node sequence without an external LLM API; the default CPU path runs without LangGraph or credentials. The policy escalates only when explicit code-to-flow provenance and a positive verifier result explicitly linked to that alert chain agree. Unlinked sandbox results remain audit evidence and force human review. Dismissal requires explicitly linked NO_EXPLOIT results and low detector scores; otherwise it requests human review. The confidence constants are uncalibrated policy values, not probabilities.

See [M5 implementation notes](docs/m5/IMPLEMENTATION.md). Neo4j, LLM providers, Shuffle, and public hosting remain optional and are not required for the CPU/mock path. No triage-accuracy or false-positive reduction result is claimed.


## Deployment and research-paper workspace

The Render read-only research demo configuration is documented in [the deployment guide](docs/deployment/RENDER_RESEARCH_DEMO.md) and the [hosted demo walkthrough](docs/operations/HOSTED_DEMO_OPERATIONS.md). The live deployment logs confirm API startup, but an external HTTP verification from the current execution environment remains unavailable; do not overstate that as a passed public smoke test.

The separate IEEE research workspace is maintained on the draft branch [`research/base-paper-study-v2`](https://github.com/Shrulex/chain2wire-soc/tree/research/base-paper-study-v2) and tracked in [PR #100](https://github.com/Shrulex/chain2wire-soc/pull/100). It contains a five-paper IEEE shortlist, the CrossHound overall comparator and ProfMal package-analysis sub-base, the rights register, an implementation-to-literature experiment map, dataset candidate screen, and a reproducible research protocol. Restricted publisher papers remain linked rather than copied; no PDF binary is included without confirmed redistribution rights.
\n## M6 dashboard and synthetic ablations

M6 adds a local Next.js incident dashboard backed by the existing SQLite SOC API, plus a deterministic CPU-only synthetic ablation runner. The UI shows incident dispositions, cross-layer provenance, typed code/flow/sandbox evidence, the Investigator/Challenger/Judge reasoning, and SARIF export. The three M6 fixture experiments compare provenance matching, triage policies, and gated feature TTA. See [M6 implementation notes](docs/m6/IMPLEMENTATION.md).

The dashboard is a loopback-only research interface; it is not authenticated for public deployment. The synthetic ablation outputs are implementation-validation data, not real-world SOC benchmark results. No false-positive reduction or generalization claim is made.



### M6 synthetic validation snapshot

The initial CPU-only synthetic M6 run (16 versioned scenarios, seed 42) produced:
- E1 explicit provenance precision/recall/F1 1.000/1.000/1.000 versus scenario-only grouping 0.875/1.000/0.933.
- E2 disposition accuracy 0.500 for score-only, 0.625 for cross-layer without verifier, and 1.000 for the full deterministic triad on the fixture oracle labels.
- E3 controlled synthetic drift benign FPR 1.000 frozen versus 0.000 with gated TTA; attack recall remained 1.000 in both cases.

These are synthetic implementation/branch-coverage measurements only, not public-dataset or operational SOC performance. Exact fixture hash, confusion matrices, runner version and CI reference are in [the M6 result record](docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md).


## M7 research evaluation tooling

The M7 branch adds a dependency-light evaluator for approved binary benchmark predictions. It validates dataset admission metadata, unique sample IDs, group-disjoint train/validation/test splits, finite scores, validation-only threshold selection at a target recall, held-out test metrics, and group-level bootstrap intervals.

It also adds a local importer for SmartBugs Curated that maps upstream vulnerable source-line annotations to the most specific overlapping Tree-sitter nodes. This is an exploratory weakly supervised localization task: unannotated nodes are not verified secure examples, and each source contract retains its original license. Dataset contents and derived graphs are not committed.

See:
- [M7 evaluation protocol](docs/research/M7_EVALUATION_PROTOCOL.md)
- [SmartBugs source and label audit](docs/research/SMARTBUGS_CURATED_PROTOCOL.md)
- [M7 research log](docs/research/M7_RESEARCH_LOG.md)
- [Dataset manifest](docs/research/DATASET_MANIFEST.md)
- [Engineering and research evidence ledger](docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-11.md)
- [Experiment log](docs/research/EXPERIMENT_LOG.md)
- [Failure and contradiction register](docs/research/FAILURE_ANALYSIS.md)

No public dataset has been acquired, no model has been trained, and no public benchmark metric is available yet. M7 tooling is not complete until the CI suite passes and a license-reviewed, independently audited dataset is admitted.

### M7 benchmark implementation

The generic benchmark evaluator is `eval/benchmark.py`. It binds predictions to the exact dataset JSONL SHA-256, rejects group leakage and unreviewed manifests, selects a threshold on validation only, and computes held-out test metrics with group-level bootstrap intervals.

The CGT eThor reentrancy/SWC-107 subset was quarantined after its own paper reported 166 problematic/incorrect classifications for this weakness category; it is not an approved training set. Its label audit is documented in [CGT Evaluation Protocol](docs/research/CGT_EVALUATION_PROTOCOL.md). ReentrancyStudy-Data is under investigation but not approved. SmartBugs Curated remains a separate weakly supervised localization candidate. See [M7 Evaluation Protocol](docs/research/M7_EVALUATION_PROTOCOL.md) and [M7 Research Log](docs/research/M7_RESEARCH_LOG.md).

No public data, graph artifacts, or model checkpoints are committed. Source contracts retain original per-file licenses. No public benchmark result is claimed.


## P2 — Version-aware SBOM vulnerability context

A local SBOM assessment route and dashboard page accept CycloneDX JSON 1.4–1.6 and SPDX JSON 2.2–2.3 with versioned Package URLs. The uploaded inventory is parsed in memory and is not stored. A separate operator consent checkbox is required before package identities/versions are sent to the free public OSV API; OSV version matching is used rather than locally approximated semver rules. Matching CVE aliases are compared against the already-imported local CISA KEV snapshot. Results are analyst context only and do not create incidents or trigger response. See [SBOM assessment boundaries](docs/security/SBOM_VULNERABILITY_CONTEXT.md).


## P2 — Global evidence reference graph

The provenance workspace now reads a bounded snapshot of all stored typed evidence records, including imported security telemetry that is not part of an incident. It creates record-to-reference edges only for exact shared PR, commit, build, container and evidence-reference values. Scenario IDs, timestamps, shared hosts and IPs are not treated as causal links. The graph is an inspectable lineage view, not a trained graph-anomaly detector. See docs/architecture/GLOBAL_EVIDENCE_REFERENCE_GRAPH.md.


## P2 — Signed source provenance

The Sigstore source-provenance workflow creates a reproducible archive of a main-branch commit and an in-toto Statement v1 with the SLSA provenance v1 predicate. It checks that the statement binds the exact archive SHA-256 and Git commit. A keyless Cosign signing job is available through a manual workflow dispatch and is gated by explicit consent because publishing to public Sigstore Rekor exposes repository, commit and workflow metadata. Normal main pushes create only a private preparation artifact. See docs/security/SIGSTORE_SOURCE_PROVENANCE.md.


## Research dataset — OpenSSF Malicious Packages

The research pipeline admits a pinned Apache-2.0 OSV metadata snapshot from OpenSSF Malicious Packages. It hashes source reports, excludes withdrawn and range-only/ambiguous reports, and supports exact ecosystem/name/version matching against CycloneDX/SPDX SBOMs. A match is an analyst-review candidate only: the SBOM does not prove whether a package came from a public or private registry. The source is positive-only and includes upstream report labels, not independently adjudicated ground truth. See docs/research/OPENSSF_MALICIOUS_PACKAGES_DATASET.md. The successful CI admission run retains packages.jsonl, manifest.json and source-hashes.json as a 30-day artifact. For local SOC use, first run python -m services.soc.openssf_package_feed --check-only, then import the verified artifact into a persistent SQLCipher-configured local database with the documented command. The local SBOM API attaches exact-version OpenSSF report context without sending the SBOM to OpenSSF, creating incidents or treating missing entries as benign. Render remains read-only and its database ephemeral.

## Local Redpanda transport security

The optional full-lab broker uses mutual TLS on both Kafka listeners and separate client identities for ingestion, relay, one-shot ACL bootstrap and runtime verification. Topic/group ACLs restrict ingestion to writing source topics and the relay to reading source topics plus publishing quarantine metadata. Export KAFKA_CERT_GID=$(id -g) and generate the short-lived local certificates before starting Compose with bash scripts/generate_local_kafka_pki.sh; generated private keys use mode 0640, are readable only by their owner and the host primary group, live under .local-secrets/, and are excluded from Git. Remote plaintext Kafka bootstrap addresses fail closed in the shared client configuration. The Redpanda node configuration is staged by an isolated one-shot initializer so the broker runs without added capabilities. The Admin API is loopback-only and protected-mode constrained for this disposable lab; it is not separately authenticated and any process inside the broker's network namespace remains trusted. See the Redpanda mTLS/ACL runbook at docs/security/REDPANDA_MTLS_AND_ACLS.md and the relay integration contract at docs/integration/INGESTION_TO_SOC_RELAY.md. This remains a single-node test broker, not a highly available production cluster.

## SQLite concurrency and idempotency

The ingestion event/outbox store and SOC evidence store use explicit SQLite write transactions for their idempotency check-and-insert paths. The SOC record store now acquires a write reservation before checking record IDs, so independent database connections return a deterministic duplicate or typed conflict instead of racing into an unhandled uniqueness error. A 12-connection regression suite covers identical and conflicting writes against both stores. This verifies correctness under a bounded same-host connection race, not throughput, multi-host distributed writes, high availability or an SLA. See docs/operations/SQLITE_CONCURRENCY_AND_IDEMPOTENCY.md. The Render demo database remains ephemeral and is not a durable evidence destination.

Sigma rule matches also preserve rule-author-supplied MITRE ATT&CK tactic tags and parse attack.t#### / attack.t####.### technique tags into official technique links. The dashboard explicitly marks them as rule metadata, not event-inferred or confirmed adversary behavior. See docs/detection/SIGMA_RULES.md.

The live Redpanda relay runtime verifier also fault-injects a single SOC API stop/start: it verifies the relay retries the exact Kafka message while the committed source offset remains exactly unchanged, then persists the message exactly once and advances the offset only after the API returns. This is a single-node controlled recovery test, not HA or an availability SLA. See the outage/recovery section in docs/integration/INGESTION_TO_SOC_RELAY.md.


## Evidence-store backup and restore

Both evidence stores have separate local backup/verification/restore commands because they use different SQLCipher keys and schemas. The SOC database uses its SOC backup CLI; the ingestion event/outbox database uses python -m services.ingestion.backup and the separate EVENT_DATABASE_ENCRYPTION_KEY. Both paths have integrity and restore tests. Backups remain manually triggered; scheduling, off-site replication, retention/rotation, alerts and managed key custody are not provided. Never use the Render demo's ephemeral storage as a backup or evidence destination. See docs/operations/SQLITE_BACKUP_RESTORE.md.

The same request ID is returned through the Next.js SOC and ingestion API proxies only when it is a valid backend-minted 32-character hexadecimal value; browser-supplied request IDs are discarded before either upstream request.

## 12 December 2026 release state

Main `3bf432f35f7ec20ff9e87af7e1879c1b6263cdac` includes merged PR #114, the opt-in static-code-candidate evidence bridge. Pre-merge exact-head CI passed 525 tests with 11 optional skips and one warning; both dependency audits, live Redpanda relay, public telemetry input, CISA KEV, malicious-package feed and OpenSSF dataset admission passed. The merge-triggered main workflows also completed successfully: CPU/application CI [48981878728](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878728), dependency audit [48981878820](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878820), live Redpanda relay [48981878754](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878754), public telemetry [48981878830](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878830), CISA KEV [48981878738](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878738), malicious-package feed [48981878683](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878683), OpenSSF admission [48981878823](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878823), and Sigstore provenance preparation [48981878978](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878978). The optional public Rekor signing step was skipped by design; no public signature publication is claimed.

PR #114 connects local Tree-sitter/static sink candidates to typed SOC evidence via an opt-in publisher. Candidate records contain bounded provenance and hashes, not source snippets; use a separate `SOC_CANDIDATE_WRITE_TOKEN`, and keep the graph API loopback-only unless a separate `GRAPH_API_TOKEN` is configured. Static candidates remain `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, and cannot carry an `alert_id` or independently create an incident. The real loopback HTTP integration test verifies publisher-to-SOC SQLite persistence, private read-back and idempotent retry. The graph-analysis service is not hosted on Render and this feature is not enabled in the public demo.

PR #110 adds streamed ASGI request-body limits to the SOC and ingestion APIs and a 1 KiB limit to the dashboard rule-toggle proxy. PR #112 rejects missing, opaque, mismatched or non-same-origin browser requests before reading/forwarding telemetry, SBOM and Sigma-rule POSTs. These are bounded request and CSRF controls, not a distributed WAF, user identity system or RBAC.

The Render API and dashboard deployment records both report `live` on exact main commit `3bf432f`: API deployment `dep-dcel3ftbedkc73buk38g` and dashboard deployment `dep-dcel3ftbedkc73buk3d0`. Both are one-instance Free web services in Singapore. The public demo remains empty/read-only and SQLite storage is ephemeral. Direct external HTTP probes were inaccessible from this execution environment; deployment status is verified from Render deploy records, not a fresh public response test.

These engineering checks do not create a trained public detector, a balanced benchmark, a fully orchestrated live code/flow/model/verifier pipeline, durable cloud evidence storage, VM-grade arbitrary-code isolation, or executed firewall/quarantine actions. No real-world precision/recall/FPR claim is made. See docs/review/CRITICAL_REVIEW_AND_ACCEPTANCE_GATES.md and docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-12.md.

## 12 December 2026 — verifier credential and CI maintenance update

Main `701ec4faf6b55dd50aa0cd3cd125cba0466320a5` includes PR #106's dedicated verifier-result ingestion credential and PR #107's Setup Node v7 migration. `sandbox_verdict` writes require both the general SOC write credential and a separate `SOC_VERIFIER_TOKEN`; if the verifier token is unset, remote verdict submissions fail closed and only loopback/local test clients are allowed. The ordinary relay does not receive this token. PR #106's exact-head CPU/application, dependency, relay, CISA, malicious-package and OpenSSF admission checks passed. PR #107's exact-head CPU CI and dependency audits passed.

The token split is not a signed attestation or proof of trusted execution. It narrows which clients may submit verdicts; a compromised verifier token can still forge verdicts. See [API access control](docs/security/API_ACCESS_AND_RATE_LIMITS.md) and [the threat model](docs/phase0/THREAT_MODEL.md).


## Current repository state — 13 December 2026

- **Main:** `0c9409bf3dcfe273fbf49011e593b3a506f90705`; PR #146 merged the isolated dual-runtime implementation after all eight exact-head GitHub Actions workflows passed.
- **Validation:** the CPU/contract suite reported 652 passed, 11 skipped and one warning. Docker/Foundry/optional ML integration skips and unexecuted full-stack acceptance remain explicit.
- **Render:** the pre-existing API and dashboard remain a read-only synthetic showcase on Free services. They are not the new interactive DEMO profile or a LIVE endpoint.
- **Interactive DEMO/LIVE:** Compose profiles and operational documentation are merged; clean full-stack startup, cross-mode fault injection, actual PostgreSQL role execution and backup/restore remain to be recorded on a Docker-capable host.
- **Research:** no balanced, independently label-audited real-data corpus is admitted, no public-data model is trained, and no real-world detection metrics are claimed.
- **Security/operations:** no production SLA, HA, compliance certification, VM-grade arbitrary-code isolation or autonomous remediation is claimed. Hosted LIVE remains NO-GO under the zero-purchase charter.

> **Operator guide:** [Service user and operator manual](docs/USER_OPERATOR_MANUAL.md) explains the public read-only Render showcase, the isolated local interactive DEMO, the local LIVE lab, credentials, telemetry workflow and production limitations. The dashboard also includes an **Operator manual** page.


## Current release — 13 December 2026

The unified interactive DEMO/LIVE implementation merged to `main` in PR [#146](https://github.com/Shrulex/chain2wire-soc/pull/146), squash commit `0c9409bf3dcfe273fbf49011e593b3a506f90705`. Project charter and execution audit plan are in main from PR #145.

The merged codebase supports one shared typed SOC processing engine with separate `SOC_MODE=demo` and `SOC_MODE=live` runtime boundaries. DEMO has an inert scenario simulator and epoch-fenced DEMO-only reset. LIVE has a separate API/worker, PostgreSQL evidence store, S3-compatible raw/evidence buckets, Kafka transport, JWT/RBAC, case workflow and DRY_RUN-only SOAR planning. Each mode has separate environment configuration, database/schema, buckets, topics and operator paths.

### Exact-head validation

All eight configured GitHub Actions workflows passed on the exact PR #146 head `788a24dd3ddf51cb0131a98bf85db877ec972b4d`:
- [Application/CPU contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100249): **652 passed, 11 skipped, 1 warning**.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100222): success.
- [Live Relay Runtime Smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100219): success.
- [Real public telemetry input smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100204): success.
- [Live malicious package manifest compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100355): success.
- [Live CISA KEV feed compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100214): success.
- [OpenSSF malicious package dataset admission](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100277): success.
- [SmartBugs Curated parser preflight](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100255): success.

The CPU-job skips cover optional PyTorch/LangGraph and separate Docker/Foundry integration tests. The exact-head CI result is code/contract evidence; it does not prove full multi-container startup, browser acceptance, actual PostgreSQL role application, backup recovery, hostile-code isolation or real-world detection quality.

### Current operational boundary

The existing Render Free API/dashboard remain the older read-only synthetic showcase. The newly merged interactive DEMO and LIVE profiles are local Compose targets and have not been deployed to Render. LIVE is not hosted and must not receive real production traffic. The no-purchase constraint remains in force.

See [LIVE operations](docs/live/OPERATIONS.md), [production readiness](docs/live/PRODUCTION_READINESS.md), [the operator manual](docs/USER_OPERATOR_MANUAL.md), and [the execution/audit plan](docs/EXECUTION_VALIDATION_AUDIT_PLAN.md).

### Render deployment

Both existing services are one-instance Free web services in Singapore and report live:
- API: [https://chain2wire-soc-api-y299.onrender.com](https://chain2wire-soc-api-y299.onrender.com), deploy `dep-dcf3q76tlv9c73caaf9g` (live; deterministic M8 startup seeding enabled, read-only).
- Dashboard: [https://chain2wire-soc-dashboard-y299.onrender.com](https://chain2wire-soc-dashboard-y299.onrender.com), deploy `dep-dcf3t1dg1s2s739bugag` (live on main `1949371`).

The Render environment-variable **name** inventory includes `SOC_API_READ_TOKEN` on the API and dashboard and `SOC_CANDIDATES_UI_TOKEN` on the dashboard; secret values are not read or written in this repository. An authenticated public-browser session has not been independently verified from this environment.

**Hosted boundary:** the public SOC API is configured for deterministic synthetic M8 startup seeding while remaining read-only. The hosted sample contains eight scenarios, seven correlated incidents and one drift-only observation; all are fixtures, not live detections. Candidate writes remain disabled, the private candidate inventory may be empty, graph analysis and npm analysis remain local-only, and telemetry file ingestion through the dashboard proxy is disabled. Do not treat the hosted page as a live scanner, ingestion endpoint, or detection service.

### SmartBugs parser/localization evidence

The pinned SmartBugs Curated source snapshot (`230e649123477eff332742a59a1c7cc6dc286cab`) was checked out transiently on ephemeral GitHub runners and parsed twice successfully:
- **143/143** contracts imported; 0 skipped.
- **72,028** syntax nodes; **212** nodes mapped to upstream annotated vulnerable source lines.
- Deterministic contract groups: 100 train / 21 validation / 22 test; grouping is exact source SHA only and does not prevent clone/template/repository-family leakage.
- All 143 contract files lacked SPDX declarations. Their original per-file licences remain **UNREVIEWED**; `license_verified=false`.
- Only aggregate reports were retained; source checkout and graph JSONL were removed from the ephemeral runner.

This validates parser/import and weakly supervised line-localization coverage only. SmartBugs is not a balanced safe/vulnerable corpus, unannotated syntax nodes are not verified safe, and no model was trained or detection metric computed. It is not admitted for classifier training, FPR estimation or generic vulnerability-detection claims.

### Research and spend status

The research question compares explicit provenance/evidence-reference correlation plus deterministic verification against isolated detectors and text-only alert triage. The 20-paper IEEE shortlist and dataset/method protocol are documented under `research/`. The shortlist is not a systematic review or novelty proof; publisher/author PDFs are linked only where access is verified, and restricted PDFs are not mirrored.

No balanced independently label-audited public dataset has passed the admission gate. DIVE, OpTC, LANL, MalwareBench and the newer npm corpora remain unadmitted for model-performance claims. No public-dataset HeteroGNN checkpoint is trained, and no Chain2Wire real-world detection metric is claimed. Synthetic M4/M6/M8 scenarios remain mechanism/regression evidence only.

Both existing Render services remain on Free plans. No paid resources, billing activation, payment method, paid API/dataset or additional hardware was used.

**Cross-layer AI-assisted security operations for software supply-chain and DeFi threat detection.**

Chain2Wire-SOC investigates whether correlating pre-deployment code provenance with runtime encrypted-flow telemetry, then requiring deterministic verification before SOC disposition, can improve multi-stage attack detection and reduce false-positive triage.

## Research question

Does cross-layer provenance correlation combined with deterministic security verification (`forge test` and `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions compared with isolated detectors and text-only multi-agent triage?

## Project status

- **Phase 0:** architecture, threat model, schemas, dataset protocol, and CPU CI baseline established.
- **M1 — Lab & Telemetry:** typed PR/build/Zeek/drift ingestion, SQLite outbox, HMAC-verified GitHub webhooks, and the schema-validating Kafka-to-SOC relay are implemented. Versioned Sigma rule-match events are derived only from validated stored telemetry and a pinned rule version/digest, published through the durable outbox to security.sigma.matches, consumed by the mTLS/ACL Redpanda relay, and stored separately in SOC evidence. Each match links only to its exact source telemetry event; Sigma-only triage remains NEEDS_HUMAN and SARIF exports context only. PR #98 passed CPU/application CI, dashboard production build, full-stack HTTP smoke, dependency audit, live public-input compatibility, OpenSSF admission and live Redpanda mTLS/ACL runtime verification. A bounded normalizer accepts JSON/JSONL, OCSF JSON, GELF JSON, CSV/TSV, Zeek JSONL/TSV, CEF, RFC5424 syslog, Windows Event/generic XML and payload-free PCAP/PCAPNG IPv4/IPv6 flow summaries; supported uploads can use one bounded gzip wrapper (`.jsonl.gz`, `.ndjson.gz`, and `.pcap.gz`). XML rejects DTD/entity declarations; PCAP parsing has byte, packet and unique-flow limits and stores metadata only. Full limits and unsupported formats are documented in [the telemetry import contract](docs/integration/TELEMETRY_INPUTS.md). An optional investigation scope only groups rows; exact identifiers are still required for graph edges. The official Zeek trace-derived conn.log documentation record is used for parser integration tests only, not as a benchmark dataset. The latest Redpanda runtime smoke run [#40](https://github.com/Shrulex/chain2wire-soc/actions/runs/48825234035) passed on Redpanda v26.3.2: four typed source records persisted, duplicate delivery remained idempotent, offsets advanced after handling, and schema-invalid data was quarantined with metadata only. Raw PR/build/Zeek/drift events alone created zero incidents. Live Neo4j/Zeek sensor integration remains unverified.
- **M2 — Code Graph & QLoRA:** Tree-sitter heterogeneous graph extraction, static analysis adapters, graph model and QLoRA training foundations merged. No audited training corpus or trained checkpoint exists.
- **M3 — Encrypted Flow & TTA:** metadata-only PCAP extraction, flow features, TCN/session-context GraphSAGE training path, KSWIN integration and guarded TTA merged. No approved traffic corpus or trained checkpoint exists.
- **M4 — Deterministic Verification:** fixed synthetic Docker/strace package fixtures and Foundry local-EVM invariant verifier are now exercised on ephemeral GitHub-hosted Linux runners. The latest Docker integration run passed 20 tests across benign, denied-egress, sinkhole connect-only, sinkhole upload and timeout fixtures; the latest Foundry run passed 10 tests, including the vulnerable-vault `PASS_EXPLOIT` and patched-vault `NO_EXPLOIT` cases. See [M4 integration evidence](docs/sandbox/M4_INTEGRATION_RESULTS.md). This validates fixed fixtures, not arbitrary hostile-code isolation.
- **M5 — Provenance & Dialectical SOC:** SQLite evidence store, explicit cross-layer correlation, deterministic Investigator/Challenger/Judge policy, and SARIF export merged. External telemetry can join an incident as context only through exact PR/commit/build/container identifiers or shared evidence references; derived Sigma matches link by exact source_event_id. Sigma-only triage remains NEEDS_HUMAN and SARIF treats the match as a context-only note; this path is merged and live-relay verified in PR #98.
- **M6 — Dashboard & Synthetic Ablations:** the Next.js dashboard provides incident overview/detail, explicit-edge provenance, read-only verification records and flow/drift context. Synthetic scenarios remain regression/ablation inputs, not user telemetry or detection evidence. The hosted Render API is configured with synthetic startup seeding enabled and remains read-only.
- **M7 — Research Evaluation:** generic manifest-gated evaluator, SmartBugs Curated weak-localization importer, dataset-agnostic graph-level HeteroGNN head, group-isolated contract loader, and manifest-gated trainer merged to `main` on 2026-12-09 (PR #12). CPU CI passed 167 tests with 8 optional tests skipped on the validated PR head. No primary public dataset has passed license and label review; no public model has been trained.
- **M7-E1 dataset audit:** the pinned CVE Smart Contracts 2026-08-14 release has 491 selected CVE-linked contracts but only one SWC-107/Iuliano 1A1 Reentrancy case. The upstream says CVE claims are not independently verified, and third-party contract sources are excluded from its repository-wide CC BY 4.0 grant. It is not admitted as the primary Reentrancy benchmark; no archive/source files were downloaded. See `docs/research/CVE_SMART_CONTRACTS_DATASET_AUDIT.md`.
- **M7-E2 — Source-line localization:** SmartBugs Curated remains weakly supervised exploration only. Its importer now records each source file's SHA-256, size and SPDX declaration(s) in the graph JSONL and sidecar manifest. Missing or multiple declarations are flagged, and every file remains `UNREVIEWED` with `license_verified=false` until human per-file review. No source archive has been downloaded.
- **M7 evaluation integrity:** held-out predictions are now bound to the evaluated Git source commit, and the evaluator independently requires at least two distinct leakage groups per class in every split. Reports include per-class group counts. This is an input-integrity safeguard, not a dataset-admission or model-performance claim.
- **M7-E3 — Encrypted-flow drift:** a synthetic-only, payload-free KSWIN experiment exercises the existing flow-summary features, warm-up and family-wise alpha correction. A separate CESNET-QUIC22 XS reader is rights-gated and requires a pre-existing cache; no real cache has been evaluated. Drift signals can now be serialized as typed `FlowDriftObservation` SOC context and published to `wire.drift`. They are not alerts: drift-only input cannot create an incident, drift does not change escalation/dismissal criteria, and SARIF renders it as an informational note. The dataset licence remains unresolved; APP service labels and drift are not malicious-traffic ground truth.
- **M8 — End-to-End SOC Demo:** an eight-case synthetic metadata runner remains in local/CI regression coverage. The hosted API now starts the same deterministic fixtures in read-only mode so the dashboard can be inspected. Synthetic policy integration does not demonstrate real-world detection accuracy.
- **Experimental status:** M4 fixed synthetic runtime fixtures, M6 synthetic mechanism results, M7-E3 synthetic distribution-drift smoke test (plus a not-yet-run, rights-gated cached-QUIC22 reader), and M8 synthetic policy-integration results only. No public-dataset training, real-model benchmark, malicious-traffic performance claim, arbitrary malicious-package isolation claim, or production detection result is claimed.

## Zero-purchase development strategy

The project must remain buildable without purchasing cloud compute or software:
- GitHub Actions runs short CPU tests and static Compose validation.
- SQLite and a transactional outbox provide local ingestion persistence; Redpanda is an optional local broker. An operator-invoked online SQLite backup/restore CLI is available; it does not add automatic or off-host backup. Synthetic fixtures remain only for regression/ablation tests.
- Colab/Kaggle free notebook sessions may be used for bounded model experiments when free resources are available. No continuous service is hosted there.
- The multi-container lab is opt-in. It is not started automatically in CI and must not be installed on the current laptop while storage is constrained.
- No paid VM, hosted database, managed queue, or paid GPU is a project dependency.

## Public deployment target

The repository includes a Render Blueprint for a **free, read-only research demo** with synthetic walkthrough data, and both services are live:
- **Dashboard:** [Chain2Wire-SOC](https://chain2wire-soc-dashboard-y299.onrender.com)
- **API:** [Health check](https://chain2wire-soc-api-y299.onrender.com/healthz) · [Read-only incident feed](https://chain2wire-soc-api-y299.onrender.com/api/v1/incidents) · [Flow-drift context](https://chain2wire-soc-api-y299.onrender.com/api/v1/telemetry/flow-drift?limit=50)
- **Dashboard analysis:** [Provenance graph](https://chain2wire-soc-dashboard-y299.onrender.com/provenance) · [Verification lab](https://chain2wire-soc-dashboard-y299.onrender.com/verification) · [Model telemetry](https://chain2wire-soc-dashboard-y299.onrender.com/telemetry)
- FastAPI Swagger/OpenAPI endpoints are intentionally disabled in hosted read-only mode; API reference and operational notes are maintained in the repository.
- The hosted SOC API has SOC_DEMO_MODE=true and SOC_READ_ONLY=true: it seeds deterministic synthetic incidents but blocks public mutations. The separate local ingestion service is not exposed by the Render Blueprint. The dashboard /ingest UI is disabled on Render and requires a configured local/self-hosted ingestion URL.
- Next.js dashboard calls the API's public HTTPS URL server-side. Both services are Free in Singapore; Render Free web services cannot receive private-network traffic, so hostport-to-hostport routing is not used.
- Services deploy after GitHub checks pass; the Blueprint has `autoSync=false`, so infrastructure changes require manual review. Keep usage within included Free quotas; do not add a payment method, paid add-on, or upgrade.
- All SOC write endpoints are disabled in hosted demo mode; no re-triage control is exposed in the dashboard.
- SQLite lives on ephemeral `/tmp` storage and is not a durable evidence store. No live telemetry is ingested by the hosted deployment; it is not production monitoring.
- No hosted database, message broker, model checkpoint, external LLM/API key, dataset acquisition, or paid resource is provisioned.
- The hosted verifier confirmed 7 GET endpoints with HTTP 200 and 4 negative write probes with HTTP 405. The report is archived at `research/evidence/render-live-verification-2026-12-10.json`.

Deployment and verification details are in [docs/deployment/RENDER_RESEARCH_DEMO.md](docs/deployment/RENDER_RESEARCH_DEMO.md).

## Configurable detection rules

A constrained Sigma YAML subset can be imported, versioned, enabled or disabled, and evaluated against normalized Windows security telemetry. Matches are context-only and do not create incidents or trigger response. The pinned public SigmaHQ reference workflow checks real rule syntax compatibility; it is not a labeled attack corpus or detection benchmark. See docs/detection/SIGMA_RULES.md for supported syntax and limits.

## Threat intelligence

The local SOC can sync the live public CISA Known Exploited Vulnerabilities (KEV) JSON catalog with `python -m services.soc.sync_kev`. The catalog has no API key requirement and its data is CC0 1.0; the synchronizer validates the full feed and SHA-256 before atomically replacing the last-known-good snapshot in the SOC SQLite/SQLCipher store. Search it in the dashboard under **Threat intelligence**. KEV matches are vulnerability context only, not IOCs, proof of an affected asset, incidents, or detector ground truth. See [threat-intelligence source handling](docs/security/THREAT_INTEL_SOURCES.md).

The local SOC can also import Datadog Security Labs' pinned npm/PyPI malicious-package manifests with `python -m services.soc.malicious_package_feed`. This fetches only two bounded JSON manifests (never malware archives), records the source commit and SHA-256 values, and adds exact-version context to local SBOM assessment. A `null` source entry means malicious intent across versions; an exact-version list marks only those versions as compromised. Missing entries are inconclusive, not benign. This positive-only, GuardDog-selected source is **not** an approved model-training or performance-evaluation dataset. See [malicious package intelligence](docs/security/MALICIOUS_PACKAGE_INTEL.md).
## Service observability

Both APIs expose bounded-cardinality Prometheus metrics at `/metrics` for local development. The SOC and ingestion APIs also emit privacy-safe JSON access logs and a generated `X-Request-ID`; raw Uvicorn access lines are disabled on those services. See [the metrics and request-logging runbook](docs/operations/SERVICE_METRICS.md); non-loopback scraping requires a separate bearer token and the hosted read-only SOC demo disables metrics by default.

## API access controls and rate limits

Local SOC data-returning endpoints require `SOC_API_READ_TOKEN` (falling back to `SOC_API_TOKEN`) when accessed remotely. Write operations continue to require `SOC_API_TOKEN`; `sandbox_verdict` ingestion also requires the separate `SOC_VERIFIER_TOKEN` via `X-Chain2Wire-Verifier-Token` (otherwise loopback-only); ingestion event detail and outbox status require `INGEST_API_TOKEN`. The Render API explicitly opts into public reads while remaining read-only and synthetically seeded. Both FastAPI services apply bounded per-peer-IP write rate limits. See [API access controls and rate limits](docs/security/API_ACCESS_AND_RATE_LIMITS.md) for environment variables, proxy credential handling and limitations.

## SQLite backup and recovery

See [the database encryption and backup/restore runbook](docs/operations/SQLITE_BACKUP_RESTORE.md) for SQLCipher-backed local evidence stores, separate out-of-band 256-bit keys, safe plaintext migration, encrypted snapshots, integrity checks and restore commands. The full local Compose lab requires encryption keys and fails closed without them. The Render `/tmp` database remains ephemeral and is not a real-evidence destination.

## Current development environment

Researcher-provided system: Windows 11, 16 GB RAM, Intel Core i5-1135G7, Intel Iris Xe integrated graphics, and Docker Desktop not installed. Latest PowerShell reading supplied on 2026-12-09 showed approximately 11.83 GiB free on C:. The 14.97 GB hidden volume labelled Image is GPT type Recovery and is not project storage. Do not assign, format, resize, or use it; do not modify DELLSUPPORT or WINRETOOLS. Dedicated GPU VRAM/CUDA capability is not assumed.

The separate 14.97 GB volume labelled `Image` is a hidden Windows Recovery partition. It is not project storage and must not be assigned, formatted, resized, or used. Do not modify `DELLSUPPORT` or `WINRETOOLS`.

Do not download datasets, container images, or large model weights to the laptop. Do not install Docker Desktop until adequate storage is available and the disk-space discrepancy is reconciled.

## CPU/mock quickstart

Requires Python 3.11 or later. These commands run without Docker, CUDA, Redpanda, Neo4j, or internet-facing services.

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,service]"
python -m pytest -q
python -m lab.chain2wire_bench.validate
```

Run the local ingestion API on loopback only:

```powershell
uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

The API exposes `/healthz`, `/api/v1/events`, `/api/v1/ingest/formats`, `/api/v1/ingest`, `/api/v1/telemetry/events`, `/api/v1/events/{event_id}`, and outbox status/flush endpoints. Multi-format import accepts bounded UTF-8 request bodies with X-Source-Format, X-Source-Name and optional JSON X-Field-Mapping headers; the dashboard forwards raw file bytes through a same-origin streaming upload route. Non-loopback writes require INGEST_API_TOKEN; the SOC write API separately requires SOC_API_TOKEN and the relay sends it as a bearer credential. Sandbox-verdict records require the additional SOC_VERIFIER_TOKEN header; the general relay never carries this credential. The full-lab Compose profile now fails during configuration unless distinct random ingestion, SOC write, SOC read and SQLCipher database secrets are supplied in the untracked `.env` file. The relay uses the SOC write token only inside the isolated Compose network and explicitly opts into HTTP there; never reuse those local values remotely. Set the separate SOC_VERIFIER_TOKEN whenever a non-loopback trusted verifier submits verdict records. GitHub webhook HMAC uses INGEST_WEBHOOK_SECRET. The Compose profile has no built-in API bearer token; required random credentials must be supplied in `.env`. GitHub webhook intake at `/webhooks/github` is disabled until an `INGEST_WEBHOOK_SECRET` is configured; it verifies GitHub's HMAC-SHA256 signature and does not store the raw webhook body.

## M1 lab options

The Compose profiles are opt-in:
- `full-lab`: Redpanda, Neo4j, Anvil, ingestion API, SOC API and the new internal SOC relay. To start only the relay path, name `redpanda ingestion-api soc-api soc-relay` explicitly in `docker compose up`; the optional heavy lab services will then stay stopped.
- `zeek-offline`: Zeek reads an explicitly supplied PCAP file; this is offline analysis, not live host capture.

To generate the tiny synthetic DNS PCAP, install the optional Scapy dependency with `python -m pip install -e ".[lab]"` and run `python -m lab.chain2wire_bench.generate_pcap`. The generated PCAP is ignored by Git. All example IPs are documentation ranges; no real traffic is sent.

The current laptop is not the target for the full container stack. The Compose files are configuration artefacts until a suitable no-cost execution slot is available. Do not run `make up` locally on this machine.

See [M1 implementation notes](docs/m1/IMPLEMENTATION.md) and [local/cloud execution strategy](docs/phase0/LOCAL_DEV_AND_CLOUD_EXECUTION.md).

## Documentation map

- `docs/phase0/SRS.md` — requirements and acceptance criteria.
- `docs/phase0/ARCHITECTURE_AND_API.md` — system components and event contracts.
- `docs/phase0/DATASET_PROTOCOL.md` — dataset governance and leakage prevention.
- `docs/phase0/THREAT_MODEL.md` — trust boundaries and sandbox requirements.
- `docs/phase0/TEST_PLAN.md` — testing strategy.
- `docs/phase0/RESEARCH_METHODOLOGY.md` — hypotheses, baselines, metrics, and ablations.
- `docs/phase0/DECISIONS.md` — architecture decision records.
- `docs/research/` — append-only research and experiment records.
- `docs/m8/IMPLEMENTATION.md` — reproducible SOC demonstration and interpretation boundaries.
- `docs/review/CRITICAL_REVIEW_AND_ACCEPTANCE_GATES.md` — traceability for all 250 engineering/research examiner questions and project acceptance gates.
- `docs/integration/INGESTION_TO_SOC_RELAY.md` — local broker-to-SOC relay contract, retry/quarantine semantics and limitations.

## M2 code graph work

The optional Tree-sitter graph extractor supports JavaScript/TypeScript, Python, and Solidity. The graph IR has separate syntax, symbol, call, and hook node types; the optional PyG scorer uses relation-specific R-GCN and GATv2. The API exposes `/analyze/code`; `/score/code` remains unavailable until a trained model checkpoint exists. Static sink rules are candidates, not vulnerability labels.

Main includes PR #114's opt-in `persist_candidates=true` path from `/analyze/code` into the SOC's typed `/api/v1/code-candidates/batch` endpoint. It stores source-free candidate metadata and hashes behind a dedicated `SOC_CANDIDATE_WRITE_TOKEN`; candidate reads require the separate SOC read token. Candidates remain context-only (`verified=false`, `model_scored=false`, no `alert_id`) and do not alter correlation or triage. PR #116 later merged a token-gated, private read-only `/code-candidates` inventory page. Render has the dashboard UI/read variable names configured, but the SOC write path remains disabled there. See [the integration design, access boundary and verification matrix](docs/m2/STATIC_CODE_CANDIDATE_INTEGRATION.md).

Install only the lightweight parser/API extras for CPU work:

```powershell
python -m pip install -e ".[dev,graph,service]"
python -m pytest -q
uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8003
```

See [M2 implementation notes](docs/m2/IMPLEMENTATION.md). The graph API is loopback-only unless `GRAPH_API_TOKEN` is configured; any remote exposure also requires HTTPS termination at a trusted proxy. Its source-analysis routes have streamed request-body limits, privacy-safe request logging and bounded per-process mutation rate limiting. PyTorch/PyG and QLoRA dependencies are optional and must not be installed on the laptop; training is deferred until labeled data is approved and free GPU capacity is available.

## M3 encrypted-flow and TTA work

M3 adds metadata-only classic-PCAP extraction, deterministic packet windows, a causal TCN + session-context GraphSAGE detector, optional River KSWIN drift monitoring, and gated feature/TENT adaptation. Multi-window scoring builds one host graph across a shared session group; overlapping windows do not inflate unique-flow counts. UDP/443 is not automatically called QUIC; TCP/443 is not automatically called DoH. Both scoring endpoints fail closed until a trained checkpoint exists.

See [M3 implementation notes](docs/m3/IMPLEMENTATION.md) for extraction, dataset validation, API and training commands, limitations, and acceptance criteria. The CPU path requires no GPU, Docker, or paid service. PyTorch/PyG and River remain optional.

## Safety boundary

All attack fixtures are synthetic or explicitly authorized. M1 fixtures contain event metadata only; they do not execute package hooks, perform exploit attempts, or generate command-and-control traffic. Dynamic analysis is deferred until the dedicated sandbox controls and security tests exist.

## Development principles

1. Evidence before claims: every milestone requires tests and artifacts.
2. Reproducibility: record commit SHA, config, seed, dataset hashes, and environment.
3. Fail closed: unknown, timed-out, and harness-error states are not benign verdicts.
4. Data integrity: preserve source labels, licensing, and dataset provenance.
5. Resource awareness: CPU/mock mode is a first-class path, not a degraded fallback.


## M4 deterministic verification

M4 adds a fixed-fixture Docker worker with preinstalled strace, non-root execution, read-only root filesystem, bounded tmpfs/CPU/memory/PIDs/time, no host mounts or Docker socket, and a private internal-only HTTP sinkhole. The verifier distinguishes connection attempts, successful connections, and independently confirmed HTTP bytes. A successful connect() alone is not exfiltration.

The Foundry fixture pair demonstrates a reentrant withdrawal against a vulnerable vault and a patched checks-effects-interactions vault. The Python verifier reads the owner-balance invariant before/after and maps failures/timeouts to non-benign verdicts.

Read [M4 implementation notes](docs/m4/IMPLEMENTATION.md). The real Docker and Foundry workflows are manual-only to prevent unexpected Actions usage. No arbitrary malware or third-party package archive is executed; containers are not treated as a VM isolation boundary.

## M5 provenance and dialectical SOC

M5 adds an SQLite-backed CPU/mock incident store, explicit provenance correlation, deterministic Investigator → Challenger → Judge triage, and SARIF 2.1.0 export. It uses shared PR, commit, build, container, event, alert, and evidence identifiers. Scenario membership alone never creates a provenance edge.

The three triage roles are structured deterministic policy agents, not separate trained LLMs. Optional LangGraph executes the same node sequence without an external LLM API; the default CPU path runs without LangGraph or credentials. The policy escalates only when explicit code-to-flow provenance and a positive verifier result explicitly linked to that alert chain agree. Unlinked sandbox results remain audit evidence and force human review. Dismissal requires explicitly linked NO_EXPLOIT results and low detector scores; otherwise it requests human review. The confidence constants are uncalibrated policy values, not probabilities.

See [M5 implementation notes](docs/m5/IMPLEMENTATION.md). Neo4j, LLM providers, Shuffle, and public hosting remain optional and are not required for the CPU/mock path. No triage-accuracy or false-positive reduction result is claimed.


## Deployment and research-paper workspace

The Render read-only research demo configuration is documented in [the deployment guide](docs/deployment/RENDER_RESEARCH_DEMO.md) and the [hosted demo walkthrough](docs/operations/HOSTED_DEMO_OPERATIONS.md). The live deployment logs confirm API startup, but an external HTTP verification from the current execution environment remains unavailable; do not overstate that as a passed public smoke test.

The separate IEEE research workspace is maintained on the draft branch [`research/base-paper-study-v2`](https://github.com/Shrulex/chain2wire-soc/tree/research/base-paper-study-v2) and tracked in [PR #100](https://github.com/Shrulex/chain2wire-soc/pull/100). It contains a five-paper IEEE shortlist, the CrossHound overall comparator and ProfMal package-analysis sub-base, the rights register, an implementation-to-literature experiment map, dataset candidate screen, and a reproducible research protocol. Restricted publisher papers remain linked rather than copied; no PDF binary is included without confirmed redistribution rights.
\n## M6 dashboard and synthetic ablations

M6 adds a local Next.js incident dashboard backed by the existing SQLite SOC API, plus a deterministic CPU-only synthetic ablation runner. The UI shows incident dispositions, cross-layer provenance, typed code/flow/sandbox evidence, the Investigator/Challenger/Judge reasoning, and SARIF export. The three M6 fixture experiments compare provenance matching, triage policies, and gated feature TTA. See [M6 implementation notes](docs/m6/IMPLEMENTATION.md).

The dashboard is a loopback-only research interface; it is not authenticated for public deployment. The synthetic ablation outputs are implementation-validation data, not real-world SOC benchmark results. No false-positive reduction or generalization claim is made.



### M6 synthetic validation snapshot

The initial CPU-only synthetic M6 run (16 versioned scenarios, seed 42) produced:
- E1 explicit provenance precision/recall/F1 1.000/1.000/1.000 versus scenario-only grouping 0.875/1.000/0.933.
- E2 disposition accuracy 0.500 for score-only, 0.625 for cross-layer without verifier, and 1.000 for the full deterministic triad on the fixture oracle labels.
- E3 controlled synthetic drift benign FPR 1.000 frozen versus 0.000 with gated TTA; attack recall remained 1.000 in both cases.

These are synthetic implementation/branch-coverage measurements only, not public-dataset or operational SOC performance. Exact fixture hash, confusion matrices, runner version and CI reference are in [the M6 result record](docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md).


## M7 research evaluation tooling

The M7 branch adds a dependency-light evaluator for approved binary benchmark predictions. It validates dataset admission metadata, unique sample IDs, group-disjoint train/validation/test splits, finite scores, validation-only threshold selection at a target recall, held-out test metrics, and group-level bootstrap intervals.

It also adds a local importer for SmartBugs Curated that maps upstream vulnerable source-line annotations to the most specific overlapping Tree-sitter nodes. This is an exploratory weakly supervised localization task: unannotated nodes are not verified secure examples, and each source contract retains its original license. Dataset contents and derived graphs are not committed.

See:
- [M7 evaluation protocol](docs/research/M7_EVALUATION_PROTOCOL.md)
- [SmartBugs source and label audit](docs/research/SMARTBUGS_CURATED_PROTOCOL.md)
- [M7 research log](docs/research/M7_RESEARCH_LOG.md)
- [Dataset manifest](docs/research/DATASET_MANIFEST.md)
- [Engineering and research evidence ledger](docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-11.md)
- [Experiment log](docs/research/EXPERIMENT_LOG.md)
- [Failure and contradiction register](docs/research/FAILURE_ANALYSIS.md)

No public dataset has been acquired, no model has been trained, and no public benchmark metric is available yet. M7 tooling is not complete until the CI suite passes and a license-reviewed, independently audited dataset is admitted.

### M7 benchmark implementation

The generic benchmark evaluator is `eval/benchmark.py`. It binds predictions to the exact dataset JSONL SHA-256, rejects group leakage and unreviewed manifests, selects a threshold on validation only, and computes held-out test metrics with group-level bootstrap intervals.

The CGT eThor reentrancy/SWC-107 subset was quarantined after its own paper reported 166 problematic/incorrect classifications for this weakness category; it is not an approved training set. Its label audit is documented in [CGT Evaluation Protocol](docs/research/CGT_EVALUATION_PROTOCOL.md). ReentrancyStudy-Data is under investigation but not approved. SmartBugs Curated remains a separate weakly supervised localization candidate. See [M7 Evaluation Protocol](docs/research/M7_EVALUATION_PROTOCOL.md) and [M7 Research Log](docs/research/M7_RESEARCH_LOG.md).

No public data, graph artifacts, or model checkpoints are committed. Source contracts retain original per-file licenses. No public benchmark result is claimed.


## P2 — Version-aware SBOM vulnerability context

A local SBOM assessment route and dashboard page accept CycloneDX JSON 1.4–1.6 and SPDX JSON 2.2–2.3 with versioned Package URLs. The uploaded inventory is parsed in memory and is not stored. A separate operator consent checkbox is required before package identities/versions are sent to the free public OSV API; OSV version matching is used rather than locally approximated semver rules. Matching CVE aliases are compared against the already-imported local CISA KEV snapshot. Results are analyst context only and do not create incidents or trigger response. See [SBOM assessment boundaries](docs/security/SBOM_VULNERABILITY_CONTEXT.md).


## P2 — Global evidence reference graph

The provenance workspace now reads a bounded snapshot of all stored typed evidence records, including imported security telemetry that is not part of an incident. It creates record-to-reference edges only for exact shared PR, commit, build, container and evidence-reference values. Scenario IDs, timestamps, shared hosts and IPs are not treated as causal links. The graph is an inspectable lineage view, not a trained graph-anomaly detector. See docs/architecture/GLOBAL_EVIDENCE_REFERENCE_GRAPH.md.


## P2 — Signed source provenance

The Sigstore source-provenance workflow creates a reproducible archive of a main-branch commit and an in-toto Statement v1 with the SLSA provenance v1 predicate. It checks that the statement binds the exact archive SHA-256 and Git commit. A keyless Cosign signing job is available through a manual workflow dispatch and is gated by explicit consent because publishing to public Sigstore Rekor exposes repository, commit and workflow metadata. Normal main pushes create only a private preparation artifact. See docs/security/SIGSTORE_SOURCE_PROVENANCE.md.


## Research dataset — OpenSSF Malicious Packages

The research pipeline admits a pinned Apache-2.0 OSV metadata snapshot from OpenSSF Malicious Packages. It hashes source reports, excludes withdrawn and range-only/ambiguous reports, and supports exact ecosystem/name/version matching against CycloneDX/SPDX SBOMs. A match is an analyst-review candidate only: the SBOM does not prove whether a package came from a public or private registry. The source is positive-only and includes upstream report labels, not independently adjudicated ground truth. See docs/research/OPENSSF_MALICIOUS_PACKAGES_DATASET.md. The successful CI admission run retains packages.jsonl, manifest.json and source-hashes.json as a 30-day artifact. For local SOC use, first run python -m services.soc.openssf_package_feed --check-only, then import the verified artifact into a persistent SQLCipher-configured local database with the documented command. The local SBOM API attaches exact-version OpenSSF report context without sending the SBOM to OpenSSF, creating incidents or treating missing entries as benign. Render remains read-only and its database ephemeral.

## Local Redpanda transport security

The optional full-lab broker uses mutual TLS on both Kafka listeners and separate client identities for ingestion, relay, one-shot ACL bootstrap and runtime verification. Topic/group ACLs restrict ingestion to writing source topics and the relay to reading source topics plus publishing quarantine metadata. Export KAFKA_CERT_GID=$(id -g) and generate the short-lived local certificates before starting Compose with bash scripts/generate_local_kafka_pki.sh; generated private keys use mode 0640, are readable only by their owner and the host primary group, live under .local-secrets/, and are excluded from Git. Remote plaintext Kafka bootstrap addresses fail closed in the shared client configuration. The Redpanda node configuration is staged by an isolated one-shot initializer so the broker runs without added capabilities. The Admin API is loopback-only and protected-mode constrained for this disposable lab; it is not separately authenticated and any process inside the broker's network namespace remains trusted. See the Redpanda mTLS/ACL runbook at docs/security/REDPANDA_MTLS_AND_ACLS.md and the relay integration contract at docs/integration/INGESTION_TO_SOC_RELAY.md. This remains a single-node test broker, not a highly available production cluster.

## SQLite concurrency and idempotency

The ingestion event/outbox store and SOC evidence store use explicit SQLite write transactions for their idempotency check-and-insert paths. The SOC record store now acquires a write reservation before checking record IDs, so independent database connections return a deterministic duplicate or typed conflict instead of racing into an unhandled uniqueness error. A 12-connection regression suite covers identical and conflicting writes against both stores. This verifies correctness under a bounded same-host connection race, not throughput, multi-host distributed writes, high availability or an SLA. See docs/operations/SQLITE_CONCURRENCY_AND_IDEMPOTENCY.md. The Render demo database remains ephemeral and is not a durable evidence destination.

Sigma rule matches also preserve rule-author-supplied MITRE ATT&CK tactic tags and parse attack.t#### / attack.t####.### technique tags into official technique links. The dashboard explicitly marks them as rule metadata, not event-inferred or confirmed adversary behavior. See docs/detection/SIGMA_RULES.md.

The live Redpanda relay runtime verifier also fault-injects a single SOC API stop/start: it verifies the relay retries the exact Kafka message while the committed source offset remains exactly unchanged, then persists the message exactly once and advances the offset only after the API returns. This is a single-node controlled recovery test, not HA or an availability SLA. See the outage/recovery section in docs/integration/INGESTION_TO_SOC_RELAY.md.


## Evidence-store backup and restore

Both evidence stores have separate local backup/verification/restore commands because they use different SQLCipher keys and schemas. The SOC database uses its SOC backup CLI; the ingestion event/outbox database uses python -m services.ingestion.backup and the separate EVENT_DATABASE_ENCRYPTION_KEY. Both paths have integrity and restore tests. Backups remain manually triggered; scheduling, off-site replication, retention/rotation, alerts and managed key custody are not provided. Never use the Render demo's ephemeral storage as a backup or evidence destination. See docs/operations/SQLITE_BACKUP_RESTORE.md.

The same request ID is returned through the Next.js SOC and ingestion API proxies only when it is a valid backend-minted 32-character hexadecimal value; browser-supplied request IDs are discarded before either upstream request.

## 12 December 2026 release state

Main `3bf432f35f7ec20ff9e87af7e1879c1b6263cdac` includes merged PR #114, the opt-in static-code-candidate evidence bridge. Pre-merge exact-head CI passed 525 tests with 11 optional skips and one warning; both dependency audits, live Redpanda relay, public telemetry input, CISA KEV, malicious-package feed and OpenSSF dataset admission passed. The merge-triggered main workflows also completed successfully: CPU/application CI [48981878728](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878728), dependency audit [48981878820](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878820), live Redpanda relay [48981878754](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878754), public telemetry [48981878830](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878830), CISA KEV [48981878738](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878738), malicious-package feed [48981878683](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878683), OpenSSF admission [48981878823](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878823), and Sigstore provenance preparation [48981878978](https://github.com/Shrulex/chain2wire-soc/actions/runs/48981878978). The optional public Rekor signing step was skipped by design; no public signature publication is claimed.

PR #114 connects local Tree-sitter/static sink candidates to typed SOC evidence via an opt-in publisher. Candidate records contain bounded provenance and hashes, not source snippets; use a separate `SOC_CANDIDATE_WRITE_TOKEN`, and keep the graph API loopback-only unless a separate `GRAPH_API_TOKEN` is configured. Static candidates remain `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, and cannot carry an `alert_id` or independently create an incident. The real loopback HTTP integration test verifies publisher-to-SOC SQLite persistence, private read-back and idempotent retry. The graph-analysis service is not hosted on Render and this feature is not enabled in the public demo.

PR #110 adds streamed ASGI request-body limits to the SOC and ingestion APIs and a 1 KiB limit to the dashboard rule-toggle proxy. PR #112 rejects missing, opaque, mismatched or non-same-origin browser requests before reading/forwarding telemetry, SBOM and Sigma-rule POSTs. These are bounded request and CSRF controls, not a distributed WAF, user identity system or RBAC.

The Render API and dashboard deployment records both report `live` on exact main commit `3bf432f`: API deployment `dep-dcel3ftbedkc73buk38g` and dashboard deployment `dep-dcel3ftbedkc73buk3d0`. Both are one-instance Free web services in Singapore. The public demo remains empty/read-only and SQLite storage is ephemeral. Direct external HTTP probes were inaccessible from this execution environment; deployment status is verified from Render deploy records, not a fresh public response test.

These engineering checks do not create a trained public detector, a balanced benchmark, a fully orchestrated live code/flow/model/verifier pipeline, durable cloud evidence storage, VM-grade arbitrary-code isolation, or executed firewall/quarantine actions. No real-world precision/recall/FPR claim is made. See docs/review/CRITICAL_REVIEW_AND_ACCEPTANCE_GATES.md and docs/research/ENGINEERING_EVIDENCE_LEDGER_2026-12-12.md.

## 12 December 2026 — verifier credential and CI maintenance update

Main `701ec4faf6b55dd50aa0cd3cd125cba0466320a5` includes PR #106's dedicated verifier-result ingestion credential and PR #107's Setup Node v7 migration. `sandbox_verdict` writes require both the general SOC write credential and a separate `SOC_VERIFIER_TOKEN`; if the verifier token is unset, remote verdict submissions fail closed and only loopback/local test clients are allowed. The ordinary relay does not receive this token. PR #106's exact-head CPU/application, dependency, relay, CISA, malicious-package and OpenSSF admission checks passed. PR #107's exact-head CPU CI and dependency audits passed.

The token split is not a signed attestation or proof of trusted execution. It narrows which clients may submit verdicts; a compromised verifier token can still forge verdicts. See [API access control](docs/security/API_ACCESS_AND_RATE_LIMITS.md) and [the threat model](docs/phase0/THREAT_MODEL.md).


## Current repository state — 12 December 2026

- **Main:** `3bf432f35f7ec20ff9e87af7e1879c1b6263cdac`; PR #114 merged with all eight required merge-triggered workflow groups green.
- **Render:** API and dashboard both report `live` on `3bf432f`, one-instance Free services in Singapore. The API remains empty/read-only; its SQLite database is ephemeral. Direct public HTTP response testing was inaccessible from this environment.
- **Research:** PR #100 remains a separate draft branch. It screens 20 IEEE works and candidate datasets; no balanced independently label-audited dataset is admitted and no public-data model or benchmark metric is claimed.
- **Dependency review:** the consolidated Next.js/React patch update is merged. Major-version proposals for TypeScript, transformers, tree-sitter-language-pack, kafka-python and Node type definitions remain unmerged pending compatibility checks.
- **Operational limits:** Render SQLite remains ephemeral; the public demo remains empty and read-only; request logs are not a tamper-proof audit trail; M4 is fixed-fixture verification, not arbitrary hostile-code isolation; automatic orchestration of all detector/model/verifier components remains incomplete.


The SOC and ingestion APIs now enforce outer request-body limits before parsing/storage. The default mutation-body limit is 1 MiB, with explicit route overrides for telemetry imports (10 MiB), SBOM assessment (2 MiB), Sigma YAML imports (16 KiB), GitHub webhooks (1 MiB), and dashboard rule-toggle JSON (1 KiB). Both declared Content-Length and chunked bodies are counted; see [API access and rate limits](docs/security/API_ACCESS_AND_RATE_LIMITS.md#request-body-size-limits).


Dashboard POST proxies for telemetry ingestion, SBOM assessment and Sigma rule administration now reject missing, opaque, mismatched or cross-origin browser requests before reading or forwarding request bodies. The API bearer tokens remain a separate authorization control; this origin check is not RBAC. See [the dashboard CSRF/origin boundary](docs/security/API_ACCESS_AND_RATE_LIMITS.md#dashboard-csrf--origin-boundary).


## Unified DEMO and LIVE runtimes — merged

PR #146 is merged to `main`. The repository now contains one shared typed SOC processing engine with two explicitly isolated runtime modes:

- `SOC_MODE=demo`: interactive examiner stack using separate DEMO Postgres schema/runtime role, MinIO buckets/prefixes, Redpanda topics/ACLs/mTLS identities, inert scenario simulator at Dashboard `/demo-lab`, CLI `python -m services.soc.demo_cli`, and epoch-fenced DEMO-only reset.
- `SOC_MODE=live`: separate LIVE ingestion API and continuous worker, Postgres/S3 evidence path, tenant-bound JWT/RBAC, LIVE dashboard at `/live`, analyst case workflow and guarded DRY_RUN SOAR planning. The production-style profile uses a trusted external identity issuer; no user directory or token-issuing service is bundled.

Use [LIVE and DEMO operations](docs/live/OPERATIONS.md), [the operator manual](docs/USER_OPERATOR_MANUAL.md), [production-readiness gates](docs/live/PRODUCTION_READINESS.md), and [SOAR/evaluation/sandbox boundaries](docs/live/SOAR_EVALUATION_AND_SANDBOX.md).

**Status:** exact PR #146 head passed all eight configured GitHub Actions workflows before merge. The existing Render Free services remain the legacy read-only synthetic showcase; they are not the new interactive DEMO or a LIVE service. Full Compose startup/fault-injection, PostgreSQL role execution, backup/restore, independent security review and real-data detection evaluation remain outstanding. Production LIVE is NO-GO. No production SLA, real-data detection metrics, HA, VM-grade hostile-code sandbox or autonomous enforcement is claimed.
