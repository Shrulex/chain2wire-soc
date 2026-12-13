# Hosted demo operations

For end-to-end usage instructions, see the [Chain2Wire-SOC service user and operator manual](../USER_OPERATOR_MANUAL.md).

## Open the dashboard

- Dashboard: https://chain2wire-soc-dashboard-y299.onrender.com
- SOC API health: https://chain2wire-soc-api-y299.onrender.com/healthz

The hosted API runs with `SOC_DEMO_MODE=true`, `SOC_READ_ONLY=true`, and `SOC_PUBLIC_READ_ONLY=true`. It seeds deterministic M8 fixtures on startup and exposes them through GET endpoints. The expected sample is eight scenarios, seven correlated incidents, and one drift-only observation. The triage outcomes include `ESCALATE_BLOCK`, `DISMISS_FP`, and `NEEDS_HUMAN`.

All displayed records are synthetic. They demonstrate the evidence-correlation and deterministic triage workflow; they are not live detections, model predictions, or benchmark results. A restart/redeploy recreates the demo fixtures because the hosted SQLite database is ephemeral.

## Suggested walkthrough

1. Open the dashboard home page and inspect the seven incidents.
2. Open an `ESCALATE_BLOCK` incident. Trace the code alert, flow alert, explicit provenance edges, and linked positive verifier fixture.
3. Open a `DISMISS_FP` incident. Confirm that the low-score code/flow pair has a linked `NO_EXPLOIT` fixture.
4. Open a `NEEDS_HUMAN` incident. Inspect the missing, timed-out, orphaned, or contradictory evidence.
5. Open the provenance page and telemetry page. The drift-only observation is informational and must not become an incident.
6. Open the verification page to inspect the verifier evidence boundary.

## What is deliberately disabled

- Hosted telemetry file uploads and live telemetry collection.
- Public record ingestion, incident correlation writes, triage mutation and candidate writes.
- Hosted graph-analysis and npm package-analysis services.
- Durable evidence retention, because the SQLite database is under `/tmp`.

The ingestion page explains that hosted uploads are disabled. Do not upload real, personal, confidential, or irreplaceable telemetry to this demo.

## Running the real ingestion path locally

The separate ingestion API and the SOC API use separate stores. The full end-to-end relay path is defined in the opt-in Compose lab and requires Redpanda plus separately configured local credentials. It is not part of the hosted demo. For a lightweight parser-only check, use the documented ingestion quickstart in [the telemetry import contract](../integration/TELEMETRY_INPUTS.md); this validates normalization and ingestion storage, but it does not populate the hosted SOC database or establish broker-to-SOC delivery.

## Acceptance boundary

The hosted demo is useful for a supervised project walkthrough and for checking the UI/API evidence path. It is not production-ready SOC infrastructure: there is no durable store, public ingestion, continuously running worker, enterprise authentication/RBAC, failover, or validated detection-performance result.
