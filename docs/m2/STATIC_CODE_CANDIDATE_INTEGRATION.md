# Static code candidate evidence integration

**Status:** merged implementation; private hosted read surface configured, but hosted candidate writes remain disabled. The local graph-to-SOC publisher path is covered by its loopback HTTP integration test.  
**Scope:** connect existing Tree-sitter sink candidates to the SOC evidence store without promoting them into alerts, model scores, vulnerability verdicts, or automatic incident decisions.

## Data path

1. The local graph service accepts source text through `POST /analyze/code`, constructs the existing typed code graph, and runs conservative parser/rule sink checks.
2. With `persist_candidates=true`, it creates one `CodeStaticCandidate` record per candidate. The payload contains repository/file provenance, PR/commit/build/container identifiers when supplied, graph/node/rule identifiers, a source hash, and a candidate-evidence hash. It does not include the source text, parser snippet, or sliced code.
3. The graph service publishes a bounded batch to `POST /api/v1/code-candidates/batch` using HTTPS and a dedicated bearer credential. Non-loopback HTTP targets are rejected. Redirects are not followed so the bearer credential cannot be forwarded by the publisher to another origin.
4. The SOC validates each item against the shared Pydantic schema and inserts the batch into its existing SQLite `records` table inside one transaction. Exact retries are duplicates; reuse of an event ID with different content is a conflict and rolls back the batch.
5. The candidate records can be viewed through `GET /api/v1/code-candidates` and represented in the global evidence graph using explicit provenance/evidence references. The candidate read route is not part of anonymous public-demo reads.

## Configuration

Set both ends of the dedicated path; do not reuse `SOC_API_TOKEN`:

- Graph service: `SOC_API_URL=https://<SOC API origin>`, `SOC_CANDIDATE_WRITE_TOKEN=<dedicated random secret>`, and `GRAPH_API_TOKEN=<separate graph API bearer token>` when access is not loopback-local.
- SOC service: `SOC_CANDIDATE_WRITE_TOKEN=<same dedicated random secret>`.
- Candidate reads: configure `SOC_API_READ_TOKEN` (or the existing read-token mapping) and pass it as a bearer token to `GET /api/v1/code-candidates`.

Candidate ingestion is rejected while `SOC_READ_ONLY` is enabled. If the dedicated write token is absent, remote candidate writes fail closed; only loopback/local test clients retain the development path. Candidate reads likewise fail closed for non-loopback clients when no read token is configured.

The graph service is loopback-only by default. Set `GRAPH_API_TOKEN` for any use behind a remote or reverse-proxy path, and use HTTPS termination at a trusted proxy. This implementation does not add a public graph-analysis service or change Render resources. PR #116 separately added a private read-only `/code-candidates` page; Render currently has the dashboard UI/read credentials configured, while the SOC API remains `SOC_READ_ONLY=true` and has no `SOC_CANDIDATE_WRITE_TOKEN`. Candidate writes are therefore disabled on Render and the hosted inventory can be empty. The graph-analysis publisher remains local-only. Telemetry file ingestion is also disabled in the hosted dashboard because `INGEST_API_BASE_URL` and `INGEST_API_TOKEN` are absent. Do not interpret the private read page as a live scanner, ingestion endpoint, or detector.


### Local loopback setup (Windows PowerShell)

The supported no-cost integration does not add a public graph-analysis service. Run the SOC API in the existing local Compose profile and run the graph API as a host process. This avoids sending the candidate-write bearer token over an unencrypted container-to-container bridge:

1. Copy `.env.example` to the ignored local `.env`, provide the existing SOC database encryption key and SOC API/read credentials as required by the full-lab setup, and set a new random `SOC_CANDIDATE_WRITE_TOKEN`. Generate a value with `python -c "import secrets; print(secrets.token_hex(32))"`. Keep the value only in the local `.env`; do not paste it into GitHub, issues, logs, or this document.
2. Start the SOC service with `docker compose --profile full-lab up -d soc-api`. The Compose service passes the dedicated candidate token to the SOC API and binds port 8002 to host loopback only. The normal full-lab SQLCipher requirements still apply.
3. In a separate PowerShell window, install the existing CPU/parser extras if they are not already installed: `python -m pip install -e ".[dev,graph,service]"`.
4. Set the graph process environment to the same local values: `$env:SOC_API_URL = "http://127.0.0.1:8002"` and `$env:SOC_CANDIDATE_WRITE_TOKEN = "<same local secret>"`. Then start `uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8003`.
5. Send an authenticated local analysis request to `http://127.0.0.1:8003/analyze/code` with `persist_candidates: true`. The request itself contains code and should be sent only for source the operator is authorized to analyze. The response reports candidate persistence counts; verify stored records through the private SOC candidate-read route.

For a remote graph-to-SOC connection, use an HTTPS SOC origin with a trusted certificate. Do not weaken the HTTPS requirement or use the general `SOC_API_TOKEN` as a substitute. The public Render read-only API will reject candidate writes.


## Multi-file npm package analysis

