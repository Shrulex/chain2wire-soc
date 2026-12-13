#!/bin/sh
set -eu

: "${SOC_MODE:?SOC_MODE must be demo or live}"
case "$SOC_MODE" in
  demo)
    : "${DEMO_DATABASE_ADMIN_URL:?DEMO_DATABASE_ADMIN_URL required}"
    : "${BACKUP_OUTPUT_DIR:?BACKUP_OUTPUT_DIR required}"
    DB_URL="$DEMO_DATABASE_ADMIN_URL"
    ;;
  live)
    : "${LIVE_MIGRATION_DATABASE_URL:?LIVE_MIGRATION_DATABASE_URL required}"
    : "${BACKUP_OUTPUT_DIR:?BACKUP_OUTPUT_DIR required}"
    DB_URL="$LIVE_MIGRATION_DATABASE_URL"
    ;;
  *)
    echo "SOC_MODE must be exactly demo or live" >&2
    exit 2
    ;;
esac

mkdir -p "$BACKUP_OUTPUT_DIR"
umask 077
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="$BACKUP_OUTPUT_DIR/chain2wire-$SOC_MODE-$STAMP.dump"
pg_dump --format=custom --no-owner --no-acl --file="$FILE" "$DB_URL"
sha256sum "$FILE" > "$FILE.sha256"
echo "Created encrypted-at-rest dependent database dump candidate: $FILE"
echo "Store it only in an access-controlled, encrypted backup destination and test restore."
