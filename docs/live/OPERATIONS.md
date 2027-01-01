# LIVE operations and local deployment

**Current repository baseline:**

**Live branch resolution:** use GitHub `main` to resolve the current commit; this document deliberately avoids a self-referential “current SHA” claim. **Last fully audited source-code baseline:** `b5b215f02df3486af704369d40ba4e5261da12ab`, with all 16 push-triggered workflows successful (15 mandatory release gates plus deterministic synthetic SOC ablations): 16 success, 0 in progress, 0 pending, 0 failed. The exact run IDs are listed in the preceding dated snapshot and the repository Actions history.

**Documentation-only overlay:** PR #387 merged as `ec02b28eb751a10737966e71e48b36063e408dd2`; its diff changes documentation/ledger files only. PR #387 exact-head checks passed 4/4. No push-triggered workflow runs were returned for the documentation-only merge commit, so the 16/16 result is attributed to source baseline `b5b215f02df3486af704369d40ba4e5261da12ab`, not to the overlay SHA. Do not use this as a production acceptance claim.

**PR ledger:** #378, #381, #382, #383, #384 and #386 merged. #379, #380 and #385 were closed unmerged as superseded. PR #382's exact-head LIVE integration passed before merge. PR #384 added the TQH-C2 node-feature-family ablations and R2 command corrections. PR #386 restored the full GraphSAGE checkpoint filename required by the downstream CESNET consumer.

**Live branch resolution:** use GitHub `main` to resolve the current commit; this document deliberately avoids a self-referential “current SHA” claim. **Last fully audited source-code baseline:** `b5b215f02df3486af704369d40ba4e5261da12ab`, with all 16 push-triggered workflows successful (15 mandatory release gates plus deterministic synthetic SOC ablations): 16 success, 0 in progress, 0 pending, 0 failed. The exact run IDs are listed in the preceding dated snapshot and the repository Actions history.

**Documentation-only overlay:** PR #387 merged as `ec02b28eb751a10737966e71e48b36063e408dd2`; its diff changes documentation/ledger files only. PR #387 exact-head checks passed 4/4. No push-triggered workflow runs were returned for the documentation-only merge commit, so the 16/16 result is attributed to source baseline `b5b215f02df3486af704369d40ba4e5261da12ab`, not to the overlay SHA. Do not use this as a production acceptance claim.

- [Core CI — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235372)
- [Dependency security audit — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235211)
- [CISA KEV compatibility — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235079)
- [Dual-runtime Compose — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235019)
- [GraphSAGE plus node-feature ablations — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235071)
- [TTA held-out evaluation — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235138)
- [Bastet ICJ evaluation — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235098)
- [Redpanda three-broker HA — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235117)
- [Encrypted PostgreSQL backup/restore — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235126)
- [Clean-clone reproducibility — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235118)
- [Local LIVE TLS — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235106)
- [Keycloak OIDC/RBAC — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235070)
- [Deterministic verification ablation — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235162)
- [Kubernetes LIVE validation — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235078)
- [Optional GNN model tests — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235039)
- [Deterministic synthetic SOC ablations — success](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235218)

