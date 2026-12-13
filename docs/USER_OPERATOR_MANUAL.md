# Chain2Wire-SOC — Service User and Operator Manual

**Status:** operator guide for the read-only hosted demonstration and the local engineering lab.  
**Audience:** project demonstrators, student operators, reviewers and developers.  
**Last checked:** 13 December 2026.

---

## 1. Choose the mode before using the service

Chain2Wire-SOC has two deliberately separate operating modes.

| Mode | What it is for | Accepts real telemetry? | Persistence |
|---|---|---:|---|
| Hosted Render demo | Demonstrating the dashboard, evidence links and deterministic triage examples | **No** | Synthetic fixtures are recreated at startup; /tmp SQLite is ephemeral |
| Local ingestion / relay lab | Testing parsers, local ingestion, Redpanda delivery and SOC evidence storage | **Yes, for controlled test data you are authorised to process** | Local SQLite/SQLCipher files and Docker named volumes |

**Do not upload real, personal, confidential or irreplaceable telemetry to the hosted Render demo.** Its upload proxy and public mutation routes are intentionally disabled. A successful dashboard page load is not evidence that a live detector is running.

## 2. Open the hosted demonstration

- **Dashboard:** https://chain2wire-soc-dashboard-y299.onrender.com
- **SOC API health:** https://chain2wire-soc-api-y299.onrender.com/healthz

The public dashboard is a read-only demonstration backed by synthetic M8 fixtures. The expected sample has eight scenarios, seven correlated incidents and one drift-only observation. All displayed incidents are test fixtures—not events detected from a live network, source repository or package registry.

### Suggested walkthrough

1. Open the dashboard and inspect the **Incident overview**. Use the disposition filter to select each triage outcome.
2. Open an **ESCALATE_BLOCK** example. Inspect the linked code alert, flow alert, shared provenance references and positive verifier fixture.
3. Open a **DISMISS_FP** example. Confirm the low detector scores and linked **NO_EXPLOIT** fixture. This is a deterministic fixture-policy example, not proof that an external event was harmless.
4. Open a **NEEDS_HUMAN** example. Inspect the missing, timed-out, orphaned or contradictory evidence that prevents a confident disposition.
5. Open **Provenance graph** to inspect exact PR, commit, build, container and evidence-reference relationships. Scenario membership, timestamps, matching IPs and host coincidence are not causal links.
6. Open **Verification lab** to inspect stored verifier records. This page does not start Docker, Foundry, strace or any remote execution job.
7. Open **Telemetry records** to inspect the seeded drift-only context. Drift is informational context; it is not automatically an alert or an attack label.
8. Open **Import telemetry** to see the import contract. The hosted environment reports uploads as disabled; this is expected.
9. Open **Operator manual** from the left navigation for this quick guide, or follow the full instructions below.

### What the dispositions mean in this demonstration

- **ESCALATE_BLOCK:** the fixture contains explicit code-to-flow provenance and a linked positive verification result. The label illustrates the policy's high-confidence escalation branch. **It does not block traffic, disable an account, quarantine a package or execute a response action.**
- **DISMISS_FP:** the fixture satisfies the configured low-score and linked negative-verification policy without an unresolved challenge. It demonstrates a rule branch; it is not a general claim that a matching real event is benign.
- **NEEDS_HUMAN:** evidence is missing, timed out, orphaned or contradictory. The system does not convert uncertainty into a benign verdict.

The public demo cannot create records, correlate new incidents or change triage. Expected write attempts return HTTP 405. The private candidate inventory separately requires the dashboard operator token; a normal public visitor is expected to receive HTTP 401. The hosted candidate write path is disabled, and the inventory can therefore be empty.

## 3. Understand the dashboard sections

