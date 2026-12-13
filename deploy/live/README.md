# LIVE operator deployment

This is a self-hosted integration profile, not a turnkey HA production cluster.

1. Copy `.env.live.example` to `.env.live`; use unique secrets and configure `SOC_JWT_ISSUER`, `SOC_JWT_AUDIENCE`, and a rotating key set from a trusted identity issuer. Never commit the file.
2. Generate local Redpanda mTLS identities: `bash scripts/generate_local_kafka_pki.sh .local-secrets/kafka`.
3. Review `docs/live/OPERATIONS.md` and `docs/live/PRODUCTION_READINESS.md`.
4. Validate and start: `sh deploy/live/up.sh`.

The wrapper intentionally does not create credentials, register an identity provider, provision cloud services, or enable billing. The operator must supply these independently.

The API binds to loopback on port 8010 and the LIVE dashboard binds to loopback on port 3000 by default. Open http://127.0.0.1:3000/live and enter a short-lived JWT from the configured trusted issuer. The dashboard uses a separate internal frontend network to reach the API; it has no database, broker or object-store credentials. Place the dashboard/API behind an operator-managed TLS ingress before remote use. The Compose profile uses one Redpanda broker and local MinIO; replication factor 1, no KMS, no off-host backups and no HA are provided. For production, replace these with independently operated multi-node Redpanda/Kafka, managed or clustered PostgreSQL with PITR, encrypted versioned object storage with Object Lock where required, external secrets, TLS for every service link, monitoring/alerting and rehearsed disaster recovery.

LIVE is one isolated operational tenant in this profile. It is not a multi-customer managed-SOC tenancy implementation. SOAR remains dry-run only; no enforcement adapter is included. Never use demo triggers/reset with LIVE data.
