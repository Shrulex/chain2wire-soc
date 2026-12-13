# Local Ingestion-to-SOC Relay

**Status:** implementation and contract tests verified; a live Redpanda v26.3.2 broker-to-relay runtime smoke passed in an ephemeral GitHub Actions runner. This is local/CI integration evidence, not production broker operation.  
**Scope:** local/CI research environment only. This is not deployed to Render.

## Purpose

The ingestion API already persists typed source events in SQLite and can publish them to Redpanda/Kafka topics. The SOC API accepts corresponding typed records. The relay closes that specific broker-to-SOC storage gap.

```text
GitHub PR webhook / typed event / normalized telemetry
                  |
                  v
        Ingestion API + SQLite outbox
                  |
            Kafka producer
                  |
                  v
              Redpanda
       pr.events / build.events
          zeek.flows / wire.drift / security.telemetry
                  |
             SOC relay
         strict schema validation
                  |
           HTTP POST /api/v1/records
                  |
                  v
          SOC API + SQLite store
```

This path transfers source context into the SOC evidence store. It does **not** claim to run code-graph inference, train/score a flow model, execute a package/contract verifier, correlate an incident, or triage automatically. Those remain separate stages.

## Topic-to-record contract

| Topic | SOC record type | Meaning |
|---|---|---|
| `pr.events` | `pull_request` | PR identity, action, repository and commit references |
| `build.events` | `build_scenario` | Build/container metadata and controlled scenario kind |
| `zeek.flows` | `zeek_connection` | Connection metadata from Zeek `conn.log`; not packet sequence features |
| `wire.drift` | `flow_drift_observation` | Distribution-change context only; not an alert or maliciousness label |
| `security.telemetry` | `security_telemetry` | Normalized external network/auth/endpoint context; not inherently an alert |

The topic determines the expected record type. The relay validates the payload using the shared Pydantic model before forwarding a normalized representation. Unknown topics, invalid JSON, oversized messages and schema mismatches are not forwarded.

## Delivery and failure semantics

- Kafka auto-commit is disabled; the relay handles one message at a time.
- The source offset is committed only after the SOC API accepts/persists the record, or after a permanent rejection has been successfully written to the quarantine topic.
- If the SOC API is temporarily unavailable, times out, or returns a retryable status, the relay leaves the source offset uncommitted and seeks back to the same offset before retrying.
- If a valid message receives a permanent HTTP 4xx rejection (except timeout/rate-limit statuses), it is quarantined.
- Invalid or oversized messages are quarantined without being sent to the SOC API.
- The quarantine topic is `chain2wire.soc.quarantine` by default. It stores topic, partition, offset, best-effort event ID, payload SHA-256, byte count and a bounded reason. It deliberately does not duplicate the raw message or unknown fields.
- If quarantine publication fails, the source offset is not committed.
- If the SOC write succeeds but the offset commit fails, Kafka may redeliver the event. SOC's event-ID idempotency check makes the repeated write safe; conflicting payload reuse remains a conflict.

The relay gives **at-least-once delivery**, not exactly-once processing. Operators must monitor the source-topic lag and quarantine topic. A quarantined event remains identifiable by its original topic/partition/offset for controlled investigation while source retention permits.

## Local Compose topology

The Redpanda image is pinned to the supported v26.3.2 release for local and CI runtime verification. The broker runs only inside the ephemeral local/CI Compose network; it is not a hosted service.

The opt-in `full-lab` profile now includes:
- `ingestion-api` on host loopback port 8001; it uses a local-development-only default bearer token (override with `INGEST_API_TOKEN`), not a production credential;
- `soc-api` on host loopback port 8002, with its SQLite database in a named local volume;
- `soc-relay`, which has no published host port, sends a separate SOC_API_TOKEN bearer credential, and connects to Redpanda and the SOC API over the Compose network;
- the existing Redpanda broker and optional lab services.

The new services use the existing Python service image build, whose install extra already includes `kafka-python`. No paid service, hosted broker, API key, external model provider or Render resource is introduced.

For an environment with Docker Compose already installed, the focused launch and runtime check are:

