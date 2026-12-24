"""Validate k6 summary and emit a bounded local LIVE load report."""
from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    source = Path("artifacts/load/k6-summary.json")
    summary = json.loads(source.read_text(encoding="utf-8"))
    metrics = summary.get("metrics", {})
    duration = metrics.get("http_req_duration", {}).get("values", {})
    failed = metrics.get("http_req_failed", {}).get("values", {})
    checks = metrics.get("checks", {}).get("values", {})
    writes = metrics.get("live_ingest_posts", {}).get("values", {}).get("count", 0)
    reads = metrics.get("live_overview_reads", {}).get("values", {}).get("count", 0)
    requests = metrics.get("http_reqs", {}).get("values", {})
    dropped = metrics.get("dropped_iterations", {}).get("values", {}).get("count", 0)
    report = {
        "benchmark": "Chain2Wire LIVE ten-minute sustained mixed-load and backpressure benchmark",
        "workload": {
            "arrival_rate_per_second": 10,
            "duration_seconds": actual_duration_ms / 1000.0,
            "burst_profile": "additional 10→50→10 writes/second over 120 seconds, starting at t=300s",
            "per_vu_token_count": 40,
            "worker_restart_at_seconds": 300,
            "worker_restart_during_burst": True,
            "writes": writes,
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
    report_path = Path("artifacts/load/load-report.json")
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if actual_duration_ms < 590_000:
        raise SystemExit(f"k6 run shorter than the 10-minute sustained workload: {actual_duration_ms / 1000:.1f}s")
    if writes < 9500 or reads < 1800:
        raise SystemExit(f"load sample count below contract: writes={writes}, reads={reads}")
    if dropped > 0:
        raise SystemExit(f"k6 dropped iterations under sustained/burst load: {dropped}")
    if (failed.get("rate") or 0) >= 0.001 or (checks.get("rate") or 0) <= 0.999:
        raise SystemExit("k6 request failure or check pass-rate threshold violated")
    if duration.get("p(95)") is None or duration["p(95)"] >= 1500:
        raise SystemExit("k6 p95 latency threshold violated")
    if duration.get("p(99)") is None or duration["p(99)"] >= 3000:
        raise SystemExit("k6 p99 latency threshold violated")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
