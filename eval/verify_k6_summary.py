"""Validate k6 summary and emit a bounded local LIVE load report."""
from __future__ import annotations

import json
import re
from pathlib import Path



def _tagged_status_counts(metrics: dict, metric_prefix: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for name, metric in metrics.items():
        if not name.startswith(metric_prefix):
            continue
        match = re.search(r"status[:=]([0-9]{3})", name)
        if match:
            counts[match.group(1)] = counts.get(match.group(1), 0) + int(
                metric.get("values", {}).get("count", 0)
            )
    return counts


def main() -> None:
    source = Path("artifacts/load/k6-summary.json")
    summary = json.loads(source.read_text(encoding="utf-8"))
    metrics = summary.get("metrics", {})
    actual_duration_ms = float(summary.get("state", {}).get("testRunDurationMs", 0))
    duration = metrics.get("http_req_duration", {}).get("values", {})
    failed = metrics.get("http_req_failed", {}).get("values", {})
    checks = metrics.get("checks", {}).get("values", {})
    writes = metrics.get("live_ingest_posts", {}).get("values", {}).get("count", 0)
    reads = metrics.get("live_overview_reads", {}).get("values", {}).get("count", 0)
    requests = metrics.get("http_reqs", {}).get("values", {})
    dropped = metrics.get("dropped_iterations", {}).get("values", {}).get("count", 0)
    ingest_status_counts = _tagged_status_counts(metrics, "live_ingest_status")
    overview_status_counts = _tagged_status_counts(metrics, "live_overview_status")
    accepted_writes = sum(ingest_status_counts.get(code, 0) for code in ("202", "207"))
    unexpected_writes = writes - accepted_writes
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
            "ingest_status_counts": ingest_status_counts,
            "overview_status_counts": overview_status_counts,
            "accepted_ingest_statuses_202_207": accepted_writes,
            "unexpected_ingest_status_count": unexpected_writes,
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
    if not ingest_status_counts or not overview_status_counts:
        raise SystemExit("k6 summary is missing per-status counters; cannot diagnose HTTP failures")
    if accepted_writes != writes or unexpected_writes != 0:
        raise SystemExit(f"unexpected LIVE ingestion response statuses: {ingest_status_counts}")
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
