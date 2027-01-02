# LIVE monitoring, incident response and operational acceptance

**Status:** operator runbook template and repository monitoring reference. No production alert receiver, paging service, on-call rota, SLO approval, SIEM forwarding, or exercised incident-response organization is claimed.

**Engineering baseline:** the repository provides privacy-safe request instrumentation, optional mode-isolated Prometheus/Grafana overlays, a small LIVE dashboard and three initial Prometheus alert rules. These are single-host/lab foundations. The operator must deploy, secure, validate, retain and operate the monitoring stack in the actual LIVE environment.

## 1. Scope and current observability contract

Read [Service metrics](../operations/SERVICE_METRICS.md) for metric semantics, operator configuration, Prometheus/Grafana profiles, retention and logging privacy. The relevant repository assets are:

- `deploy/observability/live/prometheus.yml` — scrapes `live-api:8010/metrics` every 15 seconds and supplies a bearer token from a mounted secret file.
- `deploy/observability/live/alerts.yml` — current API target, 5xx ratio and p95 latency rules.
- `deploy/observability/live/dashboard.json` — request rate, HTTP p95 latency and telemetry event rates.
- `docs/live/PRODUCTION_OPERATOR_SIGNOFF.md` — mandatory alert-delivery, on-call, outage, restore and security acceptance checklist.

The current rules are exact repository configuration, not an approved production SLO:

| Alert | Current expression/hold | Current severity | First response |
|---|---|---|---|
| `Chain2WireLiveScrapeTargetDown` | `up{job="chain2wire-live-api"} == 0`, for 2m | critical | Confirm target health/network/auth; start API availability incident if not a planned maintenance or scrape-secret issue. |
| `Chain2WireLiveHighServerErrorRatio` | LIVE ingestion 5xx / total rate over 5m greater than 5%, for 5m | warning | Correlate request IDs and service health; inspect database, object store, broker and recent changes. |
| `Chain2WireLiveHighP95Latency` | LIVE ingestion p95 over 1 second using a 5m rate window, for 10m | warning | Check API, DB latency/pool, broker lag, resource saturation and sustained load. |

The local rules only evaluate inside Prometheus. The current observability documentation explicitly says no Alertmanager receiver, email, paging integration or external notification delivery is configured. A displayed alert is not an operational alert until an operator-owned receiver delivers it, a human acknowledges it and escalation is tested.

The current dashboard includes three panels. Do not assume it already provides worker lag, DB replication, S3 error, TLS expiry, OIDC/JWKS failure, backup age or quarantine panels; add and validate these in the operator's platform or a reviewed follow-up implementation before relying on them for production.

## 2. Monitoring domains and evidence to collect

The repository now includes a diagnostic `Chain2WireLiveWorkerNotReady` warning based on the LIVE `/healthz` worker-readiness state, with positive/negative `promtool` fixtures. It does not provide alert delivery, acknowledgement, on-call ownership or a production SLO; the operator must configure and evidence those externally.

The operator must define the final metrics, telemetry sources, retention, alert routes and access roles for each deployed component.

| Domain | Minimum signals to monitor | Evidence to retain |
|---|---|---|
| API / ingestion | Scrape target health, request volume/status, 5xx ratio, p50/p95/p99 latency, body-limit rejects, auth failures and rate-limits | Dashboard export, Prometheus query snapshots, synthetic canary test and alert delivery/acknowledgement record |
| Outbox / worker | `chain2wire_outbox_pending`, `chain2wire_live_worker_ready`, worker heartbeat, consumer lag, retry/dead-letter/quarantine rate, last successful flush | Worker health evidence, broker offsets/lag, recovery drill and alert test |
| PostgreSQL | Availability, connection pool saturation, replication/PITR state, transaction errors, locks, storage, backup age and restore result | DB operator report, backup manifest and timed scratch restore evidence |
| Redpanda/Kafka | Broker quorum/replication, ISR, partition/consumer lag, auth/ACL failures, disk, message errors and TLS certificate expiry | Cluster health snapshots, ACL review, certificate lifecycle record and failover drill |
| Object storage | Write/read/delete failures, bucket/prefix isolation, versioning, encryption, quota and backup/object snapshot age | Storage policy export, version IDs, read-back hashes and restore test |
| Identity / edge | OIDC issuer/JWKS fetch/rotation, JWT rejection/expiry, TLS certificate expiry/renewal, ingress denials and DNS health | IdP configuration review, certificate inventory, rotation/revocation test and gateway logs |
| Security / evidence | Evidence hash/chain verification failures, reviewer/quarantine actions, audit write failures, secret/dependency/image findings | Access review, signed incident evidence, SBOM/security scan and independent assessment records |
| Runtime / infrastructure | CPU, memory, disk, network, pod restarts, saturation, node/zone availability and time synchronization | Platform telemetry, capacity review and host/zone loss drill |

