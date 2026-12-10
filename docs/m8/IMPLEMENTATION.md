# M8 — Reproducible end-to-end SOC demonstration

**Status:** deterministic metadata-only demo and CI contract. This is an integration demonstration of the M5 SOC API, not execution of the M4 sandbox or trained detector pipeline.

## What is exercised

The runner is \`eval/run_soc_demo.py\`. It creates an in-memory SQLite store, then uses the actual FastAPI routes to ingest typed records, correlate incidents, run Investigator → Challenger → Judge triage, retrieve saved incident decisions, and export SARIF 2.1.0. It writes a summary and one SARIF file for each incident scenario.

The eight versioned scenarios cover:

| Scenario | Expected result |
|---|---|
| Benign control without alerts | \`NO_ALERT\` |
| Code-only candidate | \`NEEDS_HUMAN\` |
| Network-only candidate | \`NEEDS_HUMAN\` |
| Explicit code/flow provenance plus linked positive verifier | \`ESCALATE_BLOCK\` |
| Low scores plus explicitly linked \`NO_EXPLOIT\` | \`DISMISS_FP\` |
| Linked verifier timeout | \`NEEDS_HUMAN\` |
| Orphan positive verifier | \`NEEDS_HUMAN\` |
| Contradictory verifier outcomes | \`NEEDS_HUMAN\` |

## Reproduce

Requires the lightweight project/dev dependencies already used by CPU CI:

\`\`\`bash
python -m eval.run_soc_demo --output-dir artifacts/demo/m8
\`\`\`

Outputs:
- \`summary.json\`: expected and observed dispositions, per-scenario incident IDs, edge counts, and SARIF SHA-256 digests;
- \`<scenario-id>.sarif.json\`: SARIF 2.1.0 evidence export for each incident scenario.

The demo uses FastAPI's in-process test client and an in-memory SQLite database. It makes no external HTTP requests. CI runs it on an ephemeral GitHub-hosted CPU runner and uploads the artifacts for 14 days.

## Strict interpretation and safety boundary

All records, detector scores, network metadata, and verifier outcomes are synthetic fixtures. The runner does not execute a package, smart contract, exploit, shell command, or sandbox process; it does not capture or emit network traffic; it does not start Docker, Foundry, Redpanda, Neo4j, or a hosted service.

The \`PASS_EXPLOIT\` fixture demonstrates that the SOC policy honors an explicitly linked positive verifier record; it is **not** evidence that an exploit was executed or independently verified. Similarly, \`NO_EXPLOIT\`, timeout, and orphan outcomes are policy fixtures, not M4 runtime test outcomes.

Passing M8 proves the typed API/orchestration, stored-decision, and SARIF integration behaves as expected on these synthetic cases. It does not prove detector accuracy, cross-layer causal truth outside the explicit IDs, sandbox isolation, or production readiness. M4's Docker and Foundry fixed-fixture integration workflows are separate and have passed on ephemeral hosted runners; see [M4 integration results](../sandbox/M4_INTEGRATION_RESULTS.md). The local unauthenticated development dashboard and SOC API must remain loopback-only. The public Render instance is a separate, deliberately read-only synthetic demo with mutation routes blocked and ephemeral storage; see [the deployment runbook](../deployment/RENDER_RESEARCH_DEMO.md).


## 6. CI acceptance

Main-branch GitHub Actions run #94 (source SHA 64fcfca11b82f48944ed44b740ca6d8a7e2b6ad3) completed successfully on 2026-12-09:
- 168 passed, 8 optional dependency/integration tests skipped, 0 failures.
- M8 scenario runner: 8/8 expected dispositions; 0 mismatches.
- M8 SARIF artifacts uploaded successfully (14-day retention): [download from GitHub Actions run #94](https://github.com/Shrulex/chain2wire-soc/actions/runs/48310384436/artifacts/16287298249).
- Both Compose configuration checks passed without starting services.
- M6 deterministic ablations and Next.js dashboard production build passed.
