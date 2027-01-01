# Dual-runtime LIVE/DEMO exact-main integration evidence — 1 January 2027

**Exact main SHA:** `a9abc98ccb474273fb3d4523e314c965a54f038e`  
**Workflow:** [Dual-runtime Compose integration #53172457187](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457187) — success.  
**LIVE artifact:** [dual-runtime-live-compose-evidence #18414699312](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457187/artifacts/18414699312).  
**LIVE artifact ZIP SHA-256:** `d5550e855659a88ba617492090abcf4e5035be6124d8ff5d2cf580a7b8de015f`.  
**DEMO artifact:** [dual-runtime-demo-compose-evidence #18414263299](https://github.com/Shrulex/chain2wire-soc/actions/runs/53172457187/artifacts/18414263299).

## Result

Both DEMO and LIVE jobs completed successfully. The LIVE job exercised JWT-authenticated ingestion, PostgreSQL, MinIO, Redpanda, worker persistence, dashboard and controlled worker restart under sustained load.

| Measurement | Result |
|---|---:|
| Sustained workload duration | 600.00 s |
| Total HTTP requests | 11,549 |
| Ingest writes | 9,599 |
| Overview reads | 1,950 |
| Per-VU short-lived JWTs | 300 |
| HTTP requests/second | 19.25 |
| Average latency | 20.46 ms |
| P95 latency | 22.69 ms |
| P99 latency | 295.80 ms |
| Maximum latency | 491.82 ms |
| Failed request rate | 0 |
| Dropped k6 iterations | 0 |
| Transient retries | 0 |
| Worker restart during burst | Yes |
| Acknowledged writes persisted after restart | 9,599 / 9,599 |
| Backlog drain wait | 0.0092 s |
| Worker quarantine delta | 0 |

The run used an initial 10 writes/second and a 120-second burst profile that increased from 10 to 50 and back to 10 writes/second, with worker restart during the burst. The post-run drain verifier confirmed the worker-processed and persisted telemetry-event deltas both equalled 9,599.

## Acceptance boundary

This is a reproducible single-host CI lab workload using repository-owned synthetic Suricata EVE events and ephemeral infrastructure. It is not production capacity certification, a multi-host HA test, an external TLS/IdP acceptance, an off-site backup test, or a production SLO/RTO guarantee. The 10-minute lab result must not be extrapolated to real traffic volumes or multi-zone failure.

The run is repository integration evidence for Track C and the DEMO/LIVE runtime boundary. C1–C6 external acceptance remains outstanding.