Some items in this table are required monitoring objectives, not necessarily metrics currently exported by this repository. Do not write a PromQL alert until its metric is confirmed in the deployed build and tested with known positive/negative fixtures. Metric labels must remain low-cardinality and privacy-safe; do not label metrics with user names, raw IPs, event IDs, tenant secrets, payload values or source paths.

## 3. SLO and alert policy approval (operator-owned)

The repository does not set production availability, durability, latency, recovery, detection or response SLOs. The service defaults and local alert thresholds above are implementation defaults, not an approved service-level objective.

Before production, the service owner and accountable risk owner must approve:

| Objective | Operator-approved target | Measurement window / source | Error budget / escalation |
|---|---|---|---|
| API availability | `[operator to define]` | `[probe, scrape and exclusions]` | `[owner to define]` |
| API latency | `[operator to define]` | `[route class and percentile]` | `[owner to define]` |
| Ingestion durability / loss | `[operator to define]` | `[acknowledged-write and reconciliation method]` | `[owner to define]` |
| Worker/outbox drain | `[operator to define]` | `[queue age / lag definition]` | `[owner to define]` |
| Backup freshness | `[operator to define]` | `[ciphertext version and verified manifest]` | `[owner to define]` |
| Restore RPO / RTO | `[operator to define]` | `[repeated independent-host restore drills]` | `[owner to define]` |
| Alert acknowledgement / containment | `[operator to define]` | `[ticket and paging audit]` | `[owner to define]` |

The owner must specify the measurement population, exclusions, maintenance treatment, clock source, alert deduplication, burn-rate policy (if used), review cadence and approval record. Do not convert a single CI duration or local benchmark into an SLO.

## 4. Incident roles and escalation

The operator must fill these fields before service activation.

| Role | Named individual/team | Contact / escalation channel | Authority |
|---|---|---|---|
| Incident commander | `[required]` | `[required]` | Declares severity, coordinates response and authorizes containment. |
| Security lead | `[required]` | `[required]` | Owns compromise investigation, evidence handling and disclosure path. |
| Service owner | `[required]` | `[required]` | Owns application changes, rollback and recovery. |
| Identity/platform owner | `[required]` | `[required]` | Owns IdP, ingress, cluster and secret/certificate actions. |
| Data/backup custodian | `[required]` | `[required]` | Owns backup access, recovery-key custody and restore coordination. |
| Communications/legal/privacy | `[required]` | `[required]` | Owns customer/regulatory/contractual notification decisions. |

Suggested operational categories (must be ratified by the operator):

- **SEV-1 / critical:** confirmed or strongly suspected cross-tenant access, credential/signing-key compromise, evidence tampering, sustained loss of acknowledged writes, unauthorized external actions, or complete LIVE outage without a safe recovery path.
- **SEV-2 / high:** material service degradation, repeated 5xx/latency alerts, worker/backlog not draining, broker/database/object-store instability, suspected unauthorized access confined to one boundary, or backup/restore failure near an operator-defined recovery objective.
- **SEV-3 / moderate:** isolated component failure with a verified workaround, intermittent alert noise, single tenant/route degradation without cross-boundary exposure, or low-risk policy/configuration drift.
- **SEV-4 / informational:** benign operational anomaly, routine vulnerability/advisory review, planned maintenance or an event with no demonstrated user/security impact.

