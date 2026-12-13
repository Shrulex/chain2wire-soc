"""Run live dashboard, S3-prefix and Kafka-ACL boundary probes.

This host-side runner is called only after one isolated Compose profile is up.
The S3 probe uses the disposable storage-init image and its mode-scoped app
credentials. The Kafka probe executes inside the API container with its mounted
mTLS identity. No test credentials are printed or uploaded.
"""
from __future__ import annotations

import json
import secrets
import subprocess
import sys
from typing import Any


def _compose(mode: str) -> list[str]:
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    project = f"chain2wire-{selected}-ci"
    env_file = f".env.{selected}"
    overlay = f"compose.{selected}.yaml"
    return [
        "docker", "compose",
        "--project-name", project,
        "--env-file", env_file,
        "-f", "docker-compose.yml",
        "-f", overlay,
        "--profile", selected,
    ]


def _run(command: list[str], *, label: str, timeout: int = 90) -> str:
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout)[-1800:]
        raise RuntimeError(f"{label} failed (exit={result.returncode}): {detail}")
    return result.stdout.strip()


def _verify_dashboard_network(mode: str, compose: list[str]) -> dict[str, Any]:
    if mode == "demo":
        dashboard, api, port = "demo-dashboard", "demo-api", 8002
        blocked = ["demo-postgres", "demo-minio", "redpanda"]
    else:
        dashboard, api, port = "live-dashboard", "live-api", 8010
        blocked = ["live-postgres", "live-minio", "redpanda"]

    node_check = r"""
const dns = require("node:dns").promises;
(async () => {
  const apiHost = process.env.CHAIN2WIRE_EXPECTED_API_HOST;
  const apiPort = Number(process.env.CHAIN2WIRE_EXPECTED_API_PORT);
  const blocked = JSON.parse(process.env.CHAIN2WIRE_BLOCKED_HOSTS || "[]");

  await dns.lookup(apiHost);
  const response = await fetch("http://" + apiHost + ":" + apiPort + "/healthz");
  if (!response.ok) throw new Error("API health returned HTTP " + response.status);

  const resolved = [];
  for (const host of blocked) {
    try {
      await dns.lookup(host);
      resolved.push(host);
    } catch (error) {
      if (!["ENOTFOUND", "EAI_AGAIN"].includes(error.code)) throw error;
    }
  }
  if (resolved.length) {
    throw new Error("dashboard resolved private data-plane services: " + resolved.join(", "));
  }
  process.stdout.write(JSON.stringify({
    dashboard_to_api: "allowed",
    dashboard_to_private_dependencies: "unresolvable",
    blocked_services: blocked
  }));
})().catch(error => {
  process.stderr.write(String(error.stack || error) + "\n");
  process.exit(1);
});
"""
    command = [
        *compose, "exec", "-T",
        "-e", f"CHAIN2WIRE_EXPECTED_API_HOST={api}",
        "-e", f"CHAIN2WIRE_EXPECTED_API_PORT={port}",
        "-e", f"CHAIN2WIRE_BLOCKED_HOSTS={json.dumps(blocked, separators=(',', ':'))}",
        dashboard, "node", "-e", node_check,
    ]
    output = _run(command, label=f"{mode.upper()} dashboard network isolation")
    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"dashboard isolation probe returned invalid JSON: {output}") from exc


