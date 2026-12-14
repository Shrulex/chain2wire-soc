# Reconciliation of the baseline deep-research report

**Review date:** 14 December 2026  
**Application main baseline:** 4cb6b3fcc254bd1adbe3474c351145d9e10d4e34  
**Source:** the uploaded deep-research-report (13 December 2026), read as the engineering baseline before the consolidated DEMO/LIVE and database/security work.

## Purpose and interpretation

The baseline report accurately characterised the then-current project as a small research/demo prototype. It highlighted critical areas that did not yet have evidence: persistence, authentication, tenant separation, encrypted transport, auditability, normalization, case workflow, recovery, monitoring, scale and hostile-code isolation.

That report predates the merged implementation of PR #146 and subsequent security/recovery PRs #155, #158 and #159. Its original assertions must not be repeated as descriptions of the current code without checking the later evidence. Equally, the later merges do not convert this research platform into a production SIEM. This document maps each major original finding to the current state and remaining gate.

## Gap-by-gap reconciliation

| Baseline finding | Change since baseline | Current evidence | Remaining gap |
|---|---|---|---|
| SQLite-only persistence and loss on restart | LIVE now uses PostgreSQL plus S3-compatible evidence storage; DEMO and legacy local modes remain distinct | PR #146 dual-runtime Compose checks; PR #155 database restore/restart; PR #159 S3 object recovery | No HA, independent off-host backup, PITR or region-loss recovery. Render remains read-only/ephemeral. |
| No RBAC, user identity or tenant separation | LIVE JWT/RBAC contract, separate service identities, fixed-tenant PostgreSQL RLS and role-specific grants; DEMO separate tokens/RLS | PR #155/#158 runtime role and tenant spoof-denial checks | External IdP production acceptance, tenant security review across broker/object/API/dashboard/network and credential lifecycle in a real environment. |
| No encrypted transport or secret separation | LIVE broker mTLS/ACL identities, mode-specific credentials and remote PostgreSQL TLS verification requirements | PR #146 dual-runtime tests; TLS settings regression contracts | Deployment CA/key custody, production ingress/TLS and independent transport assessment. |
| No audit trail or immutable evidence | LIVE audit/case records, event/evidence hash handling and S3 evidence separation now exist | Runtime and unit/Compose tests on merged profiles | No independently hosted WORM/object-lock guarantee; no compliance certification or external tamper audit. |
| Narrow JSON-only normalization | Typed adapters and normalization for supported sources, including Zeek, Suricata/EVE, GitHub-related records and OCSF mapping tests | CPU contract suite and real telemetry input smoke | Not arbitrary CEF/ECS/EVTX coverage; schema registry and broad production telemetry compatibility are absent. Unsupported fields/sources remain out of scope. |
| No usable alert/case lifecycle | LIVE case workflow with statuses, assignment, evidence trail and audit history; DEMO timeline | PR #146 CPU and Compose checks | Human-factor UX, browser-level examiner acceptance and integrations with external ITSM tools not validated. |
| No threat intelligence | CISA KEV, pinned OpenSSF Malicious Packages and Datadog positive-only package metadata context | Feed compatibility and dataset-admission workflows | No comprehensive STIX/TAXII/MISP integration. Positive-only sources cannot establish classifier performance or prove benignness. |
| No SOAR or external response | Guarded DRY_RUN SOAR planning and DEMO inert simulator | Contract tests and Compose path checks | No live action adapter or autonomous containment. This is intentional until safety/reliability gates are met. |
| No strong arbitrary-code sandbox | The verifier is now explicit about typed results and fixed repository-owned Docker/strace and Foundry fixtures | Named M4 tests | Still not VM-grade isolation. Do not run arbitrary third-party packages, real malware or hostile payloads. A microVM/remote-isolation project needs separate threat model and review. |
| No internal observability or load proof | Request logging, health checks and selected worker/relay integration telemetry exist | CPU/Compose/relay workflow evidence | Full metrics/SLOs, sustained throughput/backpressure/failover tests and alerting for service-of-service failure remain incomplete. |
| No database/object recovery process | LIVE database scratch restore/restart and S3-compatible synthetic evidence-object restore path now tested | PR #155 and #159 ephemeral Compose runs | Same-cluster/same-object-store recovery only. Off-host credentials/media, PITR, independent restore target and disaster recovery objectives are not validated. |
| Single-instance architecture and no HA | Compose lab roles separate API, worker, database, broker and object store | Named dual-runtime Compose tests | No multi-node HA, replicated broker quorum, autoscaling, sustained horizontal scaling or throughput SLA. |
| Weak API hardening | Request body limits, rate limits, auth boundaries, same-origin/CSRF checks on dashboard POST proxies and schema validation have been added | CPU tests and integration checks | Independent penetration testing, broad fuzzing and production ingress/WAF configuration remain. |
| No privacy/retention governance | Payload minimization and source/evidence hashes are retained on several paths; operational docs define data boundaries | Unit/regression tests and docs | Formal retention/deletion lifecycle, legal/privacy review and production data-controller obligations remain. |
| No meaningful research differentiator | The central hypothesis is now explicit: compare exact identity/evidence correlation and deterministic verification with weaker correlation and text-only triage | H1–H5 preregistration and 20-paper IEEE shortlist | Novelty and performance are unproven until independent datasets, group/time splits, held-out baselines and uncertainty reporting are complete. |

