# Service metrics

Chain2Wire provides a small Prometheus-compatible instrumentation endpoint without provisioning a metrics server or exposing a dashboard.

## Structured access logs and request correlation

The SOC and ingestion FastAPI applications emit a JSON access record for each HTTP request. Every response receives a server-generated `X-Request-ID` header; handlers can read the same value from `request.state.request_id`.

Each access record contains only:
- generated request ID;
- HTTP method;
- FastAPI route template (for example, `/api/v1/incidents/{incident_id}`);
- response status;
- elapsed milliseconds;
- exception class, only when an unhandled error escapes.

The middleware deliberately does **not** log raw URLs, query parameters, route parameter values, request/response bodies, headers, cookies, authorization tokens, client IP addresses, usernames, event IDs or exception messages. For an unhandled exception before response headers are sent, it returns a generic JSON 500 carrying the request ID and logs only the exception class. If an exception occurs after a streaming response has started, the status cannot be replaced; that exception is re-raised after the redacted access record is written. Unmatched routes use the fixed label `unmatched`. Uvicorn's raw access logger is disabled in the Render SOC service, the full-lab SOC container, the ingestion image, CI's SOC API smoke command, and the documented Makefile/README local ingestion commands. Custom Uvicorn invocations for either instrumented API must also pass `--no-access-log`; otherwise Uvicorn's own request-line logger can bypass this middleware's redaction.

This is operational correlation, not a durable audit trail: logs are subject to the hosting platform's retention/availability, contain no immutable evidence, and are not shipped to a separate SIEM or archive. Do not treat them as a customer audit log.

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


Unhandled exceptions raised before response headers are sent are converted to a generic HTTP 500 response carrying the same request ID; the exception class is recorded, but the exception message/traceback is not included in this access log. If an exception occurs after a streaming response has started, the middleware closes the stream and records the exception class; the already-sent HTTP status cannot be changed. This is intentionally privacy-first and means application debugging should use separately controlled, access-restricted development diagnostics.