Severity is assigned by impact and confidence, not by alert label alone. Promote severity immediately when tenant isolation, key custody, integrity, safety or customer data may be affected. The actual severity model, response times and disclosure obligations must be approved in the operator's incident policy.

## 5. First-response procedure

1. **Acknowledge and assign.** Record alert/ticket ID, first observed UTC, affected service, alert fingerprint, on-call acknowledgement, incident commander and current severity. Do not paste tokens or raw telemetry into tickets.
2. **Stabilize safely.** Determine whether the signal is a real service/security event or an instrumentation fault. Freeze risky deployments and automatic adaptation; keep `tta_adapted=false`. SOAR remains dry-run unless the operator has a separately reviewed authorization and rollback procedure.
3. **Establish scope.** Identify affected environment, tenant boundary, data classes, commit/image, services, regions and time range. Use privacy-safe request IDs and approved audit references; do not use untrusted forwarded headers as identity evidence.
4. **Contain.** Use operator-approved controls: revoke affected credentials/JWKS keys, disable compromised principals, isolate affected worker/tenant ingress, block affected network path, rotate broker/object-store/database secrets or switch to a known-good build. Record who authorized each action and its impact. Do not destroy evidence or broadly delete data.
5. **Preserve evidence.** Export restricted logs, relevant metrics, broker/DB/object-store metadata, deployment manifests, audit/provenance records and CI/build provenance. Hash exports, record timestamps and collector identity, encrypt at rest and restrict access. Preserve originals; work from copies.
6. **Recover.** Follow the service-specific restore/rollback runbooks. Restore to an isolated scratch environment first, validate tenant boundaries and hashes, then obtain operator approval before production recovery. Never restore over LIVE during a test.
7. **Communicate.** Follow the organization’s privacy, legal, customer and regulator notification matrix. Do not infer notification obligations from this technical runbook.
8. **Close and learn.** Confirm service health, queue drain, integrity checks, tenant isolation, credential revocation and alert recovery. Publish a post-incident report with impact, root cause, timeline, contributing factors, remediation, accepted residual risks and follow-up owners.

## 6. Alert-specific runbooks

### Scrape target down
- Check Prometheus target status, DNS/network reachability inside the intended private network, API health and metrics-token file mount/permissions.
- Confirm the scrape uses the expected bearer secret and that no token was included in logs or tickets.
- Compare with independent service health probes; a failed scrape can be a monitoring path/credential failure rather than API outage.
- If API is unhealthy, follow API recovery. If only monitoring is unhealthy, keep the monitoring incident open until scrape coverage and alert delivery are restored.

### Elevated 5xx ratio
- Query the 5-minute 5xx and total request rates by service/status; compare counts and route-template labels without retrieving raw path values.
- Correlate generated request IDs with privacy-safe logs; inspect DB transaction errors, worker persistence, Kafka/object-store availability, recent deployment/config changes and parser reject counts.
- Check whether the alert is data-sparse; the expression uses `clamp_min` to bound the denominator but is not a substitute for volume-aware service SLOs.
- Contain by rolling back a known-bad deploy or disabling a faulty input path only with the service owner's authorization. Do not drop acknowledged telemetry silently.

### Elevated p95 latency
- Compare p95 with request rate and errors; inspect database pool saturation, outbox pending rows, worker lag, broker pressure, object-store latency and host resource saturation.
- Determine whether latency affects all routes/tenants or one controlled test cohort. Avoid exporting sensitive labels.
- Apply bounded scaling or rollback only under an approved deployment plan. Do not loosen load-test or alert thresholds to make the incident clear.