| Page | What to use it for | Important boundary |
|---|---|---|
| Incident overview | Search/filter correlated incidents and open their evidence | A dashboard count is not a live detection rate |
| Incident detail | Read linked records, evidence references, provenance and triage reasoning | Triage is not a response control |
| Provenance graph | Trace exact shared identity references | No timestamp-only or IP-only links are inferred |
| Code candidates | Inspect private, source-free static-analysis candidate metadata | Candidate is not a vulnerability verdict or alert |
| Verification lab | Read stored verifier-result evidence | It does not execute a verifier |
| Import telemetry | Upload supported files when connected to a local ingestion API | Hosted uploads are disabled |
| Telemetry records | Inspect stored normalized security telemetry and drift context | Telemetry context does not independently create incidents |
| Detection rules | Inspect imported/evaluated Sigma rule state where configured | A rule match is evidence context, not a confirmed attacker |
| Threat intelligence | Inspect local CISA KEV context where available | A KEV match is prioritisation context, not proof of exploitation |
| SBOM assessment | Analyse an inventory and optionally query OSV after operator consent | The uploaded SBOM is not saved as a persistent incident by default |
| Operator manual | Follow this usage and operations guide | Full local setup is documented below |

## 4. Lightweight local telemetry parser mode

Use this mode to validate file normalization and ingestion storage without running Redpanda. It is suitable for small, authorised test exports. It **does not** relay events into the SOC database because no broker publisher is configured.

### Requirements

- Python 3.11 or newer.
- A local checkout of this repository.
- No Docker, GPU, hosted API key or paid service is required.

### Windows PowerShell setup

Run from the repository root:

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,service,graph,drift]"
New-Item -ItemType Directory -Force .\data | Out-Null
$env:EVENT_DB_PATH = "$PWD\data\events.sqlite3"
uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001 --no-access-log
~~~

Keep the ingestion API bound to **127.0.0.1**. With no INGEST_API_TOKEN configured, remote writes are refused; loopback-only development writes remain available.

Check the service in a second PowerShell window:

~~~powershell
Invoke-RestMethod http://127.0.0.1:8001/healthz
Invoke-RestMethod http://127.0.0.1:8001/api/v1/ingest/formats
~~~

For a local dashboard view, start the SOC API in another PowerShell window:

~~~powershell
New-Item -ItemType Directory -Force .\\data | Out-Null
$env:SOC_DATABASE_PATH = "$PWD\\data\\soc.sqlite3"
uvicorn services.soc.main:app --host 127.0.0.1 --port 8002 --no-access-log
~~~

Then start the dashboard from a third window (Node.js 24.22.1 is specified in .node-version):

~~~powershell
cd dashboard
npm install --no-audit --no-fund
$env:SOC_API_BASE_URL = "http://127.0.0.1:8002"
$env:INGEST_API_BASE_URL = "http://127.0.0.1:8001"
npm run dev -- --hostname 127.0.0.1 --port 3000
~~~

Open http://127.0.0.1:3000 and use Import telemetry. The incident/evidence pages will be empty until the SOC API receives typed records. This simple mode has no broker, so accepted imports remain in the ingestion database/outbox and are not forwarded into the SOC database.

### Import a file

The dashboard's Import telemetry page can upload a local file when its server-side ingestion proxy is configured. For a direct API test, use curl.exe:

~~~powershell
curl.exe --fail-with-body -X POST "http://127.0.0.1:8001/api/v1/ingest" `
  -H "X-Source-Format: auto" `
  -H "X-Source-Name: authorised-test-export.jsonl" `
  --data-binary "@C:\path\to\test-export.jsonl"
~~~

When you explicitly configure INGEST_API_TOKEN, add -H "Authorization: Bearer $env:INGEST_API_TOKEN" to the request. Keep the token in a local secret store; do not commit it or paste it into logs.

Supported formats and all size/record limits are defined in [the telemetry import contract](integration/TELEMETRY_INPUTS.md). In particular:

- Maximum upload: 10 MiB.
- Maximum normalized records: 5,000.
- Maximum text record: 256 KiB.
- PCAP/PCAPNG: bounded IPv4/IPv6 flow summaries only; packet payloads and application content are not retained.
- One gzip wrapper is supported within the expanded-size limit; ZIP, tar, nested archives and binary EVTX are not supported.
- Raw source lines are not persisted by the normalizer. Redacted metadata and hashes are retained; IP addresses, usernames and host/process fields can still be sensitive.

The ingestion API writes accepted records and an outbox entry to its own SQLite store. Without a configured publisher, the response reports delivery_status: not_configured. In this mode, do not expect the SOC dashboard's incident or telemetry feed to update.

## 5. Full local ingestion-to-SOC relay lab

Use this mode when you need the full path:

**file / typed event → ingestion API → SQLite outbox → mTLS Redpanda → SOC relay → SOC API → dashboard**.

It requires Docker Compose, OpenSSL, Python 3.11+, Node.js 24.22.1 (the version in .node-version) and enough disk/RAM for the container images and local databases. The Compose profile is opt-in. It is a **single-node local integration lab**, not a high-availability or production deployment.

The last recorded workstation notes for this project said Docker Desktop was not installed and free system-disk space was limited. Do not install or start the full container stack on a constrained device without first checking available storage. A free Linux/WSL environment with sufficient resources can be used instead; no paid Render resource is required.

### 5.1 Prepare local secrets

From WSL/Linux at the repository root:

~~~bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
~~~

Generate **six independent values** and place them in the untracked .env file:

~~~dotenv
NEO4J_PASSWORD=<random-password>
INGEST_API_TOKEN=<random-ingestion-api-token>
EVENT_DATABASE_ENCRYPTION_KEY=<64-hex-event-database-key>
SOC_DATABASE_ENCRYPTION_KEY=<64-hex-soc-database-key>
SOC_API_TOKEN=<random-soc-write-token>
SOC_API_READ_TOKEN=<random-soc-read-token>
KAFKA_CERT_GID=<numeric-primary-group-id>
~~~

Each 64-hex database key must be a separate 32-byte random value. Do not reuse the ingestion token, SOC tokens or database keys. The full Compose configuration now **fails closed** when the required variables are empty; it no longer supplies known fallback credentials.

The SOC relay uses the SOC write token inside the private Compose network. The relay's explicit HTTP allowance is only for that isolated local network. Do not publish the SOC API or reuse these credentials remotely.

### 5.2 Generate local mTLS certificates

~~~bash
export KAFKA_CERT_GID="$(id -g)"
bash scripts/generate_local_kafka_pki.sh
~~~

The generated keys live under .local-secrets/kafka/, are excluded from Git and are short-lived test credentials. The CA private key stays on the host. Never commit or share this directory.

### 5.3 Validate and start only the relay services

~~~bash
docker compose --profile full-lab config --quiet
python -m pip install -e ".[dev,service,encrypted-storage]"
docker compose --profile full-lab up --build --detach --wait --wait-timeout 360 redpanda ingestion-api soc-api soc-relay
~~~

Only the named broker, ingestion API, SOC API and relay services start. Neo4j, Anvil and the offline Zeek sensor are not started by this command. The APIs are published only to host loopback:

- Ingestion API: http://127.0.0.1:8001
- SOC API: http://127.0.0.1:8002
- Redpanda host Kafka listener: 127.0.0.1:19092

The local SOC and ingestion databases use separate SQLCipher keys and named Docker volumes. If a service fails to start, inspect the first failing dependency before retrying:

~~~bash
docker compose --profile full-lab ps
docker compose --profile full-lab logs --no-color --tail 160 redpanda kafka-acl-init ingestion-api soc-api soc-relay
~~~

### 5.4 Start the local dashboard

In another terminal, from the repository root:

~~~bash
cd dashboard
npm install --no-audit --no-fund
~~~

Configure these environment values in the dashboard process using the matching values from your local .env file. The values are server-side only:

~~~text
SOC_API_BASE_URL=http://127.0.0.1:8002
SOC_API_TOKEN=<same SOC_API_TOKEN value as .env>
SOC_API_READ_TOKEN=<same SOC_API_READ_TOKEN value as .env>
INGEST_API_BASE_URL=http://127.0.0.1:8001
INGEST_API_TOKEN=<same INGEST_API_TOKEN value as .env>
~~~

For PowerShell, set them as $env:NAME = "value"; for a WSL shell, use export NAME="value". Then start the dashboard:

~~~bash
npm run dev -- --hostname 127.0.0.1 --port 3000
~~~

Open http://127.0.0.1:3000. Do not bind the local dashboard or APIs to 0.0.0.0 on an untrusted network.

### 5.5 Import and inspect telemetry

1. Open **Import telemetry** in the local dashboard.
2. Select an authorised JSONL, CSV, Zeek or other supported file. Keep within the documented limits.
3. Give the source a meaningful label. Use the investigation-scope field only to group related imports; it is not an evidence link.
4. Review the accepted, duplicate, conflict and rejected-record counts in the response.
5. Open **Telemetry records** to inspect the SOC records after the broker relay delivers them.
6. Open **Provenance graph** to inspect only exact identifiers shared across the stored records.

The relay stores validated source records. It does not run a code detector, train or score a flow model, execute a package/contract verifier, infer an incident from an IP coincidence, or create a triage verdict from telemetry alone. A SOC incident requires separate code/flow alert records and explicit evidence relationships.

For the controlled broker-to-relay regression check, export the local secrets first so the verifier uses the distinct ingestion and SOC read/write credentials, then run:

~~~bash
set -a
source .env
set +a
KAFKA_SECURITY_PROTOCOL=SSL \
KAFKA_SSL_CAFILE=.local-secrets/kafka/ca.crt \
KAFKA_SSL_CERTFILE=.local-secrets/kafka/chain2wire-runtime-test.crt \
KAFKA_SSL_KEYFILE=.local-secrets/kafka/chain2wire-runtime-test.key \
python -m eval.verify_relay_runtime
~~~

This produces fixed protocol regression records and a documented trace-derived Zeek example. It is an integration test, not evidence of attack detection accuracy.

## 6. Stop, restart and preserve data

To stop the local lab while preserving named Docker volumes:

~~~bash
docker compose --profile full-lab down --remove-orphans
~~~

To start it again, repeat the up command in section 5.3. Do **not** add --volumes unless you deliberately intend to delete the local ingestion and SOC databases.

Create and verify independent encrypted backups using the commands in [the SQLite backup/restore runbook](operations/SQLITE_BACKUP_RESTORE.md). Keep the event key, SOC key and backup files under separate access controls. Test restore to a new file before relying on a backup.

## 7. Access control and error meanings

| HTTP status | Meaning | Operator action |
|---:|---|---|
| 200 | Read or health request succeeded | Inspect the returned mode and data, not only the status |
| 202 | Ingestion batch accepted for processing | Check delivery_status and outbox count |
| 207 | Partial batch accepted; row errors also exist | Review record_errors; accepted rows remain stored |
| 401 | Missing or invalid bearer token | Check that the intended token matches the server configuration |
| 403 | Browser mutation failed the same-origin/CSRF check | Use the dashboard origin; do not bypass the check |
| 405 | Hosted SOC mutation is disabled by read-only mode | Expected on Render; use a separately reviewed local environment for writes |
| 413 | Request or file exceeds a size limit | Reduce/split the input within the documented limits |
| 422 | Schema, mapping or record validation failed | Fix the source format or field mapping and retry |
| 503 | Upstream service or feature is not configured/available | Check the mode and server configuration; hosted ingestion is intentionally disabled |

### Credential roles

- INGEST_API_TOKEN: authorises ingestion API writes.
- SOC_API_TOKEN: authorises SOC write endpoints and is used by the local relay.
- SOC_API_READ_TOKEN: authorises private SOC reads; the dashboard keeps it server-side.
- SOC_VERIFIER_TOKEN: separate credential for non-loopback verifier-result submissions.
- SOC_CANDIDATE_WRITE_TOKEN: separate least-privilege static-candidate publishing credential.
- SOC_CANDIDATES_UI_TOKEN: dashboard operator token for the private candidate-inventory page; it is not a SOC API or candidate-write token.
- INGEST_WEBHOOK_SECRET: GitHub webhook HMAC secret; it is not an API bearer token.

Do not put credentials in URLs, committed files, screenshots, artifacts or browser-visible configuration. Never forward the SOC write credential to a client.

## 8. Troubleshooting

**The hosted Import telemetry page says uploads are disabled.**  
This is the intended Render configuration. Use the local parser mode or the full local relay lab. Do not add a hosted upload token or enable a public write route as a quick workaround.

**The dashboard reports that the SOC API is unavailable.**  
Check /healthz on the SOC API, confirm the local dashboard's SOC_API_BASE_URL, and inspect the SOC API logs. Render Free services may spin down while idle; the first request can be slow.

**An API returns 401.**  
The bearer token sent by the dashboard/relay does not match the configured token, or the correct token is missing. Check the variable names and restart the process after changing local environment variables. Do not paste secret values into a ticket or chat.

**An API returns 405 on Render.**  
The hosted SOC service is read-only. This is expected and should not be changed to make the public demonstration accept writes.

**An import is accepted but no SOC telemetry appears.**  
In parser-only mode the ingestion publisher is not configured. In the full lab, check pending_outbox, docker compose status, broker health, the ACL initializer and relay logs. A pending outbox item is a delivery issue, not proof that the record was lost.

**The candidate inventory is empty.**  
The Render graph-analysis and candidate-write services are not hosted. The public inventory is read-only and can correctly be empty. A static candidate also remains unverified context, not an alert.

**Docker Compose reports a required variable is missing.**  
Populate every required variable in the local, untracked .env file. Generate each value independently. Do not restore the old fallback strings.

## 9. Operational and safety limits

- Render is a Free, one-instance demonstration deployment with ephemeral /tmp storage. It is not durable evidence storage or a continuously available monitoring service.
- The hosted dashboard is read-only and only displays synthetic fixtures. It does not accept real telemetry.
- The local relay is a single-node integration lab, not a highly available broker cluster.
- SQLite is a single-file, single-writer database. Backup/restore is operator-managed.
- Rate limiting is per process; the project does not provide a distributed WAF, enterprise SSO, multi-tenant RBAC or a production identity lifecycle.
- The M4 verifier integration tests do not prove VM-grade isolation for arbitrary hostile code. Do not upload or execute untrusted packages/contracts outside the specifically documented safe workflows.
- The current system does not automatically block network traffic, quarantine hosts, disable accounts or execute response playbooks.
- Synthetic M6/M8 results and public parser-compatibility tests are not independently audited detection-performance benchmarks. No production SOC SLA or measured real-world false-positive rate is claimed.

## 10. Reference documentation

- [Telemetry input formats and limits](integration/TELEMETRY_INPUTS.md)
- [Ingestion-to-SOC relay contract](integration/INGESTION_TO_SOC_RELAY.md)
- [API access controls and rate limits](security/API_ACCESS_AND_RATE_LIMITS.md)
- [Redpanda mTLS and ACL runbook](security/REDPANDA_MTLS_AND_ACLS.md)
- [SQLite encryption, backup and restore](operations/SQLITE_BACKUP_RESTORE.md)
- [Hosted demo operations](operations/HOSTED_DEMO_OPERATIONS.md)
- [Render deployment boundary](deployment/RENDER_RESEARCH_DEMO.md)