## Updated product/research position

Chain2Wire should be positioned as a **research SOC framework for evidence-governed supply-chain and cross-source investigation**, not as a replacement for Wazuh, Elastic Security, Splunk, Sentinel, Security Onion or Graylog. These established platforms have broader ingestion, analytics, ecosystem and operational maturity. The project’s defensible research niche is narrower: testing how typed provenance references and deterministic verifier evidence affect cross-layer investigation quality and auditability.

The current code does not justify a claim of enterprise scale, 24×7 availability, HA, regulatory compliance, real-world detection performance or production readiness. The comparison should be framed as a research contribution within a larger ecosystem, not as a vendor-style head-to-head replacement claim.

## Priorities translated into acceptance gates

1. **Cross-mode adversarial boundary test:** broker, bucket/prefix, API, dashboard proxy, reset and network boundaries. Demonstrate both allowed and denied paths for DEMO and LIVE principals.
2. **Failure semantics:** kill/restart DB, broker, object storage and worker during ingestion; inject duplicates, delay, retry, backpressure and malformed records; prove idempotency and commit ordering.
3. **Independent disaster recovery:** encrypt and store backups off-host under separate credentials; restore PostgreSQL and object evidence to a separate target; measure RPO/RTO and preserve checksums.
4. **Identity-provider integration:** validate issuer, audience, tenant, roles, expiry, not-before, JWKS rotation and revocation.
5. **Operational load profile:** measure sustained ingress/throughput, queue lag, worker latency, storage growth, API p95/p99, resource use and recovery under a documented bounded test. Do not infer throughput from functional tests.
6. **Research admission and evaluation:** rights-cleared corpus, audited labels, group/time split, baseline models, raw held-out predictions, uncertainty and failure analysis.
7. **Hostile-code boundary:** keep untrusted code execution disabled until separately isolated VM/microVM or remote disposable worker passes an independent security review.

## Final decision

The original baseline report was a valid description of an earlier prototype, but it is no longer an accurate description of the merged repository in every implementation detail. The later engineering has materially closed several architectural gaps. The remaining gates are still substantial, especially independent recovery, HA/load, external identity, cross-mode adversarial testing, VM-grade isolation and empirical research.

**Controlled research/lab GO. Production/live customer telemetry NO-GO. Empirical detection claims NO-GO until qualifying data and experiments exist.**


## Recovery finding updated after PR #161 merge

PR #161 has merged at `4cb6b3fcc254bd1adbe3474c351145d9e10d4e34`. It corrected the workers' kafka-python commit/seek API usage and added exact-mode fault injection for DEMO and LIVE. The latest PR head passed CPU/contract CI, dependency audit and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285). Both mode jobs passed. The test queues a real message, stops only that mode's PostgreSQL dependency, observes offset retention, restores the database and proves replay; LIVE additionally checks duplicate upload processing with exactly one event for the original raw SHA-256.

Therefore the baseline report's general recovery warning has been partially remediated further: selected PostgreSQL outage/replay and duplicate-idempotency paths are now demonstrated. It remains incorrect to infer full disaster recovery or arbitrary failure tolerance. Broker/object-store outage, forced worker termination, backpressure/long-run behavior, independent off-host backup/PITR and recovery objectives remain unverified.


## Research data feasibility addendum — 14 December 2026

The OpTC source-level audit establishes a promising endpoint/network/bridge schema but not an admitted cross-layer benchmark. Its eCAR-BRO `bro-id` bridge must be profiled against pinned BRO files; the official errata on duplicate process objects, missing module hashes, FLOW-OPEN acuity and path formats must be represented. The ground-truth PDF has not been transcribed into exact telemetry IDs, and no file hashes or subset are available yet. See [the OpTC feasibility gate](OPTC_FEASIBILITY_GATE_2026-12-14.md).

DIVE labels are documented as Power-based multi-tool aggregates plus post-hoc validation, not independent exploit-confirmed labels. The dataset, framework code and paper have different licences; see the candidate screen. No DIVE model result or OpTC detection metric is claimed.
