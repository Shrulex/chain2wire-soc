# Chain2Wire-SOC engineering and research evidence ledger

Snapshot: 2026-12-12  
Repository: Shrulex/chain2wire-soc  
Main commit at reconciliation: a969b573a9296d93db8ff079cdc7a87ca84d7b5b

This ledger separates implemented behavior, verified runtime behavior, synthetic experiment outputs, and unresolved research hypotheses. A passing CI job is evidence only for the paths and inputs that job exercised. It is not automatically evidence of operational detection performance.


## Verified engineering claims

| ID | Claim | Evidence | Supported interpretation | Explicitly not proved |
|---|---|---|---|---|
| ENG-01 | OpenSSF malicious-package records can be admitted from a pinned upstream snapshot and checked against version-pinned SBOM components. | PR #83 merged as ab5ddcac; PR #84 merged as 1d57be83; source commit b7738a9544e02a354cbd39309daf27e27903f38c; real admission and artifact-to-SOC-API check passed. | Hash-verified exact ecosystem/name/version local analyst context is implemented. | Independent ground truth, benign negatives, public registry origin, package-code safety or ML metrics. |
| ENG-02 | Redpanda Kafka listeners authenticate clients and apply service-specific topic/group ACLs in the local lab. | PR #85 merged as 71b47fdb; live Redpanda mTLS/ACL relay workflow passed. | Separate short-lived local identities and ACL policy work for the tested single-node topology. | Enterprise PKI, revocation/rotation automation, multi-broker availability or independently authenticated Admin API. |
| ENG-03 | SOC record-ID duplicate/conflict semantics are atomic across independent same-host SQLite connections. | PR #86 merged as c61b8c88; 12-connection tests cover identical/conflicting writes in ingestion and SOC stores. | SQLite write reservation prevents the tested SELECT/INSERT race. | Multi-host distributed writes, throughput SLA, database replication or HA. |
| ENG-04 | Sigma matches preserve rule-authored ATT&CK tactic/technique references through the API and dashboard. | PR #87 merged as 25be0241; evaluator/API/dashboard tests and public Sigma compatibility smoke passed. | Strict rule-tag parsing and source labeling are implemented. | Event-inferred technique classification or proof an adversary performed the mapped technique. |
| ENG-05 | SOC reads and writes have separated token paths, with bounded mutation rate limiting. | PR #89 merged as d992e711; PR checks 48850864988, 48850865044, 48850865252, 48850865898 and 48850865526 succeeded; docs/security/API_ACCESS_AND_RATE_LIMITS.md describes defaults and limitations. | Separate read/write tokens and per-process IP token bucket are available. | Distributed quotas, RBAC, WAF, DDoS protection, token rotation or secret management. |
| ENG-06 | A relay message is not committed while the SOC API is unavailable; after the API restarts the message is persisted once before the source offset advances. | PR #90 merged as e35049d2; live run 48850803133 reported offset 2 before outage, 2 during outage, 3 after recovery; exact retry log for pr.events[0] offset 2; one SOC row; zero incidents. | One controlled single-node API outage/recovery sequence works on the ephemeral runner. | Broker outage recovery, multi-replica failover, disk/host loss or production availability SLA. |
| ENG-07 | The ingestion event/outbox database can be backed up and restored using an encrypted online snapshot. | PR #92 merged as acaa820c; full CI run 48851453207 reported 468 passed, 11 skipped, one warning. | SQLCipher/plaintext backup, integrity checks, no-clobber publication and restore-to-path are tested. | Scheduled backup, off-site replication, retention, alerting, managed key custody or host disaster recovery. |
| ENG-08 | Source-build provenance can be generated and prepared for optional Sigstore keyless signing. | PR #80/#82 merged; current-main workflow run 48851796285 completed its private preparation artifact successfully; public Rekor signing was skipped because the opt-in input remained false. | A private source-provenance artifact can be generated; public publication is explicitly opt-in. | SLSA Build L3, independent builder isolation, immutable release image, signed deployment or source safety. |
| ENG-09 | The M4 harness can run the current fixed synthetic package and Solidity fixtures and produce corroborated evidence. | Docker/strace: 20 tests, workflow 48554421499. Foundry: 10 tests, workflow 48554343795. Report: docs/sandbox/M4_INTEGRATION_RESULTS.md. | The named fixtures exercised expected typed outcomes, including an independent sinkhole byte record. | Arbitrary hostile-code isolation, kernel escape resistance, full syscall visibility, general exploit coverage or real-world detection. |

## Verified synthetic experiment results

M6-E1/E2/E3 results are in docs/research/results/M6_SYNTHETIC_ABLATIONS_SEED42.md. They are deterministic, repository-owned, oracle-labeled synthetic mechanism tests with 16 scenarios. They test selected policy branches and reproducibility; they are not public-data evaluation or production SOC performance.

No operational integration result above changes the synthetic metrics, and none should be pooled into a detection-performance table.

## Dataset admission and research gates

| Candidate / source | Current state | Allowed use | Gate still open |
|---|---|---|---|
| OpenSSF Malicious Packages | Pinned, admitted and locally integrated. | Positive-only SBOM analyst context. | Independent label audit and a benign sample would be needed before classifier use; not selected for M7. |
| Datadog malicious package manifests | Pinned and integrated as local context. | npm/PyPI analyst context. | Positive-only/selection bias and lack of a representative benign comparison prevent performance evaluation. |
| SmartBugs Curated | Importer and weak-label mapping tests exist; corpus not fully imported for a benchmark. | Weakly supervised vulnerable-line localization. | Full source-license audit, annotation audit, source hash grouping and group-disjoint evaluation. |
| CGT eThor reentrancy/SWC-107 | Rejected for primary training after upstream paper reported 166 problematic/incorrect classifications. | Label-noise review only. | Any corrected labels require independent adjudication and immutable audit. |
| CESNET-QUIC22 | Not acquired. Dataset rights/License field unresolved. | Potential payload-free service-distribution/drift observations only after rights clearance. | Rights review and paired separately labeled attack corpus. |
| ReentrancyStudy-Data / DSN 2026 reentrancy benchmark / SCRUBD | Candidate audits only; not admitted. | Further read-only label/source/license review. | Per-file rights, label semantics, duplicate grouping and feasible sampling. |

