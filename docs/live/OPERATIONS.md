# LIVE operations and local deployment

**Status:** isolated LIVE implementation branch. It is not yet merged, run against the full local dependency stack, or deployed to a cloud environment. The existing hosted service remains the synthetic, read-only DEMO.

## Isolation contract

| Plane | DEMO | LIVE |
|---|---|---|
| API | Existing SOC API | Dedicated LIVE ingestion API |
| Persistence | Existing SQLite SOC store | Dedicated PostgreSQL database and volume |
| Objects | No durable object store | Separate raw and evidence S3 buckets |
| Broker | Existing SOC topics | chain2wire.live.events.v1 and chain2wire.live.quarantine.v1 |
| Broker identity | Existing ingestion/relay identities | Dedicated LIVE API and worker mTLS principals |
| API credentials | DEMO/read-only settings | Three distinct ingestion, alert and read tokens |
| Operator view | Existing synthetic dashboard | Separate /live view behind its own UI token |

The LIVE API publishes only to the LIVE topic namespace. The worker rejects non-LIVE envelopes. PostgreSQL rows have a tenant_id='LIVE' constraint. Object references must resolve inside the configured LIVE bucket and prefix. The LIVE dashboard never queries the DEMO API. Do not point either runtime at the other's database, bucket or broker topics.

## Local launch (WSL 2 / Docker Desktop)

1. Copy the template to a separate, ignored file:

       cp .env.live.example .env.live

2. Replace every replace_with placeholder with a distinct random URL-safe value. Generate each secret independently with:

       openssl rand -hex 32

   Set LIVE_POSTGRES_PASSWORD, MINIO_ROOT_PASSWORD, LIVE_S3_SECRET_ACCESS_KEY, LIVE_INGEST_TOKEN, LIVE_ALERT_TOKEN and LIVE_READ_TOKEN to different values. Keep the MinIO root credential separate from the limited LIVE object-store credential. The six legacy NEO4J / ingestion / DEMO values in the template only satisfy Compose interpolation in inactive full-lab services; they are not mounted into LIVE containers.

3. In WSL, set KAFKA_CERT_GID to the output of id -g in .env.live. Generate the local broker and dedicated LIVE API/worker certificates:

       ./scripts/generate_local_kafka_pki.sh

   This script refuses to overwrite an existing local private-key directory. To deliberately rotate the disposable local test PKI, back up or remove .local-secrets/kafka first. Private keys remain local and are ignored by Git.

4. Start only the secured broker dependencies and LIVE services:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live up -d --build

   The LIVE profile starts the one-node local Redpanda broker, PostgreSQL, MinIO, a one-shot bucket/ACL/migration bootstrap, the isolated LIVE API and the continuous LIVE worker. It does not start the unrelated Neo4j, Anvil, ingestion or DEMO SOC services.

5. Check startup and the worker heartbeat:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live ps
       curl --fail http://127.0.0.1:8010/healthz
       curl --fail -H "Authorization: Bearer $LIVE_READ_TOKEN" http://127.0.0.1:8010/v1/overview

   /healthz returns degraded until the worker heartbeat is fresh. It is a readiness signal, not proof that a detector has high accuracy. The API listens only on host loopback port 8010. The broker, database and MinIO API/console have no host-published ports.

6. Start the separate dashboard locally. Configure dashboard/.env.local with the local API URL, the LIVE_READ_TOKEN from .env.live, and a different LIVE_UI_ACCESS_TOKEN generated with openssl rand -hex 32:

       LIVE_SOC_API_BASE_URL=http://127.0.0.1:8010
       LIVE_READ_TOKEN=<the LIVE_READ_TOKEN from .env.live>
       LIVE_UI_ACCESS_TOKEN=<a different random 64-hex-character secret>

   Then run:

       cd dashboard
       npm install
       npm run dev

   Open http://localhost:3000/live. Enter LIVE_UI_ACCESS_TOKEN in the page. That UI token stays in page memory only; the backend LIVE_READ_TOKEN is used only by the Next.js server proxy and is never sent to the browser. The hosted Render dashboard does not have these variables, so its LIVE view remains disabled by default.

7. Submit an authorised telemetry file through the API using the dedicated ingestion identity:

       curl --fail-with-body -X POST http://127.0.0.1:8010/v1/telemetry \
         -H "Authorization: Bearer $LIVE_INGEST_TOKEN" \
         -H "X-Source-Format: jsonl" \
         -H "Content-Type: application/x-ndjson" \
         --data-binary @telemetry.jsonl

   Only submit telemetry you are authorised to process. The API stores the original upload as a content-addressed raw object and then publishes normalised records. A response of 202 means all accepted records were queued; 207 indicates row-level parse errors. On an ambiguous broker-delivery failure, retry the exact same input file; IDs are stable for a given raw-object hash and row index. A different file reusing an event ID is a conflict and is quarantined.

   Typed code/flow alerts use POST /v1/alerts with the separate LIVE_ALERT_TOKEN. They must match the strict CodeSliceAlert or EncryptedFlowAlert schemas. Ordinary telemetry by itself does not create an incident.

## Read-only operator endpoints

All data-returning endpoints require Authorization: Bearer LIVE_READ_TOKEN:

