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

## Current deployment (2026-12-10)

The initial Blueprint sync has been approved and both services are live:

- API: https://chain2wire-soc-api-y299.onrender.com
- Dashboard: https://chain2wire-soc-dashboard-y299.onrender.com
- API service ID: `srv-dcd9udbl550s73cnj040`; live deploy `dep-dcdaftff3r2c7399l9i0`.
- Dashboard service ID: `srv-dcd9ut3l550s73cnl4mg`; live deploy `dep-dcdaftff3r2c7399l9f0`.
- Deployed commit: `ecb462acafa66265745c5d4bce71d81b29b36b6d`; main CI run #162 passed.
- Both services are configured as Free web services in Singapore. Until PR #65 is merged and its automatic deployment is verified, the currently running public deployment may still serve the previous seeded build. The acceptance check is the non-seeded verifier below; do not assume a code change has already reached Render.

PR #37 corrected the dashboard's Render build command to include TypeScript and type packages from `devDependencies`. The corrected production build and service startup succeeded. The Blueprint remains `autoSync=false`; review and approve future infrastructure changes manually. The services themselves auto-deploy from `main` after repository checks pass.

## Operational verification

The historical public verifier passed against the seeded demo, not the new non-seeded configuration. Its results are retained only as historical routing evidence; after the PR deploys, the non-seeded verifier below is the acceptance gate:

- **Latest workflow:** [Render live read-only smoke run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/48567316812).
- **Result:** **16/16 checks passed** against the actual public Render API and dashboard.
- **Twelve GET checks** returned HTTP 200: API health, incident list/detail, SARIF 2.1.0, standalone flow-drift telemetry, dashboard health, incident list/detail, dashboard flow-drift proxy, and the rendered `/provenance`, `/verification`, and `/telemetry` pages. The page checks assert their visible headings.
- **Four negative POST probes** returned HTTP 405: API record ingestion, API correlation, API triage, and dashboard triage.
- The historical verifier confirmed eight synthetic scenarios and seven synthetic incidents. This does not apply to the new deployment mode, which must have no seeded data.
- **Report JSON SHA-256:** `1f0ad9be729831076ea20938c6b798f68901f9dbf1319dc60542d5b7c9808b23`.
- **GitHub artifact:** ID `16414174048`; ZIP `render-live-readonly-verification-16-checks.zip`, SHA-256 `90bc890e3f6f766eca81d7aa9a92bb66c5d88216e2c133d19dbdcf90b56f8bed` (578 bytes; retained until 2027-01-09).

Earlier checkpoints: run #4 passed 13/13 API/proxy and mutation checks before the rendered-page requests were added; run #3 passed 11/11 before the standalone drift telemetry feed was added.

The reusable workflow is `.github/workflows/render-live-smoke.yml` and runs on pushes to `verification/render-live-smoke`. It performs GETs and negative POST probes only; no valid mutation is sent.

Repeat this check after meaningful changes to the API, dashboard proxy, read-only policy or deployment configuration. A passing current hosted smoke test proves only route behavior, read-only enforcement, and absence of seeded records at that time. It is not evidence of real-world detection performance, authenticated production ingestion, persistent storage, or hostile-code isolation.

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