**Release:** RC.7 remains the latest published candidate and still targets `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. No RC.8 exists. The release workflow must wait for every exact-main push workflow and all release gates; no tag is to be created while any required workflow is pending, running or failed. RC.7 remains unsigned and GitHub reports `immutable=false`.

**Research:** R1 publisher crosswalk request and R2 independent-custodian intake package are prepared; neither has been externally supplied, attested or admitted. M6 synthetic results reproduce exactly on two main commits but remain fixture-only. TQH-C2 feature-family ablations have a primary-stage artifact on `baf1fa26`; the full workflow's checkpoint-consumer regression was fixed in PR #386 and is being rerun on this main. TQH-C2 remains a flow-interaction graph, not the cross-layer PR/build/container provenance experiment. Preserve negative ICJ/TTA findings; `tta_adapted=false` remains mandatory in LIVE.

**Production:** LIVE remains **NO-GO**. C1–C6 still require independent security assessment, operator-owned identity/infrastructure governance, separately administered DR and key custody, deployed monitoring/IR/SLO ownership, authenticated LIVE browser acceptance, and independent operator sign-off. Repository CI and handoff documents do not satisfy these external gates.

## Historical deployment snapshot — 22 December 2026 (superseded)


## Historical deployment snapshot — 22 December 2026 (superseded)

The historical deployment snapshot recorded main `349c730a6ff8ad78839d8a70108686778b282fff` (PRs #225, #226 and #230 merged). The exact PR-head DEMO/LIVE Compose acceptance [run #51085905695](https://github.com/Shrulex/chain2wire-soc/actions/runs/51085905695) passed, including late Zeek/build context correlation, stable incident identity, full service restart durability, JWT revocation, outage recovery, tenant isolation and dashboard HTTP 200. The post-merge main acceptance [run #51117885485](https://github.com/Shrulex/chain2wire-soc/actions/runs/51117885485) completed successfully with both DEMO and LIVE jobs passing on `349c730a6ff8ad78839d8a70108686778b282fff`. Both Render Free services subsequently built and deployed that exact commit successfully (API deployment `dep-dclatlk9v7es73absln0`; dashboard deployment `dep-dclatlk9v7es73abslsg`). They remain a read-only showcase, not a hosted LIVE data plane. Local/private Docker Compose is the verified interactive DEMO/LIVE target. LIVE remains **NO-GO for production** pending off-host DR, multi-broker HA, external identity lifecycle, independent security review and real-data detection evaluation.
## Isolation contract

| Plane | DEMO | LIVE |
|---|---|---|
| API | Existing SOC API | Dedicated LIVE ingestion API |
| Persistence | Existing SQLite SOC store | Dedicated PostgreSQL database and volume |
| Objects | No durable object store | Separate raw and evidence S3 buckets |
| Broker | Existing SOC topics | chain2wire.live.events.v1 and chain2wire.live.quarantine.v1 |
| Broker identity | Existing ingestion/relay identities | Dedicated LIVE API and worker mTLS principals |
| API credentials | DEMO-only settings | Short-lived tenant-bound JWTs from the configured trusted issuer |
| Operator view | Existing synthetic dashboard | /live frontend in the LIVE Compose profile, forwarding operator JWTs server-side |

The LIVE API publishes only to the LIVE topic namespace. The worker rejects non-LIVE envelopes. PostgreSQL rows have a tenant_id='LIVE' constraint. Object references must resolve inside the configured LIVE bucket and prefix. The LIVE dashboard never queries the DEMO API. Do not point either runtime at the other's database, bucket or broker topics.

## Local launch (WSL 2 / Docker Desktop)

1. Copy the template to a separate, ignored file:

       cp .env.live.example .env.live

2. Replace every replace_with placeholder with a distinct random URL-safe value. Generate each secret independently with:

       openssl rand -hex 32

   Set LIVE_POSTGRES_PASSWORD, LIVE_POSTGRES_RUNTIME_PASSWORD, MINIO_ROOT_PASSWORD and LIVE_S3_SECRET_ACCESS_KEY to different values. Keep the MinIO root credential separate from the limited LIVE object-store credential. The template configures SOC_AUTH_MODE=jwt; LIVE_INGEST_TOKEN, LIVE_ALERT_TOKEN and LIVE_READ_TOKEN may remain blank because the Compose profile uses JWT/RBAC. Those static tokens are only for local compatibility mode. For an external OIDC provider, set SOC_JWT_JWKS_URL to its HTTPS JWKS endpoint, SOC_JWT_ISSUER and SOC_JWT_AUDIENCE to the exact token values, and map SOC_JWT_ROLE_CLAIM / SOC_JWT_TENANT_CLAIM to the provider's access-token claims. The verifier accepts RS256, ES256 or EdDSA and caches JWKS keys for five minutes. If JWKS is blank, the local compatibility path uses the configured HS256 SOC_JWT_SIGNING_KEYS map; do not use shared HMAC secrets as a substitute for a production identity-provider integration. The six legacy NEO4J / ingestion / DEMO values in the template only satisfy Compose interpolation in inactive full-lab services; they are not mounted into LIVE containers.

3. In WSL, set KAFKA_CERT_GID to the output of id -g in .env.live. Generate the local broker and dedicated LIVE API/worker certificates:

       ./scripts/generate_local_kafka_pki.sh

   This script refuses to overwrite an existing local private-key directory. To deliberately rotate the disposable local test PKI, back up or remove .local-secrets/kafka first. Private keys remain local and are ignored by Git.

4. Validate and start the secured LIVE stack:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live config --quiet
       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live up -d --build

   The LIVE profile starts the one-node local Redpanda broker, PostgreSQL, PGSTY SILO (a community-maintained MinIO fork) for S3-compatible object storage, bucket/ACL/migration bootstrap, LIVE API, continuous LIVE worker and the Next.js LIVE dashboard. The pinned SILO server and MCLI client release is 2026-12-07; the bootstrap helper copies the matching MCLI binary into a shell-capable Alpine image. The dashboard binds to host loopback on port 3000 by default. It does not start Neo4j, Anvil, the legacy ingestion service or the DEMO SOC stack.

5. Check startup and the worker heartbeat:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live ps
       curl --fail http://127.0.0.1:8010/healthz

   The health endpoint returns degraded until the worker heartbeat is fresh. It is a readiness signal, not proof that a detector has high accuracy. The API listens on host loopback port 8010, and the dashboard listens on host loopback port 3000. PostgreSQL, Redpanda and SILO have no host-published ports.

6. Open the LIVE workspace at http://127.0.0.1:3000/live. Enter a short-lived operator JWT minted by the configured trusted identity issuer. The JWT is held in page memory and forwarded by the Next.js server route to the LIVE API. The API validates issuer, audience, signature, tenant and role; the browser never receives database, object-store, broker or signing-key credentials. The dashboard container shares a dedicated internal network with the API only and cannot directly reach PostgreSQL, Redpanda or MinIO. No static LIVE UI token or backend read token is needed in the dashboard environment.

7. Submit an authorised telemetry file through the API using the dedicated ingestion identity:

       curl --fail-with-body -X POST http://127.0.0.1:8010/v1/telemetry \
         -H "Authorization: Bearer $LIVE_INGESTOR_JWT" \
         -H "X-Source-Format: jsonl" \
         -H "Content-Type: application/x-ndjson" \
         --data-binary @telemetry.jsonl

   Only submit telemetry you are authorised to process. The API stores the original upload as a content-addressed raw object and then publishes normalised records. A response of 202 means all accepted records were queued; 207 indicates row-level parse errors. On an ambiguous broker-delivery failure, retry the exact same input file; IDs are stable for a given raw-object hash and row index. A different file reusing an event ID is a conflict and is quarantined.

   Typed code/flow alerts use POST /v1/alerts with a short-lived LIVE JWT carrying Admin, Ingestor or Analyst role. They must match the strict CodeSliceAlert or EncryptedFlowAlert schemas. Ordinary telemetry by itself does not create an incident. Static LIVE_ALERT_TOKEN is used only when manually selecting local static-token compatibility mode, not in this JWT profile.

8. Import Zeek connection metadata and supply-chain context into the same investigation scope:

       curl --fail-with-body -X POST http://127.0.0.1:8010/v1/telemetry \
         -H "Authorization: Bearer $LIVE_INGESTOR_JWT" \
         -H "X-Source-Format: zeek-jsonl" \
         -H "X-Source-Name: sensor-east-conn.log.jsonl" \
         -H "X-Scenario-ID: investigation-417" \
         -H "Content-Type: application/x-ndjson" \
         --data-binary @conn.log.jsonl

   Zeek JSONL/TSV is converted to typed `ZeekConnectionEvent` records, not generic security telemetry. One gzip wrapper is supported within the 10 MiB expanded-input cap. The source file is stored in the LIVE raw bucket and each record is queued with a stable file-hash/row identity. For related imports, use the same `X-Scenario-ID` on every telemetry file and the same `scenario_id` in typed context records. If omitted, each file receives its own deterministic scope and will not be correlated with other uploads.

   Submit typed pull-request or build context through `POST /v1/context` using an Admin, Ingestor or Analyst JWT. The JSON body is `{"record_type":"build_scenario","payload":{...}}` or `{"record_type":"pull_request","payload":{...}}`; the payload must include a stable `event_id` and the shared `scenario_id`. Retry with the exact same event ID and payload. This endpoint rejects detector alert types. Context records are stored in the evidence bucket and remain context only.

   Zeek endpoint/time matches are analyst-only associations. They do not create causal provenance edges, prove a malicious connection, or infer DoH/HTTP3 from a port or TLS service label. Context alone never creates an incident. A code+flow alert pair or Sigma rule match is still required. If context arrives after an incident, the shared engine refreshes that existing incident and preserves its case ID.


## Authenticated LIVE operator endpoints

In the LIVE profile, all protected endpoints require a short-lived operator JWT in Authorization: Bearer <token>. When SOC_JWT_JWKS_URL is configured, the API verifies an asymmetric RS256, ES256 or EdDSA signature against the configured HTTPS JWKS endpoint, plus issuer, audience, expiry, not-before, issued-at, subject, jti, role and tenant_id=LIVE. When JWKS is not configured, the local compatibility path verifies HS256 using SOC_JWT_SIGNING_KEYS. Accepted roles are Admin, Analyst, Ingestor and Read-Only. Admin may perform all API roles; Ingestor may submit telemetry/alerts; Analyst may submit typed alerts and use analyst-only capabilities; Read-Only can only read. No DEMO-tenant JWT is accepted by LIVE. The `jti` is required for audit correlation and persistent revocation. An active Admin can revoke a LIVE token with `POST /v1/auth/revocations` by supplying its `jti`; the endpoint returns only the SHA-256 fingerprint, never the raw identifier. The revocation row and hash-chain audit entry are committed in one PostgreSQL transaction. Repeated revocation is idempotent. Entries are retained for 61 minutes after revocation, covering the verifier's one-hour maximum token lifetime plus its 30-second clock-skew leeway. Every protected JWT request checks PostgreSQL; if revocation state is unavailable, the API returns 503 and denies the request rather than failing open. Do not put secrets or personal data in the optional 256-character audit reason.

Example (the operator must obtain the target `jti` from the trusted identity system; never paste the bearer token itself):

       curl --fail-with-body -X POST http://127.0.0.1:8010/v1/auth/revocations \
         -H "Authorization: Bearer $LIVE_ADMIN_JWT" \
         -H "Content-Type: application/json" \
         --data '{"jti":"<target-jti>","reason":"operator rotation"}'


- POST /v1/auth/revocations — Admin-only revocation of a target LIVE JWT by `jti`.
- GET /v1/overview — durable counts and worker heartbeat.
- GET /v1/events?limit=100 — recent persisted telemetry/alert events.
- GET /v1/incidents?limit=100 — incident queue.
- GET /v1/incidents/{incident_id} — incident evidence lineage.
- GET /healthz — readiness summary only.

The dashboard prompts for the operator JWT and forwards it to the LIVE API. It keeps the token in page memory only; it is not written to localStorage or cookies.

The /live dashboard supports read-only telemetry review and analyst case-workflow updates for Analyst/Admin JWTs. Case status, assignee, severity and SLA are separate from the machine I-C-J verdict. Case changes are audited. The dashboard has no SOAR enforcement or containment controls.

## Kafka worker commit and PostgreSQL outage replay — PR #161

PR [#161](https://github.com/Shrulex/chain2wire-soc/pull/161), merged as `4cb6b3fcc254bd1adbe3474c351145d9e10d4e34`, fixed a real kafka-python API mismatch in both `services/soc/stream_worker.py` and `services/live/worker.py`:

- `KafkaConsumer.commit()` is synchronous and does not accept the unsupported `asynchronous=False` keyword.
- A kafka-python `ConsumerRecord` exposes `topic`, `partition` and `offset`; it does not expose `topic_partition`. Recovery now seeks with `kafka.structs.TopicPartition(message.topic, message.partition)` and the original offset.
- Workers commit only after durable persistence. If persistence or the broker acknowledgement fails, the source record is re-seeked so idempotent persistence can safely replay it. If a failed rewind itself raises, both LIVE and shared DEMO/SOC workers stop rather than polling later records; see PRs #170 and #192. PR #195 verifies reconnect after a controlled single-node Redpanda stop/restart in both modes. PR #197 tests duplicate-safe redelivery after a simulated commit-ack timeout; transport remains at-least-once and this is not exactly-once Kafka delivery.

The exact PR head `66d421887c474d5c8daabae258b52e641d988fa9` passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159260), [Python and dashboard dependency audits](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159268), and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285). The merged main commit passed the [post-merge Compose run #49186733048](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186733048); both DEMO and LIVE jobs succeeded.

The DEMO verifier pauses the worker, queues an inert scenario, stops only the DEMO PostgreSQL service, resumes the worker, observes offset retention, restores PostgreSQL and confirms the scenario completes through simulator, broker and ingestion stages. It also checks that SOAR remains DRY_RUN with no execution.

The LIVE verifier accepts telemetry while the worker is paused, stops only the LIVE PostgreSQL service, resumes the worker, observes offset retention, restores PostgreSQL and confirms durable event persistence and worker readiness. It then submits the exact same JSONL bytes again, waits for the worker processed counter to advance and verifies exactly one matching event remains for the original raw SHA-256.

These are bounded database-unavailability/replay checks on disposable single-node Compose stacks. They do **not** prove abrupt host loss, broker-node failure, sustained backpressure, multi-node failover, every possible ambiguous-ack interleaving, off-host backup/PITR, or production reliability.


## Broker outage and ambiguous acknowledgement behavior

PR #195's disposable Compose verifier pauses the selected worker, queues a synthetic event, stops only that mode's Redpanda service, resumes the worker and verifies the event is not yet durable. It starts Redpanda, waits for the broker health check, and confirms the queued event completes through the DEMO simulator/broker/ingestion stages or is persisted once in LIVE with its original raw SHA-256. The CI reports showed the worker container did not restart during this tested sequence. DEMO remains DRY_RUN. Fault injection is confined to the selected ephemeral Compose project.

PR #197 separately tests the LIVE commit-ack replay path: a deterministic fake consumer times out the first Kafka commit call after persistence; the worker seeks the original partition/offset, receives the same record again, the repository recognizes an exact duplicate, only one stored record remains, and the second commit succeeds. This does not simulate a real Redpanda crash between broker commit application and acknowledgement.

Kafka processing remains **at-least-once**. Idempotent PostgreSQL persistence prevents duplicate durable event creation for the exact replay tested, but this is not an exactly-once delivery guarantee. The broker stop/restart scenario uses one local broker and does not validate multi-broker replication, leader election, partition revocation/rebalances or sustained backpressure.

PR #198 hardens the CI fault-injection helper. It marks pause/stop as attempted before invoking Docker and uses nested cleanup to attempt broker start/health and worker unpause even when Docker reports an error after a partial side effect. This protects the test environment; it is not a production failover feature.


## Consumer-group rebalance and offset replay

PR #200 adds a short-lived second member to the selected DEMO or LIVE Kafka group during disposable Compose integration. It runs inside the existing worker service image with the same mTLS certificate, topic and group ID. The verifier requires the probe to receive a strict subset of the topic's three partitions, proving that the original worker remains a group member. It then queues synthetic test records. The probe consumes one expected event with auto-commit disabled and makes no explicit commit call; it then closes and leaves the group.

The original worker must reclaim the group and drain the complete test batch. DEMO evidence records 2 of 3 partitions assigned to the probe, 15 expected records across four scenario runs ingested exactly once, and no worker container restart; SOAR remains DRY_RUN. LIVE evidence records 2 of 3 partitions assigned, one uncommitted expected event consumed by the probe, all 24 LIVE event IDs persisted exactly once, and no worker container restart.

Exact-head [CPU/age crypto](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393576), [dependency audit](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393552) and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49703393466) passed, with both DEMO and LIVE jobs successful.

This is one graceful second-member join/leave scenario on a single-node broker. It does not establish repeated rebalance churn, abrupt member death mid-persistence, multi-broker leader failover, or sustained backpressure.

## Processing and evidence guarantees

- The worker validates mode, tenant, schema version, record type, event ID, bucket, object key and byte count.
- It downloads the referenced object and recomputes SHA-256 over the actual bytes. S3 metadata alone is not treated as proof of integrity.
- Valid records and their incident/evidence links are persisted transactionally in PostgreSQL before kafka-python's synchronous `KafkaConsumer.commit()` advances the Kafka offset. On persistence or commit failure, the worker re-seeks the original `TopicPartition(topic, partition)` and offset; idempotent persistence handles replay.
- Transient PostgreSQL, object-store, DLQ or broker failures do not advance the source offset. Processing is at-least-once; idempotency checks handle replay.
- Permanently invalid or conflicting records are published to the LIVE quarantine topic using metadata and hashes only. The original payload is not copied to the DLQ or quarantine audit record.
- Alert correlation requires an explicit shared provenance value or evidence reference, within the same scenario. An incident remains NEEDS_HUMAN; no autonomous block, dismiss or containment is performed.
- Audit entries are append-only at the SQL trigger layer and hash-chained. PostgresLiveRepository.verify_audit_chain() is available for an operator integrity check; this is tamper-evidence, not protection from a database superuser or compromised storage administrator.

## Retention, backups and shutdown

The local SILO bootstrap creates separate versioned buckets, grants the application user only list/get/put access to those buckets/prefixes, and installs configurable lifecycle expiry (default: 180 days for raw telemetry, 365 days for evidence; noncurrent versions have shorter grace periods). These are operational defaults only. Confirm legal, privacy and incident-retention requirements before using real data. Versioning plus lifecycle is not immutable/WORM storage; the local administrator can still change policy or delete data.

The merged [PR #159](https://github.com/Shrulex/chain2wire-soc/pull/159) also adds a synthetic in-cluster S3 recovery acceptance check. The LIVE application identity reads the content-addressed raw object and writes a copy to the separate evidence bucket. A short-lived Silo administrator utility then places a versioned delete marker on that synthetic raw key. The LIVE application identity reads the evidence copy, recreates the original raw key and verifies the restored bytes, size and SHA-256. In the recorded PR run, the 352-byte test object used SHA-256 `0fb002dea7c757ece52ad6978524529643312d34ea0de21b994e9f4bb911beb3`; source, backup and restored bytes all verified. The application role did not receive delete permissions.

This drill is deliberately bounded to the same ephemeral Silo server and volumes. It does **not** prove off-host/object-lock backup, independent credentials/media, cross-region replication, PITR or full disaster recovery. The test's Silo volumes and generated evidence are destroyed when the GitHub-hosted job ends.

The PostgreSQL and SILO data volumes survive normal container recreation. They do not protect against host loss. Back up the PostgreSQL database and object buckets to a separate, access-controlled destination and test restoration before relying on them. Do not use the Render DEMO SQLite filesystem for LIVE evidence.

### PostgreSQL backup and restore — age encryption by default

The repository scripts `scripts/backup_soc_database.sh` and `scripts/restore_soc_database.sh` use the open-source `age` CLI by default. Install PostgreSQL client tools (`pg_dump`, `pg_restore`) and `age` on the operator host. Use a separate age identity for DEMO and LIVE; do not reuse a key across modes.

Generate a LIVE backup identity once on a trusted operator host. The generated identity file contains the private key; keep it outside the repository and outside the backup destination:

       install -d -m 700 "$HOME/.config/chain2wire"
       age-keygen -o "$HOME/.config/chain2wire/live-backup-identity.txt"
       chmod 600 "$HOME/.config/chain2wire/live-backup-identity.txt"
       grep '^# public key:' "$HOME/.config/chain2wire/live-backup-identity.txt" | sed 's/^# public key: //'

The final command prints the public recipient (an `age1…` value). Supply that value as `AGE_RECIPIENT` to the backup command. Keep the private `live-backup-identity.txt` in separate, protected key custody; do not copy it next to the backup or put it in `.env.live`, GitHub, Git, logs or chat. Generate and protect a distinct DEMO identity for DEMO backups.

Set the LIVE migration database URL through the operator's protected environment, not a command-line literal containing a password. Then run:

       export SOC_MODE=live
       export BACKUP_OUTPUT_DIR="$HOME/chain2wire-backups/live"
       export AGE_RECIPIENT="age1…"
       bash scripts/backup_soc_database.sh

The script streams `pg_dump` directly into `age`; plaintext is not written to the backup directory or a named temporary dump file. It creates a `.dump.age` ciphertext file and a `.dump.age.sha256` sidecar with restrictive file permissions, and refuses to overwrite an existing timestamped backup. Copy **both** files to a separate access-controlled off-host destination. Keep the private age identity separate from that destination. The checksum detects accidental/corrupt transfer; age also authenticates the encrypted stream.

To restore on a recovery host, install `age` and PostgreSQL client tools, place the ciphertext and sidecar on that host, and make the matching private identity available through a protected file path. Set the destination LIVE migration URL securely, then explicitly authorize the destructive restore:

       export SOC_MODE=live
       export BACKUP_FILE="/path/to/chain2wire-live-YYYYMMDDTHHMMSSZ.dump.age"
       export AGE_IDENTITY_FILE="$HOME/.config/chain2wire/live-backup-identity.txt"
       export CONFIRM_RESTORE=RESTORE-live
       bash scripts/restore_soc_database.sh

The restore verifies the SHA-256 sidecar before decrypting, streams the authenticated age output directly into `pg_restore` (no plaintext archive file is written), and uses `--single-transaction` so a failed stream/restore does not commit a partial database replacement. The operator must still verify migrations, row counts, audit-chain continuity and object references before reopening traffic.

Unencrypted `.dump` compatibility is disabled by default. Both backup and restore require `ALLOW_UNENCRYPTED_BACKUP=1`; backup additionally requires `BACKUP_ENCRYPTION=none`. This is only for disposable, non-sensitive lab data. Do not use the plaintext option for LIVE or valuable evidence.

This procedure covers **PostgreSQL only**. It does not back up SILO objects, broker offsets, secrets, PKI or deployment configuration; does not schedule or copy files to an off-host destination; and does not provide PITR, replication or a tested host-loss disaster-recovery service. CI now requires the real `age` and `age-keygen` binaries for cryptographic round-trip and wrong-key rejection. The LIVE Compose acceptance also runs the repository backup/restore scripts against a disposable source PostgreSQL database and uniquely named scratch restore database: it verifies ciphertext SHA-256, restrictive file mode, no plaintext dump publication, wrong-identity rejection without creating application tables, correct-key restore, the LIVE JWT revocation-table fingerprint, table-count snapshot equality and LIVE/SOC audit-chain continuity. The scratch database is dropped and the ephemeral keys/ciphertext are removed at job exit. This validates a same-host ephemeral restore only; it does not prove copying to a separately controlled recovery host, independent key custody, object-store recovery, PITR, cross-region replication or host-loss recovery.


### LIVE object bucket snapshot and additive restore

PR #191 adds a second backup path for the **currently visible** canonical LIVE raw and evidence objects. This is separate from the PostgreSQL dump. The archive is streamed through the trusted `age` executable; plaintext TAR contents are not written to the helper filesystem. Restore validates the archive and every object before the first destination write, then restores only missing objects. Existing objects are re-read and verified rather than overwritten.

The optional `object-backup` helper profile is a small, isolated local-lab utility. It joins only the internal LIVE object-store network; it has a read-only root filesystem, no Linux capabilities and a bounded temporary filesystem. The Compose helper caps the snapshot at 5,000 objects, 10 MiB per object, 50 MiB aggregate source bytes and 64 MiB encrypted archive. It is not intended for larger production datasets or as an automated scheduled backup job.

Create a **separate** private age identity for object archives on a trusted operator host. Do not reuse the database backup identity:

       install -d -m 700 "$HOME/.config/chain2wire"
       age-keygen -o "$HOME/.config/chain2wire/live-object-archive-identity.txt"
       chmod 600 "$HOME/.config/chain2wire/live-object-archive-identity.txt"
       grep '^# public key:' "$HOME/.config/chain2wire/live-object-archive-identity.txt" | sed 's/^# public key: //'

Copy the resulting `age1…` public recipient value into the shell variable. The private identity remains only on the recovery host, protected with mode 0600, and is never committed or placed in `.env.live`.

Start only the optional archive helper and its required LIVE object-store dependencies:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup up -d --build live-object-archive

Set the public recipient and a new, unique archive name. Use the same basename inside and outside the container so the checksum sidecar remains portable:

       export LIVE_OBJECT_AGE_RECIPIENT="age1..."
       export LIVE_OBJECT_BACKUP_DIR="$HOME/chain2wire-backups/live-objects"
       install -d -m 700 "$LIVE_OBJECT_BACKUP_DIR"
       umask 077
       export LIVE_OBJECT_ARCHIVE_NAME="chain2wire-live-objects-$(date -u +%Y%m%dT%H%M%SZ).tar.gz.age"

Create the encrypted snapshot inside the helper, then stream only the ciphertext and checksum sidecar to the operator host. Do not use a plaintext archive or put the private identity in the container for backup:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive python -m services.live.object_backup backup --recipient "$LIVE_OBJECT_AGE_RECIPIENT" --output "/tmp/$LIVE_OBJECT_ARCHIVE_NAME"
       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive cat "/tmp/$LIVE_OBJECT_ARCHIVE_NAME" > "$LIVE_OBJECT_BACKUP_DIR/$LIVE_OBJECT_ARCHIVE_NAME"
       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive cat "/tmp/$LIVE_OBJECT_ARCHIVE_NAME.sha256" > "$LIVE_OBJECT_BACKUP_DIR/$LIVE_OBJECT_ARCHIVE_NAME.sha256"
       chmod 600 "$LIVE_OBJECT_BACKUP_DIR/$LIVE_OBJECT_ARCHIVE_NAME" "$LIVE_OBJECT_BACKUP_DIR/$LIVE_OBJECT_ARCHIVE_NAME.sha256"
       (cd "$LIVE_OBJECT_BACKUP_DIR" && sha256sum -c "$LIVE_OBJECT_ARCHIVE_NAME.sha256")

Copy the ciphertext and sidecar to a separately controlled off-host destination and verify the checksum again there. Keep the private age identity in independent key custody, not beside the archive. The repository does not automate that transfer, provide a remote destination or test recovery-host key custody.

For restore, bring up the same isolated helper in the destination environment, then securely stream the ciphertext, sidecar and protected private identity into its temporary filesystem. This procedure writes only encrypted archive bytes and the private key to the bounded tmpfs; never paste the key contents into a command:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive sh -c 'umask 077; cat > /tmp/restore.tar.gz.age' < "$LIVE_OBJECT_BACKUP_DIR/$LIVE_OBJECT_ARCHIVE_NAME"
       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive sh -c 'umask 077; cat > /tmp/restore.tar.gz.age.sha256' < "$LIVE_OBJECT_BACKUP_DIR/$LIVE_OBJECT_ARCHIVE_NAME.sha256"
       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive sh -c 'umask 077; cat > /tmp/live-object-identity.txt' < "$HOME/.config/chain2wire/live-object-archive-identity.txt"
       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive python -m services.live.object_backup restore --backup /tmp/restore.tar.gz.age --identity /tmp/live-object-identity.txt

The restore runs a complete preflight/authentication pass before a second authenticated apply pass. It is additive and idempotent: missing canonical LIVE objects are recreated; existing objects are re-read and SHA-256 verified; conflicting or corrupted objects cause failure; no destination object is deleted or overwritten. Verify the JSON report, application event references and audit-chain continuity before reopening ingestion. If archive bucket names differ from destination configuration, restore refuses it.

After the operation, remove the temporary archive, sidecar and private identity from the helper and stop it:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup exec -T live-object-archive rm -f /tmp/restore.tar.gz.age /tmp/restore.tar.gz.age.sha256 /tmp/live-object-identity.txt
       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live --profile object-backup stop live-object-archive

This snapshot is **not** an S3 version-history export: keys hidden by delete markers are not listed, version IDs/delete-marker history are not preserved, and deleted/hidden objects are not resurrected. It does not back up Kafka offsets, secrets, PKI, deployment configuration, PostgreSQL or service state. It is not PITR, WORM/object-lock, cross-region replication, host-loss DR or HA. For production use, separately validate object-store retention/permissions and perform a full off-host restore into an independent environment.

Stop services without deleting data:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live down

Destructive: adding -v deletes the separate LIVE PostgreSQL and object-store volumes.

## Off-site encrypted backup publishing

The repository now includes `services.live.offsite_backup` to publish already age-encrypted PostgreSQL or LIVE object-backup artifacts to a separately administered, versioned S3 destination. It uses destination-only credentials, checks that the operator-supplied LIVE/off-site administration identifiers differ, requires destination bucket versioning and AES256 or KMS encryption, stores content-addressed keys, and verifies exact remote object versions by streaming them back and recomputing SHA-256. See the [off-site backup runbook](OFFSITE_BACKUP_RUNBOOK.md).

This is a publisher and integrity check, not proof of account independence: the administration identifiers are operator attestations. A real separate account/region, restricted destination and restore identity, private age-key custody, retention/Object Lock configuration, transfer, and restore into a separate recovery host remain operator-owned acceptance gates. The CI tests use a fake S3 client and do not constitute a live cloud restore exercise.

## Security and production deployment requirements

The included Compose topology is for a single-host authorised lab. It uses one Redpanda broker with replication factor 1, a separate PostgreSQL migration owner and runtime application role, and SILO on an internal Docker network. The LIVE dashboard is loopback-bound and can reach only the API through a dedicated private frontend network. The topology is not HA, an audited cloud control plane, a regulated evidence vault or a hostile-code sandbox.

A production deployment must provide separate runtime and migration Postgres roles; database TLS, managed backups/PITR and restore exercises; S3 IAM scoped per role/bucket with server-side encryption, versioning, immutable retention/object-lock where required and off-site replication; a multi-node Kafka/Redpanda cluster with production mTLS/ACLs and topic replication; secret-manager-backed token rotation; HTTPS ingress, WAF/abuse controls and an external identity provider/RBAC; central monitoring/alerting; and a tested incident response process. Set LIVE_DATABASE_URL to a TLS-enforced PostgreSQL connection string and LIVE_S3_ENDPOINT_URL to an HTTPS endpoint outside local Compose.

The exact runtime variables are named in .env.live.example and compose.live.yaml. Do not put secret values in GitHub, Render YAML, build arguments, CI logs or frontend NEXT_PUBLIC_* variables. Do not deploy any LIVE service by editing the existing DEMO Render service.

## Render and the no-charge constraint

The existing two Render Free services stay unchanged and continue to serve the synthetic DEMO. Render's Free tier is unsuitable for a continuous consumer and durable incident/evidence retention: Free web services spin down after 15 minutes without inbound traffic and have ephemeral local filesystems; Free Postgres is limited to 1 GB, expires after 30 days and has no backups. Render does not offer a Free background-worker plan. See the official [Free instance limits](https://render.com/docs/free), [pricing](https://render.com/pricing), and [private-network limits](https://render.com/docs/private-network).

No paid service, Postgres, worker, Key Value, object store, plan upgrade, payment method or billing setting has been provisioned or changed for this branch. The production topology is documented and locally runnable, but hosted LIVE activation is intentionally blocked under the existing no-purchase constraint.


## LIVE JWT authentication and key rotation

The production Compose profile sets `SOC_AUTH_MODE=jwt`. The preferred integration is an external OIDC identity provider using asymmetric signing and JWKS:

- Set `SOC_JWT_JWKS_URL` to the provider's HTTPS JWKS endpoint, and set `SOC_JWT_ISSUER` and `SOC_JWT_AUDIENCE` to the exact expected values.
- Map `SOC_JWT_ROLE_CLAIM` and `SOC_JWT_TENANT_CLAIM` when the provider's access-token claim names differ from `role` and `tenant_id`.
- The verifier accepts RS256, ES256 or EdDSA, requires a `kid`, rejects token-supplied remote key URLs and unsupported critical headers, and caches JWKS keys for five minutes.
- No shared HMAC signing secret is required when JWKS is configured.

The verified token claims are:

- `iss`: the configured `SOC_JWT_ISSUER`.
- `aud`: the configured `SOC_JWT_AUDIENCE`.
- `sub`: stable user/service identity.
- `tenant_id` (or configured tenant claim): exactly LIVE.
- `role` (or configured role claim): Admin, Analyst, Ingestor or Read-Only.
- `jti`: unique token identifier required for audit correlation and checked against persistent LIVE revocation state. The database stores only a namespaced SHA-256 fingerprint, not the raw identifier.
- `iat` and `exp`: required numeric timestamps; token lifetime must not exceed one hour. `nbf`, when present, is validated and prevents use before its timestamp.

If `SOC_JWT_JWKS_URL` is blank, the verifier retains a local compatibility path using `SOC_JWT_SIGNING_KEYS` as a JSON object mapping key IDs to independent high-entropy HS256 secrets. Treat this as a local/test compatibility mechanism, not a substitute for a production external OIDC integration. The repository verifies access tokens but does not host a user directory, sign tokens, configure an identity provider, enforce MFA or implement user lifecycle management. A trusted external issuer must issue tokens using the configured algorithm and claim mapping: RS256, ES256 or EdDSA when JWKS is configured, or HS256 only through the local compatibility path. Static bearer-token mode is legacy/test compatibility; deployed LIVE refuses to start unless `SOC_AUTH_MODE=jwt`.

For JWKS deployments, rotate signing keys at the identity provider using an overlap period: publish the new public key in JWKS, begin issuing tokens with its new `kid`, allow cached key sets and previously issued short-lived tokens to age out, then retire the old key. For the HS256 compatibility path only, add a new `kid` and secret while retaining the old one; roll the API; configure the issuer to use the new `kid`; wait for old tokens to expire (plus clock skew); then remove the old key and roll again. Keep all private/signing material in a secret manager, never in source control or build arguments.

## LIVE case management

Incident rows preserve the detector's `status` as the machine I-C-J verdict. The separate `case_status` workflow accepts NEW, ACKNOWLEDGED, INVESTIGATING, ESCALATED, RESOLVED and CLOSED with constrained transitions. Analysts or Admins can update workflow state and assign an analyst with:

```bash
curl --fail-with-body -X PATCH \
  http://127.0.0.1:8010/v1/incidents/<incident-id>/case \
  -H "Authorization: Bearer $LIVE_ANALYST_JWT" \
  -H "Content-Type: application/json" \
  -d '{"case_status":"ACKNOWLEDGED","assigned_to":"analyst@example.com"}'