- GET /v1/overview — durable counts and worker heartbeat.
- GET /v1/events?limit=100 — recent persisted telemetry/alert events.
- GET /v1/incidents?limit=100 — incident queue.
- GET /v1/incidents/{incident_id} — incident evidence lineage.
- GET /healthz — readiness summary only.

The /live dashboard is read-only. It has no triage disposition buttons, SOAR switches or containment actions.

## Processing and evidence guarantees

- The worker validates mode, tenant, schema version, record type, event ID, bucket, object key and byte count.
- It downloads the referenced object and recomputes SHA-256 over the actual bytes. S3 metadata alone is not treated as proof of integrity.
- Valid records and their incident/evidence links are persisted transactionally in PostgreSQL before the Kafka offset is committed synchronously.
- Transient PostgreSQL, object-store, DLQ or broker failures do not advance the source offset. Processing is at-least-once; idempotency checks handle replay.
- Permanently invalid or conflicting records are published to the LIVE quarantine topic using metadata and hashes only. The original payload is not copied to the DLQ or quarantine audit record.
- Alert correlation requires an explicit shared provenance value or evidence reference, within the same scenario. An incident remains NEEDS_HUMAN; no autonomous block, dismiss or containment is performed.
- Audit entries are append-only at the SQL trigger layer and hash-chained. PostgresLiveRepository.verify_audit_chain() is available for an operator integrity check; this is tamper-evidence, not protection from a database superuser or compromised storage administrator.

## Retention, backups and shutdown

The local MinIO bootstrap creates separate versioned buckets, grants the application user only list/get/put access to those buckets/prefixes, and installs configurable lifecycle expiry (default: 180 days for raw telemetry, 365 days for evidence; noncurrent versions have shorter grace periods). These are operational defaults only. Confirm legal, privacy and incident-retention requirements before using real data. Versioning plus lifecycle is not immutable/WORM storage; the local administrator can still change policy or delete data.

The PostgreSQL and MinIO data volumes survive normal container recreation. They do not protect against host loss. Back up the PostgreSQL database and object buckets to a separate, access-controlled destination and test restoration before relying on them. Do not use the Render DEMO SQLite filesystem for LIVE evidence.

Stop services without deleting data:

       docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live down

Destructive: adding -v deletes the separate LIVE PostgreSQL and object-store volumes.

## Security and production deployment requirements

The included Compose topology is for a single-host authorised lab. It uses one Redpanda broker with replication factor 1, a local PostgreSQL owner account shared by the local API/worker/migrator, and MinIO on an internal Docker network. It is not HA, an audited cloud control plane, a regulated evidence vault or a hostile-code sandbox.

A production deployment must provide separate runtime and migration Postgres roles; database TLS, managed backups/PITR and restore exercises; S3 IAM scoped per role/bucket with server-side encryption, versioning, immutable retention/object-lock where required and off-site replication; a multi-node Kafka/Redpanda cluster with production mTLS/ACLs and topic replication; secret-manager-backed token rotation; HTTPS ingress, WAF/abuse controls and an external identity provider/RBAC; central monitoring/alerting; and a tested incident response process. Set LIVE_DATABASE_URL to a TLS-enforced PostgreSQL connection string and LIVE_S3_ENDPOINT_URL to an HTTPS endpoint outside local Compose.

The exact runtime variables are named in .env.live.example and compose.live.yaml. Do not put secret values in GitHub, Render YAML, build arguments, CI logs or frontend NEXT_PUBLIC_* variables. Do not deploy any LIVE service by editing the existing DEMO Render service.

## Render and the no-charge constraint

The existing two Render Free services stay unchanged and continue to serve the synthetic DEMO. Render's Free tier is unsuitable for a continuous consumer and durable incident/evidence retention: Free web services spin down after 15 minutes without inbound traffic and have ephemeral local filesystems; Free Postgres is limited to 1 GB, expires after 30 days and has no backups. Render does not offer a Free background-worker plan. See the official [Free instance limits](https://render.com/docs/free), [pricing](https://render.com/pricing), and [private-network limits](https://render.com/docs/private-network).

No paid service, Postgres, worker, Key Value, object store, plan upgrade, payment method or billing setting has been provisioned or changed for this branch. The production topology is documented and locally runnable, but hosted LIVE activation is intentionally blocked under the existing no-purchase constraint.


## Optional LIVE SOAR dry-run planning

Set independent LIVE_SOAR_ANALYST_TOKEN and LIVE_SOAR_COMMANDER_TOKEN values in .env.live, then recreate the LIVE API. These credentials provide fixed analyst/incident-commander roles; there is no client-supplied role field. The API supports only POST /v1/soar/plans for an existing LIVE incident. It returns an auditable DRY_RUN plan and cannot execute response actions. Example:

```bash
curl --fail-with-body -X POST http://127.0.0.1:8010/v1/soar/plans \
  -H "Authorization: Bearer $LIVE_SOAR_ANALYST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"playbook_id":"evidence-enrichment","incident_id":"<existing-live-incident-id>","targets":["asset:example"]}'
```

The plan request is rate-limited in PostgreSQL and recorded in the LIVE audit chain. The endpoint-containment and indicator-blocking playbooks remain disabled. No execution endpoint or vendor adapter exists. Leave both operator credentials unset to keep the API route disabled.