M7 status: no approved public smart-contract graph benchmark, no approved encrypted-flow attack dataset, no trained public checkpoint and no public ML performance result.

## Security and operational boundaries

- Local full-lab broker: ephemeral self-signed mTLS credentials and ACLs; Admin API is loopback-bound/protected-mode but not an independently authenticated production Admin API.
- Public Render deployment: read-only research demo with ephemeral storage. Do not import real telemetry, real evidence or secrets.
- Sandbox worker: fixed project-owned fixtures with process/resource/network restrictions; not a VM-grade arbitrary-malware execution boundary.
- SQLite: local embedded evidence store with same-host concurrency correctness; not distributed multi-writer infrastructure.
- Backups: manual local encrypted backup/restore paths for SOC and ingestion stores; off-site copy, retention schedule, alerting and key custody are operator responsibilities.
- No paid service, hosted broker, paid compute, hardware purchase or new billing requirement is introduced by the entries above.

## Main validation after PR #92

Main commit acaa820cdd399b3de76a43b3e394d778663408af completed these post-merge workflows on 2026-12-11:
- Full application CI: 48851796192 — success.
- Dependency audit: 48851796274 — success.
- Live Redpanda relay runtime: 48851796293 — success.
- Public telemetry compatibility: 48851796384 — success.
- CISA KEV compatibility: 48851796491 — success.
- Sigstore provenance preparation: 48851796285 — success; signing job skipped because public Rekor publication was not explicitly enabled.

The public signing skip is intentional and does not indicate a failed provenance-preparation job.

## Current main addendum — 12 December 2026

### New verified engineering evidence

| ID | Claim | Evidence | Supported interpretation | Explicitly not proved |
|---|---|---|---|---|
| ENG-10 | Validated Sigma match events can traverse a distinct durable-outbox and mTLS/ACL Redpanda topic into SOC evidence. | PR #98 merged as `26f6e8bb73778bf9702c7a080979b472e5860b7d`; exact PR-head CPU/application, dashboard build/full-stack, dependency audit, live relay and public compatibility checks passed. | The tested Windows/Sigma input path persists and forwards typed derived evidence, preserves a rule digest and exact parent-event ID, and exposes the downstream record in SOC API/dashboard. | Independent maliciousness labels, rule detection accuracy, complete orchestration of other detectors, causal certainty beyond the explicit source-event edge. |
| ENG-11 | SOC and ingestion APIs create server-generated request IDs and structured redacted access records; Next.js proxies do not trust caller-supplied IDs. | PR #99 merged as `22b764992b2e544900cbf6fce081b2d70f33b146`; eight exact-head workflow groups passed, including OpenSSF admission. | The middleware implementation, proxy propagation and read-only verifier contract passed the named CI/runtime checks. | Durable/tamper-evident audit retention, external SIEM export, live response-header test from this execution environment, or identity/authentication beyond the separate API tokens. |
| ENG-12 | The request-logging middleware disables Uvicorn's raw access logger in-process, covering Render's pre-existing dashboard-level command override. | PR #101 merged as `813c6d699e699f16ce2d0d6e54347ddae35149cf`; exact PR-head CPU/application and Python/dashboard dependency audits passed; post-merge main CI and live relay runtime passed. Render recorded both API/dashboard deploys as live on this commit. | Redaction guard is deployed with the service code and is not solely dependent on the start command in `render.yaml`. | A successful externally invoked HTTP response-header test in this session; request logs are empty after the latest release in the queried window. |

### Current validation on main commit 813c6d6

- CPU/application CI: workflow 48936053440 — success.
- Live Redpanda relay runtime: workflow 48936053416 — success.
- Python and dashboard dependency audit: workflow 48936053388 — success.
- Sigstore source-provenance preparation: workflow 48936053434 — success; public Rekor/signing step skipped because the opt-in was not enabled.
- Render API deployment: `dep-dcedltvb9u1s73cgf84g` — live.
- Render dashboard deployment: `dep-dcedltvb9u1s73cgf88g` — live.
- Both services remain on Render Free, one instance, Singapore. The deployment does not make ephemeral `/tmp` SQLite durable or suitable for customer evidence.

### Research state remains gated

Four further corpus candidates were screened on the isolated research branch: DARPA OpTC, LANL Unified Host-and-Network, MalwareBench, and Mendeley NPM V2. None was admitted. OpTC is too large for an unbounded laptop/CI acquisition and needs exact event-level ground-truth mapping; LANL is unlabelled and has no known attacks; MalwareBench's “neutral” means no malware was discovered and full access is request-gated; Mendeley V2 needs source-level rights, identity and label provenance checks. No new files were acquired, no packages executed and no public-data model trained.

M7 remains blocked on a permitted and independently label-audited benchmark with group-safe splits. Positive-only OpenSSF/Datadog intelligence remains SBOM analyst context only. No ML performance, field false-positive or detection-accuracy claim is supported.

| ENG-13 | Automatic SOC disposition is gated on explicit verifier-reference coverage for every code/flow detector alert. | PR #103 merged as `71cab95a820e9b47e4d245bc4eb204ba52bdf78b`; 493 tests passed and 11 optional/integration cases skipped on exact head; dependency audits and CISA compatibility passed; post-merge main CPU CI and Redpanda runtime passed. | The decision policy abstains when one or more incident detector alerts are not explicitly bound to a deterministic verifier result. Conflicting, inconclusive or orphan verifier outcomes also remain human-reviewed. | Independent behavioural validation of every alert, causal certainty, cryptographic evidence authenticity, actual blocking/quarantine action, or field detection precision/recall/FPR. |

