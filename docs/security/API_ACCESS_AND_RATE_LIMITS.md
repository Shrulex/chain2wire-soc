# API access controls and write rate limits

## SOC API read access

The SOC API has separate read and write credential paths:

- `SOC_API_TOKEN` authorizes mutation endpoints (record ingestion, correlation, triage and SBOM analysis).
- `SOC_API_READ_TOKEN` authorizes data-returning GET endpoints. If it is not set, the API falls back to `SOC_API_TOKEN`.
- `/healthz` remains public and returns service health only.
- Loopback clients may access local endpoints without credentials for CPU-only development. Do not expose an unauthenticated service on a non-loopback interface.
- A remote read-only deployment can explicitly set both `SOC_READ_ONLY=true` and `SOC_PUBLIC_READ_ONLY=true`. This is intended only for the empty/read-only public research demo. The public demo must not contain customer telemetry, imported evidence or secrets.

The Next.js server-side proxy selects `SOC_API_READ_TOKEN` for GET/HEAD requests and `SOC_API_TOKEN` for mutations. Neither credential is sent to the browser.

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

The SOC and ingestion APIs emit a generated `X-Request-ID` for each HTTP response and a structured `chain2wire.access` log record containing only the request ID, method, route template, status, duration, optional exception class and an optional response_truncated flag. An unhandled pre-response application exception is converted to a generic JSON 500 response carrying the same request ID; its exception message is not forwarded to the server error logger. An exception after a streaming response has started closes the stream, marks `response_truncated=true`, and logs only the exception class; the original status cannot be changed. Raw paths, query values, headers, bodies, cookies, client IPs, tokens and exception messages are not logged. The server-generated ID is also available as `request.state.request_id` inside a handler. Both Next.js server-side API proxies remove any caller-supplied ID and forward the upstream ID only when it matches the 32-character hexadecimal format minted by the backend.

The Render SOC start command, SOC/ingestion container commands, ingestion Dockerfile, CI smoke server, and documented Makefile/README local ingestion commands disable Uvicorn's raw access logger. Any custom Uvicorn launch of either instrumented API must also use `--no-access-log`; otherwise raw request-line logging could reveal path/query data alongside the redacted application log. These logs are ephemeral operational telemetry, not a durable or tamper-evident audit record.

