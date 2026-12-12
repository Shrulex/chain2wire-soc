# Changelog

All notable project changes are recorded here. Dates refer to merge or verification dates, not necessarily the first line of development.

## Unreleased

### Merged — bounded npm archive static-candidate input (PR #121)

- Added `POST /analyze/package/archive` to the local graph-analysis service, reading small gzip-tar input in memory without extracting archive members to disk or executing package code.
- Enforced compressed/expanded/member/regular-file/source-count/source-size limits, single-manifest identity validation, path and duplicate checks, non-regular/link exclusion, UTF-8 parsing and gzip CRC/ISIZE verification.
- Retains only root `package.json` and JavaScript/TypeScript source for the existing bounded analyzer. Candidate records remain source-free, unverified, unscored and alert-free; persistence remains explicit opt-in.
- Exact-head CI passed 544 tests, 11 skipped and 1 warning; Python and dashboard dependency audits passed. Post-merge main CI, both audits, Sigstore provenance and Redpanda relay runtime smoke passed on `72190e4`.
- The route is local-only and not deployed on Render. It is not a malware sandbox and the 10 MiB compressed limit is not suitable for the full 4.8 GB ASE candidate archive.

### Merged — bounded multi-file npm static-candidate analysis (PR #119)

- Added `POST /analyze/package` with manifest identity checks, normalized file paths and 50-file/1 MiB-per-file/4 MiB aggregate limits.
- Added npm lifecycle-hook context and reused the existing source sink candidate rules. Does not install dependencies, execute scripts, invoke a GNN, create alerts or make malware/vulnerability verdicts.
- Candidate output/persistence remains source-free metadata, `static_candidate_not_a_verdict`, unverified and unscored. Local-only; no Render graph-analysis service was added.


### Merged — private static-code candidate inventory (PR #116)

- Added a read-only dashboard inventory at `/code-candidates` behind a separate random UI bearer token and the independent server-side SOC read credential.
- Added server-side authorization with constant-time token comparison, disabled-by-default behavior, bounded pagination, private no-store responses and no browser storage of the operator token.
- Added a full-stack verifier path for disabled/public configuration and local CI configuration with fresh per-run credentials. Exact-head CPU/application CI, dashboard build/full-stack smoke, Python/dashboard dependency audits and CISA compatibility passed before merge. The merge-triggered main workflows are green. Render's environment-variable name inventory lists `SOC_CANDIDATES_UI_TOKEN` on the dashboard and `SOC_API_READ_TOKEN` on both the dashboard and API; values were not inspected. Authenticated public-browser use has not been independently verified. The SOC API remains read-only and hosted candidate writes are disabled.


### Merged — static code candidate evidence bridge (PR #114)

- Added a typed, source-snippet-free `CodeStaticCandidate` contract and opt-in publisher from the local code-graph API to the SOC API.
- Added dedicated candidate-write authorization, private candidate reads, bounded batch handling, atomic SQLite insertion, deterministic provenance-aware IDs, and idempotent retry/conflict semantics.
- Added exact-reference evidence-graph representation and explicit context-only handling in triage. Static candidates cannot carry an alert ID, claim verification/model scoring, or independently create a correlated incident.
- Added publisher, SOC API, persistence, graph and triage regression coverage, including a real loopback HTTP test driving the publisher into a Uvicorn-hosted SOC API and checking private SQLite read-back/idempotency.
- Pre-merge exact-head validation: 525 passed, 11 optional skips and 1 warning; Python/dashboard dependency audits, live Redpanda relay, telemetry input, CISA KEV, malicious-package compatibility and OpenSSF admission passed. Post-merge main workflow groups also passed.
- Hardened the graph API itself: remote POST calls fail closed unless `GRAPH_API_TOKEN` is configured; source routes have a 16 MiB streamed body cap, while other mutations default to 1 MiB, plus privacy-safe request logging and bounded per-process rate limiting.
- No source snippets are persisted by the publisher. The record contains source/evidence hashes and bounded provenance metadata; database encryption remains dependent on the SOC deployment's SQLCipher configuration.
- This path is local/opt-in. No graph-analysis service or candidate write credential is enabled on Render; the public demo remains read-only and empty.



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

### Added — complete verifier-binding coverage (PR #103)
- Require every code/flow detector alert in an incident to be explicitly referenced by deterministic verifier evidence before automatic `ESCALATE_BLOCK` or `DISMISS_FP` dispositions.
- Any unbound alert, incomplete/contradictory/inconclusive verifier set, orphan verdict or Challenger objection remains `NEEDS_HUMAN`.
- Updated M6/M8 synthetic regression fixtures and API tests to bind verifier results to explicit code-event and flow-alert identities; added partial-coverage escalation and dismissal tests.
- Exact PR-head CPU/application CI: 493 passed, 11 skipped; Python/dashboard dependency audits and live CISA compatibility passed. Post-merge CPU CI, live Redpanda relay, dependency audit and CISA compatibility passed.
- Both Render Free services deployed main commit `71cab95a820e9b47e4d245bc4eb204ba52bdf78b`. Post-start logs showed only platform boot banners; no external response-header probe was available. Explicit reference binding is not independent behavioral validation, and `ESCALATE_BLOCK` is not an executed blocking action.

