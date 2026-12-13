#!/usr/bin/env bash
set -euo pipefail

if [[ "$#" -gt 1 ]]; then
  echo "Usage: $0 [output-directory]" >&2
  exit 2
fi
OUT_DIR=".local-secrets/kafka"
if [[ "$#" -eq 1 ]]; then
  OUT_DIR="$1"
fi
if ! command -v openssl >/dev/null 2>&1; then
  echo "openssl is required to generate the local Redpanda mTLS PKI" >&2
  exit 2
fi

umask 077
mkdir -p "$OUT_DIR"
if find "$OUT_DIR" -maxdepth 1 -type f -name '*.key' -print -quit | grep -q .; then
  echo "Refusing to overwrite existing private keys in $OUT_DIR; move/delete the directory to rotate the local test PKI." >&2
  exit 2
fi

WORK_DIR="$(mktemp -d)"
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

openssl genrsa -out "$WORK_DIR/ca.key" 4096
openssl req -x509 -new -sha256 -days 365 -key "$WORK_DIR/ca.key" -subj "/CN=Chain2Wire Local Kafka Test CA" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out "$WORK_DIR/ca.crt"

issue_cert() {
  local name="$1"
  local usage="$2"
  local san="$3"
  openssl genrsa -out "$WORK_DIR/$name.key" 2048
  openssl req -new -sha256 -key "$WORK_DIR/$name.key" -subj "/CN=$name" -out "$WORK_DIR/$name.csr"
  local ext_file="$WORK_DIR/$name.ext"
  {
    echo "basicConstraints=critical,CA:FALSE"
    echo "keyUsage=critical,digitalSignature,keyEncipherment"
    echo "extendedKeyUsage=$usage"
    if [[ -n "$san" ]]; then
      echo "subjectAltName=$san"
    fi
  } > "$ext_file"
  openssl x509 -req -sha256 -days 30 -in "$WORK_DIR/$name.csr" -CA "$WORK_DIR/ca.crt" -CAkey "$WORK_DIR/ca.key" -CAcreateserial -extfile "$ext_file" -out "$WORK_DIR/$name.crt"
}

issue_cert "broker" "serverAuth" "DNS:redpanda,DNS:localhost,IP:127.0.0.1"
issue_cert "chain2wire-ingestion" "clientAuth" ""
issue_cert "chain2wire-relay" "clientAuth" ""
issue_cert "chain2wire-admin" "clientAuth" ""
issue_cert "chain2wire-runtime-test" "clientAuth" ""
issue_cert "chain2wire-live-api" "clientAuth" ""
issue_cert "chain2wire-live-worker" "clientAuth" ""
issue_cert "chain2wire-demo-api" "clientAuth" ""
issue_cert "chain2wire-demo-worker" "clientAuth" ""

install -m 640 "$WORK_DIR/ca.key" "$OUT_DIR/ca.key"
install -m 644 "$WORK_DIR/ca.crt" "$OUT_DIR/ca.crt"
for identity in broker chain2wire-ingestion chain2wire-relay chain2wire-admin chain2wire-runtime-test chain2wire-live-api chain2wire-live-worker chain2wire-demo-api chain2wire-demo-worker; do
  install -m 640 "$WORK_DIR/$identity.key" "$OUT_DIR/$identity.key"
  install -m 644 "$WORK_DIR/$identity.crt" "$OUT_DIR/$identity.crt"
done
rm -f "$OUT_DIR/ca.srl"

echo "Generated short-lived local mTLS test certificates in $OUT_DIR"
echo "CA private key stays on the host and must never be mounted into a service container."
