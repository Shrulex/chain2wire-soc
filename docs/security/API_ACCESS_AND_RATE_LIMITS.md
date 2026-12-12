# API access controls and write rate limits

## SOC API read access

The SOC API has separate read and write credential paths:

- `SOC_API_TOKEN` authorizes mutation endpoints (record ingestion, correlation, triage and SBOM analysis).
- `SOC_API_READ_TOKEN` authorizes data-returning GET endpoints. If it is not set, the API falls back to `SOC_API_TOKEN`.
- `/healthz` remains public and returns service health only.
- Loopback clients may access local endpoints without credentials for CPU-only development. Do not expose an unauthenticated service on a non-loopback interface.
- A remote read-only deployment can explicitly set both `SOC_READ_ONLY=true` and `SOC_PUBLIC_READ_ONLY=true`. This is intended only for the empty/read-only public research demo. The public demo must not contain customer telemetry, imported evidence or secrets.

The Next.js server-side proxy selects `SOC_API_READ_TOKEN` for GET/HEAD requests and `SOC_API_TOKEN` for mutations. Neither credential is sent to the browser.

## Verifier-result ingestion

All writes to `POST /api/v1/records` still require the general `SOC_API_TOKEN`. A record with `record_type=sandbox_verdict` has an additional trust boundary:

- The caller must also send `X-Chain2Wire-Verifier-Token`, which is compared in constant time with the separately configured `SOC_VERIFIER_TOKEN`.
- If `SOC_VERIFIER_TOKEN` is configured, the dedicated header is required even for loopback callers. The general SOC write token alone is not sufficient.
- If `SOC_VERIFIER_TOKEN` is unset or blank, verifier-result writes are allowed only to loopback/local test clients. A non-loopback caller receives HTTP 503 and the API fails closed.
- Regular telemetry, Sigma context and other non-verifier record types continue to use the general SOC write credential; the ingestion relay does not receive or forward the verifier credential.
- In Docker Compose, set a random `SOC_VERIFIER_TOKEN` in the ignored local `.env` file when a host/bridge client must submit verifier results. The SOC API port remains bound to host loopback. Never use a committed example value or reuse the SOC API token.

This is credential separation, not cryptographic attestation. A caller holding the verifier credential can still submit a forged result; the token does not prove which binary ran, that the isolation boundary was intact, that the verifier was uncompromised, or that a result is causally complete. Production verifier provenance still needs a separately trusted execution identity, authenticated transport and signed/independently verifiable attestations.

The ingestion API protects event details and outbox status with `INGEST_API_TOKEN`. Static format metadata and `/healthz` remain public. GitHub webhook authentication remains independent and uses `INGEST_WEBHOOK_SECRET`.

## Write rate limits

Both FastAPI services apply an in-process token bucket to POST, PUT, PATCH and DELETE requests. Defaults are:

- 120 mutation requests per peer IP per minute;
- a burst capacity of 30 requests;
- at most 4,096 active client buckets, with idle eviction.

Override using positive integer environment variables:

- `CHAIN2WIRE_API_WRITE_RPM`
- `CHAIN2WIRE_API_WRITE_BURST`

The limiter uses the direct ASGI peer address. It deliberately ignores `X-Forwarded-For` and similar caller-controlled headers so a client cannot evade the limit by changing a header. Excess requests receive HTTP 429 with `Retry-After` and `X-RateLimit-*` headers.

## Important limits

The rate limiter is process-local, in-memory and IP-based. It is not a distributed quota, user identity system, WAF, DDoS defense or substitute for a trusted reverse-proxy rate limiter. Multiple worker processes or replicas each have independent buckets. Behind a reverse proxy, all callers may appear to share one peer address unless the proxy/network topology is deliberately designed; this implementation does not trust forwarded client IPs automatically.

These controls do not provide RBAC, per-tenant separation, token rotation, a secret manager or transport encryption for arbitrary deployments. Use HTTPS for remote API access, protect tokens out of band and keep the SOC API behind a trusted gateway. Local Compose uses HTTP only within its isolated development network, with host ports bound to loopback; it is not a production network template.

## Privacy-safe request logs

The SOC and ingestion APIs emit a generated `X-Request-ID` for each HTTP response and a structured `chain2wire.access` log record containing only the request ID, method, route template, status, duration, optional exception class and optional `response_truncated` flag. The request ID is available inside handlers as `request.state.request_id`. The middleware does not log raw paths, query values, route parameter values, headers, bodies, cookies, client IPs, authorization tokens or exception messages.

