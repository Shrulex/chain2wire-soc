# Chain2Wire-SOC — Service User and Operator Manual

**Status:** operator guide for the merged dual-runtime implementation on `main`.  
**Last checked:** 30 December 2026.  
**Merged application baseline:** `b0170de2c77e9ad01d979889a9cde88c0c12e913` (PR #319). PR #319's PostgreSQL LIVE TTA control-plane changes passed exact-head PostgreSQL 17.6 integration (25/25), all 13 PR-head checks and the 16/16 post-merge push workflow matrix. PR #322 subsequently reconciled the main reports; the public Render deployment remains a synthetic read-only showcase and LIVE remains a lab-only profile, not production certification. The public Render surface remains a synthetic read-only showcase; this is controlled lab/CI evidence, not production certification.

## Current acceptance boundary — 27 December 2026

PR #323 is merged at `4b35f0fb44e15bf63c1e3350287820254217b20d`. Its exact PR head passed 14/14 check-runs across eight workflows. The expanded 600-second LIVE workload passed with 9,599 writes accepted and persisted exactly once, zero dropped iterations, zero failed requests, zero retries, 1,950 overview reads, 100% checks, p95 20.856 ms and p99 45.149 ms. The worker restarted during the burst; backlog drain completed in 0.0061 seconds. The load used 300 unique short-lived per-VU JWTs and 150-VU ceilings per scenario. The complete evidence is in the [LIVE Compose workflow run #52073950361](https://github.com/Shrulex/chain2wire-soc/actions/runs/52073950361) and artifact `dual-runtime-live-compose-evidence`.

This is an ephemeral single-host CI lab measurement, not a production SLO, external TLS certification, multi-host HA, or off-host disaster recovery. **Production remains NO-GO.** Independent penetration testing, identity-governance attestation, separately administered off-host backup/key custody and DR, multi-host failover, and operator sign-off remain external acceptance requirements. The Render deployment is a synthetic read-only showcase; local LIVE Compose is a lab target.

Research claims remain bounded: SynthChain v4 is acquired and integrity-audited but NOT_ADMITTED for supervised detection; R1 graph-versus-tabular efficacy is not established; R2 requires independent execution groups and blinded human adjudication; R3 remains a negative ICJ result; R4 TTA showed no detection lift and remains disconnected from live scoring.

This guide separates the existing public Render demonstration from the new local interactive DEMO and the isolated LIVE lab. They are different deployment profiles; do not connect one mode to another mode's database, object store, broker topics or credentials.

## Latest verified integration evidence — 23 December 2026

The latest full DEMO/LIVE Compose acceptance [run #51408305835](https://github.com/Shrulex/chain2wire-soc/actions/runs/51408305835) passed both jobs. LIVE verified unique event IDs and SHA-256-addressed evidence object references, including required telemetry and Zeek event IDs after PostgreSQL/API restart. It also exercised 48-event backlog drain, consumer recovery, broker/database/object-store recovery, JWT revocation persistence, stable incident identity and non-causal context association.

The hosted Render read-only smoke [run #51407897794](https://github.com/Shrulex/chain2wire-soc/actions/runs/51407897794) passed 20/20 checks: API and dashboard reads 200, seven pages 200, feeds consistent, ingestion 503, candidate inventory without token 401 and four write probes 405. The hosted surface is synthetic and read-only. Research results and their limits are in the [status and acceptance report](STATUS_AND_ACCEPTANCE_2026-12-23.md).

## Earlier dual-runtime integration evidence — 22 December 2026

The post-merge dual-runtime workflow [#51070395982](https://github.com/Shrulex/chain2wire-soc/actions/runs/51070395982) completed successfully for both jobs on exact current main `61d2e717d618400d1cd6b2ff2096bb7e3df8e8af`:

- **LIVE:** full profile startup; loopback-only published ports; JWT ingestion and durable worker persistence; S3 backup/delete-marker restore; encrypted bucket snapshot/additive restore; fixed-tenant RLS/runtime grants; dashboard, S3-prefix and Kafka-ACL isolation; ephemeral database teardown.
- **DEMO:** full interactive profile startup; loopback-only ports; scenario execution through the real simulator/broker/worker pipeline; dashboard, S3-prefix and Kafka-ACL isolation; runtime grants, fixed-tenant RLS and DEMO reset; ephemeral resource teardown.

This is exact-SHA full-stack integration evidence for the current merged implementation. The public Render deployment remains read-only synthetic showcase hosting; the interactive profiles remain local Compose targets. LIVE is still not approved for production traffic.


## 1. Choose the operating mode

| Mode | Purpose | Data allowed | Persistence |
|---|---|---|---|
| Public Render demonstration | Examiner/reviewer walkthrough of synthetic incidents and evidence | Synthetic fixtures only; no real uploads | Read-only; SQLite is under ephemeral `/tmp` |
| Local interactive DEMO | Run inert scenarios, inspect processing stages and reset DEMO-only state | Synthetic test data only | Dedicated local PostgreSQL, SILO (MinIO-compatible S3 fork) and Redpanda services/volumes |
| Local LIVE lab | Process authorised telemetry and typed code/flow alerts | Only data you are authorised to process | Separate LIVE PostgreSQL, SILO and Redpanda services/volumes |
| Research evaluation | Reproducible experiments after dataset admission | Only rights-cleared, reviewed datasets | Explicit manifests, hashes and experiment outputs |

**Do not send real, confidential, personal or irreplaceable telemetry to the public Render deployment or to the interactive DEMO profile.** A successful page load or green CI job is not proof of real-world detection effectiveness.

## 2. Public Render demonstration

- **Dashboard:** https://chain2wire-soc-dashboard-y299.onrender.com
- **API health:** https://chain2wire-soc-api-y299.onrender.com/healthz

This is the older, public, read-only synthetic showcase. It is not the newly merged interactive DEMO profile and it is not a LIVE ingestion service. The deployed dashboard includes the `/demo-lab` and `/live` UI routes, but the current Free Render workspace has no separate interactive DEMO/LIVE API, worker, PostgreSQL, object-store or broker services configured. Those routes are therefore not an operational lab on Render; use the local Compose profiles in Sections 3 and 4. Do not try to enable them by adding public write credentials.

### Suggested walkthrough

1. Open **Incident overview** and filter the sample dispositions.
2. Open an `ESCALATE_BLOCK` fixture and inspect its linked code/flow evidence, exact provenance identifiers and positive verifier fixture.
3. Open a `DISMISS_FP` fixture and confirm that the outcome is derived from the synthetic policy example; it is not a general benign verdict.
4. Open a `NEEDS_HUMAN` fixture and inspect missing, timed-out or contradictory evidence.
5. Inspect **Provenance graph**, **Verification lab**, **Telemetry records**, and **Operator manual**.

The currently documented sample contains eight synthetic scenarios, seven correlated incidents and one drift-only observation. All are fixtures, not events detected from a live network or software supply chain. Public write attempts are rejected, telemetry upload is disabled, candidate publishing is disabled, and the private candidate inventory may be empty. Do not try to enable public writes as a workaround.

## 3. Local interactive DEMO profile

Use this profile for an examiner demonstration of the simulator, queue/worker stages, provenance and deterministic triage. It is separate from both Render and LIVE.

### Requirements

A Linux/WSL host with Docker Engine and Docker Compose v2, OpenSSL, Python 3.11+ and Node.js only if you also run local developer utilities. The profile builds several containers and needs adequate free disk/RAM. Do not try to run the full stack on a constrained machine; the GitHub-hosted CPU checks do not require it.

### Setup

From the repository root in WSL/Linux:

```bash
cp .env.demo.example .env.demo
```

Replace every `replace_with...` value in `.env.demo` with a different high-entropy random value. Generate each value independently with:

```bash
openssl rand -hex 32
```

Keep database owner/runtime passwords, SILO root password, S3 application secret, API credentials, UI token, operator token, reset token and verifier/candidate tokens distinct. The template marks legacy full-lab values that are not mounted into DEMO/LIVE services; do not reuse them as active credentials. Set `KAFKA_CERT_GID` in `.env.demo` to the output of `id -g`.

The Compose dashboard receives its server-side proxy credentials directly from the root `.env.demo` file; the values `DEMO_UI_ACCESS_TOKEN`, `DEMO_READ_TOKEN`, `DEMO_OPERATOR_TOKEN` and `DEMO_RESET_TOKEN` must match the backend values in that same file. You do **not** need `dashboard/.env.local` when using the Compose profile. The separate `dashboard/.env.demo.example` template is only for a standalone Next.js dashboard process outside Compose. Never place backend credentials in `NEXT_PUBLIC_*` variables or client-side source.

Generate the local broker/API certificates once:

```bash
./scripts/generate_local_kafka_pki.sh
```

The generator refuses to overwrite an existing private-key directory. Reuse the existing test PKI if present; only rotate disposable test certificates deliberately, after backing up/removing the old `.local-secrets/kafka` directory.

Validate the merged Compose configuration, then start the DEMO profile:

```bash
docker compose --env-file .env.demo -f docker-compose.yml -f compose.demo.yaml --profile demo config --quiet
docker compose --env-file .env.demo -f docker-compose.yml -f compose.demo.yaml --profile demo up -d --build
docker compose --env-file .env.demo -f docker-compose.yml -f compose.demo.yaml --profile demo ps
```

Open **http://127.0.0.1:3000/demo-lab**.

### Run a scenario

For the CLI, export the local API URL and the separate read/operator/reset credentials from `.env.demo`:

```bash
export DEMO_SOC_API_BASE_URL=http://127.0.0.1:8002
export DEMO_READ_TOKEN='value-from-.env.demo'
export DEMO_OPERATOR_TOKEN='value-from-.env.demo'
export DEMO_RESET_TOKEN='value-from-.env.demo'

python -m services.soc.demo_cli scenarios
python -m services.soc.demo_cli run unsigned-container-deployment
python -m services.soc.demo_cli status <run-id>
```

Use the exact scenario identifier printed by `scenarios`; the sample above is one available scenario. Reset is destructive to DEMO state only:

```bash
python -m services.soc.demo_cli reset
```

The DEMO reset increments an epoch and is restricted to DEMO-owned records, runs, object prefixes and topics. Do not use reset as a generic database-cleanup command. Demo events are inert synthetic records. No real-world block, quarantine or containment is performed; SOAR remains dry-run only.

PR #161 also added a disposable Compose recovery test: the DEMO worker is paused, a scenario is queued, the DEMO PostgreSQL service is stopped, the worker is resumed and must retain its Kafka offset, then the database is restored and the scenario must complete through simulator, broker and ingestion. This verifies bounded database-unavailability replay; it is not proof of host-loss recovery or HA.

Stop without deleting volumes:

```bash
docker compose --env-file .env.demo -f docker-compose.yml -f compose.demo.yaml --profile demo down
```

Do not add `-v` unless you intentionally want to delete the DEMO databases and object-store volume.

## 4. Local LIVE profile

The LIVE profile is a controlled single-host research/integration lab. It is not deployed to Render. It accepts authorised telemetry and typed alerts through a dedicated API and worker path. It does not use DEMO credentials or DEMO storage.

### Identity prerequisite

The production-style LIVE profile uses `SOC_AUTH_MODE=jwt`. You must configure a trusted external identity provider that can issue the repository's expected HS256 JWT format with the correct issuer, audience, key ID, tenant and role claims. The repository validates tokens; it does not host a user directory, operate an OIDC login page or issue tokens. Do not invent an issuer or use placeholder signing keys as a real identity configuration.

The required JWT claims and rotation procedure are in [LIVE operations](live/OPERATIONS.md#live-jwt-authentication-and-key-rotation). Use tenant `LIVE` and only the intended roles: `Admin`, `Analyst`, `Ingestor` or `Read-Only`. A LIVE JWT is not accepted by DEMO and a DEMO credential is not accepted by LIVE.

### Setup

From the repository root:

```bash
cp .env.live.example .env.live
```

Replace every active `replace_with...` placeholder with independent random values. Configure the PostgreSQL owner/runtime passwords, SILO root password, S3 application secret and all storage/broker settings. Keep `SOC_JWT_SIGNING_KEYS`, `SOC_JWT_ISSUER` and `SOC_JWT_AUDIENCE` consistent with the trusted identity provider. `LIVE_INGEST_TOKEN`, `LIVE_ALERT_TOKEN` and `LIVE_READ_TOKEN` may remain blank in this JWT profile; they are only for local static-token compatibility mode and are not the JWT credentials.

Set `KAFKA_CERT_GID` to `id -g`. Generate the local test certificates if they do not already exist (the generator refuses to overwrite existing keys):

```bash
./scripts/generate_local_kafka_pki.sh
```

Validate and start only the LIVE overlay:

```bash
docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live config --quiet
docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live up -d --build
docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live ps
curl --fail http://127.0.0.1:8010/healthz
```

The LIVE API is loopback-published on port 8010 and the dashboard on port 3000. PostgreSQL, SILO and Redpanda are not host-published. The health endpoint reports degraded until the worker heartbeat is fresh. Open **http://127.0.0.1:3000/live** and paste a short-lived LIVE operator JWT; the dashboard holds it in page memory and forwards it server-side.

### Submit telemetry and inspect results

Use a JWT issued for tenant `LIVE` with role `Ingestor` or `Admin` to submit an authorised JSONL file:

```bash
curl --fail-with-body -X POST http://127.0.0.1:8010/v1/telemetry \
  -H "Authorization: Bearer $LIVE_INGESTOR_JWT" \
  -H "X-Source-Format: jsonl" \
  -H "Content-Type: application/x-ndjson" \
  --data-binary @telemetry.jsonl
```

A response of 202 means accepted records were queued; 207 indicates row-level parse errors. On an ambiguous broker-delivery failure, retry the exact same file for idempotent replay. Do not assume that telemetry alone creates an incident.

PR #161 verified that after a PostgreSQL outage the LIVE worker retains the broker offset, replays the accepted message when PostgreSQL returns, and persists the event. The verifier then uploads the exact same JSONL bytes again, waits for the worker processed counter to advance and asserts exactly one event remains for the original raw SHA-256.

Typed code/flow alerts must be submitted to `POST /v1/alerts` and pass strict schemas. Use a LIVE JWT with role `Admin`, `Ingestor` or `Analyst`. Read roles and endpoints are documented in [LIVE operations](live/OPERATIONS.md#read-only-operator-endpoints). Incidents require explicit code/flow provenance or evidence-reference relationships. Case-workflow changes are separate from the machine I-C-J verdict and are audited.

Static `LIVE_INGEST_TOKEN`/alert/read tokens are a local compatibility mechanism only; the production-style profile uses JWT/RBAC. Do not replace JWTs with shared long-lived static values.

Stop without deleting the stored LIVE volumes:

```bash
docker compose --env-file .env.live -f docker-compose.yml -f compose.live.yaml --profile live down
```

Do not add `-v` unless you deliberately intend to delete the LIVE PostgreSQL and object-store volumes.

### LIVE investigations: import Zeek and attach late context

Open `http://127.0.0.1:3000/live` while the isolated LIVE Compose profile is running. Use the investigation's existing `scenario_id` for every related upload:

- Import Zeek `conn.log` JSONL or TSV from the telemetry panel. Select the exact format when known; retain the source name and investigation scope.
- Submit a typed pull-request or build record through the context panel. Keep `event_id` stable across retries and include explicit identifiers such as `commit_sha`, `pr_id`, `build_id` and `container_id`.
- Review the incident's network-context column and detail evidence. A unique endpoint/time match is labelled `matched`; multiple candidates remain `ambiguous`.

The worker re-correlates late context into the existing case and preserves its incident ID. Shared commit/build/PR identifiers may form explicit provenance edges. Suricata-to-Zeek endpoint/time matches remain contextual associations, not causal edges, attack verdicts or proof of execution. Use the required LIVE JWT scopes described in [LIVE operations](live/OPERATIONS.md#live-dashboard-workflow--zeek-and-late-arriving-context). The hosted Render site remains read-only and is not a LIVE backend.

## 5. Understand the processing and decision boundaries

- The system correlates records through exact shared identifiers and evidence references, not coincident timestamps, IPs or hostnames.
- The shared deterministic Investigator/Challenger/Judge logic keeps missing, contradictory or timed-out evidence in `NEEDS_HUMAN`.
- A telemetry event or Sigma/threat-intelligence match is context; it does not independently create an incident or prove malicious activity.
- The optional graph/model path is not a deployed, trained real-world detector. Public-data baseline metrics now exist for CAM-LDS attack-step classification and THEIA T3 process-node allowlist diagnostics; these are not Chain2Wire graph-detector results, and no production precision/recall/FPR/AUROC or time-to-detect claim is made.
- kafka-python workers use synchronous `KafkaConsumer.commit()` only after durable persistence. On a processing or commit-ack failure they seek the original `TopicPartition(topic, partition)` and offset; idempotent storage handles re-delivery. Do not change this to an asynchronous commit or infer a partition from a non-existent `ConsumerRecord.topic_partition` field.
- SOAR plan generation is DRY_RUN. There is no active automatic firewall block, account disablement, host quarantine or vendor action adapter.
- Static ZIP/TAR inspection is bounded metadata/source inspection. It does not execute the contents and is not a malware verdict or a VM-grade hostile-code isolation boundary.

## 6. Backups, retention and recovery

The local LIVE Compose topology uses one Redpanda broker, PostgreSQL and MinIO volumes. Normal container recreation preserves volumes, but does not protect against host loss. Versioning/lifecycle rules are not immutable/WORM storage.

The PostgreSQL backup scripts now use age encryption by default: `pg_dump` streams directly into `age`, producing a `.dump.age` file and SHA-256 sidecar. Restore verifies the sidecar and streams authenticated decryption into a single-transaction `pg_restore`. Generate separate age identities for DEMO and LIVE; keep each private identity outside the repository and separate from the off-host ciphertext. Plaintext dump mode requires an explicit opt-in and is only for disposable, non-sensitive lab data.

These scripts cover PostgreSQL only. They do not automatically back up SILO objects, copy backups off-host, schedule retention, or provide PITR. After creating a dump, an operator must copy both the encrypted file and its sidecar to a separate access-controlled destination and perform a restore exercise on the intended recovery host. Do not use Render `/tmp` as durable evidence storage.

PR #159 verified an application-role object backup/delete-marker/restore drill in the same ephemeral Silo instance. PR #161 verified database-unavailability replay. Neither is an off-host disaster-recovery, PITR, cross-region replication or host-loss test.

Use [LIVE operations](live/OPERATIONS.md#retention-backups-and-shutdown) for the PostgreSQL encryption/key/restore commands and [SQLite backup/restore](operations/SQLITE_BACKUP_RESTORE.md) for local SQLCipher evidence databases.

## 7. Security, privacy and troubleshooting

### LIVE worker recovery and offset safety

The LIVE consumer uses at-least-once processing. A record is persisted before its Kafka offset is committed; if processing fails, the worker attempts to seek back to the original partition and offset. PR #170 makes the worker fail-stop if that seek itself fails. Do not assume the worker will continue after such a fatal exit: inspect the worker error, partition assignment/rebalance state and broker connectivity, then restart the supervised worker after the cause is understood. Do not manually advance or skip the partition offset to make the worker appear healthy.

A transient object-store connection error is retried from the original offset by the worker path; the regression test verifies no DLQ/quarantine write and no offset commit for that simulated error. This is unit-level failure injection, not proof that every external S3-compatible service will fail identically. Monitor the worker heartbeat and committed offsets; use the normal replay/idempotency contract when restarting. Sustained backpressure, broker partition revocation and real object-store network partitions still need dedicated acceptance tests.

- Keep `.env.demo`, `.env.live`, `dashboard/.env.local`, `.local-secrets/`, signing keys and JWTs out of Git, screenshots, logs and chat.
- Do not expose PostgreSQL, MinIO, Redpanda, Prometheus, Grafana or worker control ports to the public internet.
- Do not run DEMO and LIVE against shared databases, buckets, topics, identities or credentials.
- HTTP 401: missing/invalid credential or JWT claim; verify issuer, audience, tenant, role, expiry and key ID.
- HTTP 403: authenticated principal lacks the required role or the browser request failed an origin/CSRF rule.
- HTTP 405: expected on public Render write paths; hosted mutations are disabled.
- HTTP 413: reduce the request to the documented size limit.
- HTTP 422: fix the source format/schema or field mapping.
- HTTP 429: per-principal or per-scope write limit was reached.
- HTTP 503: a dependency/feature is unavailable, disabled or not ready; inspect the service logs and health state.
- A LIVE API health state of `degraded` usually means database/object-store/worker readiness is not yet satisfied; inspect the worker heartbeat and container logs.

## 8. Production-readiness boundary

The unified DEMO/LIVE runtime is merged (PR [#146](https://github.com/Shrulex/chain2wire-soc/pull/146)). PR [#155](https://github.com/Shrulex/chain2wire-soc/pull/155) verified LIVE PostgreSQL runtime privileges/RLS, scratch restore and orderly service restart. PR [#158](https://github.com/Shrulex/chain2wire-soc/pull/158) verified DEMO grants, forced RLS, tenant isolation and reset authorization. PR [#159](https://github.com/Shrulex/chain2wire-soc/pull/159) verified restricted-role S3-compatible object backup/delete-marker/restore in the same ephemeral Silo instance.

PR [#161](https://github.com/Shrulex/chain2wire-soc/pull/161) fixed both kafka-python workers: `KafkaConsumer.commit()` is synchronous and does not accept `asynchronous=False`; a `ConsumerRecord` has `topic`, `partition` and `offset`, and recovery uses `TopicPartition(topic, partition)`. Its exact head `66d421887c474d5c8daabae258b52e641d988fa9` passed [CPU/contract CI](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159260), [dependency audits](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159268) and [dual-runtime Compose integration](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186159285). The merged main commit also passed [post-merge dual-runtime Compose run #49186733048](https://github.com/Shrulex/chain2wire-soc/actions/runs/49186733048), with both DEMO and LIVE jobs successful. The recovery tests cover database unavailability, offset retention, replay and LIVE duplicate suppression. All of these are controlled synthetic checks on disposable single-node Compose stacks.

The existing Render deployment remains the two-service Free, read-only synthetic showcase. The new interactive DEMO/LIVE profiles are documented and validated in local Compose; they are not deployed as a full cloud data plane. Do not send real telemetry to the Render demo or enable hosted writes.

Still outstanding are cross-mode adversarial testing across every broker/object/API/dashboard/reset/network boundary, abrupt process/host loss, sustained backpressure, Redpanda multi-node failover, off-host and independent object-store disaster recovery/PITR, a trusted external identity provider and key lifecycle, independent security review, adversarial sandbox escape testing, browser-level examiner acceptance, and an authorised independently labelled real-telemetry evaluation. The system is not certified, high-availability or production-ready.

See [production readiness and acceptance gates](live/PRODUCTION_READINESS.md), [SOAR/evaluation/sandbox boundaries](live/SOAR_EVALUATION_AND_SANDBOX.md), [project charter](PROJECT_CHARTER.md) and [execution/audit plan](EXECUTION_VALIDATION_AUDIT_PLAN.md).

## 9. Reference documents

- [Telemetry inputs and limits](integration/TELEMETRY_INPUTS.md)
- [Ingestion-to-SOC relay contract](integration/INGESTION_TO_SOC_RELAY.md)
- [API access control and rate limits](security/API_ACCESS_AND_RATE_LIMITS.md)
- [Redpanda mTLS and ACL runbook](security/REDPANDA_MTLS_AND_ACLS.md)
- [SQLite backup and restore](operations/SQLITE_BACKUP_RESTORE.md)
- [LIVE operations and deployment](live/OPERATIONS.md)
- [LIVE production readiness](live/PRODUCTION_READINESS.md)
- [SOAR, artifact inspection and real-data evaluation](live/SOAR_EVALUATION_AND_SANDBOX.md)


## Research and release boundary — 24 December 2026

- R1: GraphSAGE's frozen CESNET benign FPR was 78.8984%; temporal validation-only calibration reduced untouched W47 benign FPR to 4.8193%, but CESNET has no attack labels and this flow-interaction graph is not the cross-layer provenance graph.
- R2: the deterministic verifier ablation still lacks independent human-adjudicated labels and independent execution groups. Do not treat runtime-derived fixture labels as independent truth.
- R3: expanded Bastet run #51565320648 (33 test rows/9 repositories) yielded macro-F1 0.3624 TF-IDF, 0.1133 text-only LLM and 0.0370 ICJ; Judge chose Access Control on 32/33 rows.
- R4: causal TTA replay had median first classifier alert delay 234.93 s and p95 955.57 s; adaptation did not improve frozen metrics and confidence-only gates admitted malicious pseudo-labels.
- PR #290 adds candidate sustained mixed-load, three-broker recovery and clean-clone reproducibility workflows. Do not claim these as passed until the current candidate SHA's workflows complete.
- LIVE remains NO-GO for production pending independent ground truth/security review, durable separately administered offsite recovery, deployment-specific TLS/identity/secrets and multi-host failure testing.


## Optional local LIVE TLS reverse proxy

For local HTTPS testing without paid services or external DNS, use the optional loopback-only Caddy profile described in [the TLS reverse-proxy runbook](live/TLS_REVERSE_PROXY_RUNBOOK.md). It uses an ephemeral Caddy internal CA, exposes only `127.0.0.1:8443`, and routes dashboard/API traffic separately. Export the local CA with `bash scripts/export_live_tls_root_ca.sh`, then run `bash scripts/verify_live_tls_profile.sh`. Do not distribute the generated root CA or treat this as production PKI. Production domain, CA, OIDC issuer/JWKS and secret custody remain operator-side gates.


## 27 December 2026 — LIVE TTA operator boundary

PR #319 adds the PostgreSQL-backed LIVE TTA control-plane endpoint. It validates the non-revoked JWT subject and role/scope, pins the operation to the LIVE tenant, requires a persisted LIVE flow alert and a separate same-scenario drift observation, checks the ordered feature names and exact numeric feature snapshot, and requires distinct authenticated stager/reviewer subjects plus a review rationale. Candidate/model/audit updates are transactional and support version checks and Admin rollback. This is an operator-controlled quarantine path, not automatic adaptation. Keep TTA opt-in, keep tta_adapted=false, and do not set the initial feature mean/name configuration until a trained checkpoint and exact training/inference normalization contract are approved. Distinct subjects are not proof of distinct people unless the external identity provider enforces that mapping. The deployment remains a lab profile; this does not certify production LIVE.


## LIVE concurrency retest — 27 December 2026

The PR #324 exact-head retest [#52078862711](https://github.com/Shrulex/chain2wire-soc/actions/runs/52078862711) passed the expanded 600-second mixed workload after moving synchronous PostgreSQL/S3/Kafka work out of the async ASGI event loop. It recorded 9,600 accepted writes, zero dropped iterations, zero failed requests, zero transient retries, 1,951 overview reads, 100% checks, p95 22.758 ms, p99 128.839 ms and maximum 322.010 ms. The worker restarted during the burst; all acknowledged writes persisted exactly once and backlog drained in 0.0091 seconds. This remains single-host ephemeral CI evidence, not production capacity or DR certification.
**Current reconciliation — 30 December 2026:** exact main SHA `bf67673958b20d47137028d78c35ac69d7f0f54b`; 15/15 exact-main push workflows passed. PR #339 updated dashboard Playwright to 1.66.1 and passed exact-head CI, security/dependency audits, Chromium E2E and dual-runtime integration before merge. The latest LIVE/DEMO lab run [#52694087748](https://github.com/Shrulex/chain2wire-soc/actions/runs/52694087748) passed its full 600.016-second mixed-load, worker-restart, persistence, backup, tenant/RLS and isolation checks: 9,600 accepted writes, 1,951 overview reads, p95 15.679 ms, p99 24.555 ms, zero drops/failures/retries and 0.00652-second backlog drain. This remains single-host synthetic CI evidence, not production capacity or certification. R1/R2 external research gates remain blocked; production LIVE remains NO-GO. See [current final status](FINAL_PROJECT_STATUS_AND_VERDICT.md).