```

Severity and SLA deadlines are initially derived from the strongest normalized evidence severity (critical 15 min, high 60 min, medium 8 hours, low 24 hours). These are starting policy defaults, not an externally approved service-level agreement. Each case update is appended to the LIVE audit hash chain; the original I-C-J verdict is not rewritten.


## Separate interactive DEMO profile

The examiner Demo stack is intentionally a different Compose overlay and credential set. It is not the hosted Render read-only showcase. From WSL 2 with Docker available:

```bash
cp .env.demo.example .env.demo
# Replace every placeholder with distinct random values (openssl rand -hex 32).
./scripts/generate_local_kafka_pki.sh

docker compose --env-file .env.demo -f docker-compose.yml -f compose.demo.yaml --profile demo up -d --build
```

Open the local Dashboard at `http://127.0.0.1:3000/demo-lab`. Configure `dashboard/.env.local` from `dashboard/.env.demo.example` and keep `DEMO_UI_ACCESS_TOKEN`, `DEMO_READ_TOKEN`, `DEMO_OPERATOR_TOKEN`, and `DEMO_RESET_TOKEN` distinct. The dashboard proxy sends the backend credentials from the server only. The public TLS overlay is optional and requires an owned domain and ACME email:

```bash
docker compose --env-file .env.demo -f docker-compose.yml -f compose.demo.yaml -f compose.demo.public.yaml --profile demo --profile demo-public up -d --build
```