### Current code main — 12 December 2026

- Code commit: `71cab95a820e9b47e4d245bc4eb204ba52bdf78b`.
- CPU/application, live Redpanda relay, Python/dashboard dependency, and CISA compatibility workflows passed after merge. Sigstore provenance preparation passed and public signing was skipped by opt-in policy.
- Both Render Free services deployed `71cab95`; their deployment status is live. They still use one Free instance in Singapore.
- Post-start API app logs showed only platform boot banners and no request-log lines in the queried window. The request-log stream was empty; no external response-header probe was available. Treat middleware and deployment as verified, but not as a complete external HTTP test.
- The new verifier-binding rule is explicit reference completeness, not independent validation that each detector alert is correct. A single verifier result bound to a code-event ID and a flow-alert ID creates two identity references to the same result, not two independent tests.
- `ESCALATE_BLOCK` is an adjudication label only; the current code does not execute a firewall or quarantine action.

| ENG-14 | Sandbox-verdict ingestion is privileged separately from general SOC telemetry writes. | PR #106 exact head merged in commit `8a4a412f52ceda365822f110b1c2f50dae53b8d4`; CPU/application, both dependency audits, live Redpanda, CISA, malicious-package and OpenSSF admission checks passed. | A client with only `SOC_API_TOKEN` cannot submit `sandbox_verdict`; configured `SOC_VERIFIER_TOKEN` is required, otherwise remote writes fail closed. | Signed verifier attestation, producer identity beyond shared-secret possession, trusted isolation, or proof the verdict is correct. |
| ENG-15 | All primary GitHub Action workflows use the v7 major versions for Checkout, Setup Python, Upload Artifact and Setup Node. | PR #105 and PR #107 merged; PR #107 exact-head CPU/application and dependency audits passed. | Updated action references were exercised by current CPU/application and dependency workflows. | Absence of all upstream action risk, reproducibility of third-party hosted actions, or changes to application runtime behaviour. |

### Main after PR #106 and PR #107

- Current code main: `701ec4faf6b55dd50aa0cd3cd125cba0466320a5`.
- PR #106's verifier-token split was validated by exact-head CI, dependency, relay, CISA, malicious-package and OpenSSF admission workflows.
- PR #107 updated Setup Node in both primary CI and dependency-security audit workflows; exact-head CPU CI and dependency audits passed.
- No Render secret was added. The hosted dashboard remains read-only and does not accept verifier writes.
- Credential separation reduces the authority of the ordinary SOC write token, but the dedicated verifier token is still a shared secret. It is not an attestation or hardware-backed identity.
- No trained model or new benchmark result is implied by these engineering checks.


## Current main addendum — PRs #108 and #109 (12 December 2026)

**Main commit:** `3043135f8e8d4dff65b5e88388580ee44ed892ad`.

- PR #108 reconciled the verifier-credential and GitHub Actions v7 documentation. It did not change runtime code.
- PR #109 pinned the dashboard patch updates to Next.js `16.5.1`, React `19.3.1` and React DOM `19.3.1`. Its exact-head CPU/application run included the dashboard production build and local read-only API/dashboard HTTP smoke; Python and dashboard dependency audits passed.
- Post-merge exact-main workflows: CPU/application CI `48941910864` — success; dependency security audit `48941910826` — success; live Redpanda relay runtime `48941910978` — success; Sigstore provenance preparation `48941910872` — success. Public Rekor signing remains opt-in and is not claimed as published.
- Render API deployment `dep-dceeklclaeos738pu44g` and dashboard deployment `dep-dceekldf07gc73cvua00` both report `live` for commit `3043135f8e8d4dff65b5e88388580ee44ed892ad`. Both are configured as one-instance Free services in Singapore. An externally initiated HTTP response/header probe could not be completed from this execution environment; the recorded deployment status is not a substitute for that check.
- The consolidated patch update superseded older Next.js/React Dependabot PRs #56, #61 and #59, which were closed. Major-version updates remain open and unmerged for separate compatibility review.
- These merges change neither the dataset admission result nor the scientific status: no balanced independently label-audited benchmark is admitted; no public dataset model is trained; no real-world detection precision/recall/FPR is claimed.

**Current scope boundary:** the public Render demo remains empty/read-only and ephemeral; no durable hosted evidence store, VM-grade hostile-code sandbox, unified live detector orchestrator, automatic containment action, or external live request/response verification is added by PRs #108/#109.


## Current main addendum — PR #110 and PR #112 (12 December 2026)

Current main commit: bb12b3b6a5dbfa2f6dfe6c6f7a754d6d0515150d.

### PR #110 — request-body limits

- Shared RequestBodyLimitMiddleware bounds streamed ASGI request bodies on POST/PUT/PATCH/DELETE and rejects declared oversized Content-Length early. Duplicate/malformed lengths return 400; over-limit bodies return 413. The logger remains outermost so the API's early responses retain server-generated request IDs.
- Limits: default SOC/ingestion write body 1 MiB; SOC SBOM 2 MiB; ingestion telemetry 10 MiB; Sigma YAML 16 KiB; GitHub webhook 1 MiB; dashboard rule toggle 1 KiB.
- Nine focused middleware regressions passed on the exact PR head. Exact PR-head CPU/application suite: 504 passed, 11 skipped; dashboard production build and local full-stack HTTP smoke passed. Python/dashboard dependency audits, live Redpanda relay, public telemetry, CISA compatibility, malicious-package compatibility, and the pinned OpenSSF corpus admission workflow all passed.
- This is a request parsing/storage bound. It does not cap response size, total concurrent memory, request duration, aggregate traffic or cross-replica rate. It is not a distributed WAF or DDoS defence.

### PR #112 — dashboard same-origin POST boundary

