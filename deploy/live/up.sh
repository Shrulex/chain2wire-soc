#!/usr/bin/env sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
cd "$ROOT"
ENV_FILE="${LIVE_ENV_FILE:-.env.live}"
[ -f "$ENV_FILE" ] || { echo "Missing $ENV_FILE; copy .env.live.example and configure a trusted JWT issuer." >&2; exit 2; }
[ -f .local-secrets/kafka/ca.crt ] || { echo "Missing local Redpanda mTLS material; run scripts/generate_local_kafka_pki.sh .local-secrets/kafka first." >&2; exit 2; }
docker compose --env-file "$ENV_FILE" -f docker-compose.yml -f compose.live.yaml --profile live config --quiet
docker compose --env-file "$ENV_FILE" -f docker-compose.yml -f compose.live.yaml --profile live up -d --build
