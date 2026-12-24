# LIVE TLS reverse-proxy runbook

## Scope

The optional local LIVE TLS profile places Caddy in front of the LIVE dashboard and API. It binds only to loopback and uses Caddy's internal CA. This gives a self-hostable, no-purchase way to test TLS termination, reverse-proxy routing and baseline security headers without exposing the LIVE services publicly.

It is **not** a production certificate or public-domain configuration. The Caddy root CA is local-only and must never be distributed as a trusted enterprise CA.

## Start the local profile

Prerequisites: Docker Compose, a configured `.env` for the LIVE profile, generated Kafka client certificates under `.local-secrets/kafka`, and the LIVE services already configured for a local Keycloak/OIDC issuer or another valid local issuer.

Start the LIVE stack and TLS proxy:

```bash
docker compose -f docker-compose.yml -f compose.live.yaml -f compose.live.tls.yaml --profile live --profile live-tls up -d --build
bash scripts/export_live_tls_root_ca.sh
bash scripts/verify_live_tls_profile.sh
```

The endpoints are:
- Dashboard: `https://soc.localhost:8443/`
- API: `https://api.soc.localhost:8443/healthz`

The CA is exported to `.local-secrets/tls/chain2wire-live-root-ca.crt` with mode 0600. Keep it private to the local machine. For command-line verification, use `curl --cacert .local-secrets/tls/chain2wire-live-root-ca.crt`. Browser trust installation is optional and should only be done on a disposable development machine.

Stop the proxy and stack with the same Compose files and `down`. Do not use `down --volumes` unless intentionally destroying local databases, object storage and Caddy's local CA.

## Reproducible smoke test

`.github/workflows/live-tls-profile.yml` starts two disposable HTTP upstreams and the same Caddyfile, exports the ephemeral root CA, verifies both HTTPS routes with certificate validation, checks backend identity and verifies security headers. This test does not need LIVE secrets, external DNS or a hosted certificate authority.

## Production adaptation

For a real deployment:
1. Replace `soc.localhost` and `api.soc.localhost` with operator-owned DNS names.
2. Use a publicly trusted ACME certificate or an approved internal PKI; do not use the local Caddy CA.
3. Restrict inbound traffic to the approved ingress and expose only the intended HTTPS listener.
4. Keep `SOC_JWT_ISSUER`, `SOC_JWT_AUDIENCE`, `SOC_JWT_JWKS_URL` and all service secrets in the deployment secret manager.
5. Validate HSTS policy, secure headers, certificate renewal, issuer/audience/JWKS rotation and monitoring in the target environment.
6. Obtain independent security review before production traffic.

External DNS, public certificate issuance, production OIDC issuer and secret custody remain operator-side boundaries.