- isSameOriginMutation requires a parseable Origin exactly matching the incoming request URL's scheme/host/port. If Sec-Fetch-Site is present, only same-origin is accepted. It is applied before body reads/proxying for /api/ingest, /api/sbom/analyze, /api/rules, and /api/rules/{ruleId}/enabled.
- Missing, opaque/null, malformed and mismatched Origin values, and cross-site/same-site/unknown Fetch Metadata are rejected with 403. The hosted triage mutation endpoint remains a hard-coded 405 and does not proxy.
- The regression script ran in CI before the Next.js build and passed. Exact PR-head CPU/application CI reported 504 passed, 11 skipped; dashboard production build, TypeScript checking and static generation passed. Python and dashboard dependency audits and CISA compatibility passed.
- This is browser CSRF defence-in-depth, not authentication/RBAC. Backend bearer token validation remains the authorization boundary. The Render dashboard remains read-only and no writable ingest service is deployed.

### Exact post-merge checks for main bb12b3b

- CPU/application CI [48944297649](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944297649) — success.
- Python and dashboard dependency audit [48944297635](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944297635) — success.
- Live Redpanda relay runtime [48944297656](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944297656) — success.
- CISA KEV compatibility [48944297762](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944297762) — success.
- Sigstore source-provenance preparation [48944297772](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944297772) — success; optional public signing was skipped, not published.

### Deployment and research boundaries at this snapshot

- Render API deploy dep-dcef16p5efls738otgng and dashboard deploy dep-dcef16p5efls738otgrg are both live for main bb12b3b, one-instance Free services in Singapore. GitHub-hosted live read-only smoke run 48944821034 (Actions v7) passed 22 public checks, including four API mutation probes returning 405 and five dashboard CSRF probes returning 403; no valid mutation was sent.
- The research-only draft PR #100 remains isolated and is synchronized with main by a two-parent merge commit. It does not add any runtime code to production.
- No balanced independently label-audited benchmark is admitted, no public-data model is trained, and no real-world detection precision/recall/FPR is claimed.
- Render SQLite remains ephemeral; M4 remains fixed-fixture verification rather than arbitrary hostile-code isolation; the unified live detector orchestrator, distributed throttling, tamper-evident audit retention and automatic containment are not provided.


### Hosted Render verification after PR #112

- Both services deployed main commit bb12b3b6a5dbfa2f6dfe6c6f7a754d6d0515150d: API deploy dep-dcef16p5efls738otgng; dashboard deploy dep-dcef16p5efls738otgrg. Both are live, Free and one-instance in Singapore.
- GitHub-hosted workflow run 48944727215 completed successfully with 22 public checks. The report JSON SHA-256 is d47f3acf50fbb252d9aae149e43de4fb80b77a9025785e6f79a3813f11d55235.
- Four API mutation probes were rejected with HTTP 405. Four dashboard telemetry/SBOM/Sigma POST proxy probes and one mismatched-Origin probe were rejected with HTTP 403. No valid mutation, upload or real telemetry was sent.
- Artifact 16604212871 (840-byte ZIP), retained to 2027-01-11; ZIP digest 95bcfc20e66cdc533c3cb68c5a4c6fe652b459b75a41fd4228815a5bdc9dce57.
- The v7 refresh for the isolated verification workflow was subsequently pushed; that follow-up hosted run is tracked separately and does not invalidate the successful pre-refresh 22-check result.


### Final public verification after migrating the smoke workflow to Actions v7

