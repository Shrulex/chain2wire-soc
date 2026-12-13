# LIVE production readiness and acceptance gates

**Current status:** LIVE and interactive DEMO source/configuration are merged into `main` by PR #146 (squash commit `0c9409bf3dcfe273fbf49011e593b3a506f90705`). All eight configured GitHub Actions workflows passed on exact PR head `788a24dd3ddf51cb0131a98bf85db877ec972b4d`; the CPU/contract suite reported **652 passed, 11 skipped, 1 warning**. This is source/CI validation, not proof that the full Compose topology has been operated end-to-end. LIVE is not deployed to a cloud environment and remains **NO-GO for production**.

| Gate | Current evidence | Acceptance still required |
|---|---|---|
| DEMO/LIVE isolation | Shared SOC engine, mode-scoped credentials, separate schemas/roles, buckets/prefixes, Kafka topics/ACLs/mTLS principals, dashboard/API proxies and DEMO epoch fencing are implemented. Relevant config and negative-contract tests passed in PR #146 CI. | Full-stack cross-mode fault injection against running Postgres, MinIO and Redpanda; inspect actual network reachability, ACL/RLS behaviour and reset effects. |
| Durable ingestion | LIVE FastAPI API, continuous Kafka worker, PostgreSQL repository, content-addressed S3-compatible storage and downloaded-byte SHA-256 verification are implemented. | Run the full Compose ingest→broker→worker→Postgres/object-store→dashboard path and verify persistence across restart. |
| Continuous processing | Manual offsets, retry/idempotency, quarantine and post-persistence offset acknowledgement are implemented; the configured relay runtime smoke workflow passed. | Exercise the new LIVE worker with live Postgres/MinIO/Redpanda outage and restart injection; prove no lost acknowledged event or offset advance before persistence. |
| Evidence integrity | Separate versioned buckets, content addressing, byte re-download verification and metadata-only quarantine are implemented. | Validate real provider checksums, access policies, retention approval, object version recovery and restore from an independent backup destination. |
| Database security | Schema/tenant constraints, RLS policy definitions, runtime roles, append-only audit triggers and hash-chain verification are implemented. Remote PostgreSQL requires `sslmode=verify-full` plus a CA certificate. Static privilege regression tests and configuration tests passed. | Execute migrations and the runtime-role script against a real PostgreSQL instance; test grants/RLS with actual runtime identities; verify certificate/hostname validation and backup/PITR restore. |
| Sandbox isolation | Bounded static ZIP/TAR inspection does not extract or execute package contents. | This is not arbitrary hostile-code execution, a malware verdict or an escape-proof sandbox. A production code-execution boundary needs an independently reviewed microVM/gVisor-class design and adversarial escape testing. |
| Case management | LIVE case fields are separate from the immutable machine I-C-J verdict; role-gated case updates are audited. | Validate full case lifecycle, concurrent updates, audit behaviour and the UI against a running LIVE database. |
| SOAR | JWT-gated plan generation, per-playbook controls, rate limits and audit hooks are implemented; plans are DRY_RUN and no execution adapter is enabled. | External approval authority, vendor adapters, rollback/kill-switch tests and operator approval are missing. No response action is executed. |
| Detection evaluation | Normalizers, exact-reference provenance, deterministic triage, optional model plumbing and synthetic scenarios exist. Eight configured CI workflows passed, including public source/compatibility admission checks. | No balanced, independently reviewed real telemetry corpus or trained checkpoint is admitted. No real-world precision/recall/FPR/AUROC/latency results are available. |
| Hosted operations | Existing Render Free deployment remains the older read-only synthetic showcase. The new DEMO/LIVE Compose profiles are local deployment targets only. | Hosted LIVE requires approved durable infrastructure, external identity, TLS, monitoring, off-host backups, recovery exercises and independent security review. |

## Exact-head CI evidence

The following runs passed on PR #146 head `788a24dd3ddf51cb0131a98bf85db877ec972b4d`:

- [Chain2Wire-SOC CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100249) — 652 passed, 11 skipped, 1 warning.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100222).
- [Live Relay Runtime Smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100219).
- [Real public telemetry input smoke](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100204).
- [Live malicious package manifest compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100355).
- [Live CISA KEV feed compatibility](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100214).
- [OpenSSF malicious package dataset admission](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100277).
- [SmartBugs Curated parser preflight](https://github.com/Shrulex/chain2wire-soc/actions/runs/49115100255).

The 11 CPU-job skips were optional PyTorch/LangGraph tests and Docker/Foundry tests intentionally assigned to separate integration execution. These successful workflows do not prove the full LIVE Compose runtime, browser workflow, PostgreSQL privilege application, backup recovery, hostile-code isolation or detection effectiveness.

## Important claims boundary

Do not report production telemetry coverage, real-world detection precision/recall/FPR, malicious-code isolation, autonomous remediation, enterprise availability, HA or compliance certification. The system has no customer telemetry, no hosted durable database/object store/worker, no production identity provider configured, no independently audited LIVE benchmark corpus, no VM-grade hostile-code sandbox and no executing response adapters.

The zero-purchase constraint is preserved. No paid Render resources, managed database, worker, broker, object store, plan upgrades, payment method or paid runner were provisioned. The public Render DEMO must not receive LIVE telemetry.

## Remaining acceptance work

1. On a Docker-capable Linux/WSL host with adequate disk and RAM, start the interactive DEMO and LIVE profiles separately using `docs/live/OPERATIONS.md`.
2. Execute cross-mode access-denial tests against running databases, buckets, topics, dashboard routes and reset operations.
3. Run the LIVE API/worker against real local PostgreSQL, MinIO and Redpanda containers; inject DB, object-store and broker outages, then restart services and inspect offsets/replay.
4. Execute `scripts/create_soc_runtime_role.sh` against PostgreSQL and test the grants with actual runtime credentials; verify external PostgreSQL CA/hostname enforcement.
5. Perform backup and restore to a separate destination and compare database/object integrity and audit-chain verification.
6. Validate a real trusted identity-provider JWT flow; verify issuer, audience, tenant, role, expiry, not-before, key rotation and revocation handling.
7. Run browser-level DEMO/LIVE acceptance tests and independent security review.
8. Admit a licensed, authorised and independently labelled dataset before training or reporting detection metrics; preserve negative results and limitations.

**Go/no-go:** the merged codebase is suitable for continued research development and controlled lab validation. It is not approved for production use until the applicable gates above are demonstrated with reproducible evidence.