```bash
export KAFKA_CERT_GID="$(id -g)"
python -m pip install -e ".[dev,service,encrypted-storage]"
bash scripts/generate_local_kafka_pki.sh
docker compose --profile full-lab up --build --detach --wait --wait-timeout 360 redpanda ingestion-api soc-api soc-relay
KAFKA_SECURITY_PROTOCOL=SSL KAFKA_SSL_CAFILE=.local-secrets/kafka/ca.crt KAFKA_SSL_CERTFILE=.local-secrets/kafka/chain2wire-runtime-test.crt KAFKA_SSL_KEYFILE=.local-secrets/kafka/chain2wire-runtime-test.key python -m eval.verify_relay_runtime
docker compose --profile full-lab logs --no-color --tail 160 redpanda kafka-acl-init soc-api ingestion-api soc-relay
docker compose --profile full-lab down --volumes --remove-orphans
```

This names only the four services needed for the relay path; it does not start the Neo4j, Anvil or Zeek services. The verifier publishes four typed regression messages for relay reliability, then imports one trace-derived Zeek record from the official Zeek documentation through the real multi-format upload endpoint. It verifies the new `security.telemetry` topic, stored normalized context, repeat-upload idempotency, source offsets, and metadata-only quarantine. The four fixed records remain protocol regression inputs, not detection evidence. It does not execute packages or contact external services. A local environment should still be resource-checked before starting containers. The same check is available through the dedicated GitHub Actions workflow's manual run or its verification-branch push trigger.

Example typed PR event:

```bash
curl -sS -X POST http://127.0.0.1:8001/api/v1/events \
  -H 'Content-Type: application/json' \
  -d '{
    "event_type": "pull_request",
    "event_id": "relay-demo-pr-001",
    "scenario_id": "relay-demo-001",
    "pr_id": "example/repo#pr-1",
    "repository": "example/repo",
    "pr_number": 1,
    "action": "opened",
    "head_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "base_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }'
```

After publication and relay delivery, the record can be retrieved from the SOC API's record-backed views. A PR-only record is not sufficient to create a SOC incident: the correlator requires at least one code or encrypted-flow alert. No detector score or security verdict is inferred from a PR event.

## Security boundaries

The full-lab broker uses a short-lived, self-signed local mTLS PKI and separate ingestion, relay, admin and runtime-test certificates. Export KAFKA_CERT_GID=$(id -g) and run the PKI generator before Compose startup. Private keys are 0640 and readable only by their owner and the host's primary group; Compose adds that group to the relevant non-root services. The CA private key stays on the host and is never mounted into containers; .local-secrets is git-ignored. The Redpanda Kafka listeners require client certificates and the ACL initializer creates least-privilege topic/group permissions. Remote plaintext Kafka connections are rejected by the shared client helper. See [the Redpanda mTLS and ACL runbook](../security/REDPANDA_MTLS_AND_ACLS.md) for identity scopes, renewal and reproducible setup.

The Admin API is intentionally bound to loopback inside the Redpanda network namespace, with protected_mode enabled. It is not separately authenticated in this disposable local lab: any process able to execute inside the broker or the ACL initializer's shared namespace remains trusted. Do not publish port 9644 or share the namespace with untrusted services. This is not a production Admin API security configuration.

- Keep the SOC API private to the Compose network and loopback host binding. Do not expose this writable SOC API to the public internet.
- Configure SOC_API_TOKEN independently from INGEST_API_TOKEN. When the relay sends that credential over HTTP, SOC_API_ALLOW_INSECURE_HTTP must be deliberately enabled only for the isolated local Compose network. Remote deployments must use HTTPS.
- The full-lab Compose profile has no bearer-token fallback: it refuses configuration unless `INGEST_API_TOKEN`, `SOC_API_TOKEN` and `SOC_API_READ_TOKEN` are set explicitly in the untracked `.env` file. Generate independent high-entropy values and keep them local. The event and SOC databases also require separate SQLCipher keys. Do not reuse any local credentials remotely.
- Do not put credentials or raw log bodies into event fields. The relay logs offsets and error types, not raw messages or response bodies.
- The 1 MiB message cap is a relay boundary, not a substitute for broker-side quotas.
- Strict Pydantic validation prevents unknown fields from being forwarded to SOC.
- The relay does not execute payloads, shell commands, package scripts or contracts.
- The relay must not turn drift into an alert or treat missing detector output as benign.
- This component is not a hostile-code sandbox and does not improve the M4 isolation boundary.

