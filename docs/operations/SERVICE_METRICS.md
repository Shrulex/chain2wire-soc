# Service metrics

Chain2Wire provides a small Prometheus-compatible instrumentation endpoint without provisioning a metrics server or exposing a dashboard.

## Endpoint and security

- Local development enables \`GET /metrics\` by default.
- Set \`METRICS_ENABLED=false\` to omit the endpoint entirely.
- For non-loopback scrapes, configure a strong, separately managed \`METRICS_AUTH_TOKEN\` and send it as \`Authorization: Bearer <token>\`.
- With no token, scrapes are limited to loopback and in-process test clients; remote access fails closed.
- The read-only hosted SOC demo disables metrics by default. Do not publish metrics without a deliberate access-control decision.
- The endpoint excludes its own scrape requests from HTTP counters to avoid self-observation loops.

## Metrics

| Metric | Labels | Meaning |
|---|---|---|
| \`chain2wire_http_requests_total\` | \`service, method, route, status\` | Request counts using FastAPI route templates; no concrete path IDs or query values. |
| \`chain2wire_http_request_duration_seconds\` | \`service, method, route\` | Latency histogram in seconds. |
| \`chain2wire_telemetry_events_total\` | \`source_format, outcome\` | Rows inserted, duplicate, conflict, and parser-rejected in the ingestion service. |
| \`chain2wire_soc_records_total\` | \`record_type, outcome\` | Typed SOC record inserts and idempotent duplicates. |
| \`chain2wire_outbox_pending\` | none | Pending outbox row gauge, refreshed on health, outbox status, ingest and flush operations. |

No IP, hostname, username, event ID, scenario ID, repository, message, source path, or payload is used as a metric label. Request paths are represented by FastAPI's route template, not the raw URL.

## Local scrape

\`\`\`bash
curl http://127.0.0.1:8001/metrics
curl http://127.0.0.1:8002/metrics
\`\`\`

For a token-protected deployment:

\`\`\`bash
METRICS_ENABLED=true
METRICS_AUTH_TOKEN=<independent-random-secret>
curl -H "Authorization: Bearer $METRICS_AUTH_TOKEN" https://service.example/metrics
\`\`\`

This endpoint is instrumentation only. No Prometheus server, Grafana, alert manager, log pipeline, retention system, or external telemetry export is provisioned. Operators must supply and secure their own scraper if desired.

## Structured access logs and request correlation

The SOC and ingestion FastAPI applications emit a JSON access record for each HTTP request. Every response receives a server-generated `X-Request-ID` header; handlers can read the same value from `request.state.request_id`.

Each access record contains only the generated request ID, HTTP method, FastAPI route template, response status, elapsed milliseconds, optional exception class and an optional `response_truncated=true` marker. Raw paths, query values, route parameter values, request/response bodies, headers, cookies, authorization tokens, client IP addresses, usernames, event IDs and exception messages are excluded. Unhandled pre-response exceptions become generic JSON 500 responses carrying the request ID; streaming failures after headers are sent close the stream and mark the record truncated. Unmatched paths use the fixed route label `unmatched`.

Uvicorn's raw access logger is disabled in-process when the privacy middleware is initialized and is also disabled by the Render SOC start command, full-lab SOC container, ingestion image, CI SOC API smoke command and documented Makefile/README local quickstart. This in-process guard covers a Render dashboard-level start-command override. Custom Uvicorn launches that bypass the middleware must still pass `--no-access-log`, or raw request-line logging could bypass redaction.

These are operational correlation logs, not a durable or tamper-evident audit trail. They remain subject to platform retention, are not shipped to a separate SIEM/archive, and should not be treated as customer audit records.
