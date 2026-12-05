# M5 Implementation — Explicit Provenance and Dialectical SOC

**Status:** CPU/mock implementation and API in development; research evaluation not yet performed.  
**Cost boundary:** SQLite and deterministic agent functions are the default. No LLM API, paid database, Neo4j server, hosted queue, or paid VM is required.

## 1. Purpose

M5 receives typed outputs from the ingestion, code-graph, encrypted-flow, and verification layers. It stores immutable-by-ID evidence records, creates provenance edges only from explicit keys, runs a structured Investigator → Challenger → Judge workflow, and exports incident evidence as SARIF 2.1.0.

The Investigator, Challenger, and Judge are deterministic policy/evidence agents. They are not claimed to be separate trained language models. An optional LangGraph StateGraph executes the same nodes; without LangGraph the CPU path invokes the same functions directly. No external LLM API or token is needed.

## 2. Supported record types

- `pull_request`: source-control metadata.
- `build_scenario`: controlled build metadata.
- `zeek_connection`: connection telemetry.
- `code_alert`: CodeSliceAlert.
- `flow_alert`: EncryptedFlowAlert.
- `sandbox_verdict`: typed deterministic verification result.

The schema version and typed contracts remain owned by `shared/schemas.py`. The SOC API validates every incoming payload against the corresponding Pydantic model before storing it.

## 3. Provenance graph policy

Records are scoped by `scenario_id`, but scenario equality alone does not create a graph edge.

Permitted explicit matches:
- same non-empty `pr_id`;
- same non-empty `commit_sha`;
- same non-empty `build_id`;
- same non-empty `container_id`;
- exact shared evidence reference;
- SandboxVerdict `event_id` matching a source event ID;
- SandboxVerdict `alert_id` matching a source event or alert ID.

Every edge records the matching key(s), source/target record IDs and types, scenario, and shared evidence references. The edge relation is named `explicit_provenance_match`. Timestamp proximity is never used as a causal link.

Code and flow APIs now accept the shared provenance identifiers and copy them into their alert envelopes. A missing identifier remains missing; the correlator does not infer it.

## 4. SQLite CPU/mock store

`SQLiteSocStore` is the default store:
- records are keyed by the record ID and store canonical JSON plus SHA-256;
- replay of identical content is idempotent;
- reuse of a record ID with different content raises a conflict;
- correlated incidents and decisions are persisted separately;
- `:memory:` is the default; `SOC_DATABASE_PATH` can select a local file.

This supports CI and local development without Docker, Neo4j, Redpanda, or paid infrastructure. Neo4j can be introduced later as an optional graph adapter without changing the shared incident model.

## 5. Investigator, Challenger, Judge

### Investigator
Builds an evidence inventory and states whether code and flow alerts share explicit provenance. A sandbox result counts toward disposition only if its event_id or alert_id explicitly links it to a code/flow alert that participates in the cross-layer edge. Orphan or unrelated sandbox results are retained in the incident but cannot justify automatic escalation or dismissal.

### Challenger
Flags missing cross-layer links, absent verifier results, TIMEOUT/HARNESS_ERROR/INCONCLUSIVE, contradictory PASS_EXPLOIT and NO_EXPLOIT results, and high detector scores contradicted by NO_EXPLOIT.

### Judge policy

| Conditions | Disposition |
|---|---|
| Explicit code-to-flow edge, at least one PASS_EXPLOIT explicitly linked to an alert in that edge, all linked verification results determinate, no orphan verifier record, no NO_EXPLOIT contradiction, no challenger finding | `ESCALATE_BLOCK` |
| At least one explicitly linked verifier result, every linked result is NO_EXPLOIT, no orphan verifier record, and every present detector score is below 0.5 | `DISMISS_FP` |
| Missing verifier, missing edge, timeout, harness error, inconclusive, contradiction, high detector score, or other ambiguity | `NEEDS_HUMAN` |

The confidence field is a deterministic policy constant (0.95, 0.90, or 0.50), **not a calibrated probability**. It must not be interpreted as a measured model confidence. The thresholds are provisional policy settings and will be evaluated through ablations; they are not reported as research findings.