The local graph API exposes `POST /analyze/package` for an already-extracted package file set. The request is bounded to 50 files, 1 MiB per file and 4 MiB aggregate UTF-8 source. It accepts one `package.json` plus JavaScript/TypeScript source files, rejects absolute or parent-traversal paths and duplicate paths, and does not accept archives directly.

The endpoint parses npm lifecycle metadata and source files with the existing Tree-sitter graph extractor. The `NPM-HOOK-001` candidate means only that a lifecycle hook is declared; it does not mean that the hook is malicious. Source sink rules remain capability indicators. No package script is run, no dependency is installed, and no JavaScript runtime is invoked.

Candidate persistence is opt-in through `persist_candidates=true`, uses the existing dedicated writer token, and shares the existing 100-record batch bound. Records contain hashes and provenance rather than source snippets. The response likewise reports candidate metadata and graph summaries without echoing source code or evidence snippets. Candidates remain `static_candidate_not_a_verdict`, unverified and unscored; this route does not invoke a trained graph model and cannot create a detector alert.

This endpoint is a local parser integration, not a malware sandbox. Use a separately isolated, read-only archive reader to extract package files before submitting them. Never install or execute benchmark packages. The current implementation has no hosted Render scanner or write path.

## Graph API access and request security

The graph-analysis API has its own access boundary; protecting the SOC writer alone is not sufficient because graph analysis accepts source text and can return candidate details.

- Without `GRAPH_API_TOKEN`, both `POST /analyze/code` and `POST /score/code` accept only loopback/local clients. A non-loopback peer receives HTTP 503; the public health endpoint remains a minimal service-health response.
- When `GRAPH_API_TOKEN` is configured, both analysis endpoints require `Authorization: Bearer <token>`. The token is compared with constant-time comparison and is limited to 4,096 characters.
- If the service is ever exposed remotely, terminate HTTPS at a trusted reverse proxy and configure `GRAPH_API_TOKEN`. Do not rely on the loopback exception behind a proxy: the proxy-to-app hop can appear as loopback, so the token must still be set.
- Streamed request bodies are limited to 16 MiB on the two source-analysis routes and 1 MiB by default elsewhere. The request model caps source at 1,000,000 characters and bounds provenance metadata. Mutating endpoints use the shared bounded per-process token-bucket limiter.
- The service uses the privacy-safe request logger and disables raw Uvicorn access logging. Logs omit request bodies, raw paths, headers, bearer credentials, client addresses, and source content.

The rate limiter is process-local; it is not a distributed quota, WAF, DDoS control, or substitute for an ingress gateway. These controls protect accidental exposure and bound resource use; they do not make the parser a sandbox for executing or safely handling arbitrary hostile programs.

## Bounds and privacy

- Source input is capped by the graph request contract at 1,000,000 characters.
- Each publication batch is limited to 100 candidates and 900 KiB of serialized payload.
- Publisher request timeout is 5 seconds and response body is capped at 64 KiB.
- SOC batch admission is independently limited to 100 typed records and remains subject to the SOC API's request-body limit.
- Source snippets and raw source code are not stored by the candidate adapter. The record contains hashes and metadata; SQLite at-rest encryption depends on the SOC database encryption configuration and must not be assumed when SQLCipher is not enabled.
- The candidate ID is deterministic over scenario, PR/commit/build/container provenance, source ecosystem, repository/file, language, source hash, graph/node/rule/sink/category, candidate-evidence hash, and extractor version. Exact retries in the same provenance context therefore reach the store's idempotency path; a new build or changed extractor/evidence version receives a distinct ID.

## Decision and evidence semantics

The schema enforces all of the following:

- `candidate_status=static_candidate_not_a_verdict`
- `model_scored=false`
- `verified=false`
- `alert_id` must be absent
- source must identify a supported code ecosystem
- graph, rule, and candidate-evidence hash references must be present

Candidates are context records, not `CodeSliceAlert` instances. They do not satisfy the code-alert prerequisite for correlation, do not count as a detector alert, and cannot establish code/flow linkage or independently change Investigator/Challenger/Judge decisions. The code-graph API's `/score/code` remains unavailable until a real trained checkpoint is configured; a static sink rule is not a GNN score.

The global evidence graph is an exact-reference inspection aid, not a causal attack graph or graph-anomaly detector. A visible shared reference still requires analyst interpretation.

## Verification matrix

| Surface | Intended check | Evidence status for this branch |
|---|---|---|
| Typed contract | Valid candidate accepted; forged `verified=true`, alert IDs, missing hashes, and non-code sources rejected | Passed exact-head PR #114 CI |
| Stable identity | Identical inputs yield identical event IDs and payloads; build/PR/extractor changes produce new IDs | Passed exact-head PR #114 CI |
| Publisher | HTTPS required except loopback, redirect refusal, batch/response bounds, timeout and malformed acknowledgement handling | Passed exact-head PR #114 CI, including loopback Uvicorn integration |
| Graph-to-SOC wire path | Graph `/analyze/code` → real `urllib` publisher → SOC Uvicorn TCP listener → SQLite → authenticated private read; exact retry and new-build ID | Passed exact-head PR #114 CPU/application CI. This is local loopback integration, not hosted Render E2E |
| SOC authorization | Dedicated candidate token, read-only rejection, no fallback to the general SOC write token, private candidate reads | Passed exact-head PR #114 CI |
| Storage | Atomic batch, exact duplicate idempotency, content conflict rollback | Passed exact-head PR #114 CPU/application CI |
| Graph and triage | Candidate visible as a non-alert node; candidate alone cannot create an incident; decisions unchanged by candidate-only context | Passed exact-head PR #114 CPU/application CI |
| Hosted production | No candidate write path enabled on the public read-only Render demo | Verified configuration and Render environment: public route remains read-only; no hosted candidate write attempted |

