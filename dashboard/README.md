# Chain2Wire-SOC Dashboard

Next.js incident overview and evidence detail UI for the local SOC API.

## Requirements

- Node.js 22 (Node 20.9 or newer is supported by the pinned Next.js release).
- The Chain2Wire SOC FastAPI service running on loopback at port 8004.

## Start the API

From the repository root:

```powershell
python -m pip install -e ".[dev,service]"
$env:SOC_DATABASE_PATH = "artifacts/soc-local.sqlite"
uvicorn services.soc.main:app --host 127.0.0.1 --port 8004
```

## Start the dashboard

In another terminal:

```powershell
cd dashboard
npm install
$env:SOC_API_BASE_URL = "http://127.0.0.1:8004"
npm run dev
```

Open http://127.0.0.1:3000.

The dashboard calls same-origin Next.js route handlers. Those handlers proxy to the SOC API; the browser does not connect directly to SQLite or receive its database path.

## Security boundary

This is an unauthenticated, single-user research interface. Keep both services bound to loopback. Do not publish the dashboard or SOC API to the internet without authentication, authorization, CSRF protection for POST actions, request limits, rate limiting, and a reviewed deployment configuration.

The dashboard contains no hosted LLM integration, external analytics, remote font dependency, or paid service. CI builds it on an ephemeral GitHub-hosted runner.


## Hosted research demo

The public Render deployment is intentionally read-only and contains synthetic M8 fixture incidents. The browser calls same-origin Next.js route handlers, which proxy to the SOC API using the API's Render-generated external HTTPS URL via `SOC_API_BASE_URL`. This server-to-server request is necessary because Free web services cannot receive private-network traffic. The backend is seeded at startup with deterministic synthetic data and blocks all write endpoints when `SOC_READ_ONLY=true`.

For deployment, review the root `render.yaml` and [Render demo deployment guide](../docs/deployment/RENDER_RESEARCH_DEMO.md). The hosted SQLite file is ephemeral and the fixtures are re-seeded after a restart. This is not a production incident store.
