#!/usr/bin/env bash
set -Eeuo pipefail

COMPOSE=(docker compose -f docker-compose.yml -f compose.live.yaml -f compose.live.tls.yaml)
PROFILE_ARGS=(--profile live --profile live-tls)
OUTPUT=".local-secrets/tls/chain2wire-live-root-ca.crt"

"${COMPOSE[@]}" "${PROFILE_ARGS[@]}" up -d live-caddy
mkdir -p "$(dirname "$OUTPUT")"

for _ in $(seq 1 30); do
  curl --insecure --silent --output /dev/null "https://soc.localhost:${LIVE_TLS_PORT:-8443}/" || true
  if "${COMPOSE[@]}" "${PROFILE_ARGS[@]}" exec -T live-caddy test -s /data/caddy/pki/authorities/local/root.crt; then
    break
  fi
  sleep 1
done

"${COMPOSE[@]}" "${PROFILE_ARGS[@]}" cp live-caddy:/data/caddy/pki/authorities/local/root.crt "$OUTPUT"
chmod 600 "$OUTPUT"
sha256sum "$OUTPUT"
printf '\nLocal-only Caddy root CA exported to %s\n' "$OUTPUT"
printf 'Use curl --cacert %s https://soc.localhost:%s/\n' "$OUTPUT" "${LIVE_TLS_PORT:-8443}"
