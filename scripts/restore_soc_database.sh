#!/usr/bin/env bash
set -Eeuo pipefail

: "${SOC_MODE:?SOC_MODE must be demo or live}"
: "${BACKUP_FILE:?BACKUP_FILE must point to a verified PostgreSQL backup}"

case "$SOC_MODE" in
  demo)
    : "${DEMO_DATABASE_ADMIN_URL:?DEMO_DATABASE_ADMIN_URL required}"
    DB_URL="$DEMO_DATABASE_ADMIN_URL"
    ;;
  live)
    : "${LIVE_MIGRATION_DATABASE_URL:?LIVE_MIGRATION_DATABASE_URL required}"
    DB_URL="$LIVE_MIGRATION_DATABASE_URL"
    ;;
  *)
    echo "SOC_MODE must be exactly demo or live" >&2
    exit 2
    ;;
esac

if [ "${CONFIRM_RESTORE:-}" != "RESTORE-$SOC_MODE" ]; then
  echo "Set CONFIRM_RESTORE=RESTORE-$SOC_MODE to authorize replacing the selected tenant database." >&2
  exit 2
fi

test -f "$BACKUP_FILE"
test -f "$BACKUP_FILE.sha256"
(
  cd "$(dirname "$BACKUP_FILE")"
  sha256sum --check "$(basename "$BACKUP_FILE").sha256"
)

PG_RESTORE_ARGS=(
  --clean
  --if-exists
  --no-owner
  --no-acl
  --exit-on-error
  --single-transaction
  "--dbname=$DB_URL"
)

case "$BACKUP_FILE" in
  *.dump.age)
    : "${AGE_IDENTITY_FILE:?AGE_IDENTITY_FILE must point to the private age identity file}"
    if [ ! -f "$AGE_IDENTITY_FILE" ] || [ ! -r "$AGE_IDENTITY_FILE" ]; then
      echo "AGE_IDENTITY_FILE must be a readable regular file" >&2
      exit 2
    fi
    command -v age >/dev/null 2>&1 || {
      echo "age is required to decrypt this backup" >&2
      exit 127
    }
    # Keep plaintext off disk. pipefail plus pg_restore --single-transaction
    # ensures authentication/decryption failure cannot be reported as success
    # or commit a partial restore.
    # With no input filename, pg_restore reads the decrypted archive from stdin.
    age --decrypt --identity "$AGE_IDENTITY_FILE" "$BACKUP_FILE" |
      pg_restore "${PG_RESTORE_ARGS[@]}"
    ;;
  *.dump)
    if [ "${ALLOW_UNENCRYPTED_BACKUP:-}" != "1" ]; then
      echo "Refusing an unencrypted backup. Set ALLOW_UNENCRYPTED_BACKUP=1 only for disposable, non-sensitive lab data." >&2
      exit 2
    fi
    pg_restore "${PG_RESTORE_ARGS[@]}" "$BACKUP_FILE"
    ;;
  *)
    echo "Unsupported backup extension; expected .dump.age or an explicitly allowed .dump" >&2
    exit 2
    ;;
esac

echo "Restore command completed for SOC_MODE=$SOC_MODE. Verify schema migrations, row counts, audit chain and object-store references before reopening traffic."