For an examiner CLI session, export the separate `DEMO_SOC_API_BASE_URL`, `DEMO_READ_TOKEN`, `DEMO_OPERATOR_TOKEN`, and `DEMO_RESET_TOKEN` values, then run:

```bash
python -m services.soc.demo_cli scenarios
python -m services.soc.demo_cli run unsigned-container-deployment
python -m services.soc.demo_cli status <run-id>
python -m services.soc.demo_cli reset
```

Each scenario emits inert, schema-validated synthetic records through the DEMO Kafka topic and object bucket. The dashboard timeline shows the broker/worker ingestion and I-C-J/provenance stages when the worker completes them. The reset increments a DEMO epoch, clears only DEMO records/incidents/runs and deletes only the DEMO prefix from the DEMO buckets. Any already queued message from an earlier epoch is discarded by the worker. It cannot address LIVE database tables, buckets, topics, credentials or SOAR actions.

The DEMO profile retains static, distinct local operator tokens for the examiner lab. For public exposure, put the dashboard behind the provided HTTPS ingress and do not publish the API, PostgreSQL, MinIO or Redpanda ports. The existing Render Free dashboard remains the older read-only synthetic showcase; it is not this interactive profile.


## LIVE dashboard workflow — Zeek and late-arriving context

The local LIVE dashboard is served at `http://127.0.0.1:3000/live` by the LIVE Compose profile. The page uses the server-side `LIVE_SOC_API_BASE_URL` proxy; do not point it at the public read-only Render API.

