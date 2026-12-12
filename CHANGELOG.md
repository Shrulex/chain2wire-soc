# Changelog

All notable project changes are recorded here. Dates refer to merge or verification dates, not necessarily the first line of development.

## Unreleased

### Added
- Added a typed, versioned Sigma rule-match evidence event with exact parent telemetry event ID, rule version and content SHA-256.
- Added a durable outbox route for derived Sigma records to the dedicated Redpanda topic `security.sigma.matches`.
- Added least-privilege broker ACLs for ingestion, relay and runtime-test identities on the new topic.
- Added SOC relay validation, SOC read API and a separate dashboard view for Sigma records received downstream.
- Added exact source-event correlation and evidence-graph reference for a Sigma match; scenario/time proximity cannot create this edge.
- Added a SARIF context-only note for Sigma matches.
- Added a Redpanda runtime test for Sigma-topic transport, relay persistence, exact source-event linkage and human-review disposition.

### Security and correctness
- Sigma match records are derived only from stored, schema-validated normalized telemetry and an enabled, versioned rule. The public raw ingest event union rejects client-submitted `sigma_rule_match` records.
- A Sigma-only case must remain `NEEDS_HUMAN`; Sigma does not independently establish maliciousness and cannot auto-block or auto-dismiss.
- The single-event ingestion response recalculates delivery status after attempting to publish the derived Sigma event. Failed publishes remain in the durable outbox and are not reported as delivered.

### Evidence boundary
- The runtime Sigma message is a controlled transport/policy fixture, not malicious ground truth or a benchmark sample.
- This change does not wire the separate code-graph, encrypted-flow or deterministic sandbox subsystems into a unified detector orchestrator and does not add ML performance evidence.
- Exact PR #98 head passed CPU/application CI, dashboard production build/full-stack HTTP smoke, dependency audit, live Redpanda mTLS/ACL runtime and public telemetry/CISA KEV/malicious-package/OpenSSF compatibility and admission workflows.

### Added — privacy-safe request correlation
- Added server-generated 32-character hexadecimal request IDs to SOC and ingestion API responses and structured route-template access logs that exclude raw paths, query values, headers, cookies, client IPs, bodies, tokens and exception messages.
- Added generic exception responses and explicit truncated-stream logging; disabled raw Uvicorn access logging across Render, Compose, Docker, CI and documented local launch paths.
- Added Next.js proxy propagation for validated backend request IDs while discarding browser-supplied IDs. Logs are operational telemetry only, not a durable/tamper-evident audit trail.

### Added — in-process request-log privacy guard (PR #101)
- Disabled the `uvicorn.access` logger when `SafeRequestLoggingMiddleware` is constructed, protecting existing Render services whose dashboard-level start command does not automatically track `render.yaml`.
- Added a regression test for the middleware-construction guard. PR #101 exact-head CPU/application and dependency audits passed; post-merge main CI and live Redpanda runtime also passed.
- Both Free Render services deployed main commit `813c6d699e699f16ce2d0d6e54347ddae35149cf`. A fresh external response-header probe remains unverified from the current execution environment.
