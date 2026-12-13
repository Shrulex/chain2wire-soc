#!/usr/bin/env bash
set -eu

rpk_admin() {
  rpk -X brokers=127.0.0.1:9092 -X tls.enabled=true -X tls.ca=/etc/redpanda/certs/ca.crt -X tls.cert=/etc/redpanda/certs/admin.crt -X tls.key=/etc/redpanda/certs/admin.key -X admin.hosts=127.0.0.1:9644 "$@"
}

rpk_admin cluster config set superusers '["CN=chain2wire-admin"]'
rpk_admin cluster config set kafka_enable_authorization true

for topic in pr.events build.events zeek.flows wire.drift security.telemetry security.sigma.matches chain2wire.soc.quarantine chain2wire.live.events.v1 chain2wire.live.quarantine.v1 chain2wire.demo.events.v1 chain2wire.demo.quarantine.v1; do
  rpk_admin topic create "$topic" --if-not-exists --partitions 3 --replicas 1
done

acl_topic() {
  rpk_admin security acl create --allow-principal "$1" --operation "$2" --topic "$3"
}

acl_group() {
  rpk_admin security acl create --allow-principal "$1" --operation "$2" --group "$3"
}

for topic in pr.events build.events zeek.flows wire.drift security.telemetry security.sigma.matches; do
  acl_topic "CN=chain2wire-ingestion" "write,describe" "$topic"
  acl_topic "CN=chain2wire-relay" "read,describe" "$topic"
  acl_topic "CN=chain2wire-runtime-test" "read,write,describe" "$topic"
done

acl_topic "CN=chain2wire-relay" "write,describe" "chain2wire.soc.quarantine"
acl_topic "CN=chain2wire-runtime-test" "read,write,describe" "chain2wire.soc.quarantine"
acl_topic "CN=chain2wire-live-api" "write,describe" "chain2wire.live.events.v1"
acl_topic "CN=chain2wire-live-worker" "read,describe" "chain2wire.live.events.v1"
acl_topic "CN=chain2wire-live-worker" "write,describe" "chain2wire.live.quarantine.v1"
acl_topic "CN=chain2wire-demo-api" "write,describe" "chain2wire.demo.events.v1"
acl_topic "CN=chain2wire-demo-worker" "read,describe" "chain2wire.demo.events.v1"
acl_topic "CN=chain2wire-demo-worker" "write,describe" "chain2wire.demo.quarantine.v1"
acl_group "CN=chain2wire-relay" "read" "chain2wire-soc-relay-v1"
acl_group "CN=chain2wire-live-worker" "read" "chain2wire-live-worker-v1"
acl_group "CN=chain2wire-demo-worker" "read" "chain2wire-demo-worker-v1"
acl_group "CN=chain2wire-runtime-test" "read" "chain2wire-relay-runtime-smoke"
acl_group "CN=chain2wire-runtime-test" "read,describe" "chain2wire-soc-relay-v1"

rpk_admin security acl list --allow-principal "CN=chain2wire-ingestion"
rpk_admin security acl list --allow-principal "CN=chain2wire-relay"
rpk_admin security acl list --allow-principal "CN=chain2wire-runtime-test"
rpk_admin security acl list --allow-principal "CN=chain2wire-live-api"
rpk_admin security acl list --allow-principal "CN=chain2wire-live-worker"
rpk_admin security acl list --allow-principal "CN=chain2wire-demo-api"
rpk_admin security acl list --allow-principal "CN=chain2wire-demo-worker"
echo "Redpanda mTLS identities, authorization and least-privilege ACLs configured."