1. Enter an investigation `scenario_id` that matches the code/flow alerts already in the case.
2. Upload Zeek `conn.log` JSONL or TSV from the telemetry panel. Choose the explicit format when known; `auto` is available for supported input detection. The upload is bounded and the raw source is retained in the LIVE raw bucket.
3. Add a typed pull-request or build event through the context panel. Supply a stable `event_id`, the same `scenario_id`, and the explicit provenance identifiers such as `commit_sha`, `pr_id`, `build_id` or `container_id`.
4. Refresh the incident list. The network-context column reports `matched` or `ambiguous`, the candidate Zeek record IDs and the bounded time delta. The evidence list on incident detail contains the original alerts and the late context records.

The context API is `POST /v1/context` and accepts only `pull_request`, `build_scenario` and `zeek_connection`; it does not accept detector verdicts. File telemetry uses `POST /v1/telemetry`. Use an Analyst/Admin/Ingestor JWT with `context:write` for context, an Ingestor JWT with `telemetry:write` for telemetry, and a Read-Only/Analyst/Admin JWT with `live:read` to inspect cases. Context identifiers must be stable, bounded and free of control characters.

**Interpretation boundary:** explicit shared identifiers (for example, the same commit SHA) can create provenance edges. Endpoint/time matching between Suricata telemetry and Zeek connection metadata is a contextual association only. An `ambiguous` association is retained with its candidate IDs; it is never promoted to a causal edge or a detector verdict. Late context re-analysis preserves the existing incident ID and enriches its evidence rather than creating a second case.

