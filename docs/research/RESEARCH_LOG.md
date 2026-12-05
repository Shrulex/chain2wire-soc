# Chain2Wire-SOC Research Log

> Append entries chronologically. Do not rewrite earlier observations to make outcomes appear successful. Corrections should be new dated entries.

## 2026-12-04 — Project initialization and Phase 0

- **Project:** Chain2Wire-SOC.
- **Research question:** Does cross-layer provenance correlation combined with deterministic security verification (`forge test` + `strace`) improve multi-stage attack detection and reduce false-positive SOC decisions versus isolated detectors and text-only multi-agent triage?
- **Repository:** `Shrulex/chain2wire-soc`, private, default branch `main`; repository access verified. Initial repository size was reported as zero and root contents returned “repository is empty”.
- **Environment supplied by researcher:** Windows 11; 16 GB RAM; Intel Core i5-1135G7; likely Intel Iris Xe integrated graphics; 1.96 GB free storage as initially reported; Docker Desktop not installed.
- **Constraint:** local Docker and dataset/model acquisition are blocked by low free storage. Local CUDA training is not assumed. Use CPU/mock development and optional remote GPU only after recording the runtime.
- **Source documents consulted:** Chain2Wire-SOC Project Charter, GitHub Roadmap v2.0, and Implementation Blueprint in the user's Library.
- **Critical protocol decisions:** cross-layer correlation is the central contribution; GNN, TTA, and agents are supporting components. Dataset provenance and leakage prevention are mandatory. DoH and QUIC are separate application/transport dimensions. Zeek conn.log alone does not provide required packet sequences. Sandbox failures/timeouts are not benign verdicts. No Docker socket mount into the sandbox.
- **Experiments:** none run. No model performance or end-to-end functionality is claimed.

## 2026-12-05 — Environment correction and Phase 0 CI validation

- **Storage correction:** the initial 1.96 GB free-space figure was superseded by the researcher's PowerShell output. C: had 12,699,545,600 bytes free (approximately 11.83 GiB). The 14.97 GB volume labelled `Image` was identified as hidden GPT partition type `Recovery`; it is not project storage and must not be modified or repurposed. Dell support and Windows recovery partitions are also excluded.
- **Existing main-branch CI:** run `47283264797` at commit `33b12261ec41d3bbedaa106e4377db1567f627a7` completed successfully. Python 3.11 installed the package and development dependencies; all 9 then-existing schema tests passed in 0.12 seconds.
- **Compose defect identified:** the Neo4j health check mixed `NEO4J_AUTH` with a separate/unset `NEO4J_PASSWORD` and used incorrect dollar escaping.
- **PR #1:** fixed Neo4j credentials, added Compose configuration tests, expanded CI and recorded the zero-cost execution strategy. PR merged as `cd7c6dd3d2ec60286c537b4b2c09370496913d9b`.
- **PR #1 CI:** run `47472153345` passed 12 tests in 0.18 seconds and passed `docker compose config --quiet` without starting containers.
- **Limitations:** no Docker containers were started; live Redpanda/Neo4j health, Zeek capture, Anvil/Foundry, strace instrumentation, worker isolation, and end-to-end flow remain untested. No model training or performance experiment has run.

## 2026-12-05 — M1 implementation work (branch: feat/m1-lab-telemetry)

- **Execution decision:** no purchases or paid cloud dependencies. Use short CI, SQLite CPU/mock event flows, and optional free notebook sessions. Do not use the hidden Recovery partition or run the full Docker stack on the current laptop.
- **Shared ingestion contracts added:** PullRequestEvent, BuildScenarioEvent, and ZeekConnectionEvent in schema version 0.1.0. IngestionEvent is a discriminated union. Unsupported schema versions are rejected.
- **Ingestion service added:** FastAPI routes for health, typed event intake, event retrieval, and outbox status/flush. SQLite persists each event and its outbox row atomically. A Kafka-compatible publisher is optional; missing broker leaves events in the durable outbox.
- **GitHub webhook support added:** HMAC-SHA256 signature validation, delivery-key-based event IDs, supported PR action mapping, 1 MiB body limit, unsupported event/action ignoring, and no raw webhook body persistence. The route is disabled until a webhook secret is explicitly configured. No GitHub webhook has been registered and no token has been created or shared.
- **Zeek ingestion adapter added:** converts JSON conn.log records to typed connection events, maps transport and application protocol separately, and deliberately does not infer DoH/HTTP3 from port 443. Packet-size/IAT sequence extraction remains a separate M3 concern.
- **Chain2Wire-Bench metadata fixtures added:** six synthetic scenario definitions (benign, code-only, network-only, cross-layer, harness-error metadata, and timeout metadata). These fixtures do not execute package hooks, exploit contracts, or generate malicious traffic.
- **Optional lab scaffolding added:** pinned optional images for Redpanda, Neo4j, Anvil, and Zeek offline PCAP analysis; ingestion API Dockerfile runs as non-root. Compose profiles are opt-in and host ports bind to loopback. Zeek profile performs offline PCAP analysis only.
- **Safety:** no Docker socket is mounted. `make down` preserves volumes; `make clean-volumes` is the separate destructive target.
- **Validation status at log time:** M1 branch tests and Compose profiles have not yet run in GitHub Actions. These commits are implementation work, not a passing integration result. No containers have been started and no full M1 acceptance claim is made.