### Tenant isolation, token or evidence-integrity concern
- Treat as security incident; escalate to incident commander and security lead.
- Preserve relevant identity, database policy, ACL, access and evidence integrity artifacts.
- Revoke affected credentials through the operator's documented identity/key process; do not use a repository demo secret or self-signed local certificate in production.
- Quarantine affected evidence and prevent it from influencing automated scoring until integrity and provenance are independently established.
- Require independent security review before re-enabling affected paths.

### Backup/restore or key-custody failure
- Mark recovery objective as at risk; notify data custodian and incident commander.
- Preserve encrypted backup, checksums, object version IDs, provider audit records and restore logs.
- Do not create a new key and assume historic archives remain recoverable. Confirm the actual key version/custodian and test recovery in isolated scratch.
- Escalate to C3 external acceptance owner; a successful emulator run is not off-site DR.

## 7. Privacy, evidence and retention

- Structured request logs include generated request ID, method, route template, response status, elapsed time, optional exception class and optional truncation marker. They intentionally omit raw paths/query values, request/response bodies, headers, cookies, authorization tokens, client IPs, usernames, event IDs and exception messages.
- These structured access logs are operational correlation records, not a durable or tamper-evident audit trail. Current documentation states they are not shipped to a separate SIEM/archive and remain subject to platform retention.
- Local Prometheus retention is up to seven days and one GiB on the optional local Compose profile. Do not assume this retention is the production retention policy.
- The current LIVE alert rules evaluate locally; no external Alertmanager/email/pager integration is configured by the repository.
- Restrict dashboards, query access, raw evidence exports, backup objects and incident tickets by operator role. Redact secrets and personal data. Set separate, approved retention and deletion policy for production logs and incident artifacts.

## 8. Drills and acceptance checklist

Complete and retain evidence for each deployed failure domain:

- [ ] Scrape target loss and recovery; prove alert receipt, acknowledgement and escalation.
- [ ] Controlled API 5xx and latency injection; verify route, request-ID and alert correlation.
- [ ] Worker crash/restart during load; reconcile acknowledged, persisted, duplicate and quarantined records.
- [ ] Database outage, pool saturation and restore; verify tenant isolation and audit continuity.
- [ ] Broker outage, partition/consumer lag and credential/ACL failure; validate bounded retries and no unauthorized publish/read.
- [ ] Object-store outage, version conflict, bucket/prefix access denial and restore.
- [ ] OIDC/JWKS rotation, token expiry/revocation and TLS certificate renewal/expiry.
- [ ] Evidence integrity/hash mismatch and reviewer/quarantine action.
- [ ] Backup freshness, restore-key retrieval, separate-host restore and measured RPO/RTO.
- [ ] Incident commander handoff, communications approval, evidence preservation and post-incident review.

| Drill | Environment / exact commit | Start/end UTC | Expected behavior | Actual result / artifact hash | Operator / reviewer |
|---|---|---|---|---|---|
| `[name]` | | | | | |

## 9. C4 production acceptance fields

| Required item | Evidence required | Current repository state |
|---|---|---|
| Metrics deployment | Exact deployed scrape config, auth/secret review and dashboard revision | Local LIVE overlay exists; external deployment not attested |
| Alert delivery | Receiver config, test notification, acknowledgement and escalation records | No Alertmanager/pager/email receiver configured by repo |
| SLOs | Signed service-owner/risk-owner objectives and measurement definitions | Not supplied |
| On-call coverage | Named rota, contact path and incident-command authority | Not supplied |
| Incident exercise | Timed drill, preserved evidence, recovery/communication outcomes and postmortem | Not supplied |
| Durable logs/audit | External SIEM/archive, access controls, retention and integrity evidence | Structured logs exist; no separate SIEM/archive asserted |
| Independent validation | Assessor or operator acceptance of monitoring/response controls | Not supplied |

**Current C4 state: PARTIAL / BLOCKED_EXTERNAL.** Repository metrics, alert rules and a dashboard are available, but production monitoring/alert delivery, SLOs, on-call ownership and incident exercises require an operator.
