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

A Free compute plan has no hourly compute charge, but workspace-level usage limits still apply. As confirmed by the researcher on 2026-12-10, **no payment method is attached to the Render workspace**. Do not add one, start a paid trial, upgrade, raise a spend limit, or accept an overage.

The two Chain2Wire services are configured as `plan: free`, one instance each, Singapore. The workspace inventory contains only these two Chain2Wire services plus the separate ForgeAI service; no Postgres or Key Value resources were created for Chain2Wire. The Blueprint has `autoSync=false`, and no persistent disk, database, queue, worker, model API or other paid resource is part of this deployment.

Render's published Free allowances and behavior can change; review the current official pages before planning long-running usage:
- https://render.com/docs/free
- https://render.com/docs/faq
- https://render.com/docs/outbound-bandwidth
- https://render.com/docs/build-pipeline

Free services may spin down after inactivity, use ephemeral storage, and share workspace quotas. If included limits are exhausted without a payment method, services/builds may be suspended or paused rather than billed. The app is a demonstration; do not send high-volume traffic or real telemetry. The no-payment-method state is based on the researcher's explicit account confirmation, not an independent billing API inspection.

## Safety boundary

- `SOC_DEMO_MODE=true` seeds only fixed, documentation-address synthetic M8 records.
- `SOC_READ_ONLY=true` blocks all SOC mutation routes, hides FastAPI documentation/OpenAPI, and leaves only the read API available.
- The dashboard contains no triage mutation control. Its triage route also returns 405.
- SARIF export remains read-only.
- The service does not accept webhook traffic, packets, files, packages, credentials, or live detections in the hosted demo.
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
- Both services are configured as Free web services in Singapore. The API is read-only and seeds fixed synthetic records at startup.

PR #37 corrected the dashboard's Render build command to include TypeScript and type packages from `devDependencies`. The corrected production build and service startup succeeded. The Blueprint remains `autoSync=false`; review and approve future infrastructure changes manually. The services themselves auto-deploy from `main` after repository checks pass.

## Operational verification

The latest public hosted verifier passed from a GitHub-hosted runner after the read-only analysis pages were deployed:

- **Latest workflow:** [Render live read-only smoke run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/48567316812).
- **Result:** **16/16 checks passed** against the actual public Render API and dashboard.
- **Twelve GET checks** returned HTTP 200: API health, incident list/detail, SARIF 2.1.0, standalone flow-drift telemetry, dashboard health, incident list/detail, dashboard flow-drift proxy, and the rendered `/provenance`, `/verification`, and `/telemetry` pages. The page checks assert their visible headings.
- **Four negative POST probes** returned HTTP 405: API record ingestion, API correlation, API triage, and dashboard triage.
- The verifier confirmed eight synthetic scenarios, seven incidents, and the three dispositions `DISMISS_FP`, `ESCALATE_BLOCK`, and `NEEDS_HUMAN`. The drift-only observation is returned by the telemetry feed but remains outside all incident record sets.
- **Report JSON SHA-256:** `1f0ad9be729831076ea20938c6b798f68901f9dbf1319dc60542d5b7c9808b23`.
- **GitHub artifact:** ID `16414174048`; ZIP `render-live-readonly-verification-16-checks.zip`, SHA-256 `90bc890e3f6f766eca81d7aa9a92bb66c5d88216e2c133d19dbdcf90b56f8bed` (578 bytes; retained until 2027-01-09).

Earlier checkpoints: run #4 passed 13/13 API/proxy and mutation checks before the rendered-page requests were added; run #3 passed 11/11 before the standalone drift telemetry feed was added.

The reusable workflow is `.github/workflows/render-live-smoke.yml` and runs on pushes to `verification/render-live-smoke`. It performs GETs and negative POST probes only; no valid mutation is sent.

Repeat this check after meaningful changes to the API, dashboard proxy, read-only policy or deployment configuration. A passing hosted smoke test proves route behavior for the synthetic demo at that time; it is not evidence of real-world detection performance, authenticated production readiness, persistent storage, or hostile-code isolation.

## Dashboard build dependency note

The dashboard's TypeScript compiler and React/Node type packages are declared in `devDependencies`. Render's production build environment may omit those packages during a plain `npm install`, causing Next.js compilation to succeed but TypeScript validation to fail. The Blueprint therefore uses `npm install --include=dev --no-audit --no-fund` before `next build`. This does not add runtime services or paid dependencies; it only ensures build-time packages are installed.

## Local validation

The repository CI validates the Blueprint's critical shape, the read-only seed tests, the dashboard production build, and a full HTTP smoke test that starts the production FastAPI and Next.js servers together, exercises the dashboard proxy, verifies all seven synthetic incidents and SARIF, and confirms every mutation route returns HTTP 405. The CI smoke test uses loopback services and does not create Render resources. If Render CLI is available, also run:

```bash
render blueprints validate render.yaml
```

The Blueprint does not cause a deployment until its initial sync is explicitly approved in Render.
