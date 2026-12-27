# Sustained operational benchmark protocol

**Execution status:** PR #292 exact-head measured acceptance passed in runs #51578937027 (LIVE mixed load) and #51578937045 (Redpanda HA). Results below are single-host CI lab measurements.

## LIVE API mixed workload

The LIVE Compose acceptance now runs a 10-minute k6 profile:

- Constant 10 ingestion requests/second for 600 seconds.
- An additional ramping arrival-rate scenario beginning at minute five, ramping from 10 to 50 and back to 10 requests/second over 120 seconds.
- A read request on every fifth ingestion iteration.
- 300 short-lived per-VU Ingestor JWTs; no token values are written to logs.
- Worker container restart at the five-minute point while ingestion and reads continue.
- LIVE Uvicorn keeps HTTP connections alive for 30 seconds so per-VU connections remain reusable across the steady-arrival profile; the HTTP failure-rate, dropped-iteration and latency thresholds are unchanged.
- Zero dropped k6 iterations, at least 9,500 ingestion requests, at least 1,800 reads, HTTP failure rate below 0.1%, and check success above 99.9%.
- Before/after authenticated LIVE overview snapshots. The baseline is accepted only after telemetry, worker-processed and quarantine counters remain stable for five consecutive two-second polls.
- After load, the worker must persist and process at least the full k6 ingestion request count; any quarantine increase fails acceptance.

This is a one-host Docker CI benchmark. It does not establish production capacity, a multi-host availability SLO, or a real-world telemetry mix.

## Three-broker Redpanda recovery

The three-broker test now sends 300 records at a target of 10 messages/second in each of three phases. The topic sets min.insync.replicas=2 and producers use acks=all:

1. All three brokers healthy.
2. One broker stopped; leaders must remain on the two surviving brokers and acks=all writes must continue with the two-replica minimum ISR. Kafka metadata ISR may lag the broker-down transition, so the data-plane acknowledgement check is authoritative for this phase.
3. After quorum-loss fail-closed verification and broker restart, all three replicas must rejoin the ISR before recovery traffic is sent.

The recovery timer starts immediately before the workflow's Docker broker restart command and stops only after all three brokers are present, all partition leaders are stable and all replicas have returned to ISR. The recovery phase then produces the final 300 records and consumes all 900 acknowledged records, measuring backlog drain time. The unacknowledged quorum-loss probe uses numeric message ID 999 and is reported separately: a producer timeout has an ambiguous delivery outcome, so the record may or may not become visible after recovery. It is not counted among the 900 positively acknowledged records.

This remains a single Docker-host failure-domain test. It does not establish multi-AZ/host-loss HA, production TLS/SASL deployment, or object-store/PostgreSQL failover.

## Interpretation

Report actual measured throughput, p95/p99 latency, dropped iterations, worker drain wait, broker recovery time and backlog drain time from the uploaded workflow artifacts. Do not convert a green CI workflow into a production SLA claim.


## HA diagnostic and acceptance correction

