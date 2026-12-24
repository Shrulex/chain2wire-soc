# LIVE API ingestion/read load benchmark — 24 December 2026

**Workflow:** [Dual-runtime Compose integration run #51504073994](https://github.com/Shrulex/chain2wire-soc/actions/runs/51504073994)  
**Merged implementation:** PR #271, merge commit `ad86d31a48c197f72013780962adeb1940bb7e9b`  
**Evidence artifact:** `dual-runtime-live-compose-evidence`, SHA-256 `ea8d3a6c098bf65daf71bb6f14f801a88a8a4c0e09006fea9a7c87982a93e6bf`.

## Workload and observed results

The k6 job exercised the complete ephemeral local LIVE Compose stack using repository-owned synthetic Suricata EVE events and short-lived per-VU Ingestor JWTs.

| Measure | Observed |
|---|---:|
| Duration | 60 seconds |
| Ingestion arrival rate | 10 writes/second |
| Accepted writes | 600 |
| Authenticated overview reads | 120 |
| Total HTTP requests | 720 |
| Request rate | 12.00 requests/second |
| Failed HTTP requests | 0 (0%) |
| k6 checks | 720/720 passed (100%) |
| Mean request latency | 11.83 ms |
| Median request latency | 13.26 ms |
| p90 request latency | 14.13 ms |
| p95 request latency | 14.68 ms |
| Maximum request latency | 92.81 ms |

The workflow's p95/p99 threshold checks passed. The report did not retain a numeric p99 value, so none is asserted here.

## Claim boundary

This is a reproducible single-host GitHub Actions lab benchmark, not production capacity certification. It does not exercise real sensor telemetry, external TLS termination, multi-broker failover, multi-host load, sustained soak, large backlog replay under load, or production SLOs. The result is a baseline for regression comparisons, not a production throughput claim.

The dual-runtime workflow also passed the DEMO and LIVE functional/integration jobs, including JWT ingestion, worker persistence, dashboard, tenant/RLS and S3/Kafka isolation checks. Exact job steps and uploaded evidence are in run #51504073994.