For an unhandled exception before response headers are sent, the API returns a generic JSON 500 carrying the request ID and logs only the exception class. A streaming exception after headers are sent closes the stream, sets `response_truncated=true`, and logs only the exception class; the already-sent status cannot be changed. Unmatched routes use the fixed label `unmatched`.

Both Next.js server-side proxies discard caller-supplied request IDs and forward only upstream IDs matching the 32-character hexadecimal format generated by the backend. The hosted dashboard's read-only triage blocker generates its own opaque ID because it does not call the backend.

The Render SOC start command, SOC/ingestion container commands, ingestion Dockerfile, CI smoke server and documented Makefile/README quickstart pass `--no-access-log`. In addition, the privacy middleware disables the `uvicorn.access` logger when it is initialized, protecting an already-created Render service even when its dashboard-level start-command override has not yet been reconciled with `render.yaml`. Any custom launch that bypasses this middleware must also use `--no-access-log`; otherwise raw request-line logging could leak URL/query information. These logs are ephemeral operational telemetry, not an immutable audit record.


## Request body size limits

Both FastAPI services apply an outer ASGI request-body cap to mutation methods before request parsing or persistence. The middleware rejects a declared oversized `Content-Length` early and counts actual bytes as the request stream is consumed, including chunked requests without a declared length. Duplicate or malformed `Content-Length` headers are rejected with HTTP 400; oversized requests receive HTTP 413. The response passes through privacy-safe request logging and receives the server-generated request ID.

| Service / route | Maximum body |
|---|---:|
| SOC API, default mutation routes (including record ingestion) | 1 MiB |
| SOC `POST /api/v1/sbom/analyze` | 2 MiB |
| Ingestion API, default mutation routes (including typed event ingestion) | 1 MiB |
| Ingestion `POST /api/v1/ingest` | 10 MiB |
| Ingestion `POST /api/v1/rules/import` | 16 KiB |
| Ingestion `POST /webhooks/github` | 1 MiB |
| Dashboard `POST /api/rules/{ruleId}/enabled` | 1 KiB |

The dashboard's rule-toggle proxy independently streams and caps its tiny JSON body before parsing or forwarding. The ingestion route retains its parser-level 10 MiB, 5,000-record and 256 KiB-per-record limits; the Sigma import and GitHub webhook handlers also retain their route-local checks. The outer middleware is defence in depth, not a replacement for format-specific decompression, XML, PCAP, record-count, schema and field-length limits.

The middleware applies to POST, PUT, PATCH and DELETE bodies. It does not cap response sizes, total concurrent memory, connection duration or aggregate traffic. It is not a DDoS control; the mutation token bucket remains process-local and a trusted reverse proxy/gateway is still required for exposed writable deployments. The public Render application remains read-only and the ingestion API is not deployed by the Render Blueprint.


## Dashboard CSRF / origin boundary

The Next.js dashboard has server-side proxy routes that attach privileged ingestion credentials. The browser must not be able to cause those routes to perform cross-origin mutations.

The following POST routes call `isSameOriginMutation(request)` before reading a body or forwarding a request:

- `/api/ingest` (telemetry import)
- `/api/rules` (Sigma YAML import)
- `/api/rules/{ruleId}/enabled` (rule enable/disable)
- `/api/sbom/analyze` (SBOM assessment and optional external OSV lookups)

The helper requires a parseable `Origin` whose scheme/host/port exactly match the incoming dashboard request URL. If `Sec-Fetch-Site` is present, only `same-origin` is accepted; `cross-site`, `same-site`, `none`, and unknown values fail closed. Missing, opaque (`null`) or malformed Origin values return HTTP 403. The checks run before request-body parsing and before the server-side proxy attaches a credential.

This is a same-origin browser CSRF boundary, not user authentication or RBAC. A non-browser client cannot call these dashboard POST proxies without supplying a matching Origin (and, when Fetch Metadata is supplied, `Sec-Fetch-Site: same-origin`). The backend FastAPI bearer-token checks remain the independent authorization boundary. The public Render dashboard remains read-only; these controls do not enable public ingestion, SBOM analysis or Sigma rule writes.
