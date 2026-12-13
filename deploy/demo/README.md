# Examiner DEMO deployment

This wrapper starts the isolated interactive DEMO stack from the repository root.

1. Copy `.env.demo.example` to `.env.demo` and replace every placeholder with independent random secrets. Do not commit the result.
2. Generate local Redpanda mTLS identities: `bash scripts/generate_local_kafka_pki.sh .local-secrets/kafka`.
3. Start locally: `sh deploy/demo/up.sh`.
4. Open `http://127.0.0.1:3000/demo-lab`.

For public HTTPS, configure `DEMO_DOMAIN` DNS and `DEMO_ACME_EMAIL`, then run `sh deploy/demo/up-public.sh`. This publishes only Caddy's HTTP/HTTPS ingress; do not publish API, PostgreSQL, Redpanda or MinIO ports.

DEMO scenarios are inert synthetic telemetry and never execute payloads. Reset is destructive to DEMO state only. Do not put customer telemetry or LIVE credentials in this profile.

This profile uses one local Redpanda node and local MinIO. It is a showcase/lab deployment, not HA or a production availability guarantee.
