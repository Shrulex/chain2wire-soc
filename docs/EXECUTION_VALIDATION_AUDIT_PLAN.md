# Chain2Wire-SOC Execution, Testing, Validation and Audit Plan

**Revision:** 2.0  
**Date:** 23 December 2026  
**Validated implementation baseline:** 597473b6c34232c30e9ff838200fa32490b4f934; documentation-only refresh merged as 61e194cf203adfb62ea254caccdab0cc50ea6e66 (PRs #253, #254, #256 and #257 also merged; artifact round-trip, THEIA/CAM baselines, full dual-runtime acceptance and Render read-only smoke passed; see [status and acceptance report](STATUS_AND_ACCEPTANCE_2026-12-23.md))  
**Related charter:** [Project Charter](PROJECT_CHARTER.md)  
**Primary research baseline:** `deep-research-report.md`

## 1. Verified starting point

### Main branch and existing service

- The default branch main is at 597473b6c34232c30e9ff838200fa32490b4f934. PR #253 moves artifact upload/download into dependent jobs and verifies exact bytes/SHA-256; PR #254 adds the pinned THEIA T3 allowlist baseline; PR #256 adds normalized grouped CAM-LDS ablations; PR #257 verifies unique event IDs and content-addressed evidence links before and after restart. Exact PR-head CPU/security/research/runtime checks passed; see the [status and acceptance report](STATUS_AND_ACCEPTANCE_2026-12-23.md). Historical exact-SHA dual-runtime Compose integration run from 22 December [#51070395982](https://github.com/Shrulex/chain2wire-soc/actions/runs/51070395982) passed both DEMO and LIVE jobs. LIVE verified JWT ingestion, durable worker persistence, encrypted backup/restore, fixed-tenant RLS/runtime grants and S3/Kafka isolation; DEMO verified the simulator-to-broker-to-worker pipeline, dashboard, RLS/runtime grants and reset. Both jobs checked loopback-only published ports and destroyed ephemeral test resources. These are controlled CI/lab checks, not multi-broker HA, off-host DR or real-data detection evidence.
- Both existing Render Free services most recently report live deployments of commit `0b31dd53ef9ac7b27580c9f69d64ffb0b2cbe22f`. Later main changes are research/CI/workflow-only. They remain a read-only synthetic showcase; the interactive DEMO and LIVE Compose profiles are not hosted there. Provider deployment status and startup logs are available, but independent external browser/HTTP health verification is not recorded.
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


### Post-merge DEMO and object-store recovery acceptance — PRs #158 and #159

**PR #158** ([merged](https://github.com/Shrulex/chain2wire-soc/pull/158), commit `36cf12fe211a13054eaad07e9fcef5562a46e5dc)) passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49153104823), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49153104900) and [full Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49153104822). The DEMO runtime role was checked against 40 table privileges; seven RLS tables were forced; seven explicit permission denials succeeded; a spoofed LIVE tenant context could not read, insert or delete the LIVE sentinel. The distinct DEMO reset token was required; reset advanced the epoch, hid the previous run and deleted six DEMO evidence objects.

**PR #159** ([merged](https://github.com/Shrulex/chain2wire-soc/pull/159), commit `75889cac4c018e304398e09e527381763b482d9f)) passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897783) with **690 passed, 11 skipped, 1 warning**, [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897707) and [full Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49160897709). The LIVE job backed up a 352-byte synthetic raw object with SHA-256 `0fb002dea7c757ece52ad6978524529643312d34ea0de21b994e9f4bb911beb3` into the distinct evidence bucket using the restricted application identity. A Silo administrator utility placed a versioned delete marker on the raw key. The same restricted application identity restored the original canonical raw key from the evidence copy; source, backup and restored bytes all passed SHA-256 verification.

These results extend the evidence for DEMO database isolation/reset and LIVE object integrity. The PR #159 object restore was in the **same ephemeral Silo instance**; it is not off-host backup, independent media, PITR, replication or full disaster recovery. The test volumes and synthetic artifacts were destroyed after the job.

The exact merged `main` commit `75889cac4c018e304398e09e527381763b482d9f` then passed [post-merge Dual-runtime Compose integration run #49161175556](https://github.com/Shrulex/chain2wire-soc/actions/runs/49161175556); both DEMO and LIVE jobs succeeded. The full evidence bundle remains a short-lived GitHub Actions artifact, not permanent evidence storage.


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

**Application main:** `4d1d2c1b1f2cdfe242e0393f6ac9e9c1d3ed0eae` (PR #206 merged). In addition to the merged DEMO/LIVE and security/storage architecture, the current baseline verifies MinIO and single-node Redpanda stop/restart replay, graceful consumer-group join/leave, ungraceful second-member SIGKILL, and bounded two-burst worker backlog drain in both modes. The shared worker and LIVE worker stop when a failed-offset rewind itself fails. The exact PR #203/#205 CPU, dependency and dual-runtime Compose workflows passed; PR #206's CPU/real-age and dependency workflows passed. Dataset admission is now evidence-backed schema v2 with explicit licence scope, independent label reviewers, label definitions, named agreement metric and threshold.

**Hosted Render:** the existing Free deployment remains the older read-only synthetic showcase. No LIVE telemetry is sent to it. Hosted LIVE is NO-GO under the zero-purchase constraint and because durable independent infrastructure, external identity, monitoring, backups and recovery have not been supplied.

**Interactive DEMO:** isolated Compose, simulator, epoch-fenced reset, tenant/RLS controls, Kafka ACLs/mTLS and S3 prefix separation are verified in disposable CI. It remains a controlled lab target, not independently penetrated or browser-usability signed off.

**LIVE lab:** synthetic JWT ingestion, event persistence, PostgreSQL grants/RLS, object byte hashing, object restore, encrypted PostgreSQL scratch restore, age-encrypted visible-object snapshot/restore, MinIO/Redpanda outage replay, second-member rebalance, abrupt member loss and bounded backlog drain are exercised in GitHub-hosted Compose. These are single-host/single-broker acceptance paths—not independent off-host recovery, S3 version-history backup, Kafka offset backup, PITR, multi-broker HA or production SLA.

**Research evaluation:** manifest schema v2 requires auditable licence/label review records, reviewer identifiers, class semantics and an agreement threshold. This is an admission gate, not evidence that a dataset has been admitted. No balanced, independently label-audited benign dataset has passed admission. CAM-LDS and THEIA now have public-data baseline experiments, but no Chain2Wire graph/GNN detector checkpoint or central-thesis result is established; no production generalisation claim is made. Corrected OpTC remains unacquired/unadmitted; Custom Dataset Terms and the event-to-ground-truth join remain unresolved.

**Production decision:** NO-GO. Local Compose is a single-host lab. Hosted production would require independently operated identity, multi-node durable services, external TLS/ingress, central monitoring/alerting, off-host backups with separate key custody and tested restoration, independent security review, VM-grade isolation for arbitrary hostile code, and licensed/authorised labelled-data evaluation. The zero-purchase constraint means those external infrastructure and review gates cannot be certified from this repository alone.

## 6. Immediate next actions

1. Use the updated [operator manual](USER_OPERATOR_MANUAL.md) and [LIVE operations guide](live/OPERATIONS.md) to prepare separate DEMO and LIVE profiles; do not combine their credentials or storage.
2. Treat the post-merge Compose run as the verified baseline; perform the optional local examiner walkthrough only on a Docker-capable host with sufficient free resources. Do not require the constrained Windows laptop for CI smoke validation.
3. Extend cross-mode access-denial testing beyond the already verified PostgreSQL RLS boundary: object bucket/prefix policy, broker topic/ACL/mTLS identity, API/dashboard route, epoch reset and network reachability.
4. Extend failure injection to repeated rebalance churn, member loss at arbitrary processing points, partition revocation during persistence, real broker crash in the ambiguous-ack window, sustained backpressure and long-duration load. PR #203 tests one ungraceful member loss; PR #205 tests two-burst pause/drain in both modes. Neither establishes multi-broker leader failover or production SLOs.
5. Validate independently stored encrypted PostgreSQL and object-store backups, off-host restore, point-in-time recovery, key custody and complete disaster recovery into a separate environment. PR #189/#190 verify an ephemeral same-host PostgreSQL restore; PR #191 verifies a bounded encrypted snapshot of currently visible LIVE objects and additive restore in the same ephemeral Silo environment. Neither is off-host disaster recovery.
6. Validate JWT issuer/audience/tenant/role/expiry/key rotation against a real trusted identity provider; do not use the placeholder identity URL or signing key from the template.
7. Complete browser acceptance and independent security review. Keep production LIVE blocked until all required identity, TLS, durability, recovery, monitoring and security gates are evidenced.
8. Apply manifest schema v2 to any future candidate; retain the actual licence/permission and label-review artifacts, recompute their hashes, verify group/time splits and record all commands, predictions, metrics and limitations. Schema validation alone is not legal approval or scientific admission.


## 14 December 2026 — historical main engineering and research checkpoint

At that checkpoint, application main was `11963342ea6ea4882a8431db8bceed35f4902158`. PRs #181–#184 have since merged: OIDC operations documentation was aligned with the verifier; LIVE JWT `jti` revocation is stored as a namespaced SHA-256 fingerprint, enforced on protected endpoints and audited transactionally; PR #183 added a real Compose/PostgreSQL acceptance test for Admin-only revocation, idempotency, hash-chain integrity and persistence across DB/API restart; and PR #184 added age-encrypted-by-default PostgreSQL dump/restore scripts with SHA-256 verification and transactional restore. Exact-head PR checks and evidence are recorded below and in `docs/live/PRODUCTION_READINESS.md`.

The next engineering validation tranche remains broader cross-mode penetration testing, abrupt DB/object/broker failure and backpressure/replay, production identity-provider acceptance, independent off-host/PITR disaster recovery, and browser-level acceptance. These are not inferred from existing happy-path Compose checks. Research remains separately gated: no balanced independently label-audited dataset is admitted, and no public model/Chain2Wire real-world metric is claimed. The next research gate is a bounded OpTC event-to-ground-truth feasibility audit, or explicitly scoped component studies if that join proves insufficient. Production LIVE remains NO-GO under the zero-purchase charter.


## 14 December 2026 — worker offset correctness and PostgreSQL outage replay merged

PR #161 is merged at `4cb6b3fcc254bd1adbe3474c351145d9e10d4e34`. Exact implementation head: `66d421887c474d5c8daabae258b52e641d988fa9`. CPU/contract CI, dependency audit and the [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285) passed. The tests inject a PostgreSQL outage after queuing a DEMO/LIVE message, verify the worker retains the Kafka source offset, restore PostgreSQL and prove replay. LIVE re-submits the same raw telemetry and verifies exactly one event for the identical SHA-256. The worker correction also replaces the unsupported asynchronous commit keyword with kafka-python's synchronous `commit()` and uses `TopicPartition` when seeking the original failed offset.

Still outstanding: broker/object-store outage, arbitrary worker termination, sustained backpressure and long-duration load, independent off-host encrypted backup/PITR/restore, production identity-provider acceptance, broader cross-mode penetration testing and empirical public-data research.


## 14 December 2026 — OpTC and weak-label admission gates

The metadata/errata audit of OpTC is documented in [docs/research/OPTC_FEASIBILITY_GATE_2026-12-14.md](research/OPTC_FEASIBILITY_GATE_2026-12-14.md). A bounded primary study requires exact file inventories/SHA-256, ground-truth PDF transcription, verified eCAR-BRO `bro-id` linkage, matched benign controls and explicit errata flags. Do not download the full ~1 TB archive to the laptop; use a small complete subset only after the ground-truth join can be reproduced.

For DIVE, preserve original per-tool labels, Power-based multi-tool aggregate labels and post-hoc validation separately. Dataset licence CC BY 4.0 does not grant the DIVE framework's CC BY-NC 4.0 rights or replace the publication article's CC BY-NC-ND 4.0 licence. Neither weak-label agreement nor OpTC metadata review is a Chain2Wire detection-performance result.


## 14 December 2026 — current main and bounded OpTC profiling

PR #161's PostgreSQL-outage replay acceptance is documented above and in the production-readiness ledger. PR #164 merged the source-level OpTC feasibility audit and a standard-library profiler. PR #165 then added the decompressed-byte cap to that profiler, preventing a gzip input from bypassing the stated per-file resource budget. Exact PR #165 head `a6489a98509f0eff8e72f756573222e9db28e598` passed 704 tests, with 11 optional/integration skips and one warning; the dependency audit's Python and dashboard jobs both passed. Immediately after PR #165 merged, the `main` branch then pointed to `e0f0dae59248d3f1d8b5778798abce4698bff0f3`; this is a historical checkpoint, not the current baseline.

The profiler is a metadata/errata tool, not an OpTC ingest or detection benchmark. No OpTC telemetry archive was downloaded, no event-to-ground-truth mapping was produced, no candidate join was declared valid, and no model result is claimed. Remaining engineering gates are abrupt broker/object-store failure, arbitrary worker termination, sustained backpressure, external IdP lifecycle and cross-mode penetration/browser acceptance. Production LIVE remains NO-GO.

## 14 December 2026 — corrected OpTC TAR inventory helper merged

PR [#168](https://github.com/Shrulex/chain2wire-soc/pull/168) merged as `2419c58a8bbff7ade19f79f2f86e38334d966266`. It adds a bounded, standard-library inventory utility for local uncompressed TAR files, with a 16 GiB default archive-size cap and a 50,000-member cap. The tool computes a full archive SHA-256 and reports header metadata, declared sizes, link/path risks, duplicate names and filename-based JSONL candidates. It does not extract, execute, decompress or interpret member contents; the checksum pass reads the archive as opaque bytes.

The exact PR #168 head `a3d7b9d00844a097a243d8a8fe06665d730728aa` passed **713 CPU/contract tests**, with 11 optional/integration skips and one warning. The dependency-security audit passed. This does not acquire or admit corrected OpTC, accept Custom Dataset Terms, inspect event contents, assign labels or validate ground-truth joins. No archive has been downloaded. The corrected OpTC gate remains closed and H1–H5 remain unconfirmed.

## 14 December 2026 — worker fail-stop after unsuccessful offset rewind

PR [#170](https://github.com/Shrulex/chain2wire-soc/pull/170) adds a fail-stop invariant to the LIVE worker. If processing a record fails, the worker must seek to that record's original `TopicPartition`/offset before another poll. If the seek itself fails, the process stops and surfaces a fatal error rather than continuing; otherwise a later successful commit on the same partition could move the committed offset past the failed record.

The PR adds a transient object-store `ConnectionError` test (no DLQ/commit; original offset sought) and a two-record rewind-failure test (one poll only, zero commits, worker exits). Exact PR head `3285585d8d81b0c38dc60a63bac18671385b7562` passed 715 CPU/contract tests, 11 skipped, one warning; dependency audit passed; full DEMO and LIVE Compose jobs passed.

Evidence ceiling: the storage error is injected at unit level, not produced by a real MinIO network partition. Full broker/object-store outage injection, partition revocation/rebalance, sustained backpressure, independent off-host/PITR recovery and multi-node HA remain open. The project still makes no production-readiness claim.

## 14 December 2026 — persistent LIVE JWT revocation and encrypted PostgreSQL backups merged

PR [#181](https://github.com/Shrulex/chain2wire-soc/pull/181) corrected the LIVE OIDC/JWKS operations guide and aligned the documented `nbf` behavior with the verifier: `iat` and `exp` are required; `nbf` is validated when present.

PR [#182](https://github.com/Shrulex/chain2wire-soc/pull/182) added migration `0004_live_token_revocations`, namespaced SHA-256 storage of LIVE JWT identifiers, an Admin-only revocation endpoint, append-only hash-chain audit in the same PostgreSQL transaction, 61-minute retention, a startup migration guard and fail-closed revocation checks across protected LIVE endpoints. The LIVE runtime role receives only SELECT/INSERT/DELETE on the revocation table. PR [#183](https://github.com/Shrulex/chain2wire-soc/pull/183) extended the ephemeral LIVE Compose verifier to exercise the endpoint against real PostgreSQL: non-Admin denial, Admin revocation, hashed-only persistence, audit-chain validity, duplicate-expiry idempotency and continued denial after PostgreSQL/API restart. The exact PR #183 head passed [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770738), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770626) and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49318770761).

PR [#184](https://github.com/Shrulex/chain2wire-soc/pull/184) changed PostgreSQL backup scripts to age encryption by default, streams `pg_dump` directly into encryption, verifies a SHA-256 sidecar, and streams decryption into a single-transaction `pg_restore`. Plaintext compatibility needs explicit opt-ins and is documented only for disposable non-sensitive lab data. Exact-head validation passed [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49322250449) (**750 passed, 13 skipped, 1 warning**), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49322250472) and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49322250350). The optional real-age CLI test skipped because the runner did not have `age`/`age-keygen`; the mock-based shell-contract/failure tests passed. No actual PostgreSQL restore or independent off-host recovery was performed by PR #184. After merge, main `11963342ea6ea4882a8431db8bceed35f4902158` passed post-merge [dual-runtime Compose run #49323395832](https://github.com/Shrulex/chain2wire-soc/actions/runs/49323395832); both DEMO and LIVE jobs completed successfully.

**Evidence boundary remains:** persistent revocation is verified against the disposable LIVE PostgreSQL stack, but it does not revoke tokens at the external identity provider or across other services. The backup scripts cover PostgreSQL only and do not automate off-host copying, S3 evidence backup, PITR, replication or host-loss recovery. The local Compose topology remains a single-node lab; production LIVE remains NO-GO. No independently label-audited real-world dataset or empirical Chain2Wire detection metric is admitted.


## 15 December 2026 — encrypted LIVE object snapshot and restore merged

PR [#191](https://github.com/Shrulex/chain2wire-soc/pull/191) merged to main as `72f31823bcd1806361882c845bb4e609baaa21fa` (implementation head `917553e87a3702e783f81ca6c22e2e61e16d86a`). It adds a bounded archive for currently visible objects under the canonical LIVE raw and evidence SHA-256 prefixes. The backup streams object bytes through TAR/gzip and the real `age` CLI; it validates metadata and actual object bytes against content-addressed keys, writes an encrypted archive plus SHA-256 sidecar, and refuses to overwrite existing output. Restore verifies the sidecar, age authentication, manifest, canonical bucket/key scope, member type/size and every object digest before any destination write. It then restores additively and idempotently; existing destination bytes are verified and never overwritten or deleted.

Exact-head evidence:
- [CPU/contract CI and real age crypto round-trip](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554269): passed. The `age-crypto-roundtrip` job installed `age` and `age-keygen`, required both, exercised encryption/decryption and rejected a wrong key.
- [Python and dashboard dependency-security audits](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554204): passed.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49388554372): DEMO and LIVE jobs passed. LIVE exercised encrypted object snapshot, wrong-key rejection before restore, correct-key additive restore and content re-verification through the application role.
- Post-merge [main dual-runtime Compose run #49389567936](https://github.com/Shrulex/chain2wire-soc/actions/runs/49389567936): DEMO and LIVE jobs passed.

The archive captures only objects visible at snapshot time under the two canonical LIVE prefixes. It does not preserve S3 version IDs/delete-marker history or recover keys already hidden by delete markers; it does not back up Kafka offsets, secrets, PKI or deployment configuration, and it does not automate off-host transfer or independent age-key custody. The Compose helper is resource-capped and is a local-lab operator utility, not an independently operated backup service. Production LIVE remains NO-GO. The research boundary is unchanged: no real-world dataset is admitted and no detection-performance metric is claimed.


## PR #192 — shared DEMO/SOC worker offset fail-stop — 15 December 2026

PR [#192](https://github.com/Shrulex/chain2wire-soc/pull/192) merged to main as `9f5684171f1b67e444f865dbb810147b901d0b85` (exact PR head `17b8fbe1b19ca80271c008cf98f33483543f43cf`). The shared `services/soc/stream_worker.py` previously logged a failed Kafka offset rewind and continued polling. A later commit could move the partition's committed offset beyond an unprocessed record. It now sets the stop event and raises a fatal error when the rewind fails, matching the fail-stop invariant already present in the LIVE worker.

The regression test injects both a processing/storage failure and a broker failure during `seek()`. It asserts that the worker raises, the stop event is set, only one poll occurs, no commit occurs, the original offset is sought once, and the consumer closes.

Exact PR-head validation:
- [CPU/contract CI and real age crypto](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178411): passed.
- [Python and dashboard dependency-security audits](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178541): passed.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49587178427): both LIVE and DEMO jobs passed.

This closes the shared-worker parity gap for the tested failed-rewind path. It does not test Redpanda outage/recovery, partition revocation/rebalance, uncertain broker acknowledgements, arbitrary worker termination, sustained backpressure or multi-node Kafka HA.


## 16 December 2026 — Redpanda recovery and ambiguous-ack replay

PR [#195](https://github.com/Shrulex/chain2wire-soc/pull/195) merged as `d6412ad6a539862ec50df2daa094ce5c17675631`. Its mode-scoped Compose sequence pauses the selected worker, queues a synthetic record, stops only that project's Redpanda broker, resumes the worker and confirms the record is not yet durable. After Redpanda restarts and its health check passes, DEMO completes the simulator/broker/ingestion stages while remaining DRY_RUN; LIVE persists exactly one event with the original raw SHA-256. Both workers reconnect without their containers restarting.

PR #195 exact-head checks passed: [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181158), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181071) and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49698181126); both DEMO and LIVE jobs passed.

PR [#197](https://github.com/Shrulex/chain2wire-soc/pull/197) merged as `60e2954b0eabb4a010b557da342e9c1bcf83cc57`. Its LIVE worker unit test simulates a commit-ack timeout after persistence, seeks the original partition/offset, redelivers the same event, and verifies that idempotent persistence stores one record while the retry commit succeeds. Exact-head [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699369863), including age crypto, and [dependency-security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699370046) passed.

## PR #198 — compensating cleanup after partial Docker failures

PR [#198](https://github.com/Shrulex/chain2wire-soc/pull/198) merged to main as `b33c10a85b04ae6b6d1882429785a6d356e1ada6`. The Compose fault-injection helper now marks pause/stop as attempted before invoking Docker and uses nested cleanup so a worker unpause is still attempted even if broker restoration fails. Tests cover partial pause and partial broker-stop failures. Exact-head [CPU CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576710), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576650) and [dual-runtime Compose](https://github.com/Shrulex/chain2wire-soc/actions/runs/49699576657) passed, with both DEMO and LIVE jobs successful.

Evidence ceiling: PR #195 is a single-node stop/start drill, not broker replication, leader election or group rebalance acceptance. PR #197 is deterministic unit-level fault injection, not a real broker crash between commit application and acknowledgement; transport remains at-least-once. PR #198 improves CI fault-injection cleanup, not production worker failover. Off-host DR, multi-broker HA, partition rebalances, sustained backpressure and real-data detection remain open.


## PR #200 — real consumer-group rebalance and offset replay — 16 December 2026

PR [#200](https://github.com/Shrulex/chain2wire-soc/pull/200) merged to main as `c92721d578da6649502c603f1a4aa41aea31a586` (exact PR head `32099303251562c3e3d930b8a65cd264b76cb2da`). The Compose verifier starts a short-lived second consumer inside the selected mode's worker service container, reusing the same worker mTLS identity, topic and consumer-group ID; no new principal or ACL is created. It requires the new member to receive a strict subset of the topic's three partitions, publishes synthetic records, verifies the probe consumes one expected record with auto-commit disabled and zero explicit commits, then closes the probe. The original worker must reclaim the group and persist/ingest the complete test batch exactly once.

The exact DEMO evidence artifact reports group `chain2wire-demo-worker-v1`, partitions 0 and 1 of 3 assigned to the probe, one expected record consumed without commit, four completed runs, and all 15 expected record IDs ingested exactly once; the worker did not restart and SOAR execution remained false. The exact LIVE evidence artifact reports group `chain2wire-live-worker-v1`, partitions 0 and 1 of 3 assigned, one expected record consumed without commit, and all 24 LIVE event IDs persisted exactly once; the worker did not restart.

Exact PR-head checks passed:
- [CPU/contract CI and real age crypto](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393576): passed.
- [Python and dashboard dependency-security audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393552): passed.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393466): both DEMO and LIVE jobs passed and uploaded the two mode-specific evidence artifacts.

Evidence ceiling: this proves one temporary member joining/leaving a three-partition group on a single-node broker and the original worker reclaiming and draining the tested batch. It does not validate repeated rebalance churn, arbitrary partition revocation during persistence, member death without graceful close, broker leader failover, multi-broker replication or sustained backpressure. Production LIVE remains NO-GO.


## 16 December 2026 — abrupt member loss, backlog drain and dataset review governance

- **PR #203 — abrupt consumer-group member loss:** the disposable second member is SIGKILLed after it consumes an expected event with auto-commit disabled and zero explicit commits. DEMO and LIVE original workers regain group assignments and persist unique batches exactly once without restarting. Exact-head CPU, dependency and both-mode Compose runs passed.
- **PR #204 — CI credential masking:** generated dashboard smoke tokens are registered with the Actions log masker before export to later steps. The Actions log was inspected and generated random values were redacted. This hardens CI logging; it is not production secret management.
- **PR #205 — bounded backlog/drain:** two distinct synthetic bursts are queued while each real worker is paused; the API confirms accepted records are not yet durable; after unpause, every event ID must persist exactly once within a bounded timeout, with no worker container restart. The measured drain rate is a CI observation, not a Kafka lag metric or throughput SLA. Exact-head CPU/dependency and DEMO/LIVE Compose workflows passed.
- **PR #206 — dataset review provenance:** generic benchmark and GNN training gates now require manifest schema 2.0.0 with licence review, allowed-use scope, timestamped evidence references, independent label reviewers, positive/negative/unknown semantics and a named agreement metric/threshold. Training additionally requires explicit training permission. Reports retain review provenance. Exact-head CPU/real-age and dependency audits passed; the change did not admit any dataset or train any model.

**Remaining gates:** repeated rebalance churn; partition revocation during persistence; real broker crash inside the ambiguous-ack window; multi-broker leader failover; long-running backpressure/load; independent off-host database/object restore and key custody; production IdP and MFA lifecycle; independent security and browser acceptance; licensed and independently label-audited corpus; trained checkpoint and reproducible held-out research results. Production LIVE remains NO-GO.


## 23 December 2026 — latest integrated acceptance

- Full DEMO and LIVE Compose acceptance passed in [run #51408305835](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305835). The LIVE run checked 48-event backlog drain, broker/database/object-store recovery, JWT revocation persistence, non-causal Zeek/Suricata context association, stable incident identity, five evidence types, unique event IDs, SHA-256-addressed object keys, and persistence of all evidence links after PostgreSQL/API restart.
- Public Render read-only smoke passed 20/20 in [run #51407897794](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407897794): seven dashboard pages 200, API/dashboard feeds consistent, ingestion disabled (503), unauthorized candidate inventory denied (401), and four write probes rejected (405).
- CAM-LDS grouped multi-label baseline [run #51407608744](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407608744) and THEIA T3 allowlist baseline [run #51406180171](https://github.com/Shrulex/chain2wire-soc/actions/runs/51406180171) now provide reproducible public-data baseline results. They do not establish the graph/provenance thesis.
- Production LIVE remains NO-GO: no off-host host-loss restore, multi-broker HA, external IdP lifecycle, independent security review or production capacity/SLO evidence.