A passing CI run can validate the tested contracts and local service interaction. It does not establish scanner precision, exploitability, real-world detection performance, durable cloud retention, or hostile-code isolation.

## Private dashboard inventory (PR #116, merged)

The dashboard includes a private read-only `/code-candidates` page and server-side API proxy.

The dashboard API route requires two independent configuration values:

- `SOC_CANDIDATES_UI_TOKEN`: random operator access credential (minimum 32 UTF-8 bytes). The operator enters it into the page; it is held in component memory only and sent only to the same-origin dashboard API route.
- `SOC_API_READ_TOKEN`: independent read credential used only by the dashboard server when calling the SOC API. It is never sent to the browser.

The route fails closed with HTTP 503 if either setting is absent, returns 401 for missing/incorrect operator authorization, validates a bounded limit (1–200), and sets `Cache-Control: private, no-store`. It never accepts a write request. Render's current environment-variable name inventory includes the UI token on the dashboard and the SOC read token on both services; values were not inspected. The SOC API remains read-only and lacks `SOC_CANDIDATE_WRITE_TOKEN`, so hosted candidate writes are disabled. An authenticated public-browser session has not been independently verified.

For a local-only setup, generate two independent values with `python -c "import secrets; print(secrets.token_hex(32))"`. Configure `SOC_API_READ_TOKEN` on both the SOC API and dashboard server, and configure `SOC_CANDIDATES_UI_TOKEN` only on the dashboard server. Use the local dashboard environment file, never commit real values, and never re-use `SOC_API_TOKEN` or `SOC_CANDIDATE_WRITE_TOKEN`.

The full-stack CI smoke uses two fresh per-run random credentials, tests disabled mode, missing-token rejection, invalid-limit rejection, and an authorized read of an empty candidate list. These checks passed on the exact PR #116 head. The dashboard does not write to SOC or create incidents.

## Bounded multi-file npm source analysis (PR #119, merged)

The local graph API exposes `POST /analyze/package` for an already-extracted package file set. The request requires a matching root `package.json`, accepts up to 50 files, caps each file at 1 MiB and aggregate UTF-8 source at 4 MiB, and rejects unsafe/duplicate paths and unsupported file types.

The endpoint parses manifest lifecycle metadata and JavaScript/TypeScript source with the existing Tree-sitter graph extractor. `NPM-HOOK-001` means only that a lifecycle hook is declared; it is not evidence that the package is malicious. Existing source sink rules are capability indicators. No dependency is installed and no npm script or JavaScript runtime is invoked.

Candidate persistence is opt-in through `persist_candidates=true`, uses the separate dedicated writer token, and shares the 100-record batch bound. Records contain hashes and provenance rather than source snippets. Candidates remain `static_candidate_not_a_verdict`, unverified and unscored; the route does not load a trained graph model or create detector alerts.

## Bounded npm tarball input (PR #121, merged)

The local graph API also exposes `POST /analyze/package/archive`. It accepts an npm gzip tarball as the raw HTTP body and explicit package/repository identity headers. It does not use filesystem extraction.

The in-memory reader applies fail-closed limits: 10 MiB compressed archive, 32 MiB expanded tar stream, 24 MiB total declared regular-file content, 1,000 archive members, 50 retained source files, 1 MiB per file and 4 MiB selected source total. It requires exactly one shallowest package manifest, validates it against identity headers, rejects duplicate/unsafe paths, skips symlinks/hardlinks and other non-regular members, and drains the decompressor through EOF to verify the gzip CRC/ISIZE footer. Only UTF-8 `package.json` and JavaScript/TypeScript source are retained in memory.

No archive member is written to disk, no link is followed, and no package script/dependency/runtime is executed. The existing package analyzer emits unverified, unscored static candidates only; candidate publishing remains explicitly opt-in and requires the dedicated local writer credential. This is not a malware sandbox and the 10 MiB compressed limit is not suitable for the full 4.8 GB ASE archive.

Neither local route is deployed on Render. The hosted SOC API has no candidate-writer credential, and the private dashboard is a read-only operator surface that may show an empty candidate inventory.

## Remaining work

- Obtain and validate a licensed, checksummed dataset sample with an exact package/version or contract-to-label manifest before any training or performance evaluation.
- Add a separately reviewed dataset adapter and label/split protocol; neither the npm candidate benchmark nor the DIVE smart-contract candidate is admitted yet.
- Keep candidates excluded from alert counts, automatic disposition gates, and model evaluation unless a separately reviewed design explicitly changes those contracts.

