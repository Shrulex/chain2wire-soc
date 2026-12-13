# Chain2Wire-SOC Execution, Testing, Validation and Audit Plan

**Revision:** 1.0  
**Date:** 13 December 2026  
**Baseline:** main `1aed46f8045548c8f220298e4ae8ba7b93dedc7a` (PR #155 merged)  
**Related charter:** [Project Charter](PROJECT_CHARTER.md)  
**Primary research baseline:** `deep-research-report.md`

## 1. Verified starting point

### Main branch and existing service

- The default branch `main` is at `1aed46f8045548c8f220298e4ae8ba7b93dedc7a`, the squash merge of PR #155. PR #146 is the consolidated runtime implementation; PR #155 adds tenant-bound RLS and real PostgreSQL role/recovery acceptance.
- PR #145 merged the user-approved project charter and execution/validation audit plan before the implementation merge.
- The existing Render deployment remains the legacy read-only synthetic showcase. It is not the newly merged interactive DEMO profile and is not a LIVE ingestion endpoint.
- The repository retains the earlier M1–M8 research/demo modules, benchmark admission controls, operator documentation and CI tests. The merged implementation extends the same system rather than replacing it with a parallel SOC engine.
- No balanced, independently label-audited dataset has passed admission for model training or performance evaluation. Positive-only threat-intelligence feeds remain enrichment context, not balanced benchmark datasets.

### Consolidated dual-mode implementation — merged

- **PR #146** ([merged implementation](https://github.com/Shrulex/chain2wire-soc/pull/146)) consolidated the earlier implementation work and is merged into `main` as `0c9409b`.
- It adds a shared typed SOC engine with isolated `SOC_MODE=demo` and `SOC_MODE=live` adapters; DEMO-only inert scenario simulation and epoch-fenced reset; LIVE PostgreSQL/S3-compatible evidence storage and continuous Kafka worker; mTLS/ACL and role-scoped database configuration; JWT/RBAC; case workflow; DRY_RUN-only SOAR planning; static artifact inspection; separate Compose profiles; and operating/readiness documentation.
- The exact PR head `788a24dd3ddf51cb0131a98bf85db877ec972b4d` passed all eight configured workflows. The CPU/contract CI reported **652 passed, 11 skipped, 1 warning**. The eight runs are linked in [the LIVE readiness ledger](live/PRODUCTION_READINESS.md#exact-head-ci-evidence).
- The skipped CPU tests require optional PyTorch/LangGraph packages or separate Docker/Foundry integration execution. Green CI is not evidence that the complete multi-container topology, browser workflow, backup recovery, sandbox escape resistance or real-world detection performance has been validated.
- The final CI failures on earlier heads were not hidden or waived: the stale health-mode contract and the empty-demo verifier assumption were corrected, then the entire exact-head workflow set passed.

### Post-merge security and recovery acceptance — PR #155

PR [#155](https://github.com/Shrulex/chain2wire-soc/pull/155) is merged as `1aed46f8045548c8f220298e4ae8ba7b93dedc7a`. Its exact head `f85d89aff3325675b0636488e5ab82b63c5f566d` passed:
- [Chain2Wire-SOC CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385209).
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385076).
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150), with both isolated Compose jobs successful.

The LIVE job applied migrations and runtime role setup, then verified 75 table privileges with the actual restricted database role; six forbidden database operations were denied. The RLS probe verified that a session trying to change the tenant setting could neither read a DEMO row nor insert one into LIVE. A custom-format PostgreSQL dump was restored to an ephemeral scratch database, and table counts plus audit-chain continuity matched the source. The same run restarted PostgreSQL, MinIO, Redpanda, the worker and API, then confirmed the synthetic event survived in PostgreSQL, the raw object's SHA-256 still verified, the worker heartbeat recovered and `/live` returned HTTP 200.

This is reproducible in-stack acceptance evidence for restricted-role behaviour, fixed-tenant RLS, a scratch PostgreSQL restore and orderly service restart. It is not off-host backup/restore, point-in-time recovery, abrupt-failure/backpressure testing, external IdP acceptance, a cross-mode penetration test of every service boundary, production reliability or detection-quality evaluation.

### Research-report findings translated into priorities

The baseline research review identifies this system as a research and controlled-lab implementation, not a hardened production SOC product. Durable/recoverable storage, tested transport, trust boundaries, transport/storage encryption, input normalization, auditability, observability, sandbox isolation and real-data evaluation remain separate acceptance gates. The implementation now contains substantially more of these primitives, but end-to-end operational proof and research evaluation remain outstanding.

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

**Main branch:** PR #146 merged the consolidated interactive DEMO/LIVE implementation as `0c9409bf3dcfe273fbf49011e593b3a506f90705`; PR #155 merged schema-bound tenant RLS and LIVE database/restart acceptance as `1aed46f8045548c8f220298e4ae8ba7b93dedc7a`. PR #146 passed all eight configured workflows. PR #155 passed its [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385209), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385076) and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150).

**Hosted Render:** the existing Free deployment remains a read-only synthetic showcase. No LIVE telemetry is sent to it. Hosted LIVE is NO-GO under the zero-purchase constraint and because durable infrastructure, identity, monitoring, backups and recovery have not been supplied.

**Interactive DEMO:** the isolated Compose profile and epoch-fenced simulator are implemented. Post-merge [Dual-runtime Compose integration run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318) successfully started the full DEMO Compose stack on an ephemeral GitHub-hosted Docker runner and completed an inert scenario through simulator, broker and worker/ingestion stages. The run also confirmed the DRY_RUN/no-execution guarantee and loopback-only API/dashboard publication. This is HTTP/runtime acceptance, not browser-level manual acceptance or fault-injection proof.

**LIVE lab:** the full Compose stack, synthetic JWT ingest, object-store SHA-256 verification, worker persistence and dashboard route were verified in the PR #146 post-merge run. PR #155 extended acceptance: the actual restricted role was checked against 75 table privileges and six forbidden operations; fixed-tenant RLS blocked spoofed-tenant reads and inserts; `pg_dump`/`pg_restore` to a temporary scratch database matched table-count and audit-chain snapshots; and an orderly restart of PostgreSQL, MinIO, Redpanda, worker and API retained the event/object and restored worker health. Still unproven: cross-mode denial across broker/object/API/dashboard/reset/network boundaries, abrupt outage/backpressure/ambiguous-ack replay testing, off-host independent backup/PITR and object-store recovery, production IdP/JWKS lifecycle, browser acceptance and independent security review.

**Research evaluation:** no primary real-world dataset has passed the licence/label admission gates; no public-data model is trained and no real-world detection metric is claimed. SmartBugs parser compatibility and positive-only threat-intelligence admission checks do not establish classifier performance.

**Production-ready claim:** NO-GO. The local single-node Compose deployment is a lab, not HA. Independent security review, externally trusted identity, off-host backup/recovery, hardened object retention, production monitoring, VM-grade hostile-code isolation and authorised labelled-data evaluation remain mandatory before operational production use.

## 6. Immediate next actions

1. Use the updated [operator manual](USER_OPERATOR_MANUAL.md) and [LIVE operations guide](live/OPERATIONS.md) to prepare separate DEMO and LIVE profiles; do not combine their credentials or storage.
2. Treat the post-merge Compose run as the verified baseline; perform the optional local examiner walkthrough only on a Docker-capable host with sufficient free resources. Do not require the constrained Windows laptop for CI smoke validation.
3. Extend cross-mode access-denial testing beyond the already verified PostgreSQL RLS boundary: object bucket/prefix policy, broker topic/ACL/mTLS identity, API/dashboard route, epoch reset and network reachability.
4. Inject abrupt Postgres, MinIO and Redpanda outages, worker/container termination, uncertain acknowledgements, duplicate delivery and backpressure; verify no source offset advances before durable persistence, replay remains idempotent and quarantine contains metadata only.
5. Validate independently stored encrypted PostgreSQL and object-store backups, off-host restore, point-in-time recovery, key custody and complete disaster recovery into a separate environment. The PR #155 scratch restore is only an in-stack PostgreSQL restore.
6. Validate JWT issuer/audience/tenant/role/expiry/key rotation against a real trusted identity provider; do not use the placeholder identity URL or signing key from the template.
7. Complete browser acceptance and independent security review. Keep production LIVE blocked until all required identity, TLS, durability, recovery, monitoring and security gates are evidenced.
8. Continue dataset source/license/label review before any training or public detection-performance claim. Record experiment commits, manifests, hashes, commands, predictions, metrics and limitations.
