#!/usr/bin/env bash
set -Eeuo pipefail

: "${SOC_MODE:?SOC_MODE must be demo or live}"
: "${BACKUP_OUTPUT_DIR:?BACKUP_OUTPUT_DIR required}"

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

BACKUP_ENCRYPTION="${BACKUP_ENCRYPTION:-age}"
case "$BACKUP_ENCRYPTION" in
  age)
    : "${AGE_RECIPIENT:?AGE_RECIPIENT is required; generate an age key pair and use its public recipient}"
    command -v age >/dev/null 2>&1 || {
      echo "age is required for encrypted backups; install age or explicitly opt into an unencrypted lab backup." >&2
      exit 127
    }
    EXTENSION=".dump.age"
    ;;
  none)
    if [ "${ALLOW_UNENCRYPTED_BACKUP:-}" != "1" ]; then
      echo "Unencrypted backups are disabled. Set ALLOW_UNENCRYPTED_BACKUP=1 only for disposable, non-sensitive lab data." >&2
      exit 2
    fi
    EXTENSION=".dump"
    ;;
  *)
    echo "BACKUP_ENCRYPTION must be age or none" >&2
    exit 2
    ;;
esac

mkdir -p "$BACKUP_OUTPUT_DIR"
umask 077
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="${BACKUP_OUTPUT_DIR%/}/chain2wire-$SOC_MODE-$STAMP$EXTENSION"
WORK_DIR="$(mktemp -d "${BACKUP_OUTPUT_DIR%/}/.chain2wire-$SOC_MODE-backup.XXXXXX")"
TEMP_FILE="$WORK_DIR/backup"
CHECKSUM_TEMP="$WORK_DIR/checksum"
FILE_CREATED=0
CHECKSUM_CREATED=0
SUCCESS=0

cleanup() {
  status=$?
  if [ "$SUCCESS" != "1" ]; then
    if [ "$CHECKSUM_CREATED" = "1" ]; then
      rm -f -- "$FILE.sha256"
    fi
    if [ "$FILE_CREATED" = "1" ]; then
      rm -f -- "$FILE"
    fi
  fi
  rm -rf -- "$WORK_DIR"
  exit "$status"
}
trap cleanup EXIT

if [ -e "$FILE" ] || [ -e "$FILE.sha256" ]; then
  echo "Refusing to overwrite an existing backup or checksum: $FILE" >&2
  exit 1
fi

case "$BACKUP_ENCRYPTION" in
  age)
    # pipefail is important: a failed pg_dump must not be hidden by age's
    # successful finalisation of a truncated stream. Plaintext never reaches
    # the backup directory or a named temporary file.
    pg_dump --format=custom --no-owner --no-acl "$DB_URL" |
      age --encrypt --recipient "$AGE_RECIPIENT" > "$TEMP_FILE"
    ;;
  none)
    # Compatibility for disposable, non-sensitive local lab data only.
    pg_dump --format=custom --no-owner --no-acl "$DB_URL" > "$TEMP_FILE"
    ;;
esac

test -s "$TEMP_FILE"
chmod 600 "$TEMP_FILE"
DIGEST="$(sha256sum "$TEMP_FILE" | awk '{print $1}')"
if [[ ! "$DIGEST" =~ ^[0-9a-f]{64}$ ]]; then
  echo "Could not calculate a valid SHA-256 for the backup" >&2
  exit 1
fi
printf '%s  %s\n' "$DIGEST" "$(basename "$FILE")" > "$CHECKSUM_TEMP"
chmod 600 "$CHECKSUM_TEMP"

# Hard links publish the completed files atomically and refuse to replace an
# existing destination. WORK_DIR is created inside BACKUP_OUTPUT_DIR so both
# links are on the same filesystem.
ln "$TEMP_FILE" "$FILE"
FILE_CREATED=1
ln "$CHECKSUM_TEMP" "$FILE.sha256"
CHECKSUM_CREATED=1
SUCCESS=1

if [ "$BACKUP_ENCRYPTION" = "age" ]; then
  echo "Created age-encrypted PostgreSQL backup: $FILE"
  echo "SHA-256 sidecar: $FILE.sha256"
  echo "Copy both files to a separate access-controlled destination; keep the age identity private and separate."
else
  echo "Created UNENCRYPTED PostgreSQL lab backup: $FILE"
  echo "Do not use this mode for sensitive or operational LIVE data."
  echo "SHA-256 sidecar: $FILE.sha256"
fi