def _verify_s3_policy(mode: str, compose: list[str]) -> dict[str, Any]:
    nonce = secrets.token_hex(8)
    if mode == "demo":
        helper = "demo-storage-init"
        endpoint = "http://demo-minio:9000"
        access_key, secret_key = "$DEMO_S3_ACCESS_KEY_ID", "$DEMO_S3_SECRET_ACCESS_KEY"
        raw_bucket = "$DEMO_RAW_BUCKET"
        own_prefix, forbidden_prefix = "DEMO/raw/sha256", "LIVE/raw/sha256"
        delete_policy = "allow"
    else:
        helper = "live-storage-init"
        endpoint = "http://live-minio:9000"
        access_key, secret_key = "$LIVE_S3_ACCESS_KEY_ID", "$LIVE_S3_SECRET_ACCESS_KEY"
        raw_bucket = "$LIVE_RAW_BUCKET"
        own_prefix, forbidden_prefix = "LIVE/raw/sha256", "DEMO/raw/sha256"
        delete_policy = "deny"

    own_key = f"{own_prefix}/chain2wire-policy-probe-{nonce}"
    forbidden_key = f"{forbidden_prefix}/chain2wire-policy-probe-{nonce}"
    delete_check = (
        f"""if mc rm "app/$RAW_BUCKET/{own_key}" >/tmp/delete-denial.txt 2>&1; then
  echo "LIVE application identity unexpectedly deleted an object" >&2
  exit 43
fi
if ! grep -Eiq 'Access Denied|AccessDenied|Forbidden|Insufficient permissions|not authorized' /tmp/delete-denial.txt; then
  cat /tmp/delete-denial.txt >&2
  echo "LIVE delete failed for a reason other than an explicit access denial" >&2
  exit 44
fi"""
        if delete_policy == "deny"
        else f"""mc rm "app/$RAW_BUCKET/{own_key}" >/dev/null"""
    )
    script = f"""set -eu
umask 077
mc alias set app "{endpoint}" "{access_key}" "{secret_key}" >/dev/null
mc alias set root "{endpoint}" "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null
RAW_BUCKET={raw_bucket}
printf '%s\\n' 'chain2wire S3 policy isolation probe' >/tmp/s3-policy-probe.txt
mc ls "app/$RAW_BUCKET" >/dev/null
mc cp /tmp/s3-policy-probe.txt "app/$RAW_BUCKET/{own_key}" >/dev/null
mc cp "app/$RAW_BUCKET/{own_key}" /tmp/s3-policy-readback.txt >/dev/null
cmp -s /tmp/s3-policy-probe.txt /tmp/s3-policy-readback.txt
if mc cp /tmp/s3-policy-probe.txt "app/$RAW_BUCKET/{forbidden_key}" >/tmp/prefix-denial.txt 2>&1; then
  echo "{mode.upper()} application identity unexpectedly wrote to the other tenant prefix" >&2
  exit 41
fi
if ! grep -Eiq 'Access Denied|AccessDenied|Forbidden|Insufficient permissions|not authorized' /tmp/prefix-denial.txt; then
  cat /tmp/prefix-denial.txt >&2
  echo "prefix write failed for a reason other than an explicit access denial" >&2
  exit 42
fi
{delete_check}
mc rm --force "root/$RAW_BUCKET/{own_key}" >/dev/null 2>&1 || true
echo "S3_POLICY_PROBE_OK"
"""
    command = [
        *compose, "run", "--rm", "--no-deps",
        "--entrypoint", "/bin/sh",
        helper, "-c", script,
    ]
    output = _run(command, label=f"{mode.upper()} S3 policy isolation", timeout=90)
    if "S3_POLICY_PROBE_OK" not in output:
        raise RuntimeError("S3 policy probe did not emit its success marker")
    return {
        "mode": mode.upper(),
        "allowed_prefix": own_prefix,
        "forbidden_other_tenant_prefix": forbidden_prefix,
        "read_write_allowed_for_own_prefix": True,
        "cross_tenant_prefix_write_denied": True,
        "delete_policy": delete_policy,
    }


def _verify_kafka_acl(mode: str, compose: list[str]) -> dict[str, Any]:
    api = "demo-api" if mode == "demo" else "live-api"
    output = _run(
        [*compose, "exec", "-T", api, "python", "-m", "eval.verify_kafka_acl_denial", mode],
        label=f"{mode.upper()} Kafka ACL isolation",
        timeout=90,
    )
    try:
        report = json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Kafka ACL probe returned invalid JSON: {output}") from exc
    if report.get("passed") is not True or len(report.get("denied_topics", [])) != 2:
        raise RuntimeError(f"Kafka ACL probe did not confirm both explicit denials: {report}")
    return report


def verify(mode: str) -> dict[str, Any]:
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    compose = _compose(selected)
    dashboard = _verify_dashboard_network(selected, compose)
    s3 = _verify_s3_policy(selected, compose)
    kafka = _verify_kafka_acl(selected, compose)
    return {
        "passed": True,
        "mode": selected.upper(),
        "dashboard_network": dashboard,
        "s3_policy": s3,
        "kafka_acl": kafka,
    }


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m eval.verify_data_plane_isolation demo|live")
    report = verify(sys.argv[1])
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
