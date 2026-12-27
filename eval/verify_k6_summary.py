"""Validate k6 summary and emit a bounded local LIVE load report."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_report(summary: dict[str, Any]) -> tuple[dict[str, Any], float]:
    metrics = summary.get("metrics", {})
    state = summary.get("state", {})
    actual_duration_ms = float(state.get("testRunDurationMs") or 0)
    if actual_duration_ms <= 0:
        raise ValueError("k6 summary is missing a positive state.testRunDurationMs")

    duration = metrics.get("http_req_duration", {}).get("values", {})
    failed = metrics.get("http_req_failed", {}).get("values", {})
    checks = metrics.get("checks", {}).get("values", {})
    writes = metrics.get("live_ingest_posts", {}).get("values", {}).get("count", 0)
    attempts = metrics.get("live_ingest_attempts", {}).get("values", {}).get("count", writes)
    retries = metrics.get("live_ingest_retries", {}).get("values", {}).get("count", 0)
    reads = metrics.get("live_overview_reads", {}).get("values", {}).get("count", 0)
    requests = metrics.get("http_reqs", {}).get("values", {})
    dropped = metrics.get("dropped_iterations", {}).get("values", {}).get("count", 0)
    report = {
        "benchmark": "Chain2Wire LIVE ten-minute sustained mixed-load and backpressure benchmark",
        "workload": {
            "arrival_rate_per_second": 10,
            "duration_seconds": actual_duration_ms / 1000.0,
            "burst_profile": "additional 10→50→10 writes/second over 120 seconds, starting at t=300s",
            "per_vu_token_count": 300,
            "worker_restart_at_seconds": 300,
            "worker_restart_during_burst": True,
            "writes": writes,
            "write_attempts": attempts,
            "transient_retries": retries,
            "overview_reads": reads,
            "total_http_requests": requests.get("count", 0),
            "dropped_iterations": dropped,
            "http_requests_per_second": requests.get("rate", 0),
        },
        "latency_ms": {
            "avg": duration.get("avg"),
            "p95": duration.get("p(95)"),
            "p99": duration.get("p(99)"),
            "max": duration.get("max"),
        },
        "quality": {
            "failed_request_rate": failed.get("rate"),
            "check_pass_rate": checks.get("rate"),
        },
        "limitations": [
            "This is a reproducible single-host CI lab workload, not a production capacity or multi-host SLO certification.",
            "The workload sends repository-owned synthetic Suricata EVE events to the ephemeral LIVE Compose stack.",
            "The benchmark includes a controlled worker restart and post-run backlog-drain verification; it does not include external TLS termination, real sensor traffic, multi-host HA, or off-host storage.",
        ],
    }
    return report, actual_duration_ms


def validate_report(report: dict[str, Any], actual_duration_ms: float) -> None:
    workload = report["workload"]
    quality = report["quality"]
    latency = report["latency_ms"]
    if actual_duration_ms < 590_000:
        raise SystemExit(f"k6 run shorter than the 10-minute sustained workload: {actual_duration_ms / 1000:.1f}s")
    if workload["writes"] < 9500 or workload["overview_reads"] < 1800 or workload["write_attempts"] < workload["writes"]:
        raise SystemExit(
            f"load sample count below contract: accepted_writes={workload['writes']}, attempts={workload['write_attempts']}, reads={workload['overview_reads']}"
        )
    if workload["dropped_iterations"] > 0:
        raise SystemExit(f"k6 dropped iterations under sustained/burst load: {workload['dropped_iterations']}")
    if (quality["failed_request_rate"] or 0) >= 0.001 or (quality["check_pass_rate"] or 0) <= 0.999:
        raise SystemExit("k6 request failure or check pass-rate threshold violated")
    if latency["p95"] is None or latency["p95"] >= 1500:
        raise SystemExit("k6 p95 latency threshold violated")
    if latency["p99"] is None or latency["p99"] >= 3000:
        raise SystemExit("k6 p99 latency threshold violated")


def main() -> None:
    source = Path("artifacts/load/k6-summary.json")
    summary = json.loads(source.read_text(encoding="utf-8"))
    try:
        report, actual_duration_ms = build_report(summary)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    report_path = Path("artifacts/load/load-report.json")
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    validate_report(report, actual_duration_ms)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
