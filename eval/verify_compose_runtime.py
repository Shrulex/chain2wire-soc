"""Exercise the isolated DEMO and LIVE Compose profiles over HTTP.

This is a disposable integration smoke test. It creates only synthetic fixtures,
uses short-lived CI JWTs, and never calls a public service or an active SOAR adapter.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def read_dotenv(path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value
    return values


def make_ci_jwt(role: str, settings: dict[str, str]) -> str:
    keys = json.loads(settings["SOC_JWT_SIGNING_KEYS"])
    kid, secret = next(iter(keys.items()))
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT", "kid": kid}
    claims = {
        "sub": "chain2wire-compose-ci",
        "jti": f"compose-ci-{role.lower()}-{now}",
        "iss": settings["SOC_JWT_ISSUER"],
        "aud": settings["SOC_JWT_AUDIENCE"],
        "tenant_id": "LIVE",
        "role": role,
        "iat": now,
        "nbf": now - 5,
        "exp": now + 900,
    }
    signing_input = (
        _b64url(json.dumps(header, separators=(",", ":"), sort_keys=True).encode())
        + "."
        + _b64url(json.dumps(claims, separators=(",", ":"), sort_keys=True).encode())
    )
    signature = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return signing_input + "." + _b64url(signature)


def request(
    url: str,
    *,
    method: str = "GET",
    token: str | None = None,
    payload: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, Any]:
    request_headers = {"Accept": "application/json"}
    if payload is not None:
        request_headers["Content-Type"] = "application/json"
    if headers:
        request_headers.update(headers)
    if token:
        request_headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=payload, method=method, headers=request_headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            status, raw = response.status, response.read(4 * 1024 * 1024)
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read(4 * 1024 * 1024)
    try:
        decoded = raw.decode("utf-8")
        if decoded:
            try:
                return status, json.loads(decoded)
            except json.JSONDecodeError:
                return status, decoded
        return status, None
    except UnicodeDecodeError:
        return status, raw


def expect(url: str, *, token: str | None = None, status: int = 200) -> Any:
    actual, body = request(url, token=token)
    if actual != status:
        raise RuntimeError(f"{url.rsplit('/', 1)[-1]} returned HTTP {actual}, expected {status}: {body}")
    return body



def _restart_live_services(services: tuple[str, ...]) -> None:
    compose = [
        "docker", "compose",
        "--project-name", "chain2wire-live-ci",
        "--env-file", ".env.live",
        "-f", "docker-compose.yml",
        "-f", "compose.live.yaml",
        "--profile", "live",
    ]
    for service in services:
        result = subprocess.run(
            [*compose, "restart", service],
            check=False,
            capture_output=True,
            text=True,
            timeout=150,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout)[-1500:]
            raise RuntimeError(
                f"LIVE service restart failed for {service}: {detail}"
            )


def _verify_live_raw_object_after_restart(
    *, bucket: str, key: str, sha256: str, size_bytes: int
) -> None:
    verifier = (
        "from services.live.settings import LiveSettings; "
        "from services.live.object_store import S3ObjectStore; "
        "import sys; "
        "s=LiveSettings.from_env(); "
        "ok=S3ObjectStore(s).verify("
        "sys.argv[1], sys.argv[2], sys.argv[3], "
        "expected_size=int(sys.argv[4]), max_bytes=s.max_event_bytes); "
        "print('OBJECT_OK' if ok else 'OBJECT_FAILED')"
    )
    command = [
        "docker", "compose",
        "--project-name", "chain2wire-live-ci",
        "--env-file", ".env.live",
        "-f", "docker-compose.yml",
        "-f", "compose.live.yaml",
        "--profile", "live",
        "exec", "-T", "live-api",
        "python", "-c", verifier, bucket, key, sha256, str(size_bytes),
    ]
    result = subprocess.run(
        command, check=False, capture_output=True, text=True, timeout=45
    )
    if result.returncode != 0 or "OBJECT_OK" not in result.stdout:
        detail = (result.stderr or result.stdout)[-1500:]
        raise RuntimeError(
            f"LIVE raw object could not be re-verified after restart: {detail}"
        )


def _wait_for_live_recovery(base: str, *, timeout: int = 180) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    latest: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        try:
            candidate = expect(base + "/healthz")
            latest = candidate if isinstance(candidate, dict) else None
            if (
                isinstance(candidate, dict)
                and candidate.get("status") == "ok"
                and candidate.get("mode") == "LIVE"
                and candidate.get("tenant_id") == "LIVE"
                and candidate.get("database_ready") is True
                and candidate.get("worker_ready") is True
            ):
                return candidate
        except Exception:
            pass
        time.sleep(3)
    raise RuntimeError(
        "LIVE services did not recover after dependency restart; "
        f"last_health={latest!r}"
    )

def verify_demo(timeout: int = 150) -> dict[str, Any]:
    base = os.getenv("DEMO_CI_API_URL", "http://127.0.0.1:8002").rstrip("/")
    demo_env = read_dotenv(".env.demo")
    read_token = demo_env["DEMO_READ_TOKEN"]
    operator_token = demo_env["DEMO_OPERATOR_TOKEN"]

    deadline = time.monotonic() + 120
    health: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        try:
            candidate = expect(base + "/healthz")
            if candidate.get("status") == "ok" and candidate.get("interactive_demo") is True:
                health = candidate
                break
        except Exception:
            pass
        time.sleep(3)
    if health is None:
        raise RuntimeError("DEMO API did not become healthy with interactive DEMO enabled")
    if health.get("backend") != "postgresql" or health.get("tenant_id") != "DEMO":
        raise RuntimeError("DEMO API is not using its isolated PostgreSQL tenant")

    catalogue = expect(base + "/api/v1/demo/scenarios", token=read_token)
    scenarios = catalogue.get("scenarios") if isinstance(catalogue, dict) else None
    if catalogue.get("mode") != "demo" or catalogue.get("tenant_id") != "DEMO":
        raise RuntimeError("DEMO scenario catalogue did not report its tenant/mode")
    if not isinstance(scenarios, list) or len(scenarios) != 4:
        raise RuntimeError("DEMO catalogue did not return all four inert scenarios")
    policy = catalogue.get("simulation_policy", {})
    if policy.get("payload_execution") is not False or policy.get("external_network_activity") is not False:
        raise RuntimeError("DEMO simulator policy allows an execution or external-network side effect")

    scenario = next((item for item in scenarios if item.get("key") == "unsigned-container-deployment"), None)
    if scenario is None:
        raise RuntimeError("expected deterministic unsigned-container-deployment fixture is missing")
    payload = json.dumps({}).encode("utf-8")
    status, started = request(
        base + "/api/v1/demo/scenarios/unsigned-container-deployment/run",
        method="POST",
        token=operator_token,
        payload=payload,
    )
    if status != 202 or not isinstance(started, dict):
        raise RuntimeError(f"DEMO scenario trigger returned HTTP {status}: {started}")
    if started.get("mode") != "demo" or started.get("tenant_id") != "DEMO":
        raise RuntimeError("DEMO scenario trigger returned the wrong tenant/mode")
    run_id = started.get("run_id")
    if not isinstance(run_id, str) or not run_id:
        raise RuntimeError("DEMO scenario trigger did not return a run_id")

    deadline = time.monotonic() + timeout
    run: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        body = expect(base + "/api/v1/demo/runs/" + run_id, token=read_token)
        run = body.get("run") if isinstance(body, dict) else None
        if isinstance(run, dict) and run.get("status") in {"COMPLETED", "FAILED"}:
            break
        time.sleep(2)
    if not isinstance(run, dict) or run.get("status") != "COMPLETED":
        last_status = run.get("status") if isinstance(run, dict) else "missing"
        raise RuntimeError(f"DEMO worker did not complete the queued scenario (status={last_status})")

    events = run.get("events", [])
    stages = {event.get("stage") for event in events if isinstance(event, dict)}
    if not {"simulator", "broker", "ingestion"}.issubset(stages):
        raise RuntimeError(f"DEMO processing stage evidence is incomplete: {sorted(str(x) for x in stages)}")
    result = run.get("result") or {}
    dry_run = result.get("dry_run_soar") or {}
    if dry_run.get("execution_performed") is not False:
        raise RuntimeError("DEMO scenario did not preserve its DRY_RUN/no-execution guarantee")

    dashboard_status, _dashboard = request("http://127.0.0.1:3000/demo-lab")
    if dashboard_status != 200:
        raise RuntimeError(f"DEMO dashboard /demo-lab returned HTTP {dashboard_status}")

    return {
        "passed": True,
        "mode": "DEMO",
        "tenant_id": "DEMO",
        "backend": health.get("backend"),
        "scenarios": len(scenarios),
        "run_id": run_id,
        "run_status": run.get("status"),
        "accepted_records": started.get("accepted_records"),
        "observed_stages": sorted(str(x) for x in stages),
        "soar_execution_performed": dry_run.get("execution_performed"),
        "dashboard_http_status": dashboard_status,
    }


def verify_live(timeout: int = 180) -> dict[str, Any]:
    base = os.getenv("LIVE_CI_API_URL", "http://127.0.0.1:8010").rstrip("/")
    live_env = read_dotenv(".env.live")
    ingest_token = make_ci_jwt("Ingestor", live_env)
    read_token = make_ci_jwt("Read-Only", live_env)

    deadline = time.monotonic() + 120
    initial_health: dict[str, Any] | None = None
    last_health: dict[str, Any] | None = None
    last_health_error: str | None = None
    while time.monotonic() < deadline:
        try:
            candidate = expect(base + "/healthz")
            if isinstance(candidate, dict):
                last_health = {
                    key: candidate.get(key)
                    for key in (
                        "status", "service", "mode", "tenant_id",
                        "database_ready", "worker_ready", "demo_store_connected",
                    )
                }
                if candidate.get("database_ready") is True:
                    initial_health = candidate
                    break
            else:
                last_health_error = f"unexpected health response type: {type(candidate).__name__}"
        except Exception as exc:
            last_health_error = f"{type(exc).__name__}: {str(exc)[:180]}"
        time.sleep(3)
    if initial_health is None:
        raise RuntimeError(
            "LIVE API did not become ready with its isolated database/object store; "
            f"last_health={last_health!r}; last_error={last_health_error!r}"
        )

    now = datetime.now(timezone.utc).isoformat()
    record = {
        "timestamp": now,
        "event_type": "alert",
        "src_ip": "203.0.113.10",
        "src_port": 53001,
        "dest_ip": "198.51.100.53",
        "dest_port": 53,
        "proto": "UDP",
        "flow_id": 987654321,
        "alert": {
            "signature": "Chain2Wire CI synthetic DNS alert",
            "category": "Potentially Bad Traffic",
            "severity": 1,
        },
        "app_proto": "dns",
        "custom_sensor": "chain2wire-compose-ci",
    }
    raw = (json.dumps(record, separators=(",", ":")) + "\n").encode("utf-8")
    ingest_headers = {
        "X-Source-Format": "auto",
        "X-Source-Name": "chain2wire-compose-ci-suricata.jsonl",
        "Content-Type": "application/x-ndjson",
    }
    ingest_status, accepted = request(
        base + "/v1/telemetry",
        method="POST",
        token=ingest_token,
        payload=raw,
        headers=ingest_headers,
    )
    if ingest_status not in {202, 207} or not isinstance(accepted, dict) or accepted.get("accepted", 0) < 1:
        raise RuntimeError(f"LIVE telemetry submission failed (HTTP {ingest_status}): {accepted}")
    raw_sha = (accepted.get("raw_object") or {}).get("sha256")
    if not isinstance(raw_sha, str) or len(raw_sha) != 64:
        raise RuntimeError("LIVE API did not return the stored raw object SHA-256")

    deadline = time.monotonic() + timeout
    found: dict[str, Any] | None = None
    health: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        events_body = expect(base + "/v1/events?limit=100", token=read_token)
        items = events_body.get("items") if isinstance(events_body, dict) else None
        if isinstance(items, list):
            found = next((item for item in items if item.get("raw_sha256") == raw_sha), None)
        candidate_health = expect(base + "/healthz")
        if candidate_health.get("status") == "ok" and candidate_health.get("worker_ready") is True:
            health = candidate_health
        if found is not None and health is not None:
            break
        time.sleep(3)

    if found is None:
        raise RuntimeError("LIVE worker did not persist the submitted event into the LIVE PostgreSQL event store")
    if health is None:
        raise RuntimeError("LIVE worker heartbeat did not become healthy after processing the submitted event")

    dashboard_status, _dashboard = request("http://127.0.0.1:3000/live")
    if dashboard_status != 200:
        raise RuntimeError(f"LIVE dashboard /live returned HTTP {dashboard_status}")

    raw_object = accepted.get("raw_object")
    if (
        not isinstance(raw_object, dict)
        or not isinstance(raw_object.get("bucket"), str)
        or not isinstance(raw_object.get("key"), str)
        or raw_object.get("sha256") != raw_sha
        or not isinstance(raw_object.get("size_bytes"), int)
    ):
        raise RuntimeError("LIVE API returned an incomplete raw-object reference")

    # Exercise service recovery with real container restarts after the test
    # event has been durably acknowledged. Volumes must retain the event and
    # the content-addressed raw object, and the worker must heartbeat again.
    restarted_services = (
        "live-postgres", "live-minio", "redpanda", "live-worker", "live-api"
    )
    _restart_live_services(restarted_services)
    recovered_health = _wait_for_live_recovery(base, timeout=max(timeout, 180))

    restored_events = expect(base + "/v1/events?limit=100", token=read_token)
    restored_items = restored_events.get("items") if isinstance(restored_events, dict) else None
    restored_record = (
        next((item for item in restored_items if item.get("raw_sha256") == raw_sha), None)
        if isinstance(restored_items, list) else None
    )
    if restored_record is None:
        raise RuntimeError("LIVE PostgreSQL event was not present after database and worker restart")

    _verify_live_raw_object_after_restart(
        bucket=raw_object["bucket"],
        key=raw_object["key"],
        sha256=raw_sha,
        size_bytes=raw_object["size_bytes"],
    )
    recovered_dashboard_status, _ = request("http://127.0.0.1:3000/live")
    if recovered_dashboard_status != 200:
        raise RuntimeError(
            f"LIVE dashboard /live returned HTTP {recovered_dashboard_status} after restart"
        )

    return {
        "passed": True,
        "mode": "LIVE",
        "tenant_id": "LIVE",
        "accepted": accepted.get("accepted"),
        "raw_sha256": raw_sha,
        "persisted_event_id": found.get("event_id"),
        "raw_object": {
            "bucket": raw_object["bucket"],
            "key": raw_object["key"],
            "sha256": raw_object["sha256"],
            "size_bytes": raw_object["size_bytes"],
        },
        "worker_ready": recovered_health.get("worker_ready"),
        "dashboard_http_status": recovered_dashboard_status,
        "restart_recovery": {
            "services_restarted": list(restarted_services),
            "postgres_event_survived": True,
            "object_sha256_reverified": True,
            "worker_heartbeat_recovered": True,
            "dashboard_http_status": recovered_dashboard_status,
        },
    }


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"demo", "live"}:
        raise SystemExit("usage: python -m eval.verify_compose_runtime demo|live")
    result = verify_demo() if sys.argv[1] == "demo" else verify_live()
    print(json.dumps(result, indent=2, sort_keys=True))
    artifacts = Path("artifacts/compose-runtime")
    artifacts.mkdir(parents=True, exist_ok=True)
    (artifacts / f"{sys.argv[1]}.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