The first sustained-traffic attempt, workflow [#51563435375](https://github.com/Shrulex/chain2wire-soc/actions/runs/51563435375), failed closed during the one-broker-down phase because the Kafka metadata snapshot continued to list the stopped broker in ISR after leader election. Broker logs showed the node marked unavailable and leadership moved to a surviving broker, but the metadata-based ISR equality assertion did not converge within the timeout. The test had not yet exercised sustained writes in that failed attempt.

The acceptance was corrected to avoid treating a lagging Kafka metadata field as authoritative: the topic now enforces min.insync.replicas=2, producers use acks=all, surviving leaders are required during single-broker loss, and the test sends 300 acknowledged records at the sustained target rate. On recovery, all three replicas must be present in ISR before the remaining traffic and 900-record drain are accepted. The subsequent workflow result is the evidence of whether this corrected data-plane contract passes.


## Kafka ambiguous-delivery correction

A producer-side timeout or error during a no-quorum write does not prove that the broker never appended the record. The record may become visible after replicas recover. The acceptance therefore validates all 900 positively acknowledged records, requires every acknowledged ID to be present, reports duplicate stable IDs for downstream idempotent deduplication, and reports the ID 999 probe separately as an unknown-delivery outcome. It does not assert non-delivery for an unacknowledged write. This reflects Kafka producer semantics and avoids treating at-least-once/ambiguous delivery as a guaranteed drop.


### At-least-once delivery and leader refresh

During broker loss, partition metadata can lag leader movement. The sustained producer therefore uses bounded retries, short metadata refresh, and serial in-flight requests while retaining `acks=all` and `min.insync.replicas=2`. The recovery consumer requires all 900 acknowledged stable IDs, reports duplicate deliveries rather than treating them as data loss, and separately records the ambiguous ID 999 quorum-loss probe. Downstream event persistence must deduplicate by stable event ID; this broker test does not claim exactly-once delivery.


### First 10-minute mixed-load attempt and capacity correction

The first current-head run [#51575081507](https://github.com/Shrulex/chain2wire-soc/actions/runs/51575081507) exercised the full 600-second workload and worker restart. It produced 9,259 accepted writes and 1,868 overview reads with zero HTTP failures, 100% checks, and p95 669.1 ms, but reported 342 dropped iterations and missed the 9,500-write minimum. The burst profile reached 50 arrivals/second while the burst scenario was capped at 30 VUs; the sample shortfall is therefore treated as a real generator-capacity failure, not waived. The next attempt provisions 60 burst VUs and 300 distinct short-lived tokens (covering the 150-VU steady and 150-VU burst scenario ceilings) and explicitly includes p(99) in the k6 summary statistics. The next attempt expands each k6 scenario to 150 preallocated/max VUs and provisions 300 distinct JWTs; the acceptance still requires zero dropped iterations and unchanged latency/error gates.

The 27 December 2026 PR #323 LIVE run reached the full 600-second duration and completed the worker restart, but the unchanged zero-drop acceptance rejected 7 dropped iterations. The workflow correctly skipped post-load drain acceptance after the load gate failed, preserved diagnostics, and destroyed the ephemeral stack. This is a measured generator-capacity miss, not a reason to waive the zero-drop gate. The follow-up increases the two concurrent scenario ceilings from 100 to 150 VUs each and the unique tenant-scoped JWT pool from 200 to 300. Re-run and inspect actual k6 metrics before claiming the gate passes.


## Exact candidate measurements

### LIVE mixed workload — run #51578937027

- Runtime: 600.022 seconds.
- 9,600 accepted ingestion writes; 1,928 overview reads; 11,528 total HTTP requests; 19.213 requests/second.
- Zero dropped iterations; zero failed HTTP requests; check pass rate 100%.
- Mean latency 21.20 ms; p95 46.99 ms; p99 169.24 ms; maximum 329.50 ms.
- Worker restart occurred at 300 seconds during the burst.
- Post-run verification found all 9,600 accepted writes persisted and processed; measured quiescent backlog-drain wait 0.00824 seconds.
- Artifact: [dual-runtime LIVE evidence](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578937027).

### Three-broker recovery — run #51578937045

- 300 records at target 10 msg/s in each of three phases (healthy, one broker down, after recovery).
- Broker recovery: 6.389 seconds from before Docker restart to stable leaders and full ISR.
- Acknowledged records: 900 expected, 900 observed, zero missing, zero duplicate IDs.
- Backlog drain: 2.241 seconds.
- Quorum-loss timed-out probe: not observed in the bounded drain; producer outcome remains ambiguous and is not counted among the 900 acknowledged records.
- Artifact: [Redpanda HA evidence](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578937045).

Both measurements use synthetic test workloads on one Docker host. They do not establish multi-host availability, production capacity, external sensor traffic, or a production SLO.