### Security — dedicated verifier-result ingestion credential
- Kept `SandboxVerdict` submission behind both the general SOC write credential and a separate `SOC_VERIFIER_TOKEN` supplied with `X-Chain2Wire-Verifier-Token`.
- When the dedicated token is not configured, remote verifier-result writes fail closed; loopback/local test clients retain the developer workflow.
- The SOC relay does not receive or forward the verifier token, and the Render read-only demo remains unaffected.
- Added regression tests proving that a general SOC write token alone cannot submit verifier results and that remote submissions are rejected when the verifier token is absent.
- Token separation narrows privilege but is not a signed attestation or proof of runtime integrity.

### Security — dedicated sandbox-verdict credential (PR #106)
- Required both `SOC_API_TOKEN` and a separate `SOC_VERIFIER_TOKEN` header for sandbox-verdict ingestion.
- When the dedicated token is unset, remote verifier-result submissions fail closed; local loopback/test clients retain the development path.
- Kept the general ingestion relay free of the verifier credential. Added positive remote-authorized, wrong-token, general-token-only and missing-token regression coverage.
- Exact PR-head CPU/application, both dependency audits, live relay, CISA, malicious-package and OpenSSF dataset-admission checks passed.
- This is credential separation, not a signed attestation or proof of runtime integrity.

### CI maintenance — GitHub Actions major-version refresh (PR #107)
- Upgraded `actions/setup-node` to v7 in both the main CI and dependency-security audit workflows, completing the v7 refresh for Checkout, Setup Python and Upload Artifact from PR #105.
- Exact-head CPU/application CI and dependency audits passed.


### Security — bounded API request bodies (PR #110)
- Added a shared ASGI request-body guard to the SOC and ingestion APIs. It rejects over-limit declared Content-Length before parsing and counts the streamed body so chunked requests cannot evade the cap.
- Preserved the established limits: 1 MiB default mutations; SOC SBOM 2 MiB; telemetry import 10 MiB; Sigma YAML 16 KiB; GitHub webhook 1 MiB. The dashboard rule-toggle proxy is independently capped at 1 KiB.
- Added nine focused regressions for early rejection, exact-boundary acceptance, route overrides, chunked streams, malformed/duplicate/very long Content-Length values and trailing-slash path normalization.
- PR #110 exact head passed 504 CPU/application tests (11 skipped), the dashboard production build/full-stack smoke, Python/dashboard dependency audits, live Redpanda, CISA, public telemetry, malicious-package compatibility and pinned OpenSSF dataset admission.
- These controls do not provide a distributed rate limiter, aggregate concurrency cap, DDoS defence or response-size limit.

### Security — dashboard same-origin POST boundary (PR #112)
- Added a fail-closed Origin and Fetch Metadata check before body reads or proxying on telemetry import, SBOM analysis/optional OSV lookup, Sigma rule import, and Sigma rule enable/disable.
- Missing, opaque, mismatched or non-same-origin browser requests are rejected with HTTP 403. The hosted triage POST remains hard-disabled with HTTP 405.
- Added a Node regression script to the CPU/application CI and covered valid same-origin, absent/mismatched/opaque/malformed origin, and cross-site/same-site/unknown Fetch Metadata cases.
- PR #112 exact head passed 504 CPU/application tests (11 skipped), the origin regression script, Next.js production build/TypeScript/static generation, Python/dashboard dependency audits and CISA compatibility.
- This is CSRF defence-in-depth, not authentication or RBAC. The public Render dashboard remains read-only.


### Deployment verification — current Render Free release (12 December 2026)
- API and dashboard are both live on main bb12b3b6a5dbfa2f6dfe6c6f7a754d6d0515150d.
- GitHub-hosted Render verification run 48944821034 passed 22/22 checks with the dedicated smoke workflow migrated to Actions v7.
- The checks include empty/read-only API and dashboard state, 405 on four backend mutation attempts, and 403 on four dashboard POST proxy CSRF attempts plus one mismatched-Origin attempt. No valid mutation was sent.
- Artifact 16604342207 retained to 2027-01-11; report SHA-256 07b940e7d562dab386a5cfdbd3c37b697734b1f09c913d8bd42ff0a75d7a80cb.
