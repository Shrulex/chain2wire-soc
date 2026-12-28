# Render deployment: read-only research demo

## What this deploys

The Blueprint provisions exactly two **free** Render Web Services in Singapore:

1. `chain2wire-soc-api` — FastAPI SOC API, configured with `SOC_DEMO_MODE=true`, `SOC_READ_ONLY=true` and `SOC_PUBLIC_READ_ONLY=true`. It seeds deterministic synthetic M8 evidence on startup and exposes read-only GET routes. Record ingestion, correlation, and triage POST routes return HTTP 405.
2. `chain2wire-soc-dashboard` — the Next.js dashboard. It calls the API's Render-generated external HTTPS URL from a server-side Next.js route handler; the browser never receives the backend URL. This is deliberate: Render Free web services can initiate private-network requests but cannot receive them, so the API cannot accept a private-network request from the free dashboard service. See [Render's private-network limits](https://render.com/docs/private-network).

It does **not** provision Postgres, Redis/Key Value, a queue, a worker, a model service, or the Docker/Foundry lab. No LLM, model checkpoint, external API key, dataset download, or paid resource is required.

## Persistence and availability

The two Free web services communicate through the API's generated public HTTPS URL. Only server-side Next.js route handlers use this URL; the browser calls same-origin dashboard endpoints. The API is intentionally public but read-only and seeds deterministic M8 fixtures into its ephemeral store at startup. It is not an ingestion endpoint. Requests from the dashboard consume outbound bandwidth, so keep demo traffic within the workspace's included allowance.

The API uses SQLite at `/tmp/chain2wire-soc.sqlite3`. A consistent online backup/restore CLI is documented in `docs/operations/SQLITE_BACKUP_RESTORE.md`, but this does not make `/tmp` durable or move backups off-host. This is intentionally ephemeral storage: a new instance/redeploy may clear it, and startup seeding recreates the same synthetic fixtures after a restart. This is suitable for an academic walkthrough, not production incident retention. Do not import real or irreplaceable telemetry here; no automatic or off-host backup is configured. Do not treat this hosted API as a telemetry collector: ingestion is not exposed and there is no durable evidence storage.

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

- `SOC_DEMO_MODE=true` seeds deterministic synthetic incidents and drift context; all seeded records are explicitly synthetic.
- `SOC_READ_ONLY=true` blocks all SOC mutation routes, hides FastAPI documentation/OpenAPI, and leaves only the read API available.
- The dashboard contains no triage mutation control. Its triage route also returns 405.
- SARIF export remains read-only.
- The hosted service does not accept telemetry uploads, webhook traffic, packets, packages, credentials or live detections.
- The API is reachable over its public HTTPS URL because Free web services cannot receive private-network traffic; all mutation routes remain blocked with HTTP 405.
- Flow drift observations remain informational context and cannot create an incident or change disposition.
- No model is trained or loaded, and synthetic M8 scenarios are not detection-performance evidence.

## Current deployment snapshot (28 December 2026, 13:37 UTC)

Both Chain2Wire services are one-instance Free web services in Singapore. Live Render metadata confirms both are `live`, use automatic deployment with the `checksPass` trigger, and point at the public GitHub repository's `main` branch. Their currently live deploys both use audited main commit `b9fb020299dc67a7fe4f4aba5e35c4c7ee26fa2d`.

- **API:** https://chain2wire-soc-api-y299.onrender.com  
  Service ID: `srv-dcd9udbl550s73cnj040` · Free · Singapore · health check `/healthz`  
  Live deploy: `dep-dcp0u5lckfvc73alb8og` · commit `b9fb020299dc67a7fe4f4aba5e35c4c7ee26fa2d` · Render status `live`.
  Runtime environment-variable names: `SOC_API_READ_TOKEN`, `SOC_DATABASE_PATH`, `SOC_DEMO_MODE`, `SOC_PUBLIC_READ_ONLY`, `SOC_READ_ONLY`.

- **Dashboard:** https://chain2wire-soc-dashboard-y299.onrender.com  
  Service ID: `srv-dcd9ut3l550s73cnl4mg` · Free · Singapore · health check `/api/health`  
  Live deploy: `dep-dcp0u5lckfvc73alb8t0` · commit `b9fb020299dc67a7fe4f4aba5e35c4c7ee26fa2d` · Render status `live`.
  Runtime environment-variable names: `NODE_ENV`, `SOC_API_BASE_URL`, `SOC_API_READ_TOKEN`, `SOC_CANDIDATES_UI_TOKEN`.

Secret values were not read. The dashboard has no `INGEST_API_BASE_URL` or `INGEST_API_TOKEN`; the API has no `SOC_CANDIDATE_WRITE_TOKEN`. Hosted telemetry uploads and candidate writes therefore remain disabled by configuration. The graph-analysis and npm package-analysis services remain local-only.

The hosted API seeds eight synthetic scenarios, seven correlated incidents and one drift-only observation. These are walkthrough fixtures, not real detections or model outputs. The public API remains read-only; the hosted SQLite database is `/tmp/chain2wire-soc.sqlite3` and is ephemeral. The Render workspace still contains only these two Chain2Wire services plus the separate ForgeAI service; no Chain2Wire Postgres, Key Value, queue, worker, model service or paid resource was created.

Read-only Render log queries for the preceding seven-day window returned no application logs and no request logs of any status for either service. Therefore no 5xx errors were observed, but successful public traffic was not confirmed either. CPU, memory, request-count and latency metrics returned no datapoints, so this is not a measured availability or performance claim. The external HTTP probe from this execution environment could not be completed; Render's `live` deploy status and logs verify deployment state, not a fresh end-to-end public-route smoke test.

No Render resource, database, queue, worker, model service, paid plan, payment method or billing setting was added or changed.
## Historical operational verification before PR #116 (12 December 2026)

The latest public verification ran from GitHub-hosted Ubuntu after both services deployed main commit bb12b3b6a5dbfa2f6dfe6c6f7a754d6d0515150d:

- **Workflow:** [Render live read-only smoke run #48944821034](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944821034), completed successfully using actions/checkout@v7, actions/setup-python@v7 and actions/upload-artifact@v7.
- **Result:** **22/22 checks passed**. The JSON report SHA-256 is 07b940e7d562dab386a5cfdbd3c37b697734b1f09c913d8bd42ff0a75d7a80cb.
- **API checks:** health reports read-only mode, demo mode disabled and no seed summary; incident, security telemetry and flow-drift feeds are empty.
- **Dashboard checks:** health, incident list, drift, import-disabled endpoint and five rendered pages return their expected status/content.
- **Mutation boundary:** four deliberately invalid API POST probes return HTTP 405. Four dashboard credentialed proxy POST probes (telemetry import, SBOM analysis, Sigma rule import and rule toggle) return HTTP 403 before parsing/proxying; a separate mismatched-Origin probe also returns 403. No valid mutation or telemetry upload was sent.
- **Artifact:** render-live-read-only-verification, artifact ID 16604342207, 839-byte ZIP, retained until 2027-01-11. Artifact ZIP SHA-256: 223167c038d107160eeb8fd4f620c231d4a4197f7b0033fd190b8ebfc2498930.

This is a contemporaneous public route, request-ID, empty-state, read-only and negative-CSRF verification. It does not prove persistent storage, production ingestion, enterprise authentication/RBAC, multi-instance failover, malicious-traffic detection performance or sandbox isolation. The verifier's negative POST requests are not valid mutations.

The verifier lives in .github/workflows/render-live-smoke.yml and eval/verify_render_demo.py, on the isolated verification/render-live-smoke branch so it does not gate or recursively trigger the main Render deployment. It uses the repository's v7 GitHub Actions baseline and performs GETs plus negative POST probes only; it never sends a valid mutation.
## Dashboard build dependency note

The dashboard's TypeScript compiler and React/Node type packages are declared in `devDependencies`. Render's production build environment may omit those packages during a plain `npm install`, causing Next.js compilation to succeed but TypeScript validation to fail. The Blueprint therefore uses `npm install --include=dev --no-audit --no-fund` before `next build`. This does not add runtime services or paid dependencies; it only ensures build-time packages are installed.

## Local validation

The repository CI validates the Blueprint's critical shape, both seeded and non-seeded read-only startup modes, the dashboard production build, and a full HTTP smoke test that starts the production FastAPI and Next.js servers together, exercises the dashboard proxy, checks the empty default path, and confirms every mutation route returns HTTP 405. The CI smoke test uses loopback services and does not create Render resources. If Render CLI is available, also run:

```bash
render blueprints validate render.yaml
```

The Blueprint does not cause a deployment until its initial sync is explicitly approved in Render.


## Local real-telemetry ingestion boundary (not hosted)

The optional full-lab Compose profile includes the ingestion API. It accepts bounded UTF-8 JSON, JSONL, CSV, TSV, Zeek JSONL/TSV, CEF and RFC5424 syslog, with optional canonical field-to-source-path mapping. The API is bound to loopback in Compose. If remote access is explicitly introduced in a separately reviewed deployment, INGEST_API_TOKEN must be set; it is distinct from the GitHub webhook HMAC secret INGEST_WEBHOOK_SECRET. No new Render service or external collector is provisioned by this change. The hosted dashboard/API now exposes seeded, synthetic read-only walkthrough records. Adding a remotely reachable ingestion service would require a separate security design and secret provision step.


The local Compose profile uses the fixed development-only value `chain2wire-local-development-only` solely because host-loopback-published traffic is source-address-translated to a Docker bridge address inside the container. It is not a production credential, is never configured in Render, and must be replaced with a long random secret before any independently designed remote deployment. The ingestion service remains unpublished by the Render Blueprint.



## Post-PR #114 deployment state — 12 December 2026

Both existing Render services redeployed from main commit `3bf432f35f7ec20ff9e87af7e1879c1b6263cdac` and their deploy records report `live`:

- API: deployment `dep-dcel3ftbedkc73buk38g`, service `chain2wire-soc-api-y299`.
- Dashboard: deployment `dep-dcel3ftbedkc73buk3d0`, service `chain2wire-soc-dashboard-y299`.

Both remain one-instance Free web services in Singapore. This deployment did not add a new Render service, paid resource, payment method or billing setting. Direct public URL probes were inaccessible from the current verification environment, so the status above is based on Render deployment records.

PR #114's static-code-candidate evidence path is not enabled on the hosted demo. The graph-analysis API is not deployed by the Render Blueprint; no `GRAPH_API_TOKEN` or `SOC_CANDIDATE_WRITE_TOKEN` is configured for a public graph-to-SOC path. The hosted SOC API remains deliberately read-only and empty, and its SQLite `/tmp` database remains ephemeral. Candidate ingestion and graph analysis are for a separately operated local deployment only.


## Private candidate dashboard after PR #116

The dashboard build includes the private read-only `/code-candidates` page and its server API proxy. The current Render environment-variable inventory lists `SOC_CANDIDATES_UI_TOKEN` on the dashboard and `SOC_API_READ_TOKEN` on both the dashboard and API; secret values were not inspected. The page is a read-only operator view, not an ingestion interface, and adds no SOC write capability. An authenticated public session has not been independently verified from the current execution environment.

The current API and dashboard deployment records report `live` on main `72190e4bfa69bb5ce41d988b7c411e9407cb1377`. Both remain one-instance Free web services in Singapore; no new service, plan, instance, payment method or billing setting was introduced.


## Local package static-analysis route

PR #119 adds `POST /analyze/package` to the repository's local graph-analysis service. It accepts one matching root `package.json` plus bounded JavaScript/TypeScript source files. Candidate signals include declared npm lifecycle hooks and the existing conservative source sink rules.

PR #121 adds `POST /analyze/package/archive`, which reads a small raw gzip-tar body in memory. It applies strict compressed/expanded/member/file/source limits, validates package identity and paths, skips links/non-regular entries, drains the gzip stream to validate the footer, and never writes archive members to disk or executes package content.

Neither route is deployed on either Render service. Candidate persistence is opt-in and requires the dedicated local graph/SOC writer configuration, which remains unavailable on the hosted read-only API. Results are unverified, unscored static candidates and never create detector alerts. The archive reader is not a malware sandbox and is not suitable for the full 4.8 GB ASE dataset archive. Do not describe these routes as a live hosted npm scanner or a malware verdict.
