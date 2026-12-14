# LIVE operations and local deployment

**Status:** the unified DEMO/LIVE implementation, recovery hardening and subsequent security/research increments are merged to `main`. Foundational isolation and recovery work is recorded in PRs [#146](https://github.com/Shrulex/chain2wire-soc/pull/146), [#155](https://github.com/Shrulex/chain2wire-soc/pull/155), [#158](https://github.com/Shrulex/chain2wire-soc/pull/158), [#159](https://github.com/Shrulex/chain2wire-soc/pull/159) and [#161](https://github.com/Shrulex/chain2wire-soc/pull/161). Later increments include [#172](https://github.com/Shrulex/chain2wire-soc/pull/172) (broker offset retention/replay tests), [#173](https://github.com/Shrulex/chain2wire-soc/pull/173) (bounded non-executing static artifact scanning), [#174](https://github.com/Shrulex/chain2wire-soc/pull/174) (Brier score, fixed-bin ECE and support-gated family slices), [#175](https://github.com/Shrulex/chain2wire-soc/pull/175) (asymmetric OIDC/JWKS JWT verification with a local HS256 compatibility path), and [#176](https://github.com/Shrulex/chain2wire-soc/pull/176) (bounded OpTC TAR JSONL profiling without filesystem extraction). PR #175's verifier accepts RS256, ES256 and EdDSA when a JWKS URL is configured; it does not configure an external identity provider. Persistent LIVE JWT revocation is implemented by the forward-only migration and Admin API described below. PR #176 is schema/errata inspection only: it does not admit OpTC, assign labels or establish detection performance. The existing Render services remain the separate synthetic, read-only showcase. These are controlled, ephemeral in-stack lab and CI checks—not off-host disaster recovery, HA, production certification or proof of detector accuracy.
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
- Workers commit only after durable persistence. If persistence or the broker acknowledgement fails, the source record is re-seeked so idempotent persistence can safely replay it.

The exact PR head `66d421887c474d5c8daabae258b52e641d988fa9` passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159260), [Python and dashboard dependency audits](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159268), and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285). The merged main commit passed the [post-merge Compose run #49186733048](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186733048); both DEMO and LIVE jobs succeeded.

The DEMO verifier pauses the worker, queues an inert scenario, stops only the DEMO PostgreSQL service, resumes the worker, observes offset retention, restores PostgreSQL and confirms the scenario completes through simulator, broker and ingestion stages. It also checks that SOAR remains DRY_RUN with no execution.

The LIVE verifier accepts telemetry while the worker is paused, stops only the LIVE PostgreSQL service, resumes the worker, observes offset retention, restores PostgreSQL and confirms durable event persistence and worker readiness. It then submits the exact same JSONL bytes again, waits for the worker processed counter to advance and verifies exactly one matching event remains for the original raw SHA-256.

These are bounded database-unavailability/replay checks on disposable single-node Compose stacks. They do **not** prove abrupt host loss, broker-node failure, sustained backpressure, multi-node failover, every possible ambiguous-ack interleaving, off-host backup/PITR, or production reliability.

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

This procedure covers **PostgreSQL only**. It does not back up SILO objects, broker offsets, secrets, PKI or deployment configuration; does not schedule or copy files to an off-host destination; and does not provide PITR, replication or a tested host-loss disaster-recovery service. The CPU suite exercises the shell/CLI boundary with mock commands and includes a real age-keypair cryptographic round-trip when `age` and `age-keygen` are installed on the runner; that optional test skips otherwise. The operator must still perform a real PostgreSQL restore exercise on the intended recovery host. A successful local backup is not proof of off-host recovery.

Stop services without deleting data:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live down

Destructive: adding -v deletes the separate LIVE PostgreSQL and object-store volumes.

## Security and production deployment requirements

The included Compose topology is for a single-host authorised lab. It uses one Redpanda broker with replication factor 1, a separate PostgreSQL migration owner and runtime application role, and SILO on an internal Docker network. The LIVE dashboard is loopback-bound and can reach only the API through a dedicated private frontend network. The topology is not HA, an audited cloud control plane, a regulated evidence vault or a hostile-code sandbox.

A production deployment must provide separate runtime and migration Postgres roles; database TLS, managed backups/PITR and restore exercises; S3 IAM scoped per role/bucket with server-side encryption, versioning, immutable retention/object-lock where required and off-site replication; a multi-node Kafka/Redpanda cluster with production mTLS/ACLs and topic replication; secret-manager-backed token rotation; HTTPS ingress, WAF/abuse controls and an external identity provider/RBAC; central monitoring/alerting; and a tested incident response process. Set LIVE_DATABASE_URL to a TLS-enforced PostgreSQL connection string and LIVE_S3_ENDPOINT_URL to an HTTPS endpoint outside local Compose.

The exact runtime variables are named in .env.live.example and compose.live.yaml. Do not put secret values in GitHub, Render YAML, build arguments, CI logs or frontend NEXT_PUBLIC_* variables. Do not deploy any LIVE service by editing the existing DEMO Render service.

## Render and the no-charge constraint

The existing two Render Free services stay unchanged and continue to serve the synthetic DEMO. Render's Free tier is unsuitable for a continuous consumer and durable incident/evidence retention: Free web services spin down after 15 minutes without inbound traffic and have ephemeral local filesystems; Free Postgres is limited to 1 GB, expires after 30 days and has no backups. Render does not offer a Free background-worker plan. See the official [Free instance limits](https://render.com/docs/free), [pricing](https://render.com/pricing), and [private-network limits](https://render.com/docs/private-network).

No paid service, Postgres, worker, Key Value, object store, plan upgrade, payment method or billing setting has been provisioned or changed for this branch. The production topology is documented and locally runnable, but hosted LIVE activation is intentionally blocked under the existing no-purchase constraint.


## LIVE JWT authentication and key rotation

The production Compose profile sets SOC_AUTH_MODE=jwt. The preferred integration is an external OIDC identity provider using asymmetric signing and JWKS:

- Set SOC_JWT_JWKS_URL to the provider's HTTPS JWKS endpoint, SOC_JWT_ISSUER and SOC_JWT_AUDIENCE to the exact expected values.
- Map SOC_JWT_ROLE_CLAIM and SOC_JWT_TENANT_CLAIM to the provider's access-token claim names when they differ from `role` and `tenant_id`.
- The verifier accepts RS256, ES256 or EdDSA, requires a `kid`, rejects token-supplied remote key URLs/unsupported critical headers, and caches JWKS keys for five minutes.
- No shared HMAC signing secret is required when JWKS is configured.

The token must contain the following verified claims (the role and tenant claim names may be configured):

- `iss`: the configured SOC_JWT_ISSUER.
- `aud`: the configured SOC_JWT_AUDIENCE.
- `sub`: stable user/service identity.
- `tenant_id` (or configured tenant claim): exactly LIVE.
- `role` (or configured role claim): Admin, Analyst, Ingestor or Read-Only.
- `jti`: unique token identifier required for audit correlation. A persistent jti revocation list is not implemented.
- `iat` and `exp`: required numeric timestamps; token lifetime must not exceed one hour. `nbf`, when present, is validated and prevents use before its timestamp.

If SOC_JWT_JWKS_URL is blank, the verifier retains a local compatibility path using SOC_JWT_SIGNING_KEYS as a JSON object mapping key IDs to independent high-entropy HS256 secrets. Treat this as a local/test compatibility mechanism, not a substitute for a production external OIDC integration. The repository verifies tokens; it does not host a user directory, sign tokens, configure an identity provider, enforce MFA or implement user lifecycle management.

For JWKS deployments, rotate signing keys at the identity provider using an overlap period: publish the new public key in JWKS, begin issuing tokens with its new `kid`, allow cached key sets and previously issued short-lived tokens to age out, then retire the old key. For the HS256 compatibility path only, add a new `kid` and secret while retaining the old one; roll the API; configure the issuer to use the new `kid`; wait for old tokens to expire (plus clock skew); then remove the old key and roll again. Keep all private/signing material in a secret manager, never in source control or build arguments.
- iat, nbf, exp: numeric Unix timestamps; maximum lifetime is one hour.

The repository verifies these claims but does not host a user directory, sign tokens or implement an OIDC login page. Connect a trusted identity provider that can issue the configured HS256 format; do not hand out a shared long-lived bearer token. The local static bearer-token mode exists only for test/legacy compatibility and the LIVE API refuses to start in deployed mode unless SOC_AUTH_MODE=jwt.

To rotate: add a new kid and a new random signing secret to SOC_JWT_SIGNING_KEYS while retaining the old kid; roll the API; configure the identity provider to issue new tokens with the new kid; wait for all old one-hour tokens to expire (plus clock skew); then remove the old kid and roll again. Keep signing secrets in a secret manager, never in source control or build arguments.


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
