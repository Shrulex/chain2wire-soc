# Render deployment: read-only research demo

## What this deploys

The Blueprint provisions exactly two **free** Render Web Services in Singapore:

1. `chain2wire-soc-api` — FastAPI SOC API, configured with `SOC_DEMO_MODE=false` and `SOC_READ_ONLY=true`. It starts without synthetic seed incidents and exposes read-only GET routes. Record ingestion, correlation, and triage POST routes return HTTP 405.
2. `chain2wire-soc-dashboard` — the Next.js dashboard. It calls the API's Render-generated external HTTPS URL from a server-side Next.js route handler; the browser never receives the backend URL. This is deliberate: Render Free web services can initiate private-network requests but cannot receive them, so the API cannot accept a private-network request from the free dashboard service. See [Render's private-network limits](https://render.com/docs/private-network).

It does **not** provision Postgres, Redis/Key Value, a queue, a worker, a model service, or the Docker/Foundry lab. No LLM, model checkpoint, external API key, dataset download, or paid resource is required.

## Persistence and availability

The two Free web services communicate through the API's generated public HTTPS URL. Only server-side Next.js route handlers use this URL; the browser calls same-origin dashboard endpoints. The API is intentionally public but read-only and starts with an empty ephemeral store. It is not an ingestion endpoint. Requests from the dashboard consume outbound bandwidth, so keep demo traffic within the workspace's included allowance.

The API uses SQLite at `/tmp/chain2wire-soc.sqlite3`. A consistent online backup/restore CLI is documented in `docs/operations/SQLITE_BACKUP_RESTORE.md`, but this does not make `/tmp` durable or move backups off-host. This is intentionally ephemeral storage: a new instance/redeploy may clear it, and the store starts empty on restart because synthetic startup seeding is disabled. This is suitable for an academic demonstration, not production incident retention. Do not import real or irreplaceable telemetry here; no automatic or off-host backup is configured. Do not treat this hosted API as a telemetry collector: ingestion is not exposed and there is no durable evidence storage.

Free web services may spin down when idle, so the first request after inactivity can be slow. This is a cost-free demonstration trade-off. If durable storage, continuous uptime, authentication, custom access control, or real telemetry is required, treat that as a separate production-readiness project and cost review; do not silently attach paid infrastructure.

## Zero-charge preflight (required)

A Free compute plan has no hourly compute charge, but workspace-level usage limits still apply. As confirmed by the researcher on 2026-12-10, **no payment method is attached to the Render workspace**. Do not add one, start a paid trial, upgrade, raise a spend limit, or accept an overage.

The two Chain2Wire services are configured as `plan: free`, one instance each, Singapore. The workspace inventory contains only these two Chain2Wire services plus the separate ForgeAI service; no Postgres or Key Value resources were created for Chain2Wire. The Blueprint has `autoSync=false`, and no persistent disk, database, queue, worker, model API or other paid resource is part of this deployment.

Render's published Free allowances and behavior can change; review the current official pages before planning long-running usage:
- https://render.com/docs/free
- https://render.com/docs/faq
- https://render.com/docs/outbound-bandwidth
- https://render.com/docs/build-pipeline

Free services may spin down after inactivity, use ephemeral storage, and share workspace quotas. If included limits are exhausted without a payment method, services/builds may be suspended or paused rather than billed. The app is a demonstration; do not send high-volume traffic or real telemetry. The no-payment-method state is based on the researcher's explicit account confirmation, not an independent billing API inspection.

## Safety boundary

- `SOC_DEMO_MODE=false` disables synthetic startup seeding in the hosted deployment.
- `SOC_READ_ONLY=true` blocks all SOC mutation routes, hides FastAPI documentation/OpenAPI, and leaves only the read API available.
- The dashboard contains no triage mutation control. Its triage route also returns 405.
- SARIF export remains read-only.
- The hosted service does not accept telemetry uploads, webhook traffic, packets, packages, credentials or live detections.
- The API is reachable over its public HTTPS URL because Free web services cannot receive private-network traffic; all mutation routes remain blocked with HTTP 405.
- Flow drift observations remain informational context and cannot create an incident or change disposition.
- No model is trained or loaded, and synthetic M8 scenarios are not detection-performance evidence.

## Current deployment (12 December 2026)

Both existing Chain2Wire services are deployed from the current main branch after PR #89 (separate SOC read token and write-rate limiting) and PR #92 (encrypted ingestion-store backup/restore tooling). No additional Render service or paid resource was created.

- **API:** https://chain2wire-soc-api-y299.onrender.com  
  Service ID: \`srv-dcd9udbl550s73cnj040\` · plan: Free · region: Singapore  
  Live deploy: \`dep-dce4cq4s7djs73cghmk0\` · commit: \`acaa820cdd399b3de76a43b3e394d778663408af\`
- **Dashboard:** https://chain2wire-soc-dashboard-y299.onrender.com  
  Service ID: \`srv-dcd9ut3l550s73cnl4mg\` · plan: Free · region: Singapore  
  Live deploy: \`dep-dce4cq6l4cnc73apcn3g\` · commit: \`acaa820cdd399b3de76a43b3e394d778663408af\`

The API has \`SOC_READ_ONLY=true\`, \`SOC_DEMO_MODE=false\` and an explicit \`SOC_PUBLIC_READ_ONLY=true\` opt-in. The last variable was set on the existing Free API service and is also declared in \`render.yaml\`; it allows unauthenticated reads only for this intentionally empty/read-only research demonstration. SOC write endpoints remain blocked. The dashboard uses the server-side proxy; credentials, if configured for local/self-hosted use, remain server-side.

The hosted API still uses SQLite at \`/tmp/chain2wire-soc.sqlite3\`. PR #92 adds encrypted ingestion database backup/restore tooling for local/self-hosted stores, but it does not make Render ephemeral storage durable. Do not import real or irreplaceable telemetry into the hosted service. The public verification below establishes that the current instance is empty; it is not a claim that a production evidence-retention workflow exists.

Both services remain one-instance Free web services in Singapore. Render Free services may spin down when idle. The local Redpanda broker, SQLCipher full lab, ingestion API and sandbox are not hosted on Render. The Blueprint still has \`autoSync=false\`; service code auto-deploys from main after repository checks pass, while infrastructure changes require explicit review.

## Operational verification (12 December 2026)

The latest live public verification was performed after the API and dashboard deployed commit \`acaa820cdd399b3de76a43b3e394d778663408af\`:

- **Workflow:** [Render live read-only smoke run #48852408296](https://github.com/Shrulex/chain2wire-soc/actions/runs/48852408296), completed successfully.
- **Result:** **25/25 checks passed** against the actual public API and dashboard.
- **API checks:** health reports read-only mode, demo mode disabled and no seed summary; incidents, security telemetry and flow-drift are empty; the global provenance graph has no records/nodes/edges; telemetry search returns zero rows; the local KEV view is empty and marked context-only.
- **Dashboard API checks:** health, incident list, drift, provenance graph and KEV proxy return HTTP 200; the hosted import-format endpoint returns HTTP 503 with an explicit disabled explanation.
- **Rendered pages:** home, provenance, verification, telemetry, import, detection rules, SBOM assessment and CISA KEV pages return HTTP 200 and contain the expected headings.
- **Mutation boundary:** four deliberately invalid POST probes (record ingestion, correlation, API triage and dashboard triage) return HTTP 405. The verifier does not send a valid write or upload telemetry.
- **Artifact:** \`render-live-read-only-verification\`, artifact ID \`16558428759\`, 584-byte ZIP, retained until 2027-01-10. Artifact ZIP SHA-256: \`f5e457897f9a4c6bb80dab27db16d681d5ccbf1fca61a03bfdce7528a7134267\`.

This is a contemporaneous route/read-only/empty-state verification. It does not prove persistent storage, production ingestion, enterprise authentication/RBAC, multi-instance failover, malicious-traffic detection performance or sandbox isolation. Repeat it after future API, proxy, dashboard or deployment-policy changes.

The reusable workflow is \`.github/workflows/render-live-smoke.yml\`; its push trigger is isolated to \`verification/render-live-smoke\` so hosted verification does not gate or recursively trigger the main Render deployment. It performs GETs and negative POST probes only; no valid mutation is sent.

## Dashboard build dependency note

The dashboard's TypeScript compiler and React/Node type packages are declared in `devDependencies`. Render's production build environment may omit those packages during a plain `npm install`, causing Next.js compilation to succeed but TypeScript validation to fail. The Blueprint therefore uses `npm install --include=dev --no-audit --no-fund` before `next build`. This does not add runtime services or paid dependencies; it only ensures build-time packages are installed.

## Local validation

The repository CI validates the Blueprint's critical shape, non-seeded read-only startup tests, the dashboard production build, and a full HTTP smoke test that starts the production FastAPI and Next.js servers together, exercises the dashboard proxy, checks empty initial incident/telemetry feeds, and confirms every mutation route returns HTTP 405. The CI smoke test uses loopback services and does not create Render resources. If Render CLI is available, also run:

```bash
render blueprints validate render.yaml
```

The Blueprint does not cause a deployment until its initial sync is explicitly approved in Render.


## Local real-telemetry ingestion boundary (not hosted)

The optional full-lab Compose profile includes the ingestion API. It accepts bounded UTF-8 JSON, JSONL, CSV, TSV, Zeek JSONL/TSV, CEF and RFC5424 syslog, with optional canonical field-to-source-path mapping. The API is bound to loopback in Compose. If remote access is explicitly introduced in a separately reviewed deployment, INGEST_API_TOKEN must be set; it is distinct from the GitHub webhook HMAC secret INGEST_WEBHOOK_SECRET. No new Render service or external collector is provisioned by this change. The hosted dashboard/API remains an empty read-only research view because adding a remotely reachable ingestion service would require a separate security design and secret provision step.


The local Compose profile uses the fixed development-only value `chain2wire-local-development-only` solely because host-loopback-published traffic is source-address-translated to a Docker bridge address inside the container. It is not a production credential, is never configured in Render, and must be replaced with a long random secret before any independently designed remote deployment. The ingestion service remains unpublished by the Render Blueprint.
