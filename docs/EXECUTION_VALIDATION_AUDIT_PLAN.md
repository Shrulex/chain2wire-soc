# Chain2Wire-SOC Execution, Testing, Validation and Audit Plan

**Revision:** 1.0  
**Date:** 13 December 2026  
**Baseline:** main `64fb55baa1f933d681799072f58a5f68121e5fc1`  
**Related charter:** [Project Charter](PROJECT_CHARTER.md)  
**Primary research baseline:** `deep-research-report.md`

## 1. Verified starting point

### Main branch and existing service

- The repository's current default branch is `main`, at commit `64fb55baa1f933d681799072f58a5f68121e5fc1`.
- The existing hosted Render dashboard/API are a read-only synthetic showcase. The operator manual states that the hosted sample is fixture data, the SQLite path is ephemeral, upload/mutation routes are disabled, and the page is not a live detector.
- The current main branch already contains substantial M1–M8 code, a dashboard, research protocols, dataset audits, CPU tests, and operator documentation. Those assets are to be retained and reconciled, not replaced with a second implementation.
- The research manifest explicitly says that no balanced, independently label-audited public dataset has been approved for model training or performance evaluation. Positive-only package threat-intelligence feeds are analyst context, not benchmark datasets.

### Open dual-mode implementation work

- **PR #143** (`5238bce876f0a67b59c100e63a25ad45391e61bb`) proposes the unified DEMO/LIVE engine, PostgreSQL/S3-compatible evidence storage, Kafka worker, normalization adapters, JWT/RBAC, audit chain, case workflow, dry-run SOAR planning, and an evaluation admission gate. It is a draft with 76 changed files and 7,933 additions. Eight reported check runs are failed.
- **PR #144** (`8102abc37431024098f7c15efc8f8be912f611d3`) is stacked on #143 and adds mode-scoped configuration/credential hardening and deployment wrappers. It is a draft with 10 changed files. No check runs were reported for its head.
- For the failed #143 jobs, the available job-step query returned no steps and the log download returned a missing artifact. The failure cause is therefore **unresolved**, not proven to be either code failure or runner/quota failure. Do not merge either PR until the exact tested head has trustworthy required-check evidence.

### Research-report findings translated into priorities

The report identifies the system as a research demo rather than a hardened SOC product. Its main blockers are durable/recoverable storage, tested event transport, authentication and tenant boundaries, encrypted transport/storage, input normalization, tamper-evident audit, observability, sandbox isolation, real-data evaluation and measured performance. The plan prioritises these foundations before adding more detection features.

## 2. Execution sequence and exit gates

### Gate 0 — repository reconciliation and safety baseline

Tasks:
- Reconcile main, PR #143 and PR #144; record the exact base/head commits and all changed files.
- Review runtime entry points, environment-variable resolution, Compose networks, Kafka principals/ACLs, database roles/RLS, bucket policies, dashboard proxies and reset behaviour.
- Identify duplicated or divergent processing paths. Confirm DEMO and LIVE invoke the same versioned normalization, provenance and deterministic triage semantics.
- Capture current main CPU/CI state without triggering redundant workflows.
- Review secrets, dependency pins, image tags/digests, permissions and workflow triggers.
- Freeze threat model, data-flow diagram, mode-isolation invariant and acceptance matrix.

Exit:
- No unresolved ambiguity about which runtime is deployed or which credentials/storage it can reach.
- Every proposed mode boundary has a negative test.
- All known CI failures have a classified cause or are explicitly recorded as blocked/unresolved.

### Phase 0 — strict dual-mode architecture

Tasks:
- One shared processing core; mode-specific API adapters and deployment configuration.
- Fail-closed, mode-scoped configuration. No generic `SOC_*` or opposite-mode fallback for secrets, database, broker or object-store endpoints.
- Separate DEMO/LIVE database schemas or databases, roles, object buckets/prefixes, Kafka topics, ACL principals and dashboard access tokens.
- DEMO-only inert scenario generator, run timeline and epoch-fenced reset.
- LIVE must reject DEMO run/reset/simulator endpoints and DEMO credentials; DEMO must reject LIVE credentials and resources.
- Preserve the legacy hosted Render service as read-only synthetic until the new profile passes its gates.

Tests:
- Environment matrix for missing, malformed, generic, opposite-mode and conflicting variables.
- Cross-mode credential substitution and database/bucket/topic access denial.
- Route inventory tests proving LIVE does not mount demo mutations and public demo remains read-only.
- Reset tests proving only DEMO records, object versions and queue generations are affected.
- Dashboard proxy tests proving secrets remain server-side and tenant tokens are not mixed.

Exit:
- All negative isolation tests pass on the same code revision as the deployment files.
- No mode can silently start against SQLite or the other mode's infrastructure when configured for an operational profile.

### Phase 1 — durable ingestion and operational security

