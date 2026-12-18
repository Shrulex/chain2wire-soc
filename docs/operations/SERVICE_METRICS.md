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

This endpoint is instrumentation only. Optional local Prometheus/Grafana stacks are available in separate Compose overlays; they are not enabled by default and do not require a hosted metrics service or billing account.

## Optional mode-isolated local dashboards

Run these commands from the repository root inside WSL/Linux. Secret creation refuses non-POSIX hosts because Windows ACLs cannot be verified using POSIX mode bits.

Use a non-root WSL/Linux account with a private primary group. Export that primary group ID before creating secrets or starting Compose. The bootstrap rejects root execution (effective UID 0) and the root primary group (GID 0):

~~~bash
export OBSERVABILITY_GID="$(id -g)"
~~~

### DEMO

~~~bash
python scripts/bootstrap_metrics_secrets.py --mode demo
docker compose \
  -f docker-compose.yml \
  -f compose.demo.yaml \
  -f compose.observability.demo.yaml \
  --profile demo \
  --profile observability-demo \
  up --build
~~~

Open Grafana at http://127.0.0.1:3030 and Prometheus at http://127.0.0.1:9090.

The DEMO scraper targets only the unified demo-api:8002 inside demo_private. It does not scrape the legacy full-lab ingestion-api or soc-api services. Grafana is on the isolated demo_observability network and cannot directly reach demo-api; only Prometheus is attached to the application network used for scraping.

### LIVE

~~~bash
python scripts/bootstrap_metrics_secrets.py --mode live
docker compose \
  -f docker-compose.yml \
  -f compose.live.yaml \
  -f compose.observability.live.yaml \
  --profile live \
  --profile observability-live \
  up --build
~~~

Open Grafana at http://127.0.0.1:3300 and Prometheus at http://127.0.0.1:9091.

The LIVE scraper targets only live-api:8010. Prometheus is the only monitoring service attached to live_private; Grafana connects only to the separate internal live_observability network. Neither collector publishes on a non-loopback host interface. The LIVE and DEMO stacks have different credential filenames, data volumes, datasource UIDs, dashboards and alert rules.

### Secret and retention behaviour

- The secret bootstrap creates separate random metrics and Grafana administrator secrets per mode. It writes the values only to .local-secrets/observability/, never prints the values, enforces a 0700 directory and 0640 files (owner read/write plus private-primary-group read, no world access), and refuses to overwrite existing credentials.
- METRICS_AUTH_TOKEN_FILE is authoritative when configured. Missing, insecure, unreadable or empty files fail closed with HTTP 503; the application does not fall back to an environment token.
- Set OBSERVABILITY_GID to the creator's non-root primary group. Compose adds this supplementary group to the app (UID 10001), Prometheus and Grafana containers. The two monitoring files are group-readable only by this private group; the API additionally compares the metrics file's actual GID with METRICS_AUTH_TOKEN_GID before reading it. The container images retain their normal non-root UIDs and data-volume ownership.
- Prometheus retains up to seven days and one GiB of time-series data in its mode-specific named volume. Grafana data is also stored in a mode-specific named volume.
- Alerts are evaluated locally and shown in Prometheus. No Alertmanager receiver, email, paging integration or external notification delivery is configured.
- These Compose overlays are optional single-host monitoring profiles, not production-grade HA monitoring or off-host log retention. The repository does not provision cloud resources, and these profiles do not change Render services or billing.

The generated secret directory is ignored by Git. Keep it backed up only through the approved secret-custody process; do not commit or paste secret values. To rotate credentials, stop the affected observability profile, preserve or revoke the prior credentials as appropriate, remove only that mode's two local secret files, run the bootstrap command again and restart the same overlay.

## Structured access logs and request correlation

The SOC and ingestion FastAPI applications emit a JSON access record for each HTTP request. Every response receives a server-generated `X-Request-ID` header; handlers can read the same value from `request.state.request_id`.

Each access record contains only the generated request ID, HTTP method, FastAPI route template, response status, elapsed milliseconds, optional exception class and an optional `response_truncated=true` marker. Raw paths, query values, route parameter values, request/response bodies, headers, cookies, authorization tokens, client IP addresses, usernames, event IDs and exception messages are excluded. Unhandled pre-response exceptions become generic JSON 500 responses carrying the request ID; streaming failures after headers are sent close the stream and mark the record truncated. Unmatched paths use the fixed route label `unmatched`.

Uvicorn's raw access logger is disabled in-process when the privacy middleware is initialized and is also disabled by the Render SOC start command, full-lab SOC container, ingestion image, CI SOC API smoke command and documented Makefile/README local quickstart. This in-process guard covers a Render dashboard-level start-command override. Custom Uvicorn launches that bypass the middleware must still pass `--no-access-log`, or raw request-line logging could bypass redaction.

These are operational correlation logs, not a durable or tamper-evident audit trail. They remain subject to platform retention, are not shipped to a separate SIEM/archive, and should not be treated as customer audit records.
