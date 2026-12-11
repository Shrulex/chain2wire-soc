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
