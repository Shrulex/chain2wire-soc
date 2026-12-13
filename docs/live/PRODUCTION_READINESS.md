# LIVE production readiness and acceptance gates

**Current status:** Phase 1 source implementation and local Compose topology are on the isolated live-phase1-durable-ingestion-worker branch. They are not yet merged, built, run against the full local dependency stack or deployed. This file is a gate register, not a claim that production is ready.

| Gate | Current evidence | Acceptance required before claiming production-ready |
|---|---|---|
| DEMO/LIVE isolation | Separate app, Postgres schema, buckets, Kafka topic namespace, broker principals and read-only dashboard proxy are implemented | Integration test proves writes and reads in each plane cannot see the other; public DEMO deployment remains unchanged |
| Durable ingestion | FastAPI raw upload and typed alert paths publish to the LIVE Kafka topic | End-to-end test against running Postgres, MinIO and Redpanda, including retries, partial broker failure, oversized input and duplicate/conflicting IDs |
| Continuous processing | Worker uses manual offsets, strict validation, DLQ and synchronous post-commit acknowledgement | Live broker outage and database/object-store outage fault injection; restart and partition reprocessing test; prove no offset loss |
| Evidence integrity | Versioned S3/MinIO bucket, SHA-256 content addressing, byte re-download verification, metadata-only DLQ | Provider-specific checksum/object-lock test, restore test, access-policy review, retention approval and audit-chain verification |
| Database security | LIVE-only tables have tenant checks; audit log has immutable trigger; migrations have checksums and advisory lock | Separate migration/runtime roles, least-privilege grants, RLS or equivalent isolation review, TLS, backup/PITR and restore evidence |
| Sandbox isolation | Existing M4 accepts only fixed synthetic fixtures; Docker containers share the host kernel | Production execution requires a dedicated VM/microVM or hardened sandbox platform, default-deny egress, fresh ephemeral workers, resource controls, no host/socket mounts, adversarial escape testing and independent review |
| SOAR | No production response integration is enabled in the LIVE API or dashboard | Typed action registry, per-playbook enable switch, dry-run default, RBAC, explicit approval for high-impact actions, idempotency, blast-radius/rate caps, rollback and immutable action audit; integration tests against a lab adapter |
| Detection evaluation | Existing M6 metrics are synthetic; M7 generic evaluator requires admitted manifests | Licensed, independently labelled real telemetry corpus; signed manifest/hash and label audit; group/chronological split; held-out test precision, recall, FPR and latency with uncertainty intervals; no metrics from synthetic fixtures |
| Hosted operations | Local Compose only; hosted Free demo remains read-only | Paid/approved managed infrastructure or customer-owned infrastructure, secrets, TLS, monitoring, backups, HA, incident procedures and recovery rehearsal |

## Important claims boundary

The current branch has no authorised customer telemetry, no deployment secrets, no provisioned durable cloud database/object store/worker, no validated VM-grade arbitrary-code sandbox, no executing response adapters, and no independently audited LIVE benchmark corpus. Consequently, do not report production telemetry coverage, production detection precision/recall/FPR, malicious-code isolation, automated remediation or an availability SLA.

The user's no-purchase preference is respected. Until an approved external runtime and security credentials exist, the correct operational target is the local isolated Compose integration lab and its deterministic tests—not the hosted Render DEMO.
