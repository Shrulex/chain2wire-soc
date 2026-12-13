#!/usr/bin/env sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
cd "$ROOT"
ENV_FILE="${DEMO_ENV_FILE:-.env.demo}"
[ -f "$ENV_FILE" ] || { echo "Missing $ENV_FILE; copy .env.demo.example and generate independent secrets." >&2; exit 2; }
[ -f .local-secrets/kafka/ca.crt ] || { echo "Missing local Redpanda mTLS material; run scripts/generate_local_kafka_pki.sh .local-secrets/kafka first." >&2; exit 2; }
docker compose --env-file "$ENV_FILE" -f docker-compose.yml -f compose.demo.yaml --profile demo up -d --build
