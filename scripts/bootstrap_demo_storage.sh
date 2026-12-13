#!/bin/sh
set -eu

: "${MINIO_ROOT_USER:?MINIO_ROOT_USER is required}"
: "${MINIO_ROOT_PASSWORD:?MINIO_ROOT_PASSWORD is required}"
: "${DEMO_S3_ACCESS_KEY_ID:?DEMO_S3_ACCESS_KEY_ID is required}"
: "${DEMO_S3_SECRET_ACCESS_KEY:?DEMO_S3_SECRET_ACCESS_KEY is required}"

: "${DEMO_RAW_BUCKET:?DEMO_RAW_BUCKET is required}"
: "${DEMO_EVIDENCE_BUCKET:?DEMO_EVIDENCE_BUCKET is required}"
if [ "$DEMO_RAW_BUCKET" != "chain2wire-demo-raw" ] || [ "$DEMO_EVIDENCE_BUCKET" != "chain2wire-demo-evidence" ]; then
  echo "DEMO bucket names must remain chain2wire-demo-raw and chain2wire-demo-evidence; update IAM policy before renaming." >&2
  exit 1
fi

attempt=0
until mc alias set demo http://demo-minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null 2>&1 \
  && mc ls demo >/dev/null 2>&1; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 60 ]; then
    echo "DEMO S3 object store did not become ready after 120 seconds" >&2
    exit 1
  fi
  sleep 2
done

mc mb --ignore-existing "demo/$DEMO_RAW_BUCKET"
mc mb --ignore-existing "demo/$DEMO_EVIDENCE_BUCKET"
mc version enable "demo/$DEMO_RAW_BUCKET"
mc version enable "demo/$DEMO_EVIDENCE_BUCKET"

if ! mc admin user info demo "$DEMO_S3_ACCESS_KEY_ID" >/dev/null 2>&1; then
  mc admin user add demo "$DEMO_S3_ACCESS_KEY_ID" "$DEMO_S3_SECRET_ACCESS_KEY"
fi
if ! mc admin policy info demo chain2wire-demo-object-access >/dev/null 2>&1; then
  mc admin policy create demo chain2wire-demo-object-access /policy/demo-s3-policy.json
fi
mc admin policy attach demo chain2wire-demo-object-access --user "$DEMO_S3_ACCESS_KEY_ID"

if ! mc ilm rule ls "demo/$DEMO_RAW_BUCKET" | grep -F "DEMO/raw/sha256/" >/dev/null 2>&1; then
  mc ilm rule add --prefix "DEMO/raw/sha256/" \
    --expire-days "${DEMO_RAW_RETENTION_DAYS:-7}" \
    --noncurrent-expire-days "${DEMO_RAW_NONCURRENT_RETENTION_DAYS:-1}" \
    "demo/$DEMO_RAW_BUCKET"
fi
if ! mc ilm rule ls "demo/$DEMO_EVIDENCE_BUCKET" | grep -F "DEMO/evidence/sha256/" >/dev/null 2>&1; then
  mc ilm rule add --prefix "DEMO/evidence/sha256/" \
    --expire-days "${DEMO_EVIDENCE_RETENTION_DAYS:-14}" \
    --noncurrent-expire-days "${DEMO_EVIDENCE_NONCURRENT_RETENTION_DAYS:-2}" \
    "demo/$DEMO_EVIDENCE_BUCKET"
fi

echo "DEMO buckets, app identity, object reset permissions and short retention are configured."
