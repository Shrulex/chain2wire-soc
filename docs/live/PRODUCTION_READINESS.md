# LIVE production readiness and acceptance gates

**Current status:** Phase 1 source implementation and local Compose topology are on the isolated live-phase1-durable-ingestion-worker branch. They are not yet merged, built, run against the full local dependency stack or deployed. This file is a gate register, not a claim that production is ready.

| Gate | Current evidence | Acceptance required before claiming production-ready |
|---|---|---|
| DEMO/LIVE isolation | Separate app, Postgres schema, buckets, Kafka topic namespace, broker principals and read-only dashboard proxy are implemented | Integration test proves writes and reads in each plane cannot see the other; public DEMO deployment remains unchanged |
| Durable ingestion | FastAPI raw upload and typed alert paths publish to the LIVE Kafka topic | End-to-end test against running Postgres, MinIO and Redpanda, including retries, partial broker failure, oversized input and duplicate/conflicting IDs |
| Continuous processing | Worker uses manual offsets, strict validation, DLQ and synchronous post-commit acknowledgement | Live broker outage and database/object-store outage fault injection; restart and partition reprocessing test; prove no offset loss |
| Evidence integrity | Versioned S3/MinIO bucket, SHA-256 content addressing, byte re-download verification, metadata-only DLQ | Provider-specific checksum/object-lock test, restore test, access-policy review, retention approval and audit-chain verification |
| Database security | LIVE-only tables have tenant checks; audit log has immutable trigger; migrations have checksums and advisory lock | Separate migration/runtime roles, least-privilege grants, RLS or equivalent isolation review, TLS, backup/PITR and restore evidence |
| Sandbox isolation | Existing M4 accepts only fixed synthetic fixtures; new static artifact metadata scanner accepts stdin bytes and never extracts/executes; Docker containers share host kernel | Before arbitrary code execution, production requires dedicated microVMs or independently assessed hardened runtime, external default-deny egress, ephemeral worker disks, no host/socket mounts, adversarial escape testing and independent review |
| SOAR | Tested policy engine, durable PostgreSQL audit and rolling-hour rate-limit ledger; all plans are DRY_RUN, high-impact playbooks disabled, global enforcement false, no adapter/approval authority is registered | Introduce and independently assess a real identity/approval authority, idempotent vendor adapters, rollback/kill switches and integration tests against each target system before enabling enforcement |
| Detection evaluation | Real-telemetry evaluator now enforces authorisation/license/label attestations, dataset hashes, chronological non-overlap, group disjointness and measured test latency; current fixtures are test-only | Still requires a genuinely authorised and independently labelled real dataset plus reviewed owner approvals; no production precision, recall, FPR or latency results exist yet |
| Hosted operations | Local Compose only; hosted Free demo remains read-only | Paid/approved managed infrastructure or customer-owned infrastructure, secrets, TLS, monitoring, backups, HA, incident procedures and recovery rehearsal |

## Important claims boundary

The current branch has no authorised customer telemetry, no deployment secrets, no provisioned durable cloud database/object store/worker, no validated VM-grade arbitrary-code sandbox, no approved production SOAR action adapters/identity authority, and no independently audited LIVE benchmark corpus. Consequently, do not report production telemetry coverage, production detection precision/recall/FPR, malicious-code isolation, automated remediation or an availability SLA.

The user's no-purchase preference is respected. Until an approved external runtime and security credentials exist, the correct operational target is the local isolated Compose integration lab and its deterministic tests—not the hosted Render DEMO.


Additional Phase 2 details are documented in [SOAR, evaluation and sandbox controls](SOAR_EVALUATION_AND_SANDBOX.md). The static artifact scanner is metadata-only and the benchmark admission tests use synthetic test fixtures; neither is evidence of production malware verdicts or real-world model quality.
