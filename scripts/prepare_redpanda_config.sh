#!/bin/sh
set -eu

CONFIG_DIR="/etc/redpanda"
SOURCE_NODE_CONFIG="/source/redpanda.yaml"
SOURCE_BOOTSTRAP_CONFIG="/source/.bootstrap.yaml"

if ! id redpanda >/dev/null 2>&1; then
  echo "Redpanda image does not contain the expected redpanda runtime account" >&2
  exit 2
fi

REDPANDA_UID="$(id -u redpanda)"
REDPANDA_GID="$(id -g redpanda)"

mkdir -p "$CONFIG_DIR"
cp "$SOURCE_NODE_CONFIG" "$CONFIG_DIR/redpanda.yaml"
cp "$SOURCE_BOOTSTRAP_CONFIG" "$CONFIG_DIR/.bootstrap.yaml"
chown -R "$REDPANDA_UID:$REDPANDA_GID" "$CONFIG_DIR"
chmod 0755 "$CONFIG_DIR"
chmod 0644 "$CONFIG_DIR/redpanda.yaml" "$CONFIG_DIR/.bootstrap.yaml"

printf 'Prepared Redpanda configuration volume for uid=%s gid=%s\n' "$REDPANDA_UID" "$REDPANDA_GID"