A positive sandbox verdict that is not explicitly linked to an alert participating in the code/flow provenance edge is insufficient for automatic escalation. Unlinked verifier records remain visible in evidence and force human review. A single NO_EXPLOIT verdict is not enough to dismiss high detector scores. Unknown and failed verification states never collapse to a benign verdict.

## 6. API

Run only on loopback for local development:

```powershell
python -m pip install -e ".[dev,service]"
uvicorn services.soc.main:app --host 127.0.0.1 --port 8004
```

Routes:
- `GET /healthz`
- `POST /api/v1/records`
- `POST /api/v1/incidents/correlate`
- `POST /api/v1/incidents/{incident_id}/triage`
- `GET /api/v1/incidents`
- `GET /api/v1/incidents/{incident_id}`
- `GET /api/v1/incidents/{incident_id}/sarif`

The SARIF route requires a completed triage decision. This API is not publicly exposed or authenticated for multi-tenant use; do not deploy it to a public endpoint without authentication, authorization, rate limiting, request-size controls, and hardened storage.

## 7. Optional LangGraph

Install the optional `soc` extra only in a free cloud notebook/runtime if graph execution itself needs to be demonstrated:

```bash
python -m pip install -e ".[dev,service,soc]"
```

The StateGraph contains three sequential nodes: Investigator → Challenger → Judge. It does not call a hosted LLM, use a token, or fetch external data. The optional test checks that LangGraph output matches the deterministic direct-function fallback. The normal CPU CI does not install LangGraph.

## 8. SARIF

The SARIF exporter produces version 2.1.0 with:
- code sink candidate results and source file locations;
- encrypted-flow results with transport and application protocol fields kept distinct;
- deterministic sandbox verdicts, transferred byte counts, invariant results, and evidence references;
- incident ID, scenario ID, correlation edge IDs, and final policy disposition in run properties.

The SARIF results reflect the evidence supplied to the API. They do not constitute proof that a scanner or verifier executed successfully unless the corresponding evidence record says so.

## 9. Planned research evaluation — not run

M5 evaluation should compare:
1. scenario/time-only grouping versus explicit-identifier provenance linking;
2. Investigator-only versus Investigator+Challenger+Judge;
3. triage without verification versus verification-gated disposition;
4. deterministic policy agents versus optional LangGraph orchestration using the same node functions.

Measure edge precision/recall against synthetic known ground-truth links, final disposition accuracy, false dismissal/escalation rates, unhandled/needs-human rate, evidence completeness, and triage latency. Use only labelled synthetic fixtures at first; no benchmark result is claimed yet.

## 10. Limitations and acceptance boundary

- No external LLM agent, model fine-tuning, Shuffle SOAR integration, or public dashboard is implemented here.
- LangGraph is optional and not installed by the default CPU workflow.
- SQLite is a single-process CPU/mock store; it is not presented as a distributed production graph database.
- Provenance depends on upstream producers populating correct PR/commit/build/container identifiers. Missing keys are not inferred.
- The deterministic Judge thresholds are provisional and confidence constants are uncalibrated.
- No analyst study, triage-quality experiment, false-positive reduction, or latency result has been measured.
- M5 remains in progress until CPU tests pass and the cross-layer pipeline is exercised end-to-end with recorded synthetic evidence. Research claims require later ablations.


## 11. Replay and verifier-link invariants

- The SQLite idempotency digest includes the record type and the original validated request payload. This makes a byte-for-byte semantic replay idempotent even when Pydantic fills an omitted timestamp default again on receipt.
- Reusing a record ID with modified content or a different record type is a conflict.
- A verifier record is considered decision evidence only when its event_id or alert_id explicitly matches a code/flow alert that participates in the cross-layer provenance edge.
- Orphan verifier records are still retained in the incident and SARIF evidence, but the Challenger flags them and the Judge routes the incident to NEEDS_HUMAN.
- A scenario-scoped verifier record, by itself, cannot prove or disprove the related code/flow alert chain.
