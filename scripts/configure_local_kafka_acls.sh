#!/usr/bin/env bash
set -euo pipefail

rpk_admin() {
  rpk -X brokers=127.0.0.1:9092 -X tls.enabled=true -X tls.ca=/etc/redpanda/certs/ca.crt -X tls.cert=/etc/redpanda/certs/admin.crt -X tls.key=/etc/redpanda/certs/admin.key -X admin.hosts=127.0.0.1:9644 "$@"
}

rpk_admin cluster config set superusers '["CN=chain2wire-admin"]'
rpk_admin cluster config set kafka_enable_authorization true

for topic in pr.events build.events zeek.flows wire.drift security.telemetry chain2wire.soc.quarantine; do
  rpk_admin topic create "$topic" --if-not-exists --partitions 1 --replicas 1
done

acl_topic() {
  local principal="$1"
  local operations="$2"
  local topic="$3"
  rpk_admin security acl create --allow-principal "$principal" --operation "$operations" --topic "$topic"
}

acl_group() {
  local principal="$1"
  local operations="$2"
  local group="$3"
  rpk_admin security acl create --allow-principal "$principal" --operation "$operations" --group "$group"
}

for topic in pr.events build.events zeek.flows wire.drift security.telemetry; do
  acl_topic "CN=chain2wire-ingestion" "write,describe" "$topic"
  acl_topic "CN=chain2wire-relay" "read,describe" "$topic"
  acl_topic "CN=chain2wire-runtime-test" "read,write,describe" "$topic"
done

acl_topic "CN=chain2wire-relay" "write,describe" "chain2wire.soc.quarantine"
acl_topic "CN=chain2wire-runtime-test" "read,write,describe" "chain2wire.soc.quarantine"
acl_group "CN=chain2wire-relay" "read" "chain2wire-soc-relay-v1"
acl_group "CN=chain2wire-runtime-test" "read" "chain2wire-relay-runtime-smoke"
acl_group "CN=chain2wire-runtime-test" "read,describe" "chain2wire-soc-relay-v1"

rpk_admin security acl list --allow-principal "CN=chain2wire-ingestion"
rpk_admin security acl list --allow-principal "CN=chain2wire-relay"
rpk_admin security acl list --allow-principal "CN=chain2wire-runtime-test"
echo "Redpanda mTLS identities, authorization and least-privilege ACLs configured."