The dashboard and API do not make LIVE writes available on the hosted Render showcase. Run the isolated LIVE profile locally or in an appropriately provisioned private environment; see the no-charge and hosted-LIVE boundary above.


## Final-lap verification and operational boundaries — 22 December 2026

The latest merged main commit `349c730a6ff8ad78839d8a70108686778b282fff` passed [post-merge dual-runtime Compose integration #51117885485](https://github.com/Shrulex/chain2wire-soc/actions/runs/51117885485), with both DEMO and LIVE jobs successful. Render API deployment `dep-dclatlk9v7es73absln0` and dashboard deployment `dep-dclatlk9v7es73abslsg` both report successful deployment of the same commit. This is deployment-version alignment for the public showcase; it does not turn the Render services into the full interactive LIVE data plane.

Before a final project sign-off, execute and retain evidence for the following: (1) Python tests and security/contract suite; (2) dashboard lint, typecheck, build and browser E2E; (3) DEMO and LIVE Compose integration in isolation and together; (4) invalid, partial, oversized, duplicate, replayed and conflicting input cases; (5) correlation ambiguity, timestamp quality, clock skew and non-causal edge invariants; (6) repeated worker, database, object-store and broker outage/recovery plus backlog drain; (7) JWT revocation, RLS, broker ACL, S3-prefix and cross-mode denial; (8) dataset licence/hash/label/split admission; and (9) reproducible research baselines/ablations with per-class metrics and uncertainty.

**Release boundary:** local/private Compose is the verified interactive DEMO/LIVE deployment target. Render Free remains a public read-only synthetic showcase. LIVE production remains NO-GO until independently administered off-host recovery and separate-host restore, multi-broker HA, external identity lifecycle, independent security review, operational SLOs and real-data detection evaluation are demonstrated. Do not send customer or sensitive telemetry to the public showcase. No paid resources or billing changes are authorised by this operational plan.
