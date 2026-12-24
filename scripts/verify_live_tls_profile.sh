#!/usr/bin/env bash
set -Eeuo pipefail

PORT="${LIVE_TLS_PORT:-8443}"
ROOT_CA=".local-secrets/tls/chain2wire-live-root-ca.crt"
for _ in $(seq 1 30); do
  if curl --silent --fail --cacert "$ROOT_CA" "https://soc.localhost:$PORT/" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

dashboard="$(curl --silent --show-error --fail --cacert "$ROOT_CA" -D - "https://soc.localhost:$PORT/")"
api="$(curl --silent --show-error --fail --cacert "$ROOT_CA" -D - "https://api.soc.localhost:$PORT/healthz")"
grep -qi '^X-Content-Type-Options: nosniff' <<<"$dashboard"
grep -qi '^X-Frame-Options: DENY' <<<"$dashboard"
grep -q '"backend": "live-dashboard"' <<<"$dashboard"
grep -q '"backend": "live-api"' <<<"$api"
printf 'LIVE TLS reverse proxy verified on loopback port %s\n' "$PORT"
