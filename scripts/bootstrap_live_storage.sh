#!/bin/sh
set -eu

: "${MINIO_ROOT_USER:?MINIO_ROOT_USER is required}"
: "${MINIO_ROOT_PASSWORD:?MINIO_ROOT_PASSWORD is required}"
: "${LIVE_S3_ACCESS_KEY_ID:?LIVE_S3_ACCESS_KEY_ID is required}"
: "${LIVE_S3_SECRET_ACCESS_KEY:?LIVE_S3_SECRET_ACCESS_KEY is required}"
: "${LIVE_RAW_BUCKET:?LIVE_RAW_BUCKET is required}"
: "${LIVE_EVIDENCE_BUCKET:?LIVE_EVIDENCE_BUCKET is required}"

attempt=0
until mc alias set live http://live-minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null 2>&1 \
  && mc ls live >/dev/null 2>&1; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 60 ]; then
    echo "LIVE S3 object store did not become ready after 120 seconds" >&2
    exit 1
  fi
  sleep 2
done

mc mb --ignore-existing "live/$LIVE_RAW_BUCKET"
mc mb --ignore-existing "live/$LIVE_EVIDENCE_BUCKET"
mc version enable "live/$LIVE_RAW_BUCKET"
mc version enable "live/$LIVE_EVIDENCE_BUCKET"

if ! mc admin user info live "$LIVE_S3_ACCESS_KEY_ID" >/dev/null 2>&1; then
  mc admin user add live "$LIVE_S3_ACCESS_KEY_ID" "$LIVE_S3_SECRET_ACCESS_KEY"
fi
if ! mc admin policy info live chain2wire-live-object-access >/dev/null 2>&1; then
  mc admin policy create live chain2wire-live-object-access /policy/live-s3-policy.json
fi
mc admin policy attach live chain2wire-live-object-access --user "$LIVE_S3_ACCESS_KEY_ID"

# Prefix-scoped lifecycle rules preserve historical object versions for a
# bounded grace period. Check the configured prefix before adding each rule so
# that rerunning this bootstrap does not accumulate duplicate expirations.
if ! mc ilm rule ls "live/$LIVE_RAW_BUCKET" | grep -F "LIVE/raw/sha256/" >/dev/null 2>&1; then
  mc ilm rule add --prefix "LIVE/raw/sha256/" \
    --expire-days "${LIVE_RAW_RETENTION_DAYS:-180}" \
    --noncurrent-expire-days "${LIVE_RAW_NONCURRENT_RETENTION_DAYS:-30}" \
    "live/$LIVE_RAW_BUCKET"
fi
if ! mc ilm rule ls "live/$LIVE_EVIDENCE_BUCKET" | grep -F "LIVE/evidence/sha256/" >/dev/null 2>&1; then
  mc ilm rule add --prefix "LIVE/evidence/sha256/" \
    --expire-days "${LIVE_EVIDENCE_RETENTION_DAYS:-365}" \
    --noncurrent-expire-days "${LIVE_EVIDENCE_NONCURRENT_RETENTION_DAYS:-90}" \
    "live/$LIVE_EVIDENCE_BUCKET"
fi

echo "LIVE buckets, versioning, least-privilege object identity and lifecycle retention are configured."
