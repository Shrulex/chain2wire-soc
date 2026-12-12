# Static code candidate evidence integration

**Status:** implementation branch; exact-head CI and hosted integration verification pending.  
**Scope:** connect existing Tree-sitter sink candidates to the SOC evidence store without promoting them into alerts, model scores, vulnerability verdicts, or automatic incident decisions.

## Data path

1. The local graph service accepts source text through `POST /analyze/code`, constructs the existing typed code graph, and runs conservative parser/rule sink checks.
2. With `persist_candidates=true`, it creates one `CodeStaticCandidate` record per candidate. The payload contains repository/file provenance, PR/commit/build/container identifiers when supplied, graph/node/rule identifiers, a source hash, and a candidate-evidence hash. It does not include the source text, parser snippet, or sliced code.
3. The graph service publishes a bounded batch to `POST /api/v1/code-candidates/batch` using HTTPS and a dedicated bearer credential. Non-loopback HTTP targets are rejected. Redirects are not followed so the bearer credential cannot be forwarded by the publisher to another origin.
4. The SOC validates each item against the shared Pydantic schema and inserts the batch into its existing SQLite `records` table inside one transaction. Exact retries are duplicates; reuse of an event ID with different content is a conflict and rolls back the batch.
5. The candidate records can be viewed through `GET /api/v1/code-candidates` and represented in the global evidence graph using explicit provenance/evidence references. The candidate read route is not part of anonymous public-demo reads.

## Configuration

Set both ends of the dedicated path; do not reuse `SOC_API_TOKEN`:

- Graph service: `SOC_API_URL=https://<SOC API origin>` and `SOC_CANDIDATE_WRITE_TOKEN=<dedicated random secret>`.
- SOC service: `SOC_CANDIDATE_WRITE_TOKEN=<same dedicated random secret>`.
- Candidate reads: configure `SOC_API_READ_TOKEN` (or the existing read-token mapping) and pass it as a bearer token to `GET /api/v1/code-candidates`.

Candidate ingestion is rejected while `SOC_READ_ONLY` is enabled. If the dedicated write token is absent, remote candidate writes fail closed; only loopback/local test clients retain the development path. Candidate reads likewise fail closed for non-loopback clients when no read token is configured.

The graph service is documented for local development on loopback. This implementation does not add a new public Render service or change Render resources. Existing Render API and dashboard services remain read-only; this feature is not enabled in the hosted demo by this change.


### Local loopback setup (Windows PowerShell)

The supported no-cost integration does not add a public graph-analysis service. Run the SOC API in the existing local Compose profile and run the graph API as a host process. This avoids sending the candidate-write bearer token over an unencrypted container-to-container bridge:

1. Copy `.env.example` to the ignored local `.env`, provide the existing SOC database encryption key and SOC API/read credentials as required by the full-lab setup, and set a new random `SOC_CANDIDATE_WRITE_TOKEN`. Generate a value with `python -c "import secrets; print(secrets.token_hex(32))"`. Keep the value only in the local `.env`; do not paste it into GitHub, issues, logs, or this document.
2. Start the SOC service with `docker compose --profile full-lab up -d soc-api`. The Compose service passes the dedicated candidate token to the SOC API and binds port 8002 to host loopback only. The normal full-lab SQLCipher requirements still apply.
3. In a separate PowerShell window, install the existing CPU/parser extras if they are not already installed: `python -m pip install -e ".[dev,graph,service]"`.
4. Set the graph process environment to the same local values: `$env:SOC_API_URL = "http://127.0.0.1:8002"` and `$env:SOC_CANDIDATE_WRITE_TOKEN = "<same local secret>"`. Then start `uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8003`.
5. Send an authenticated local analysis request to `http://127.0.0.1:8003/analyze/code` with `persist_candidates: true`. The request itself contains code and should be sent only for source the operator is authorized to analyze. The response reports candidate persistence counts; verify stored records through the private SOC candidate-read route.

For a remote graph-to-SOC connection, use an HTTPS SOC origin with a trusted certificate. Do not weaken the HTTPS requirement or use the general `SOC_API_TOKEN` as a substitute. The public Render read-only API will reject candidate writes.

## Bounds and privacy

- Source input is capped by the graph request contract at 1,000,000 characters.
- Each publication batch is limited to 100 candidates and 900 KiB of serialized payload.
- Publisher request timeout is 5 seconds and response body is capped at 64 KiB.
- SOC batch admission is independently limited to 100 typed records and remains subject to the SOC API's request-body limit.
- Source snippets and raw source code are not stored by the candidate adapter. The record contains hashes and metadata; SQLite at-rest encryption depends on the SOC database encryption configuration and must not be assumed when SQLCipher is not enabled.
- The candidate ID is deterministic over the scenario, repository/file, commit, source hash, graph/node, and rule identity. Exact retries therefore reach the store's idempotency path.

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
| Typed contract | Valid candidate accepted; forged `verified=true`, alert IDs, missing hashes, and non-code sources rejected | Added tests; CI pending |
| Stable identity | Identical inputs yield identical event IDs and payloads | Added tests; CI pending |
| Publisher | HTTPS required except loopback, redirect refusal, batch/response bounds, timeout and malformed acknowledgement handling | Added tests; CI pending |
| SOC authorization | Dedicated candidate token, read-only rejection, no fallback to the general SOC write token, private candidate reads | Added API tests; CI pending |
| Storage | Atomic batch, exact duplicate idempotency, content conflict rollback | Existing store transaction path reused; branch tests pending |
| Graph and triage | Candidate visible as a non-alert node; candidate alone cannot create an incident; decisions unchanged by candidate-only context | Added tests; CI pending |
| Hosted production | No candidate write path enabled on the public read-only Render demo | Configuration review only; no hosted candidate write attempted |

A passing CI run can validate the tested contracts and local service interaction. It does not establish scanner precision, exploitability, real-world detection performance, durable cloud retention, or hostile-code isolation.

## Remaining work

- Run exact-head CPU/application and dependency-security CI; inspect any failures before merge.
- Exercise publisher-to-SOC persistence through a local integration test with a generated test token; never use production data or expose the token in logs/artifacts.
- Add dashboard presentation only after the stored candidate shape and read permissions are stable.
- Keep candidates excluded from alert counts, automatic disposition gates, and model evaluation unless a separately reviewed design explicitly changes those contracts.