- Run [48944821034](https://github.com/Shrulex/chain2wire-soc/actions/runs/48944821034) completed successfully on 12 December 2026 with 22/22 checks. The workflow used checkout@v7, setup-python@v7 and upload-artifact@v7.
- The deployed API and dashboard remained on main bb12b3b. Four backend mutation probes returned 405; four dashboard POST proxies plus a mismatched-Origin probe returned 403. All empty/read-only checks and rendered page checks passed. No valid write was attempted.
- Report SHA-256: 07b940e7d562dab386a5cfdbd3c37b697734b1f09c913d8bd42ff0a75d7a80cb. Artifact 16604342207, 839 bytes, retained to 2027-01-11; ZIP SHA-256 223167c038d107160eeb8fd4f620c231d4a4197f7b0033fd190b8ebfc2498930.


## PR #114 — static candidate evidence bridge (12 December 2026)

- **Merged main:** `3bf432f35f7ec20ff9e87af7e1879c1b6263cdac`.
- **Pre-merge exact-head CI:** 525 passed, 11 skipped, 1 warning; Python and dashboard dependency audits passed; live Redpanda relay passed; public telemetry, CISA KEV and malicious-package compatibility checks passed; OpenSSF admission passed.
- **OpenSSF run:** 243,043 upstream reports examined; 36,452 admitted; 77,857 exact package-version positive observations; 36,451 packages; 362 withdrawn reports excluded. Curated records SHA-256: `192ce6509f18611a34c5c8b9b7453ed91cc22f181be559a64e9847bbd2088916`. This is positive-only SOC/SBOM context, not ground truth for model evaluation.
- **Bridge test:** `tests/test_graph_soc_http_integration.py` runs the actual graph publisher over loopback TCP into a Uvicorn SOC API and verifies persisted SQLite records, exact retry deduplication, distinct build identity, private readback and absence of raw source snippets.
- **Security contract:** separate `SOC_CANDIDATE_WRITE_TOKEN` and `GRAPH_API_TOKEN`; graph analysis loopback-only by default; bounded batches and request bodies; source/evidence hashes only; private candidate reads; candidate records are `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`, with no `alert_id`.
- **Post-merge status:** on main commit `3bf432f`, CPU/application CI, dependency audits, live relay, public telemetry, CISA KEV, malicious-package feed and Sigstore provenance preparation passed; post-merge OpenSSF admission was still running when this ledger entry was written. Render deploy records were still on the previous `e5a0c72` commit at this check; do not imply the new route is hosted.
- **Limitations:** graph service remains local only, source snippets are not persisted, the Render demo remains read-only and ephemeral, no public graph service or candidate ingestion is enabled, and no detection/model-performance claim follows from this work.


## PR #116 — private static candidate inventory (12 December 2026)

- **Merged main:** `c9c5020e9806806ca6068c29b1f41a865d34b03b`.
- **Exact-head validation:** 525 CPU/application tests passed, 11 skipped; dashboard production build and full-stack smoke passed for both authorized local access and disabled/no-operator-token mode; Python/dashboard dependency audits and CISA compatibility passed. The post-merge main workflow groups completed successfully.
- **Access model:** independent `SOC_CANDIDATES_UI_TOKEN` and `SOC_API_READ_TOKEN`; UI token held in React page memory only, SOC read token server-side. Missing either setting returns 503; unauthorized requests return 401; limit is 1–200; response is private/no-store.
- **Data safeguards:** browser validates candidate record type, explicit context-only status, `verified=false`, `model_scored=false`, absence of alert IDs and raw source/snippet/evidence fields. This is read-only operator visibility, not a detector result.
- **Render:** both existing Free service deploy records report live on `c9c5020`; neither candidate access credential was added to Render, so the public candidate API remains disabled. Direct external HTTP response testing was not available; deployment-record verification only.
- **No billing/service changes:** no additional Render service, resource, plan, payment method or billing setting was introduced.


## Deployment and private candidate-view reconciliation — 12 December 2026

The current production main snapshot is `1f19f90ea674662042e65a60a1fd41975b6e60a5`. The GitHub push-triggered application CI, dependency audit, live relay runtime smoke, public telemetry compatibility and CISA KEV compatibility workflows on the preceding main commit `9a5d14a729dcbf1295074587288e65164c8272e4` all completed successfully; the newer commit changes documentation only.

Render reports the existing API service (`srv-dcd9udbl550s73cnj040`) and dashboard (`srv-dcd9ut3l550s73cnl4mg`) deployed from `9a5d14a` as live on their existing one-instance Free plans in Singapore. The environment-variable name inventory lists `SOC_API_READ_TOKEN` on the API and dashboard and `SOC_CANDIDATES_UI_TOKEN` on the dashboard. Values were not inspected. This is configuration evidence, not authenticated public-browser verification.

The private `/code-candidates` page is an operator read surface. The API remains `SOC_READ_ONLY=true`; no `SOC_CANDIDATE_WRITE_TOKEN` is configured, the graph-analysis publisher is not deployed on Render, and hosted candidate writes remain disabled. The hosted inventory can be empty. The dashboard has no `INGEST_API_BASE_URL` or `INGEST_API_TOKEN`; telemetry file ingestion remains local-only. These deployment facts do not establish detector accuracy, live telemetry monitoring, or data persistence.

No additional Render service, database, queue, paid resource, payment method or billing change was made. Public HTTP connectivity and authenticated candidate-page use were not verified from the current execution environment.


## Package-level parser extension — 12 December 2026

Draft PR #118 (`db9b712c970c7a2e610d396cc1a69fe5a509e5c7`) adds a bounded `POST /analyze/package` path to the local Tree-sitter graph API. It requires one root package manifest whose declared name/version match request metadata; accepts up to 50 JS/TS/manifest files, 1 MiB per file and 4 MiB aggregate source; and caps candidate publication at 100 records. The implementation parses source/manifest text only and never invokes npm, installs dependencies or executes scripts. Lifecycle-hook declarations become explicit context candidates, not maliciousness verdicts. Candidate persistence remains opt-in and source-free/hash-only, and records remain unverified/unscored with no alert creation.

PR #118 is draft and exact-head CI was observed queued/in progress at this evidence snapshot; no pass/fail outcome is claimed until completed. The local route is not deployed on Render. Hosted SOC writes remain disabled.

The ASE 2026 NPM benchmark and a public replication were screened as a promising package-data basis. Paper-reported final labels (6,420 malicious versions across 4,286 packages) differ from the replication archive README counts (6,546 tarballs; 7,132 benign names). Licence, archive lineage and count discrepancies remain unresolved; no data was downloaded, no labels were admitted and no Chain2Wire performance is reported.


## Package-level npm static candidate API — PR #119

PR #119 merged as `a808cd4ae1d5760bb65c89c426d6e555af383361`. It adds `POST /analyze/package` to the local graph-analysis API. The route requires one root `package.json` whose name/version match caller metadata, accepts up to 50 JS/TS/manifest files (1 MiB each, 4 MiB aggregate), rejects traversal/unsupported paths, and caps candidate publication to 100 records. It parses files as text only, extracts lifecycle-hook declarations plus the existing static sink rules, and does not install dependencies or execute code. Output/persisted records remain source-free `code_static_candidate` context with `static_candidate_not_a_verdict`, `verified=false`, `model_scored=false`; it cannot create detector alerts and does not invoke a trained model.

The exact PR head passed **533 tests, 11 skipped, 1 warning** and both Python/dashboard dependency audits. Skipped checks are optional PyTorch/LangGraph and Foundry/Docker-dependent tests. The post-merge main workflows on `a808cd4` also passed: application CI, dependency security audit, live Redpanda relay runtime smoke and Sigstore source provenance. PR #120 later merged documentation-only changes as `aec2358`; its PR-head CI, dependency audit and CISA KEV feed compatibility passed. These results establish the tested engineering paths only, not package-detection accuracy.

The local graph-analysis service is not hosted on Render. Render's SOC API remains read-only without a candidate-writer credential; hosted package candidate ingestion is not enabled. The private dashboard page remains an operator read surface, and its inventory may be empty. No hosted npm scanner claim is supported.



## DIVE data review — 12 December 2026

The DIVE multi-label smart-contract dataset was screened from its 2026 Scientific Data descriptor and DOI. The paper reports 22,330 verified Ethereum contracts from 2016–2024, eight DASP-aligned multi-label categories, 221 pre-deployment and 176 post-deployment features, six analysis tools with Power-based voting and post-hoc validation, and a CC BY 4.0 dataset license (separate framework code CC BY-NC 4.0). The paper explicitly notes the labels are not manually audited at scale and reports no formal precision/recall estimate. It reports 3,455/22,330 (15.47%) contracts sharing normalized opcode skeletons, with a largest repeated family of 241. These facts make group-disjoint splits mandatory. Zenodo record API metadata was verified by run `49001244338`: record-level `cc-by-4.0`, five files and 1,157,339,921 total bytes. The bounded schema preflight run `49002085450` downloaded only `DIVE_Preprocessed_Data.zip` (16,330,057 bytes) and `DIVE_Labels.zip` (253,939 bytes) into runner memory, verified publisher MD5 values, computed SHA-256 values (`2b8891c25d79f2a6b92a8cc458637302e2936f7534bc130524672dca91720df8` and `fba327761d8aec2b75c19acf97211f85a83e48fa900304ca942a8a7ed863baaf` respectively), validated ZIP CRC, and emitted only aggregate schema report artifact `16628214304` (3,443 bytes). The raw source (546,748,517 bytes) and EDA/profiling (593,961,997 bytes) archives were not downloaded. The consensus CSV has 22,330 rows/unique IDs across 9 columns; the tool-level output CSV has 26,071 rows, 22,330 unique IDs, 3,741 duplicate-ID rows and 49 columns. The two nested feature tables each have 22,330 rows/unique IDs with 177 and 222 columns. The eight consensus-label positive counts are Access Control 16,723; Arithmetic 9,542; Bad Randomness 634; DoS 3,781; Front Running 606; Reentrancy 11,400; Time manipulation 6,322; Unchecked Return Values 5,911. These are tool-derived targets, not verified vulnerability incidence. Main run `49002597741` (commit `2ebe85a`) completed PR #133's SHA-256 identifier-set comparison: consensus labels (table 2) exactly match both feature tables (tables 3 and 4), 22,330 shared identifiers each, 100% coverage, Jaccard 1.0, equality true. Identifiers and digests are not persisted. The repeated-ID analyzer table remains 26,071 rows/22,330 unique IDs. No contract IDs/rows, source code or feature matrices were retained; no training/metrics. Dataset licence does not resolve third-party source rights; labels remain unaudited and repeated opcode skeletons require group-aware splits.

## Bounded npm tarball reader — merged PR #121

PR #121 merged as `72190e4bfa69bb5ce41d988b7c411e9407cb1377`. It adds `POST /analyze/package/archive` to the local graph service. The in-memory streaming gzip/tar reader applies 10 MiB compressed, 32 MiB expanded tar, 24 MiB declared regular-file, 1,000 member, 50 retained source-file, 1 MiB/file and 4 MiB aggregate source caps. It requires one shallowest package manifest, validates package identity, rejects unsafe/duplicate paths, skips links and non-regular members, keeps only UTF-8 manifest/JS/TS source, and writes nothing to disk or executes scripts.

Final exact-head CI: **544 passed, 11 skipped, 1 warning**. Python and dashboard dependency audits passed. The corrupt-CRC regression prompted an implementation change: after tar end-of-archive, the bounded gzip stream is drained to EOF so the footer checksum/ISIZE are verified. This remains a local-only static evidence reader, not a malware sandbox or verdict engine; it is not deployed to Render.


## Release-documentation reconciliation — PR #123
PR #123 merged as `a969b573a9296d93db8ff079cdc7a87ca84d7b5b`. README, changelog, Render runbook and M2 guide were reconciled to correctly state that PR #119 and PR #121 provide local-only, non-executing npm static-candidate routes. Render remains a Free, one-instance, read-only operator demo; dashboard UI/read credential variable names are configured, but no SOC candidate-writer token or hosted graph-analysis service exists. The PR's CPU CI, Python/dashboard dependency audits and CISA feed compatibility all passed. No runtime or infrastructure changes were made.


## DIVE schema and licence correction — 12 December 2026

A source-level re-check of the Scientific Data article corrected an ambiguity in the initial screen. The dataset has exactly eight vulnerability-label columns (Reentrancy, Access control, Arithmetic issues, Unchecked low-level calls, DoS, Bad randomness, Front running, Time manipulation); Short address attack and Unknown unknowns are excluded. There is no separate Safe label described. Tool output 0 means that tool made no finding, not that the contract is independently proven safe. Individual tool labels and the final Power-voted/post-hoc filtered labels must be kept separately. The paper's collection funnel is 32,766 queried addresses, 23,228 with complete response from all three Etherscan APIs, and 22,330 analysed by at least one security tool. Data Records describes raw API output, cleaned/preprocessed datasets and contract labels in CSV/XLSX/Solidity/JSON, plus feature registry and profiling information.

The article's Data Availability section states the Zenodo dataset is CC BY 4.0; its Code Availability section states the separately released DIVE framework code is CC BY-NC 4.0. These licences are not interchangeable. The framework code is not copied into Chain2Wire. Before redistributing source contracts, inspect included LicenseType / SPDX declarations and any original source restrictions. The exact Zenodo file list, bytes, sizes/checksums and per-source rights were not independently obtained. DIVE remains not admitted and no data/model/metrics were produced.

Sources reviewed: Scientific Data article Data Records / Labels / Data Overview / Technical Validation / Limitations / Data Availability / Code Availability; https://doi.org/10.1038/s41597-026-07025-5; https://doi.org/10.5281/zenodo.18519253.

## Latest reconciliation — 12 December 2026

**Current main:** `a969b573a9296d93db8ff079cdc7a87ca84d7b5b` (PR #123 documentation reconciliation after PR #121 bounded npm archive analysis).

- **Main push workflows:** application CI, Python dependency audit, dashboard dependency audit, CISA KEV compatibility, Sigstore source provenance, and live Redpanda relay runtime smoke all completed successfully for this commit.
- **Render:** the API service `srv-dcd9udbl550s73cnj040` reports one Free instance in Singapore and live deploy `dep-dcencu6q1p3s73cngeu0`; the dashboard service `srv-dcd9ut3l550s73cnl4mg` reports one Free instance in Singapore and live deploy `dep-dcenda6gekts73cee6b0`. Public authenticated access has not been independently verified from this environment.
- **Hosted boundary:** Render's environment-variable name inventory includes `SOC_API_READ_TOKEN` on API/dashboard and `SOC_CANDIDATES_UI_TOKEN` on the dashboard. Values were not read. Hosted candidate writes remain disabled because `SOC_CANDIDATE_WRITE_TOKEN` is absent; the graph-analysis server and npm analysis routes are local-only. Telemetry ingestion through the dashboard proxy is disabled. Hosted candidate inventory may be empty.
- **npm archive analysis:** PR #121 adds bounded in-memory gzip-tar parsing, static-only; exact PR-head validation passed 544 tests, 11 skipped, one warning. No package is installed or executed, and this is not a malware verdict or sandbox.
- **SmartBugs:** the importer is a weakly supervised source-line localization path only. It does not establish safe negatives, source-level redistribution rights, clone-family splits or vulnerability detection metrics. No real SmartBugs archive/import or trained model is claimed.
- **Research:** DIVE, OpTC, LANL, MalwareBench, ASE 2026 npm and Mendeley NPM V2 remain unadmitted. No new dataset has passed the independent rights/label gate, and no public-dataset model has been trained.
- **Spend boundary:** both existing Render services remain Free; no paid resources, payment method, billing activation or paid API was added or used.


## Solidity parser/API verification — PR #125
PR #125 merged as `a969b573a9296d93db8ff079cdc7a87ca84d7b5b`, adding end-to-end API tests for Solidity parsing through `POST /analyze/code`. The test checks `.sol` inference, explicit `solidity` selection, static candidate rules for `address.call`, `delegatecall`, and `selfdestruct`, source location metadata, and no scoring/verification/alert creation. Exact-head CI: 546 passed, 11 skipped, 1 warning; Python/dashboard dependency audits passed. This adds test coverage only: no new vulnerability detector, symbolic execution, cross-function dataflow, reentrancy proof, DIVE adapter or dataset evaluation.

## Current-main verification — 12 December 2026 (after PR #128)

**Application main:** `b4e503640252c48781e3378f689b3335e623c18d`.

### CI and deployment evidence

- **Application CI:** run `49000432929` — success; `546 passed, 11 skipped, 1 warning`. The optional skips are the PyTorch/LangGraph-dependent tests and the separately enabled Docker/Foundry integration suites. The CI suite also completed its dashboard production build and security smoke paths.
- **Dependency security audit:** run `49000432964` — success (Python and dashboard audit jobs).
- **Live Redpanda relay runtime smoke:** run `49000432945` — success.
- **Sigstore source provenance preparation:** run `49000432984` — success; public signing remained opt-in and was skipped.
- **Pinned SmartBugs parser preflight:** run `49000432978` — success on the same main commit; identical aggregate import results to the first run `49000179509`. The second aggregate artifact is ID `16626924776`, 1,218 bytes, ZIP SHA-256 `fdb8e3d522e48f8725abf4e7bde0bcfa2fac1c0897c7d85fd01948667b4daea9`.
- **Prior PR #126 validation:** exact PR-head application CI, dependency audit, public telemetry compatibility and live relay smoke all passed before merge. The clock injection affects only the test seam; the production RPM and burst defaults were not changed.
- **Render services:** both services are one-instance Free plans in Singapore and completed live deployments on `b4e503640252c48781e3378f689b3335e623c18d`: API `dep-dcenpa95efls7392gdhg`; dashboard `dep-dcenpa95efls7392gdm0`. No public authenticated browser test was completed from this environment.

### SmartBugs Curated pinned preflight — dataset/parser evidence

The workflow fetched SmartBugs Curated commit `230e649123477eff332742a59a1c7cc6dc286cab` into the ephemeral GitHub runner, verified the exact checkout SHA, ran the existing Tree-sitter importer without compiling or executing contracts, published a summary-only artifact, and removed the source checkout and graph JSONL/manifest in its cleanup step.

- Importer result: **143 manifest contracts, 143 imported, 0 skipped**.
- Contract splits: **100 train / 21 validation / 22 test**; groups are exact source SHA only.
- Parser output: **72,028 syntax nodes** — train 43,287; validation 15,030; test 13,711.
- Weak positive localization nodes: **212** — train 140; validation 37; test 35. These are upstream annotated-line mappings, not independently adjudicated vulnerability labels or exploitability results.
- Vulnerability-category contract counts: access control 18; arithmetic 15; bad randomness 8; denial of service 6; front running 4; other 3; reentrancy 31; short addresses 1; time manipulation 5; unchecked low-level calls 52.
- Source rights status: **143/143 files had no SPDX declaration**; `source_license_review.status=UNREVIEWED`, `license_verified=false`. Original per-file contract licences remain unresolved.
- Upstream metadata SHA-256: `2a7c119406b1c56df6087fbfb041f5d3aacbb07a82ee350e2220b51f429646bc`.
- Aggregate artifact: ID `16627307651`, 1,218 bytes, SHA-256 `6b7c7b4577993596e6794420cf49738af7a3e057c245ea318721c6a3a76a8f5b`, 14-day retention. Artifact contents are summary counts and limits only; no per-file source hashes, contract source, source snippets or graph JSONL were uploaded.

**Interpretation:** this verifies the importer can parse the full pinned SmartBugs Curated corpus and map its vulnerable-line annotations into syntax nodes under this environment. It does not establish completeness/correctness of annotations, safe negatives, lineage-disjoint splits, permission to reuse source or derived graphs, contract-level vulnerability detection, a trained graph model, or any detection metric. Exact-source hashes do not eliminate clone/template/repository-family leakage. SmartBugs remains a parser/localization input only, not an admitted classifier benchmark.

### Open issues retained

- No rights-cleared, independently label-audited balanced corpus has passed the manifest gate. No public-data HeteroGNN has been trained; no public performance metric is claimed.
- The private Render candidate inventory is a read-only operator view; authenticated access has not been independently verified and the inventory may be empty. Hosted writes and local graph analysis are not deployed.
- The exposed dashboard UI credential has not been rotated by the deployment integration. Treat it as compromised; rotate it in the Render dashboard before further use. Backend read credentials were not disclosed.
- No source contract data, graph records or package code were placed in Git; the SmartBugs ephemeral checkout was deleted by the workflow cleanup.
- No paid resources, payment method, billing activation, paid API or additional hardware was used.

## DIVE opcode-family and chronological split audit — 12 December 2026

**Pinned inputs:** Zenodo record `18519253`, DOI `10.5281/zenodo.18519253`, dataset-level CC BY 4.0. Only `DIVE_Preprocessed_Data.zip` (SHA-256 `2b8891c25d79f2a6b92a8cc458637302e2936f7534bc130524672dca91720df8`) and `DIVE_Labels.zip` (SHA-256 `fba327761d8aec2b75c19acf97211f85a83e48fa900304ca942a8a7ed863baaf`) were downloaded to ephemeral runner memory. Publisher MD5 values and ZIP CRC checks passed. Raw source and the 594 MB EDA/profiling archive were not downloaded. No rows, IDs, vectors, source or model artefacts were retained.

**Audit execution:** main workflow run `49003497954` on commit `b6e13a189e86c69130174b57ca13508102df080a`. It revalidated the exact 22,330-ID join across the consensus labels and both lifecycle tables; all selected opcode metric cells were nonblank/finite under the audit checks; all 22,330 `timeStamp` values parsed to deployment years 2016–2024 with zero timestamp parse errors.

**Opcode-metric family proxy:**

| View | Opcode-derived metrics | Distinct exact feature vectors | Repeated-vector groups | Contracts in repeated groups | Largest vector group |
|---|---:|---:|---:|---:|---:|
| Pre-deployment | 168 | 22,328 | 2 | 4 | 2 |
| Post-deployment | 158 | 19,516 | 725 | 3,539 | 241 |
| Union across both views | — | 19,516 families | 725 multi-contract families | 3,539 | 241 |

A total of 208 union families span more than one deployment year. The grouping key is SHA-256 of a canonicalized full opcode-derived feature vector; connected components are merged across the pre- and post-deployment views. Identical vectors are kept in one family, and every family is assigned to the split containing its **latest** deployment year. This is deliberately conservative: different opcode sequences can share the same count/distribution vector and be over-merged. Conversely, the metric proxy does not discover source-code clones, proxies, repository lineage or visually similar source. The paper's independent normalized-opcode-skeleton result is 3,455/22,330 contracts (15.47%), largest family 241; our 3,539 repeated-vector contracts are similar in scale but are not a reproduction of that exact sequence-level analysis.

**Deployment year distribution from the pre-deployment `timeStamp` column:**

| Year | Contracts |
|---:|---:|
| 2016 | 16 |
| 2017 | 1,094 |
| 2018 | 5,909 |
| 2019 | 1,817 |
| 2020 | 11 |
| 2021 | 1,103 |
| 2022 | 1,014 |
| 2023 | 7,166 |
| 2024 | 4,200 |
| **Total** | **22,330** |

**Split freeze before modelling:** assign each entire family using its latest deployment year; train through 2020, validate 2021–2023, and keep 2024 as the untouched test period.

| Split | Deployment cutoff | Contracts after family assignment | Independent opcode families |
|---|---|---:|---:|
| Train | Latest family year ≤ 2020 | 8,480 | 6,200 |
| Validation | 2021–2023 | 9,634 | 9,120 |
| Test | 2024 only | 4,216 | 4,196 |

Positive-family support by DIVE consensus label (same order as the label table):

| Label | Train | Validation | Test |
|---|---:|---:|---:|
| Reentrancy | 3,089 | 5,201 | 1,904 |
| Access Control | 5,085 | 6,734 | 2,842 |
| Arithmetic | 2,021 | 5,294 | 1,681 |
| Unchecked Return Values | 983 | 3,526 | 937 |
| DoS | 1,773 | 1,261 | 268 |
| Bad Randomness | 349 | 143 | 111 |
| Front Running | 498 | 9 | 11 |
| Time manipulation | 2,012 | 2,383 | 1,705 |

Every label has at least two positive families in each split, but Front Running has only 9 validation and 11 test positive families, so its uncertainty will be high and should be reported separately. The split is a reproducible weak-label study design, not a safe/unsafe-ground-truth split.

**Status and claim boundary:** schema, ID joins and a conservative metric-family/time split are now verified. This permits an exploratory tabular baseline whose target is agreement with DIVE's six-tool/filtered labels. It does **not** admit claims of true vulnerability-detection accuracy, because labels are not human-adjudicated and zero labels are not verified-safe. Do not describe this tabular study as evaluation of Chain2Wire's host/network correlation hypothesis or as validation of the graph neural network. No model has yet been trained and no predictive metric exists.

### Split interpretation clarification

The split assigns each **entire family** according to its latest member deployment year: train if latest year ≤2020, validation if latest year is 2021–2023, and test if latest year ≥2024. Therefore, an earlier-deployed member of a family containing a later deployment is moved with that family into validation/test. This is a family-disjoint temporal grouping, not a strict row-wise holdout where every test member itself must have a 2024 timestamp. The baseline report records the actual member-year histogram for each assigned split; include it in result tables and avoid describing the test rows as exclusively deployed in 2024.
