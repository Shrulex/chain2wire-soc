"""Verify that sustained LIVE load drains through the worker after a restart."""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request
from pathlib import Path
from typing import Any

import jwt


def _read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value.strip().strip('"').strip("'")
    return values


def _read_token(env: dict[str, str]) -> str:
    key_map = json.loads(env["SOC_JWT_SIGNING_KEYS"])
    if len(key_map) != 1:
        raise RuntimeError("backlog verifier expects exactly one ephemeral LIVE signing key")
    kid, secret = next(iter(key_map.items()))
    now = int(time.time())
    claims = {
        "iss": env["SOC_JWT_ISSUER"],
        "aud": env["SOC_JWT_AUDIENCE"],
        "sub": "chain2wire-load-backlog-reader",
        "tenant_id": "LIVE",
        "role": "Read-Only",
        "jti": f"chain2wire-load-backlog-{now}",
        "iat": now,
        "nbf": now - 1,
        "exp": now + 300,
    }
    return jwt.encode(claims, secret, algorithm="HS256", headers={"kid": kid, "typ": "JWT"})


def fetch_overview(url: str, token: str, *, timeout: float = 5.0) -> dict[str, Any]:
    request = urllib.request.Request(
        url.rstrip("/") + "/v1/overview",
        headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"LIVE overview returned HTTP {response.status}")
        payload = json.loads(response.read())
    if payload.get("mode") != "LIVE" or payload.get("tenant_id") != "LIVE":
        raise RuntimeError("LIVE overview returned an unexpected tenant or mode")
    return payload


def drain_complete(
    before: dict[str, Any], after: dict[str, Any], expected_writes: int
) -> bool:
    before_worker = before.get("worker", {})
    after_worker = after.get("worker", {})
    return (
        int(after.get("telemetry_events", 0)) - int(before.get("telemetry_events", 0)) >= expected_writes
        and int(after_worker.get("processed_count", 0)) - int(before_worker.get("processed_count", 0)) >= expected_writes
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--capture-baseline", action="store_true")
    group.add_argument("--verify-drain", action="store_true")
    parser.add_argument("--timeout-seconds", type=int, default=180)
    args = parser.parse_args()

    env = _read_env(Path(".env.live"))
    url = os.getenv("LIVE_API_URL", "http://127.0.0.1:8010")
    token = _read_token(env)
    output_dir = Path("artifacts/load")
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.capture_baseline:
        baseline = fetch_overview(url, token)
        previous = baseline
        stable_rounds = 0
        stable_started = time.monotonic()
        while stable_rounds < 5 and time.monotonic() - stable_started < 45:
            time.sleep(2)
            current = fetch_overview(url, token)
            before_counts = (
                int(previous["telemetry_events"]),
                int(previous["worker"]["processed_count"]),
                int(previous["worker"]["quarantined_count"]),
            )
            current_counts = (
                int(current["telemetry_events"]),
                int(current["worker"]["processed_count"]),
                int(current["worker"]["quarantined_count"]),
            )
            stable_rounds = stable_rounds + 1 if current_counts == before_counts else 0
            previous = current
            baseline = current
        if stable_rounds < 5:
            raise SystemExit("LIVE counters did not become quiescent before sustained load")
        baseline["baseline_stable_rounds"] = stable_rounds
        baseline["baseline_stable_seconds"] = time.monotonic() - stable_started
        (output_dir / "overview-before.json").write_text(
            json.dumps(baseline, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(json.dumps({
            "captured": True,
            "telemetry_events": baseline["telemetry_events"],
            "worker_processed_count": baseline["worker"]["processed_count"],
            "stable_rounds": stable_rounds,
        }, sort_keys=True))
        return

    before = json.loads((output_dir / "overview-before.json").read_text(encoding="utf-8"))
    summary = json.loads((output_dir / "k6-summary.json").read_text(encoding="utf-8"))
    expected_writes = int(
        summary.get("metrics", {}).get("live_ingest_posts", {}).get("values", {}).get("count", 0)
    )
    if expected_writes < 9500:
        raise SystemExit(f"load sample count below sustained workload contract: {expected_writes}")
    started = time.monotonic()
    last: dict[str, Any] | None = None
    while time.monotonic() - started < args.timeout_seconds:
        last = fetch_overview(url, token)
        if drain_complete(before, last, expected_writes):
            break
        time.sleep(2)
    if last is None or not drain_complete(before, last, expected_writes):
        raise SystemExit("LIVE worker did not drain the acknowledged sustained-load backlog before timeout")

    before_worker = before.get("worker", {})
    after_worker = last.get("worker", {})
    quarantine_delta = int(after_worker.get("quarantined_count", 0)) - int(before_worker.get("quarantined_count", 0))
    report = {
        "benchmark": "Chain2Wire LIVE sustained mixed-load worker-recovery drain",
        "expected_ingest_requests": expected_writes,
        "telemetry_event_delta": int(last["telemetry_events"]) - int(before["telemetry_events"]),
        "worker_processed_delta": int(after_worker["processed_count"]) - int(before_worker["processed_count"]),
        "worker_quarantine_delta": quarantine_delta,
        "worker_last_seen": after_worker.get("last_seen"),
        "backlog_drain_wait_seconds": time.monotonic() - started,
        "worker_restart_included_during_load": True,
        "interpretation": "All accepted k6 writes were persisted by the LIVE worker after a controlled worker restart; one-host CI lab measurement, not a production RTO/SLO.",
    }
    (output_dir / "load-backlog-report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if quarantine_delta != 0:
        raise SystemExit(f"unexpected LIVE quarantine increase during load: {quarantine_delta}")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