Tasks:
- PostgreSQL migrations with checksums, least-privilege runtime roles, connection pooling, schema ownership separation, tenant constraints/RLS and transactional persistence.
- S3-compatible content-addressed raw/evidence storage, SHA-256 recomputation over downloaded bytes, separate buckets/prefixes, lifecycle/retention and explicit encryption settings.
- Kafka/Redpanda topic partitioning, consumer groups, mTLS/ACLs, manual offset commits, bounded retries, idempotency, conflict handling and metadata-only quarantine/DLQ.
- Normalization adapters for Zeek, Suricata EVE, CEF, GELF, OCSF/ECS, Syslog and CI webhooks. Preserve safe unknown context within limits; redact secrets and avoid raw payload leakage.
- OIDC/JWT validation from an external trusted issuer, tenant pinning, role checks (Admin, Analyst, Ingestor, Read-Only), credential rotation, request-size/rate limits and TLS.
- Append-only, hash-chained audit records; Prometheus metrics and structured redacted logs.
- Documented backup, restore, retention and recovery runbooks.

Tests:
- Postgres migrations from empty and previous schema; migration checksum mismatch and rollback tests.
- DB/object store/broker outage and restart fault injection; prove offsets do not advance before durable processing.
- Duplicate replay and changed-payload idempotency-conflict tests.
- Object tampering, missing object, wrong bucket/prefix, oversized body and malformed schema tests.
- JWT issuer/audience/time/key/tenant/role/expiry tests; cross-tenant 401/403/404 behaviour.
- TLS/mTLS configuration and ACL denial checks; inspect all exposed ports and Docker network attachments.
- Audit hash-chain verification, append-only privilege tests and backup/restore data-integrity comparison.

Exit:
- A clean local Compose run completes the ingest→broker→worker→storage→incident→dashboard path.
- Broker, database and object-store failure/recovery tests pass with no acknowledged data loss.
- Backup restore and audit-chain verification are reproducible.
- No claims of HA are made for the single-node local stack.

### Phase 2 — differentiated security workflow

Tasks:
- Exact-reference provenance: PR/commit/build/attestation/image digest/runtime event and evidence-reference relationships. Matching keys must be recorded on every edge.
- Deterministic verification outcomes remain distinct: PASS_EXPLOIT, NO_EXPLOIT, HARNESS_ERROR, TIMEOUT and INCONCLUSIVE.
- Sigma rule lifecycle and MITRE ATT&CK mapping; optional YARA only with safe static scanning and a reviewed rule-source policy.
- Threat-intelligence enrichment with source/version/expiry and positive-only feed semantics; consider STIX/TAXII only if a free, rights-compatible source and implementation scope exist.
- Case workflow and deduplication remain separate from immutable machine I-C-J verdicts.
- SOAR plan generation is dry-run by default. No execution adapter until a separate authorization model, two-person approval for high-impact actions, rate/blast-radius limits, idempotency, rollback, kill switch and lab-only test adapter exist.
- Static archive inspection is not arbitrary-code execution. Any future hostile-code execution requires a separate VM/microVM or independently reviewed gVisor-class boundary, default-deny egress and adversarial escape review.
- GNN/anomaly outputs are secondary, versioned candidate signals. They cannot independently create an incident or override deterministic evidence.

Tests:
- Provenance spoofing, missing-link, conflicting-link and cross-scenario linkage tests.
- Verifier failure/timeout/error tests must never map to NO_EXPLOIT.
- Rule parsing, rule version, false-positive and ATT&CK mapping contract tests.
- Case transition authorization, audit and deduplication tests.
- SOAR disabled-by-default and no-execution tests; approval, target cap, rate cap and idempotency tests for any future adapter.
- Sandbox policy tests for non-root, dropped capabilities, read-only filesystem, no host mounts/socket, CPU/memory/PID/time limits and denied egress. Do not call these escape-proof without adversarial testing in a VM boundary.
- Model absence, stale checkpoint, schema mismatch and low-confidence behaviour tests.

Exit:
- Each decision is explainable from persisted evidence identifiers and deterministic outcomes.
- All uncertain or contradictory evidence stays NEEDS_HUMAN.
- No active containment capability is enabled under the current no-purchase charter.

### Phase 3 — scientific evaluation and publication

Dataset admission:
- Record exact source URL/release/commit, licence and permitted use, access date, archive/file SHA-256, labels and their provenance, annotation review, duplicate/group identity, split manifest and exclusions.
- Do not admit a dataset based on repository-level licence alone when source files have separate rights.
- Keep SmartBugs Curated limited to weakly supervised line localization; unannotated nodes are not verified secure negatives.
- Keep CESNET-QUIC22 as flow-distribution/drift context only unless its data licence is resolved; it is not an attack corpus.
- Positive-only OpenSSF/Datadog feeds are enrichment context, not a benign/malicious classifier benchmark.
- No dataset download or large artifact acquisition until licence, size, storage and label review passes.

