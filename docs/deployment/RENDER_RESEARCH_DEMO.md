# Render deployment: read-only research demo

## What this deploys

The Blueprint provisions exactly two **free** Render Web Services in Singapore:

1. `chain2wire-soc-api` — FastAPI SOC API, seeded at process startup with the eight fixed M8 synthetic scenarios (seven incidents). It exposes GET evidence/detail/SARIF routes only in hosted mode; record ingestion, correlation, and triage POST routes return HTTP 405.
2. `chain2wire-soc-dashboard` — the Next.js dashboard. It calls the API's Render-generated external HTTPS URL from a server-side Next.js route handler; the browser never receives the backend URL. This is deliberate: Render Free web services can initiate private-network requests but cannot receive them, so the API cannot accept a private-network request from the free dashboard service. See [Render's private-network limits](https://render.com/docs/private-network).

It does **not** provision Postgres, Redis/Key Value, a queue, a worker, a model service, or the Docker/Foundry lab. No LLM, model checkpoint, external API key, dataset download, or paid resource is required.

## Persistence and availability

The two Free web services communicate through the API's generated public HTTPS URL. Only server-side Next.js route handlers use this URL; the browser calls same-origin dashboard endpoints. The API is intentionally public but read-only and serves fixed synthetic data only. Requests from the dashboard consume outbound bandwidth, so keep demo traffic within the workspace's included allowance.

The API uses SQLite at `/tmp/chain2wire-soc.sqlite3`. This is intentionally ephemeral storage: a new instance/redeploy may clear it, after which the same deterministic synthetic fixtures are re-seeded on startup. This is suitable for an academic demonstration, not production incident retention. Do not ingest real alerts, personal data, customer logs, or sensitive source code.

Free web services may spin down when idle, so the first request after inactivity can be slow. This is a cost-free demonstration trade-off. If durable storage, continuous uptime, authentication, custom access control, or real telemetry is required, treat that as a separate production-readiness project and cost review; do not silently attach paid infrastructure.

## Zero-charge preflight (required)

A free compute plan means the service instance itself has no hourly compute charge. It does **not** by itself guarantee that a workspace can never incur usage charges. Render bills workspace-level usage separately.

As checked on 2026-12-10, Render's published Hobby allowances include:
- 750 Free instance hours per workspace per calendar month, shared across free web services.
- 5 GB outbound bandwidth per month for the Hobby workspace.
- 500 Starter build-pipeline minutes per month.

Free web services spin down after 15 minutes without inbound traffic; restarting may take about one minute. The filesystem is ephemeral and is cleared on spin-down, restart, or redeploy. Outbound bandwidth above the included allowance can be billed at the published overage rate when a payment method is attached. Pipeline-minute overages can also be billed unless the workspace spend limit stops new builds. Without a payment method, Render suspends free services or stops new builds after the relevant included limits are exhausted.

**Before approving the Blueprint, open Workspace → Billing and check the account's actual plan, included usage, payment-method state, and pipeline spend limit.** For the strict no-purchase requirement, do not proceed while a payment method could authorize overage charges. If there is no payment method, exceeding included usage should suspend services or stop new builds rather than create a charge. The ForgeAI service currently reports a free service compute plan; that does not reveal the workspace billing/payment-method state.

References:
- https://render.com/docs/free
- https://render.com/docs/outbound-bandwidth
- https://render.com/docs/build-pipeline

The Blueprint provisions only free web-service compute, but workspace-level usage and billing are still controlled by the account. Do not upgrade the workspace, increase spend limits, attach a payment method, add paid resources, or accept any overage to make this demo run.

## Safety boundary

- `SOC_DEMO_MODE=true` seeds only fixed, documentation-address synthetic M8 records.
- `SOC_READ_ONLY=true` blocks all SOC mutation routes, hides FastAPI documentation/OpenAPI, and leaves only the read API available.
- The dashboard contains no triage mutation control. Its triage route also returns 405.
- SARIF export remains read-only.
- The service does not accept webhook traffic, packets, files, packages, credentials, or live detections in the hosted demo.
- The API is reachable over its public HTTPS URL because Free web services cannot receive private-network traffic; all mutation routes remain blocked with HTTP 405.
- Flow drift observations remain informational context and cannot create an incident or change disposition.
- No model is trained or loaded, and synthetic M8 scenarios are not detection-performance evidence.

## Deploy after merge

The Blueprint and read-only demo code are already merged into `main`.

1. **Grant Render GitHub App access to this private repository.** Render's first plan attempt returned HTTP 400 because Render could not access `Shrulex/chain2wire-soc`, even though GitHub Actions can read it. Open [Render's GitHub App installation settings](https://github.com/apps/render/installations/new), choose the GitHub account that owns the repository, and edit the existing Render app installation. Under repository access, grant access to **only** `Shrulex/chain2wire-soc` (do not select all repositories unless you independently prefer that). Save the installation. This is an account permission change; it does not create or deploy infrastructure.
2. After the permission update, open [Render Blueprint creation](https://dashboard.render.com/blueprint/new?repo=https://github.com/Shrulex/chain2wire-soc), or ask the deployment agent to run the Blueprint plan again.
3. Confirm the target workspace is **My Workspace** and the Blueprint proposes only the two free web services above, both in Singapore.
4. Check that there are no databases, disks, secrets, paid plans, or unexpected existing-resource updates.
5. Review and approve the initial sync only after the plan has been presented and checked. No manual environment variables should be requested.
6. Wait for both deploys to become `live`, then test:
   - Dashboard: `https://chain2wire-soc-dashboard.onrender.com`
   - Dashboard health: `https://chain2wire-soc-dashboard.onrender.com/api/health`
   - API health: `https://chain2wire-soc-api.onrender.com/healthz`
   - API incidents: `https://chain2wire-soc-api.onrender.com/api/v1/incidents`

The service URL slugs are illustrative until Render confirms the generated hostnames in the plan; use the actual URLs returned by Render. The Dashboard's SOC_API_BASE_URL is dynamically sourced from the API service's RENDER_EXTERNAL_URL environment variable, avoiding hard-coded hostnames.

## Operational verification

After Render confirms both services are live, run the safe read-only hosted verifier from the repository root:

```bash
python -m eval.verify_render_demo \
  --api-url https://<actual-api-host>.onrender.com \
  --dashboard-url https://<actual-dashboard-host>.onrender.com \
  --timeout 120 \
  --output artifacts/deployment/render-demo-verification.json
```

The verifier uses GET requests plus POST probes that must return HTTP 405; it never submits a valid mutation. It checks API and dashboard health, all seven synthetic incidents, all three demo dispositions, incident detail, SARIF 2.1.0 export, and the four read-only mutation boundaries. The verifier defaults to a 120-second per-request timeout to accommodate Free-tier spin-up. It writes the JSON report and prints the report's SHA-256. Preserve both the report and digest as live-system evidence in the research evidence ledger.

Expected API health includes `read_only: true`, `demo_mode: true`, and a seed summary with 8 scenarios and 7 incidents. The dashboard should show seven synthetic incidents spanning `ESCALATE_BLOCK`, `NEEDS_HUMAN`, and `DISMISS_FP`.

These requests must return HTTP 405:
- `POST /api/v1/records`
- `POST /api/v1/incidents/correlate`
- `POST /api/v1/incidents/{incident_id}/triage`

The dashboard's own `POST /api/incidents/{incident_id}/triage` route also returns 405. Verify GET incident detail and SARIF export remain available.

## Dashboard build dependency note

The dashboard's TypeScript compiler and React/Node type packages are declared in `devDependencies`. Render's production build environment may omit those packages during a plain `npm install`, causing Next.js compilation to succeed but TypeScript validation to fail. The Blueprint therefore uses `npm install --include=dev --no-audit --no-fund` before `next build`. This does not add runtime services or paid dependencies; it only ensures build-time packages are installed.

## Local validation

The repository CI validates the Blueprint's critical shape, the read-only seed tests, the dashboard production build, and a full HTTP smoke test that starts the production FastAPI and Next.js servers together, exercises the dashboard proxy, verifies all seven synthetic incidents and SARIF, and confirms every mutation route returns HTTP 405. The CI smoke test uses loopback services and does not create Render resources. If Render CLI is available, also run:

```bash
render blueprints validate render.yaml
```

The Blueprint does not cause a deployment until its initial sync is explicitly approved in Render.