## Runtime verification — passed 11 December 2026

The dedicated [live runtime smoke workflow run #10](https://github.com/Shrulex/chain2wire-soc/actions/runs/48737032703) completed successfully using an ephemeral GitHub-hosted runner and Redpanda v26.3.2. It started the real Redpanda, ingestion API, SOC API and SOC relay containers together; it did not use a hosted broker or Render service.

The machine-readable verifier reported:

| Check | Observed result |
|---|---|
| Typed relay regression records | Four records published and stored: pull request, build scenario, Zeek connection, flow-drift observation |
| Trace-derived real telemetry | One Zeek conn.log record from the official tmi1.pcap-derived documentation example imported via `POST /api/v1/ingest`, published to `security.telemetry`, relayed, and read back with source IP/destination IP/port/protocol intact |
| Telemetry repeat upload | Same file and source name replayed; one insert followed by one duplicate, with no extra outbox record |
| SOC evidence store | Five matching typed records persisted (four protocol regression records plus one trace-derived telemetry record) |
| Drift semantics | Flow-drift record is visible as context only |
| Incident side effect | Zero incidents created from source records alone |
| Duplicate replay | Same PR event delivered twice; one SOC record retained |
| Duplicate source offset | pr.events committed offset advanced to 2 |
| Invalid schema event | Quarantined with source topic/partition/offset, event ID, payload SHA-256, byte count and bounded reason |
| Quarantine privacy | Raw sentinel payload not present in quarantine envelope |
| Poison source offset | pr.events committed offset advanced to 3 only after quarantine publish succeeded |
| SOC API outage | Source committed offset remained exactly unchanged while SOC API was stopped; after restart the event was persisted once and the offset advanced by one |

The relay's offset commit path was corrected as part of this exercise. kafka-python 2.3.x requires leader_epoch as an integer; -1 is the protocol's unknown-epoch sentinel. Passing None caused a ValueError during offset serialization, so the relay could store an event while repeatedly failing to acknowledge its source offset. The runtime run passed after changing this to OffsetAndMetadata(next_offset, empty_metadata, -1). The two-field fallback remains for older supported client constructors.

The local broker configuration was also updated: Redpanda is pinned to v26.3.2, uses dev-container mode, has explicit Kafka/RPC advertised addresses, and its health check points to the Admin API. The shared Python service Dockerfile now copies all Python packages declared in pyproject.toml (shared, services, lab, and eval).

### Live SOC API outage/recovery verification

The runtime verifier now deliberately stops the SOC API after a known Kafka source offset has committed, publishes one additional valid PR event, and waits for the relay to log a retry for that exact topic/partition/offset. It confirms the committed offset remains exactly equal to the pre-outage value while the SOC API is unavailable, and checks that the newly published message is exactly the next offset in the single-partition test topic. It then starts the same SOC API container, waits for its health endpoint, verifies the event is persisted exactly once, and confirms the source offset advances only after persistence succeeds. The post-recovery incident list remains empty because the injected item is raw source context, not a detector/verifier-backed incident.

The retry log includes source topic, partition, offset and exception class only; it does not log the payload, authorization header, or exception detail/response body. The live workflow also verifies the duplicate replay and schema-invalid quarantine paths on the same ephemeral broker.

The verifier restarts SOC API in a finally path even when the fault-injection assertions fail. This validates one controlled, single-node SOC API stop/start recovery case on an ephemeral GitHub Actions runner. It does not establish multi-replica failover, broker outage recovery, disk corruption recovery, multi-host failover, queue saturation/throughput guarantees, or a production availability SLA. Quarantine-publication failure remains unit/contract-tested rather than separately fault-injected in this live run.

### Remaining runtime scope

Live Neo4j/Zeek sensor integration, production identity lifecycle, durable production storage, automated backup scheduling, and enterprise broker operation remain unverified. Render is still read-only and its database ephemeral.

The passing runtime smoke proves one trace-derived telemetry record can traverse the current local ingestion/outbox/Redpanda/relay/SOC context path, typed event delivery, idempotent replay, offset-commit, one controlled SOC API outage/recovery, and poison-message quarantine. It does not prove real attack detection, code/flow model fusion, incident triage from raw source events, production throughput, multi-node broker resilience, or arbitrary-code isolation.