Experiments:
- Compare isolated detectors, provenance correlation + deterministic verification, and provenance + verification + optional GNN/anomaly signal.
- Use fixed, disjoint group/chronological splits; keep final test data locked until configuration and thresholds are frozen.
- Report precision, recall, F1, FPR, AUROC/PR-AUC where class design supports them, calibration where relevant, confidence intervals, per-sample latency, throughput, p50/p95/p99, queue lag and resource use.
- Run ablations, repeated seeds, class-imbalance analysis, error taxonomy, adversarial schema drift/obfuscation and failure analysis.
- Retain raw predictions, run configuration, commit, environment, dataset hashes, metrics and figure-generation scripts.

Exit:
- Dataset licence and labels are approved for the exact reported use.
- Results are reproducible from a clean checkout.
- Synthetic-only results are explicitly separated from real-data results.
- Null/negative results and limitations are included in the paper.

### Phase 4 — deployment, operator acceptance and release

DEMO:
- Preserve current Render read-only showcase unless its free service configuration is verified safe for the target change.
- Full interactive examiner path runs on local/self-hosted Compose; public HTTPS requires a user-owned domain and operator-managed ingress. Do not assume Render Free can host a continuous broker, database, object store and worker.

LIVE:
- Local Compose is a single-host integration lab only.
- Do not activate remote LIVE use until external identity, TLS on all links, durable encrypted storage, off-host backups, monitoring/alerting, recovery exercises and independent security review are supplied.
- Do not expose PostgreSQL, Redpanda, MinIO, Prometheus, Grafana or worker control ports publicly.

Release artefacts:
- Updated user/operator manual, architecture and data-flow diagrams, threat model, deployment guide, environment template, migration/recovery instructions, acceptance matrix, test evidence ledger, dataset manifest, experiment log, limitations and research paper materials.

## 3. Test and audit status vocabulary

| Status | Meaning |
|---|---|
| VERIFIED | Exact commit was exercised by a reproducible test or live check; output and environment are recorded. |
| IMPLEMENTED / NOT VERIFIED | Code/configuration exists, but required end-to-end, adversarial, performance or clean-environment validation is outstanding. |
| SYNTHETIC ONLY | Demonstrated on generated fixtures only; no real-world generalisation claim. |
| BLOCKED | Test cannot run because required no-cost infrastructure, credentials, runner or user-side action is unavailable. |
| FAILED | Test ran and produced a reproducible failing result. |
| NOT IN SCOPE | Deliberately excluded under the charter, with rationale recorded. |

Every audit entry records: timestamp, commit SHA, test command/workflow/run ID, environment, inputs/dataset hashes, expected result, actual result, status, logs/artifact reference, reviewer and remediation/limitations.

## 4. CI and no-cost execution controls

- Use CPU/mock tests for the default PR gate. Keep Docker/Foundry/large-model/data-acquisition workflows opt-in and narrowly scoped.
- Check the exact changed paths and current Actions budget before triggering a workflow.
- Do not trigger duplicate PR and merge-push runs. Cancel superseded work where supported.
- Do not rerun a whole workflow to investigate one failed job; first retrieve the job output and classify the cause.
- If a workflow fails without step records/logs, mark it BLOCKED/UNRESOLVED until runner evidence exists; do not assume the application failed or that quota was the cause.
- No paid runner, overage, service upgrade or billing change is allowed. Wait for included quota to reset or use an available free local/hosted execution path.
- A green CPU suite does not prove Docker networking, broker semantics, TLS, recovery, sandbox escape resistance or real-data detection quality.

## 5. Current go/no-go decision

**Current main:** suitable for a read-only synthetic demonstration and research/lab development, not an operational production SOC.

**PR #143/#144:** do not merge yet. #143 has eight failed check runs with no retrievable step/log evidence; #144 has no reported check runs. The exact code and deployment changes remain implemented-but-not-verified until test evidence is available.

**Hosted LIVE:** NO-GO under the current free-tier/no-purchase environment. The existing Render Free services are not the full LIVE data plane and must not receive real telemetry.

**Local interactive DEMO / LIVE lab:** configuration and code are present on the open implementation branches; clean Compose startup, broker/database/object-store fault injection, TLS, restore and end-to-end operation still require execution on a Docker-capable host.

**Production-ready claim:** NO-GO until every applicable Phase 0/1 gate passes, security and recovery evidence is independently reviewed, and a real-data evaluation supports only the specific claims made. Enterprise HA, compliance and arbitrary hostile-code execution remain outside this charter unless separately resourced and reviewed.

## 6. Immediate next actions

1. Finish static review of #143/#144 and reconcile mode configuration across API, worker, migrations, dashboard and Compose.
2. Obtain a trustworthy explanation for the failed #143 checks without spending additional Actions minutes.
3. Run the CPU suite and targeted mode tests on a no-cost environment when one is available.
4. Run DEMO and LIVE Compose configuration/startup and isolation tests on a Docker-capable host; capture logs and recovery evidence.
5. Fix failures at source, update the acceptance matrix, and only then request required CI checks on the final PR head.
6. Keep LIVE deployment and production claims blocked until the listed external operational requirements are satisfied.
