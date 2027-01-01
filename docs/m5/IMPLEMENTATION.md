# M5 Implementation — Explicit Provenance and Dialectical SOC

**Status:** deterministic CPU policy pipeline, SQLite store, API, SARIF export and synthetic mechanism tests are implemented. Independent M5 research evaluation, analyst utility and generalization remain unproven.  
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

Every edge records the matching key(s), source/target record IDs and types, scenario, and shared evidence references. The legacy `relation` remains `explicit_provenance_match` for compatibility. The additive `relation_type` field classifies the strongest explicit association as `source_lineage` (PR/commit), `execution_lineage` (build/container), `evidence_reference`, or `verifier_binding` (sandbox event/alert). A verifier binding takes precedence when a pair matches a verifier event/alert. This taxonomy does not change which pairs create edges; it distinguishes their evidentiary scope. Timestamp proximity is never used as a causal link.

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

## 9. Evaluation status and research boundary

M5 has CPU/API and optional LangGraph parity tests, and repository-owned synthetic mechanism coverage is recorded in `docs/research/M5_SYNTHETIC_ABLATION_STATUS_2027-01-01.md` and `docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md`. The M6 runner exercises provenance matching, dialectical triage and gated TTA on fixed synthetic fixtures. This is implementation/regression evidence only; it is not an independent M5 benchmark, analyst study, public-data result or real-world false-positive measurement.

The M4 Foundry/strace factorial experiment is documented separately in `docs/research/DETERMINISTIC_VERIFICATION_ABLATION_2026-12-24.md`. Its raw-evidence oracle reuses the underlying executions and therefore remains circular for independent accuracy claims.

A confirmatory M5 evaluation still requires independent, group-disjoint case labels, frozen test predictions and blinded review under the R2 protocol. Compare isolated detector, explicit provenance, provenance plus deterministic verification, and full Investigator/Challenger/Judge on identical cases. Keep orchestration parity separate from evidence of agent intelligence. Do not report accuracy, FPR reduction or analyst utility from the synthetic fixtures.

## 10. Limitations and acceptance boundary

- No external LLM agent, model fine-tuning, Shuffle SOAR integration, or public dashboard is implemented here.
- LangGraph is optional and not installed by the default CPU workflow.
- SQLite is a single-process CPU/mock store; it is not presented as a distributed production graph database.
- Provenance depends on upstream producers populating correct PR/commit/build/container identifiers. Missing keys are not inferred.
- The deterministic Judge thresholds are provisional and confidence constants are uncalibrated.
- No analyst study, triage-quality experiment, false-positive reduction, or latency result has been measured.
- M5 remains in progress until CPU tests pass and the cross-layer pipeline is exercised end-to-end with recorded synthetic evidence. Research claims require later ablations.
