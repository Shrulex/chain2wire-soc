"""Verify mode-scoped S3-compatible object-prefix permissions on the disposable stack."""
from __future__ import annotations

import json
import subprocess
import sys


INLINE = r"""
import json, os, secrets
import boto3
from botocore.exceptions import ClientError

mode = os.environ.get("SOC_MODE", "").upper()
if mode not in {"DEMO", "LIVE"}:
    raise SystemExit("container does not declare DEMO/LIVE mode")
prefix = mode
other = "LIVE" if mode == "DEMO" else "DEMO"
env_prefix = mode
client = boto3.client(
    "s3",
    endpoint_url=os.environ[f"{env_prefix}_S3_ENDPOINT_URL"],
    region_name=os.environ.get(f"{env_prefix}_S3_REGION", "us-east-1"),
    aws_access_key_id=os.environ[f"{env_prefix}_S3_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ[f"{env_prefix}_S3_SECRET_ACCESS_KEY"],
)
raw_bucket = os.environ[f"{env_prefix}_RAW_BUCKET"]
evidence_bucket = os.environ[f"{env_prefix}_EVIDENCE_BUCKET"]
nonce = secrets.token_hex(12)
body = ("chain2wire-cross-mode-acl:" + mode + ":" + nonce).encode()
own_raw = f"{prefix}/raw/sha256/ci-{nonce}"
own_evidence = f"{prefix}/evidence/sha256/ci-{nonce}"
other_raw = f"{other}/raw/sha256/ci-{nonce}"
other_evidence = f"{other}/evidence/sha256/ci-{nonce}"

def expect_denied(label, call):
    try:
        call()
    except ClientError as exc:
        response = exc.response
        status = response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        code = str(response.get("Error", {}).get("Code", ""))
        if status not in {401, 403} and code.lower() not in {"accessdenied", "unauthorizedaccess", "allaccessdisabled"}:
            raise RuntimeError(f"{label}: expected 401/403 AccessDenied, received {status} {code}")
        return
    raise RuntimeError(f"{label}: cross-mode object access unexpectedly succeeded")

created = []
try:
    for bucket, key in ((raw_bucket, own_raw), (evidence_bucket, own_evidence)):
        client.put_object(Bucket=bucket, Key=key, Body=body)
        created.append((bucket, key))
        received = client.get_object(Bucket=bucket, Key=key)["Body"].read()
        if received != body:
            raise RuntimeError(f"{label if False else mode} own-prefix object read did not match")
        client.head_object(Bucket=bucket, Key=key)
        listed = client.list_objects_v2(Bucket=bucket, Prefix=f"{prefix}/")
        if not any(item["Key"] == key for item in listed.get("Contents", [])):
            raise RuntimeError(f"{mode} cannot list its own prefix in {bucket}")

    # The same application identity may not create or read objects under the
    # opposite tenant prefix, even though bucket listing itself is allowed.
    expect_denied("opposite-tenant raw prefix write",
        lambda: client.put_object(Bucket=raw_bucket, Key=other_raw, Body=body))
    expect_denied("opposite-tenant evidence prefix write",
        lambda: client.put_object(Bucket=evidence_bucket, Key=other_evidence, Body=body))
    expect_denied("opposite-tenant raw prefix read",
        lambda: client.get_object(Bucket=raw_bucket, Key=other_raw))
    expect_denied("opposite-tenant evidence prefix read",
        lambda: client.get_object(Bucket=evidence_bucket, Key=other_evidence))

    if mode == "DEMO":
        for bucket, key in created:
            client.delete_object(Bucket=bucket, Key=key)
    else:
        for bucket, key in created:
            expect_denied(
                "LIVE immutable object delete",
                lambda bucket=bucket, key=key: client.delete_object(Bucket=bucket, Key=key),
            )
finally:
    # DEMO may clean up through its own scoped delete grant. LIVE objects are
    # intentionally retained only until the ephemeral CI volume is destroyed.
    if mode == "DEMO":
        for bucket, key in created:
            try:
                client.delete_object(Bucket=bucket, Key=key)
            except Exception:
                pass

print(json.dumps({
    "passed": True, "mode": mode,
    "own_raw_and_evidence_rw": True,
    "opposite_tenant_prefix_access_denied": True,
    "live_object_delete_denied": mode == "LIVE",
}, sort_keys=True))
"""


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"demo", "live"}:
        raise SystemExit("usage: python -m eval.verify_object_store_acl demo|live")
    mode = sys.argv[1]
    project = "chain2wire-demo-ci" if mode == "demo" else "chain2wire-live-ci"
    env_file = ".env.demo" if mode == "demo" else ".env.live"
    overlay = "compose.demo.yaml" if mode == "demo" else "compose.live.yaml"
    service = "demo-api" if mode == "demo" else "live-api"
    command = [
        "docker", "compose", "--project-name", project,
        "--env-file", env_file, "-f", "docker-compose.yml", "-f", overlay,
        "--profile", mode, "exec", "-T", service,
        "python", "-c", INLINE,
    ]
    result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=90)
    if result.returncode:
        detail = (result.stderr or result.stdout)[-2200:]
        raise SystemExit(f"{mode.upper()} object ACL verifier failed: {detail}")
    print(result.stdout.strip())


if __name__ == "__main__":
    main()
