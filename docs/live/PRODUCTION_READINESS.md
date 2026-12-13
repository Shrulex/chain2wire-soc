# LIVE production readiness and acceptance gates

**Current status:** LIVE and interactive DEMO source/configuration are merged into `main` (PR #146); PR [#155](https://github.com/Shrulex/chain2wire-soc/pull/155) merged fixed-tenant RLS and database/restart acceptance as `1aed46f8045548c8f220298e4ae8ba7b93dedc7a`. PR #155 passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385209), [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385076) and [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150). The full Compose jobs passed; LIVE also verified 75 actual PostgreSQL table privileges, six explicit denials, spoofed-tenant RLS read/write denial, a scratch PostgreSQL restore with matching table-count/audit-chain snapshots, and event/object integrity across orderly dependency restarts. This is basic security and recovery acceptance for the synthetic lab, not production readiness. LIVE is not hosted and remains **NO-GO for production**.

| Gate | Current evidence | Acceptance still required |
|---|---|---|
| DEMO/LIVE isolation | Shared engine; mode-scoped credentials; separate schemas/roles, buckets/prefixes, Kafka topics/ACLs/mTLS identities and DEMO epoch fencing. PR #155 added schema-bound fixed-tenant RLS, removed legacy permissive policies, and proved with the actual LIVE runtime role that session-tenant spoofing cannot read a DEMO row or insert a DEMO row into LIVE. | Cross-mode penetration/fault injection across object-store, broker/ACL, API/dashboard, simulator/reset and network paths; independent review of ACL/RLS/IAM configuration. |
| Durable ingestion | PR #155 restarted PostgreSQL, MinIO, Redpanda, worker and API after synthetic ingest; the persisted LIVE event remained readable, the raw object SHA-256 re-verified, the worker heartbeat recovered and `/live` returned HTTP 200. | Test abrupt process/container kill, power-loss equivalents, broker/database/object-store unavailability, uncertain acknowledgements, duplicate/replay and backpressure. |
| Continuous processing | The LIVE worker persisted the accepted event before the restart sequence; after Redpanda and worker restart the service recovered and the event remained visible. The separate relay runtime smoke also passed. | Abrupt outage/backpressure and duplicate delivery tests; prove offset ordering and idempotent replay across failures; inspect quarantine under malformed and poison-message loads. |
| Evidence integrity | Separate versioned buckets, content addressing, byte re-download verification and metadata-only quarantine are implemented. | Validate real provider checksums, access policies, retention approval, object version recovery and restore from an independent backup destination. |
| Database security | PR #155 tested the actual restricted LIVE role: 75 table privileges matched the expected matrix; six explicit forbidden operations were denied; fixed-tenant RLS denied spoofed read and insert attempts. A custom-format `pg_dump` restored to an ephemeral scratch database with matching table-count and audit-chain-continuity snapshots. Remote PostgreSQL requires `sslmode=verify-full` plus a CA certificate. | Validate CA/hostname enforcement against an external PostgreSQL endpoint; test independent off-host backups, PITR, encrypted key custody and disaster restoration. Repeat the privilege/RLS tests for DEMO and in deployment-specific production IAM. |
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

The 11 CPU-job skips were optional PyTorch/LangGraph tests and Foundry tests assigned to separate execution. The separate post-merge [Dual-runtime Compose integration run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318) supplies full-stack happy-path evidence: DEMO scenario completion and LIVE synthetic ingest, object hash, worker persistence, PostgreSQL event read-back and dashboard HTTP response. It is not a browser-interaction test, failure/recovery exercise, cross-mode penetration test, backup restore, hostile-code isolation proof or detection-effectiveness benchmark.

## Post-merge Compose integration evidence

Run [#49124257318](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318) executed two independent jobs on GitHub-hosted Docker runners:

- **Interactive DEMO:** built and started PostgreSQL, S3-compatible storage, Redpanda, migration/runtime-role initialization, worker, API and dashboard. The verifier confirmed `SOC_MODE=demo`, `tenant_id=DEMO`, PostgreSQL backend, four inert scenarios, simulator/broker/ingestion stages, successful run completion, `DRY_RUN` with no execution, and HTTP 200 from `/demo-lab`.
- **LIVE:** built and started its separate PostgreSQL, S3-compatible storage, Redpanda, migration/runtime-role initialization, worker, API and dashboard. The verifier generated a short-lived CI JWT, submitted one synthetic Suricata-style record, checked the raw object SHA-256, read the corresponding event after worker persistence into the LIVE PostgreSQL event store, observed a healthy worker heartbeat and received HTTP 200 from `/live`.
- Both jobs verified that API and dashboard host ports were bound to `127.0.0.1`. They removed their ephemeral `.env` files, test PKI and Compose volumes after the run; artifacts were retained for seven days.

**What this proves:** the declared local deployment profiles can build, start and complete these bounded synthetic happy paths on the recorded runner. It does not prove cross-tenant attack resistance, outage recovery, backup restore, long-duration reliability, browser interaction, external identity integration or real-data detection performance.

## PR #155 security and recovery acceptance

The following results passed on exact PR #155 head `f85d89aff3325675b0636488e5ab82b63c5f566d`:

- [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385209) — success.
- [Dependency Security Audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385076) — success.
- [Dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150) — DEMO and LIVE jobs both successful.
- The new checksum-pinned migration drops legacy policies and hard-binds each SOC schema's RLS policy to its selected tenant; RLS is enabled and forced on seven SOC tables.
- The LIVE verifier confirmed the runtime role is not superuser, cannot create databases or roles, does not inherit another role and cannot bypass RLS. It checked 75 table privilege combinations and confirmed six forbidden operations fail.
- With the actual LIVE runtime role, a transaction that changed `app.soc_tenant` to DEMO still could not read the DEMO sentinel or insert a DEMO-tagged row into LIVE.
- A PostgreSQL custom-format dump was restored into a temporary scratch database. The source/restore table-count snapshot and audit-chain continuity snapshot matched; the dump was SHA-256 recorded. This is not an off-host backup, independent storage restore, PITR or disaster-recovery proof.
- After LIVE ingestion, PostgreSQL, MinIO, Redpanda, worker and API were restarted. The event survived, the content-addressed raw object's SHA-256 re-verified, the worker heartbeat recovered and `/live` returned HTTP 200. DEMO's complete integration job passed in the same run.

The evidence is recorded by [workflow run #49147385150](https://github.com/Shrulex/chain2wire-soc/actions/runs/49147385150). All CI databases, credentials, test PKI and Compose volumes were ephemeral and destroyed after each job.

## Important claims boundary

Do not report production telemetry coverage, real-world detection precision/recall/FPR, malicious-code isolation, autonomous remediation, enterprise availability, HA or compliance certification. The system has no customer telemetry, no hosted durable database/object store/worker, no production identity provider configured, no independently audited LIVE benchmark corpus, no VM-grade hostile-code sandbox and no executing response adapters.

The zero-purchase constraint is preserved. No paid Render resources, managed database, worker, broker, object store, plan upgrades, payment method or paid runner were provisioned. The public Render DEMO must not receive LIVE telemetry.

## Remaining acceptance work

1. Perform cross-mode denial testing across the full broker/ACL, object-store, API/dashboard, simulator/reset and network boundaries, extending beyond the already verified PostgreSQL RLS controls.
2. Inject abrupt DB, object-store and broker outages, duplicate delivery, worker termination and backpressure; verify replay/idempotency and offset ordering.
3. Validate remote PostgreSQL CA/hostname enforcement and production-specific grants/RLS using deployment identities.
4. Test off-host encrypted backups, object-store backup/restore, PITR and complete disaster recovery into an independent environment; preserve key custody and recovery-point evidence.
5. Validate a trusted external identity-provider JWT flow, including issuer, audience, tenant, role, expiry, not-before, JWKS/key rotation and revocation.
6. Run browser-level DEMO/LIVE acceptance and independent security review.
7. Admit a licensed, authorised and independently labelled dataset before training or reporting detection metrics; preserve negative results and limitations.

**Go/no-go:** the merged codebase is suitable for continued research development and controlled lab validation. It is not approved for production use until the applicable gates above are demonstrated with reproducible evidence.
