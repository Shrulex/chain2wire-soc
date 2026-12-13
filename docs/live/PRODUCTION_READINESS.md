# LIVE production readiness and acceptance gates

**Current status:** LIVE and interactive DEMO source/configuration are merged into `main` by PR #146 (squash commit `0c9409bf3dcfe273fbf49011e593b3a506f90705`). All eight configured GitHub Actions workflows passed on exact PR head `788a24dd3ddf51cb0131a98bf85db877ec972b4d`; the CPU/contract suite reported **652 passed, 11 skipped, 1 warning**. Post-merge [Dual-runtime Compose integration run #5](https://github.com/Shrulex/chain2wire-soc/actions/runs/49124257318) started both full profiles on ephemeral GitHub-hosted Linux runners and passed the synthetic DEMO scenario and LIVE ingest→object-store→broker→worker→PostgreSQL→dashboard smoke paths. This raises the status from source-only validation to basic end-to-end lab acceptance, but it does not establish recovery, adversarial isolation or production readiness. LIVE is not deployed to a cloud environment and remains **NO-GO for production**.

| Gate | Current evidence | Acceptance still required |
|---|---|---|
| DEMO/LIVE isolation | Shared engine; mode-scoped credentials; separate schemas/roles, buckets/prefixes, Kafka topics/ACLs/mTLS identities and DEMO epoch fencing. The post-merge Compose workflow started each profile separately and verified loopback-only API/dashboard ports and its intended tenant/mode. | Cross-mode penetration/fault injection against running services; verify denial of cross-tenant DB, object, topic, API and reset access; inspect ACL/RLS effects. |
| Durable ingestion | Compose smoke submitted synthetic LIVE telemetry through the JWT-protected API, verified raw-object SHA-256 metadata, observed the matching event persisted by the LIVE worker in PostgreSQL and confirmed the LIVE dashboard route. | Verify event/object persistence across worker, API, broker, database and object-store restart; test duplicate/replay and ambiguous delivery after outages. |
| Continuous processing | The post-merge LIVE Compose smoke observed a worker-persisted event and a healthy worker heartbeat after a real in-stack synthetic ingest. The separate relay runtime smoke also passed. | Inject broker/database/object-store outages and worker restarts; prove offset ordering, no acknowledged-event loss, idempotent replay and metadata-only quarantine. |
| Evidence integrity | Separate versioned buckets, content addressing, byte re-download verification and metadata-only quarantine are implemented. | Validate real provider checksums, access policies, retention approval, object version recovery and restore from an independent backup destination. |
| Database security | PostgreSQL migrations and runtime-role initialization were exercised during both Compose stack starts; application/worker connections completed the synthetic happy paths. Static least-privilege regression tests passed. Remote PostgreSQL requires `sslmode=verify-full` plus a CA certificate. | Assert explicit denied operations and tenant RLS boundaries using the actual restricted runtime identities; verify remote certificate/hostname validation and backup/PITR restore. |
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
