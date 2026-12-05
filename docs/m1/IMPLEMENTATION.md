# M1 Implementation Notes

**Scope:** ingestion, event contracts, telemetry metadata, and benchmark fixtures.  
**State:** code and tests prepared; hosted validation is pending. No live container integration is claimed.

## 1. Zero-cost execution model

The default repeatable path is Python, FastAPI, SQLite, synthetic fixtures, and a fake publisher in tests. It does not require Docker, Redpanda, Neo4j, Anvil, Zeek, CUDA, or paid compute.

The optional Compose services are scaffolding for a later one-off lab run:
- `full-lab`: Redpanda, Neo4j, Anvil, ingestion API.
- `zeek-offline`: pinned Zeek image reading a PCAP file from `lab/pcaps`.

No container starts by default. The Zeek profile is offline PCAP processing, not live interface capture. Do not run the full-lab profile on the researcher's current laptop.

## 2. CPU/mock setup

Python 3.11+:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,service]"
python -m pytest -q
python -m lab.chain2wire_bench.validate
```

Run the local API on loopback:

```powershell
uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001
```

API checks:
- `GET http://127.0.0.1:8001/healthz`
- `GET http://127.0.0.1:8001/api/v1/outbox/status`
- `POST http://127.0.0.1:8001/api/v1/events`
- `GET http://127.0.0.1:8001/api/v1/events/{event_id}`

Without a publisher, accepted events are persisted to SQLite and remain visible as pending outbox entries. Identical replay is idempotent. Reuse of an event ID with different contents is rejected with HTTP 409.

## 3. GitHub webhook contract

`POST /webhooks/github` accepts GitHub pull-request webhooks only when `INGEST_WEBHOOK_SECRET` is configured. It:
- verifies `X-Hub-Signature-256` against the raw request bytes using HMAC-SHA256;
- rejects invalid signatures before storing an event;
- rejects bodies over 1 MiB;
- handles opened, synchronize, reopened, and closed PR actions;
- uses `X-GitHub-Delivery` for stable retry identity;
- stores selected PR metadata only, not the full raw webhook body.

The webhook endpoint is not publicly exposed by this repository. It must not be configured in GitHub until a suitable authenticated HTTPS endpoint exists. A later account/device connection step will be requested only when that endpoint is actually ready.

## 4. Event types and topics

| Event | Topic | Purpose |
|---|---|---|
| PullRequestEvent | `pr.events` | PR number, repository, action, head/base SHA |
| BuildScenarioEvent | `build.events` | synthetic or authorized build/container metadata |
| ZeekConnectionEvent | `zeek.flows` | Zeek connection metadata and protocol axes |

All events use schema version 0.1.0 and timezone-aware timestamps. A schema-version change must be deliberate and accompanied by compatibility tests.

## 5. Synthetic benchmark fixtures

Run:

```powershell
python -m lab.chain2wire_bench.validate
```

The metadata benchmark includes six scenarios: benign, code-only suspicious metadata, network-only metadata, explicitly linked cross-layer metadata, harness-error metadata, and timeout metadata.

These are metadata fixtures only. They do not execute packages, attempt exploit code, emit traffic, or establish malicious ground truth. HARNESS_ERROR and TIMEOUT are placeholder expected states for later M4 harness tests.

## 6. Zeek adapter and PCAP generator

The adapter consumes Zeek JSON `conn.log` records. It maps:
- TCP/QUIC/UDP into `transport_protocol`;
- Zeek's explicit `service=dns` to DNS;
- unknown services to UNKNOWN.

It never infers DoH or HTTP/3 from port 443. Zeek conn.log is not a source of packet-by-packet size and inter-arrival-time sequences; those are deferred to M3 packet extraction.

Optional PCAP generation:

```powershell
python -m pip install -e ".[lab]"
python -m lab.chain2wire_bench.generate_pcap
```

This generates two benign DNS packets with documentation-only IP addresses. The PCAP is ignored by Git.

## 7. Compose configuration

The repository CI checks profile syntax with `docker compose config --quiet`; it does not download images or start services. The following commands are reserved for a future suitable Linux runner:

```bash
make compose-config
make up
make down
```

`make down` preserves named volumes. `make clean-volumes` deletes them and must be used only when data loss is intended.

The full-lab services bind host ports to loopback and do not mount the Docker socket. The API's webhook secret should be set only in a local secret store, never committed to `.env.example` or source control.

## 8. M1 acceptance status

- [x] Versioned PR/build/Zeek event contracts.
- [x] SQLite event store and transactional outbox.
- [x] Optional Redpanda publisher adapter.
- [x] FastAPI typed event ingest/retrieval/health routes.
- [x] Signed GitHub PR webhook intake implementation (HMAC-SHA256, retry-idempotent delivery, streaming 1 MiB body limit).
- [x] Six synthetic benchmark metadata scenarios and validator.
- [x] Zeek conn.log JSON adapter and parser tests.
- [x] Optional offline Zeek, Anvil, Neo4j, Redpanda Compose scaffolding.
- [x] Hosted GitHub Actions run #12: 39 tests passed; full-lab and zeek-offline Compose profile configuration checks passed without starting containers.
- [ ] Live Redpanda, Neo4j, Anvil container startup/health integration.
- [ ] Actual Zeek PCAP run and output inspection.
- [ ] End-to-end event path through a real broker.

The live container, actual PCAP-processing, and broker end-to-end integration gates remain unchecked. Until those gates have evidence, M1 remains in progress. We will not claim the full M1 lab deliverable is operational based solely on unit tests or YAML validation.
