# LIVE production readiness and acceptance gates

**Current status:** Phase 1 source implementation and local Compose topology are on the isolated live-phase1-durable-ingestion-worker branch. They are not yet merged, built, run against the full local dependency stack or deployed. This file is a gate register, not a claim that production is ready.

| Gate | Current evidence | Acceptance required before claiming production-ready |
|---|---|---|
| DEMO/LIVE isolation | Shared SOC engine; separate PostgreSQL schemas/roles, S3 buckets/prefixes, Kafka topics/ACLs/mTLS principals and separate dashboards/API proxies. DEMO run epoch prevents stale queue messages after reset. | Still requires full-stack fault-injection proving no cross-tenant access and verification of production IAM/RLS configuration; hosted Render DEMO remains unchanged. |
| Durable ingestion | Separate LIVE FastAPI API + continuous Kafka worker, PostgreSQL repository and content-addressed S3 object storage with downloaded-byte hash verification; offset commits are post-persistence. | Full-stack Postgres/MinIO/Redpanda integration, broker restart/recovery, DB outage, DLQ fault injection, backup and restore exercises are still required. |
| Continuous processing | Worker uses manual offsets, strict validation, DLQ and synchronous post-commit acknowledgement | Live broker outage and database/object-store outage fault injection; restart and partition reprocessing test; prove no offset loss |
| Evidence integrity | Versioned S3/MinIO bucket, SHA-256 content addressing, byte re-download verification, metadata-only DLQ | Provider-specific checksum/object-lock test, restore test, access-policy review, retention approval and audit-chain verification |
| Database security | Separate DEMO/LIVE schemas, FORCE RLS policies, NOBYPASSRLS runtime roles and append-only hash-chained audit entries; versioned/checksummed migrations. | Independent role/RLS audit, DB TLS, production PITR/backups, restore proof and off-host audit-log anchoring are still required. |
| Sandbox isolation | Optional static ZIP/TAR metadata inspector reads bounded bytes on stdin, never extracts or executes; Docker profile has no network/capabilities/host mounts. | This is not a malware verdict or hostile-code execution boundary. Production arbitrary-code execution still requires a separately reviewed microVM/gVisor-class boundary and escape testing. |
| Case management | LIVE case table now separates immutable I-C-J verdict from severity, SLA, assignment and analyst workflow state; duplicate semantic alerts get a dedup key; case changes are JWT-gated and audited. | DB migration execution, concurrent update tests, SLA policy approval and complete analyst case lifecycle UI/reports still require full integration validation. |
| SOAR | JWT-gated dry-run plan endpoint, per-playbook controls, PostgreSQL rate limits and hash-chained audit; high-impact playbooks disabled and no execution endpoint/adapter. | External approval authority, idempotent vendor adapters, tested rollback/kill switches, independent authorization tests and operator sign-off are missing. No enforcement is enabled. |
| Detection evaluation | ECS, Suricata EVE and CI webhook normalization adapters; optional versioned GNN candidate score plumbing; Demo scenarios are inert fixtures. | No checkpoint is bundled and no independently reviewed licensed real telemetry corpus has been supplied. No real-world precision/recall/FPR/AUROC/latency claims are available. |
| Hosted operations | Local Compose only; hosted Free demo remains read-only | Paid/approved managed infrastructure or customer-owned infrastructure, secrets, TLS, monitoring, backups, HA, incident procedures and recovery rehearsal |

## Important claims boundary

The current branch has no authorised customer telemetry, no deployment secrets, no provisioned durable cloud database/object store/worker, no validated VM-grade arbitrary-code sandbox, no executing response adapters, and no independently audited LIVE benchmark corpus. Consequently, do not report production telemetry coverage, production detection precision/recall/FPR, malicious-code isolation, automated remediation or an availability SLA.

The user's no-purchase preference is respected. Until an approved external runtime and security credentials exist, the correct operational target is the local isolated Compose integration lab and its deterministic tests—not the hosted Render DEMO.


## Updated implementation state

The interactive examiner profile is implemented in `compose.demo.yaml`, with an optional Caddy HTTPS overlay in `compose.demo.public.yaml`, Dashboard `/demo-lab`, a CLI (`python -m services.soc.demo_cli`), and a DEMO epoch-fenced reset. The production LIVE API uses tenant-bound HS256 JWT verification when deployed, and the LIVE dashboard forwards short-lived operator JWTs. Analyst case workflow fields (case status, assignment, severity, SLA) are now distinct from the I-C-J machine verdict and case updates are audited.

These are code/configuration additions, not proof of production operation. GitHub Actions on the current branch have not yet provided a valid completed test execution: recent workflow attempts returned failed jobs with no runner step records/logs. Local Compose startup, database/object-store migration, inter-container mTLS, reset/failure injection, TLS to API/PostgreSQL, and object-store offsite recovery remain unverified from this environment. Keep PR #143 as draft until real checks and a full local integration run succeed.


The separate static-inspection utility and authorised real-telemetry admission gate are available at `services/live/artifact_sandbox.py` and `eval/real_telemetry.py`. Their software tests use synthetic fixtures only; the system has not been evaluated against an independently approved real-world labelled corpus.
