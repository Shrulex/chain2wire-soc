# Render deployment: read-only research demo

## What this deploys

The Blueprint provisions exactly two **free** Render Web Services in Singapore:

1. `chain2wire-soc-api` — FastAPI SOC API, seeded at process startup with the eight fixed M8 synthetic scenarios (seven incidents). It exposes GET evidence/detail/SARIF routes only in hosted mode; record ingestion, correlation, and triage POST routes return HTTP 405.
2. `chain2wire-soc-dashboard` — the Next.js dashboard. It reaches the API over Render's private network using a Blueprint `fromService` host-port reference; the browser never receives the backend address.

It does **not** provision Postgres, Redis/Key Value, a queue, a worker, a model service, or the Docker/Foundry lab. No LLM, model checkpoint, external API key, dataset download, or paid resource is required.

## Persistence and availability

The API uses SQLite at `/tmp/chain2wire-soc.sqlite3`. This is intentionally ephemeral storage: a new instance/redeploy may clear it, after which the same deterministic synthetic fixtures are re-seeded on startup. This is suitable for an academic demonstration, not production incident retention. Do not ingest real alerts, personal data, customer logs, or sensitive source code.

Free web services may spin down when idle, so the first request after inactivity can be slow. This is a cost-free demonstration trade-off. If durable storage, continuous uptime, authentication, custom access control, or real telemetry is required, treat that as a separate production-readiness project and cost review; do not silently attach paid infrastructure.

## Safety boundary

- `SOC_DEMO_MODE=true` seeds only fixed, documentation-address synthetic M8 records.
- `SOC_READ_ONLY=true` blocks all SOC mutation routes, hides FastAPI documentation/OpenAPI, and leaves only the read API available.
- The dashboard contains no triage mutation control. Its triage route also returns 405.
- SARIF export remains read-only.
- The service does not accept webhook traffic, packets, files, packages, credentials, or live detections in the hosted demo.
- Flow drift observations remain informational context and cannot create an incident or change disposition.
- No model is trained or loaded, and synthetic M8 scenarios are not detection-performance evidence.

## Deploy after merge

1. Merge this Blueprint and its read-only demo code to `main`.
2. **Grant Render GitHub App access to this private repository.** Render's first plan attempt returned HTTP 400 because Render could not access `Shrulex/chain2wire-soc`, even though GitHub Actions can read it. Open [Render's GitHub App installation settings](https://github.com/apps/render/installations/new), choose the GitHub account that owns the repository, and edit the existing Render app installation. Under repository access, grant access to **only** `Shrulex/chain2wire-soc` (do not select all repositories unless you independently prefer that). Save the installation. This is an account permission change; it does not create or deploy infrastructure.
3. After the permission update, open [Render Blueprint creation](https://dashboard.render.com/blueprint/new?repo=https://github.com/Shrulex/chain2wire-soc), or ask the deployment agent to run the Blueprint plan again.
4. Confirm the target workspace is **My Workspace** and the Blueprint proposes only the two free web services above, both in Singapore.
4. Check that there are no databases, disks, secrets, paid plans, or unexpected existing-resource updates.
5. Approve the initial sync only after reviewing the plan. No manual environment variables should be requested. The first sync plan must be reviewed before it is applied.
6. Wait for both deploys to become `live`, then test:
   - Dashboard: `https://chain2wire-soc-dashboard.onrender.com`
   - Dashboard health: `https://chain2wire-soc-dashboard.onrender.com/api/health`
   - API health: `https://chain2wire-soc-api.onrender.com/healthz`
   - API incidents: `https://chain2wire-soc-api.onrender.com/api/v1/incidents`

The service URL slugs are illustrative until Render confirms the generated hostnames in the plan; use the actual URLs returned by Render.

## Operational verification

Expected API health includes `read_only: true`, `demo_mode: true`, and a seed summary with 8 scenarios and 7 incidents. The dashboard should show seven synthetic incidents spanning `ESCALATE_BLOCK`, `NEEDS_HUMAN`, and `DISMISS_FP`.

These requests must return HTTP 405:
- `POST /api/v1/records`
- `POST /api/v1/incidents/correlate`
- `POST /api/v1/incidents/{incident_id}/triage`

The dashboard's own `POST /api/incidents/{incident_id}/triage` route also returns 405. Verify GET incident detail and SARIF export remain available.

## Local validation

The repository CI validates the Blueprint's critical shape, the read-only seed tests, the dashboard build, and the existing SOC/experiment suite. If Render CLI is available, also run:

```bash
render blueprints validate render.yaml
```

The Blueprint does not cause a deployment until its initial sync is explicitly approved in Render.
