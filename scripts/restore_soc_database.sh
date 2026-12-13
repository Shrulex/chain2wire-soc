#!/bin/sh
set -eu

: "${SOC_MODE:?SOC_MODE must be demo or live}"
: "${BACKUP_FILE:?BACKUP_FILE must point to a verified custom-format pg_dump}"
case "$SOC_MODE" in
  demo) : "${DEMO_DATABASE_ADMIN_URL:?DEMO_DATABASE_ADMIN_URL required}"; DB_URL="$DEMO_DATABASE_ADMIN_URL" ;;
  live) : "${LIVE_MIGRATION_DATABASE_URL:?LIVE_MIGRATION_DATABASE_URL required}"; DB_URL="$LIVE_MIGRATION_DATABASE_URL" ;;
  *) echo "SOC_MODE must be exactly demo or live" >&2; exit 2 ;;
esac

test -f "$BACKUP_FILE"
test -f "$BACKUP_FILE.sha256"
(cd "$(dirname "$BACKUP_FILE")" && sha256sum --check "$(basename "$BACKUP_FILE").sha256")
if [ "${CONFIRM_RESTORE:-}" != "RESTORE-$SOC_MODE" ]; then
  echo "Set CONFIRM_RESTORE=RESTORE-$SOC_MODE to authorize replacing the selected tenant database." >&2
  exit 2
fi
pg_restore --clean --if-exists --no-owner --no-acl --exit-on-error --dbname="$DB_URL" "$BACKUP_FILE"
echo "Restore command completed for SOC_MODE=$SOC_MODE. Verify schema migrations, row counts, audit chain and object-store references before reopening traffic."
