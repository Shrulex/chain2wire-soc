# Track C — Production acceptance evidence pack

**Latest repository snapshot — 2 January 2027.** Main is `ec02b28eb751a10737966e71e48b36063e408dd2`. All 17 exact-SHA push-triggered workflows passed. PR #388 remains the open documentation closeout; its previously observed head `fb606f763f5f4879a29cfffd53031bce98a87b8a` passed all four applicable PR workflows, but this documentation refresh requires new-head checks. No reviews or review threads were recorded. The rulesets API returned an empty list; standard branch-protection access returned HTTP 403, so required reviews/checks remain unverified.

**Release gate:** [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed all exact-main workflow checks but returned WAITING because PR #388 was open; publish was skipped. RC.7 is latest, targets `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, is unsigned and `immutable=false`; RC.8 absent.

**Current gate register:** C1 BLOCKED_EXTERNAL; C2 BLOCKED_EXTERNAL; C3 BLOCKED_EXTERNAL; C4 PARTIAL/BLOCKED_EXTERNAL; C5 BLOCKED_EXTERNAL; C6 BLOCKED_EXTERNAL. The CI workflows below are repository/lab evidence only and do not close these gates.

**Historical snapshot:** 31 December 2026, 04:02 UTC (superseded)  
**Repository baseline reviewed:** `a9abc98ccb474273fb3d4523e314c965a54f038e` (main; 15/15 exact-main push workflows passed; no workflows remained in progress or failed at 1 January 2027, 17:50 UTC)  
**Decision:** **NO-GO for production LIVE**  
**Purpose:** convert Track C into explicit, auditable acceptance gates. This document distinguishes repository/lab evidence from external operational evidence. A checked box requires a retained artifact and named accountable owner; a workflow passing is not a substitute for a third-party report or operator sign-off.

## Current main snapshot — 1 January 2027, 17:50 UTC

Current main: `a9abc98ccb474273fb3d4523e314c965a54f038e` after PR #382. All 15 exact-main push workflows passed. Release gate [#53175852197](https://github.com/Shrulex/chain2wire-soc/actions/runs/53175852197) checked all 15 on this SHA and waited because PR #383 remained open. PR #383 is a pre-merge closeout PR; a new 16-workflow matrix is required after it merges. RC.7 remains the latest published prerelease; no RC.8 was created.

New repository-side handoff artifacts:
- [Exact-main DEMO/LIVE Compose integration evidence](../validation/DUAL_RUNTIME_EXACT_MAIN_ACCEPTANCE_2027-01-01.md) — 10-minute LIVE mixed-load test, worker restart and post-restart drain verification.

- [Independent security assessor handoff](SECURITY_ASSESSMENT_HANDOFF.md)
- [LIVE monitoring and incident-response runbook](INCIDENT_RESPONSE_AND_MONITORING_RUNBOOK.md)
- [C1–C6 external acceptance index](TRACK_C_EXTERNAL_HANDOFF_INDEX.md)
- [R1/R2 independent reviewer and custodian index](../research/EXTERNAL_REVIEWER_CUSTODIAN_HANDOFF_INDEX.md)
- [TQH-C2 matched-feature experiment report](../research/TQH_C2_MATCHED_FEATURE_BASELINES_2026-12-31.md)

The existence of these packages does not close an external gate. **Production LIVE remains NO-GO.**

## 1. Executive decision

Track C is **not complete**. The repository contains meaningful security, identity, Kubernetes, observability, backup, and runbook foundations. However, no evidence reviewed here establishes an independently administered production environment or acceptance by an independent security assessor and production operator.

The current LIVE Compose profile is a **single-host integration profile**: one Redpanda broker, local MinIO, no KMS, no off-host backups, and no HA. The Kubernetes manifests are a production-oriented application workload template, not a provisioned cluster. They intentionally leave PostgreSQL, Redpanda/Kafka, S3, OIDC, ingress, certificate authority, metrics-server, secrets manager and registry to the operator.

The public Render services are a read-only synthetic showcase, not authenticated LIVE. On 30 December 2026 at 14:50 UTC the Render dashboard and API services were rechecked on the Free plan in Singapore, each configured for one instance, public IP allow-list `0.0.0.0/0`, health paths `/api/health` and `/healthz`, and latest observed successful deploy commit `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. Both services were still reported not suspended at the time of review. The Render event history shows successful deploy/build completion for that commit; the API log shows application startup completion and the service-live message. The current repository main HEAD is newer (`7d79bb15abbc59eaa447e212946a3ef92292856d`), so the hosted service is not running the current main HEAD. The hosted demo's documented configuration is `SOC_DEMO_MODE=true`, `SOC_READ_ONLY=true`, and `SOC_PUBLIC_READ_ONLY=true`; fixtures are synthetic and SQLite is ephemeral. Do not treat the public service as a production LIVE acceptance target. No authenticated browser acceptance was performed against an operator-provisioned LIVE target.

## 2. Gate register

| Gate | Repository/lab evidence | External acceptance still required | State |
|---|---|---|---|
| C1 Independent security assessment | Automated dependency/secret/IaC checks and security-oriented integration tests exist. | Independent scoped penetration test, signed report, severity-rated findings, remediation evidence and independent retest. | **BLOCKED_EXTERNAL** |
| C2 Identity and infrastructure governance | Keycloak OIDC/RBAC lifecycle CI; JWT issuer/audience/JWKS and revocation controls; Kubernetes and TLS templates. | Operator-owned IdP tenant, issuer/audience/JWKS, role/tenant lifecycle, DNS, public TLS, secret custody, rotation and break-glass ownership. | **BLOCKED_EXTERNAL** |
| C3 Separate-host and multi-zone DR | Encrypted PostgreSQL backup/cross-runner restore workflow; three-broker Redpanda CI; recovery runbooks and Kubernetes workload templates. | Independently administered off-host backup destination, retention/immutability, offline key custody, host-loss restore, multi-host/multi-zone data-plane failover and measured RPO/RTO. | **BLOCKED_EXTERNAL** |
| C4 Monitoring, incident response and SLO ownership | Prometheus/Grafana dashboards, privacy-conscious metrics/access logs and alert rules. | Deployed independent monitoring, alert routing and delivery tests, named on-call/incident commander, approved SLO/error budgets and exercised incident process. | **PARTIAL / BLOCKED_EXTERNAL** |
| C5 Authenticated LIVE browser acceptance | Local authenticated LIVE API/dashboard flow and OIDC/RBAC integration tests. | Browser E2E against the actual operator-provisioned LIVE environment, using real external IdP identities and validated TLS; evidence for role boundaries, revocation and tenant isolation. | **BLOCKED_EXTERNAL** |
| C6 Independent operator sign-off | Operator runbooks, Kubernetes/Compose instructions and sign-off template. | Named operator reviews evidence, rehearses operations and recovery, accepts residual risks and signs the final go/no-go record. | **BLOCKED_EXTERNAL** |

No gate may be marked PASS solely because documentation, manifests or tests exist.

## 3. Evidence currently available

### 3.1 Security assessment boundary

Repository evidence includes automated security/dependency workflows and prior Gitleaks/Trivy/SBOM work. These are valuable software supply-chain controls. They are not an independent penetration test, do not cover the deployed environment's full attack surface, and do not provide independent exploitability assessment.

Required independent report fields:
- assessor organization and named lead, independence/conflict statement and assessment dates;
- exact repository release SHA, image digests, target domains/IP ranges and environment scope;
- methodology and exclusions, authenticated/unauthenticated coverage, API/UI and infrastructure coverage;
- finding ID, severity, affected asset, reproducible evidence, impact and remediation recommendation;
- retest status and residual risk acceptance signed by the accountable owner.

Do not put secrets, raw customer data or exploitable details in public issues. Store the report in the approved restricted evidence location and publish only a sanitized summary.

### 3.2 Identity and infrastructure governance

The self-hosted Keycloak OIDC/RBAC integration workflow validates an integration path, not the existence of a production identity tenant. Kubernetes deployment instructions require operator-supplied OIDC issuer/JWKS, audience, role and tenant claims; external secrets; DNS and TLS; registry credentials; database, broker and object-store services.

Required records:
- production issuer URL, audience, JWKS URL, supported algorithms, key rotation and outage owner;
- role mapping and least-privilege matrix for Admin, Analyst, Ingestor and Read-Only;
- tenant provisioning, deprovisioning, access review and emergency revocation procedure;
- DNS zone owner, certificate issuer, renewal automation and expiry alert test;
- secret manager owner, workload identity, secret rotation evidence, break-glass access and audit trail;
- approved network topology and ingress/egress rules.

No issuer, credential, certificate, domain, external service or identity tenant is asserted to be provisioned by this repository.

### 3.3 Separate-host and multi-zone disaster recovery

Existing CI evidence is bounded:
- encrypted PostgreSQL backup and cross-runner restore is not a test of a separately administered production backup account or physical host-loss recovery;
- three-broker Redpanda failover on a CI host is not multi-host or multi-zone availability;
- local MinIO and single-host Compose do not provide off-site object durability or KMS-backed key custody;
- PDBs, HPA and pod anti-affinity do not create zone diversity when the cluster topology lacks multiple independent zones.

Required DR architecture and evidence:
1. Primary and recovery failure domains, including independent cloud account/tenant and region/zone.
2. Encrypted, versioned backups with retention/immutability and deletion protection.
3. Offline or separately controlled recovery-key custody; two-person access and key recovery test.
4. Database PITR, broker topic/configuration recovery, object-store version/replication and application image/config recovery.
5. Documented RPO/RTO targets approved by the service owner.
6. A witnessed host-loss and zone-loss drill; timestamps, restore logs, integrity checks, record counts and measured RPO/RTO.
7. Failback plan and evidence that restored services preserve tenant isolation and evidence integrity.

Suggested minimum drill record (targets must be chosen and approved by the operator; do not infer targets from CI timing):

| Field | Required value |
|---|---|
| Drill ID / date / environment | Operator-supplied |
| Failure injected | Named host, zone or dependency loss |
| Backup snapshot / object version | Immutable identifiers |
| Key custodian / recovery approval | Named independent custodian(s) |
| Data recovery start / end | Timestamped evidence |
| Measured RPO / RTO | Calculated from observed timestamps |
| Integrity and tenant-isolation tests | Test IDs and results |
| Failback and residual issues | Evidence and owner |
| Witness / approver | Named independent operator |

### 3.4 Monitoring, incident response and SLOs

The repository's LIVE Prometheus config scrapes the LIVE API with bearer-token authentication. Alert rules currently cover scrape target down, 5xx ratio above 5% and p95 latency above one second. Metrics avoid high-cardinality or identifying labels. Structured request logs intentionally omit raw paths, query strings, payloads, tokens and client IPs.

Important limitation: the local observability profiles retain up to seven days/one GiB of Prometheus data and do not configure Alertmanager, email, paging or external notification delivery. Application access logs are not a durable or tamper-evident audit trail and are not shipped to an external SIEM/archive.

Before acceptance, the operator must:
- deploy monitoring outside the application failure domain;
- configure Alertmanager or an approved equivalent with authenticated receivers;
- test alert delivery to primary and secondary on-call contacts;
- define SLI queries and approve SLOs/error budgets for availability, request latency, ingestion lag, evidence persistence, worker heartbeat and recovery;
- document severity, incident commander, escalation, communications, evidence preservation and post-incident review;
- test a simulated outage and prove alert acknowledgement and escalation;
- set retention and access controls for logs, metrics and audit records.

No SLO is claimed in this pack. The numeric thresholds in alert rules are alert conditions, not an approved service-level objective.

### 3.5 Authenticated LIVE browser acceptance

The public Render dashboard/API are deliberately synthetic and read-only. They cannot satisfy this gate. The target must be the operator-provisioned LIVE environment behind trusted TLS and the external IdP.

Required browser evidence:
- Admin, Analyst, Ingestor and Read-Only login/role tests;
- allowed and denied route/action matrix for each role;
- wrong issuer, audience, tenant, expired token, revoked token and unavailable revocation store tests;
- tenant-crossing read/write denial;
- API and dashboard request correlation without token or PII leakage;
- ingest, worker processing, persisted evidence, incident display and restart/recovery checks;
- certificate chain, hostname, expiry and redirect/cookie/session checks;
- screenshots or trace files with secrets, personal data and bearer tokens redacted.

Record browser version, test build SHA, deployment image digests, environment, IdP tenant identifier (non-secret), test account role, UTC timestamps, test case IDs and pass/fail results. Do not publish tokens or session traces.

### 3.6 Independent operator sign-off

A final sign-off must be made by a named operator who did not author the acceptance evidence alone. The operator must review the six gates, evidence links, residual findings, rollback and recovery procedures, monitoring ownership, access governance and research/detection limitations.

The sign-off template is in section 6. Until completed by the actual accountable operator, C6 is blocked.

### 3.7 Current-main repository validation (30 December 2026, 14:50 UTC)

The evidence pack was revalidated against main commit `e9707607bda2209c4671f6be1e5cb614d8571176`. The following exact-main GitHub Actions runs completed successfully:

- Core CI (1,004 passed, 46 skipped on the successful rerun): [run #52773673977](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673977).
- Dependency/security audit: [run #52773673891](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673891).
- Kubernetes manifest/schema validation: [run #52773673875](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673875).
- Local TLS reverse-proxy acceptance: [run #52773673833](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673833).
- Keycloak OIDC identity lifecycle/RBAC integration: [run #52773673932](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673932).
- Encrypted PostgreSQL backup and cross-runner restore: [run #52773673849](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673849). Backup and restore artifacts were retained as [artifact 18251305532](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673849/artifacts/18251305532) and [artifact 18250990871](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673849/artifacts/18250990871).
- Three-broker Redpanda failover acceptance: [run #52773673866](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673866), with retained evidence [artifact 18250072729](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673866/artifacts/18250072729).
- Clean-clone release reproducibility: [run #52773673903](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673903), with retained evidence [artifact 18251150482](https://github.com/Shrulex/chain2wire-soc/actions/runs/52773673903/artifacts/18251150482).

The Track C evidence-integrity workflow itself passed on ancestor main commit `35134331fa5383f691d93cfdec4892df2839140a`: [run #52771992935](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771992935). Its workflow and evidence pack remain unchanged on the current main SHA.

These are repository/CI acceptance results only. The Redpanda and PostgreSQL tests run in disposable CI infrastructure; they do not establish independent production hosts, multi-zone resilience, separate backup-account custody, production RPO/RTO, or a witnessed operator DR drill. Keycloak and TLS workflows exercise local disposable integrations, not an operator-owned external IdP or authenticated production browser session. The dependency audit is automated, not an independent penetration test. None of these runs changes C1–C6 external gate states or the production NO-GO verdict.

The Render recheck still showed both public services on Free, one instance, Singapore, allow-listed to `0.0.0.0/0`, not suspended, and last successfully deployed at `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. They are not running current main `e9707607bda2209c4671f6be1e5cb614d8571176` and remain a synthetic read-only showcase, not the LIVE acceptance target.

## 4. Required external dependencies / user-side actions

The following are indispensable and cannot be safely invented or provisioned from repository automation:

1. **Independent assessor:** appoint an independent penetration-testing organization/person and provide an approved scope and access. Obtain signed report and retest.
2. **Production environment owner:** identify the organization/account, approved region/zones, cluster and service owners. The current Render Free showcase is not a suitable substitute for multi-zone production infrastructure.
3. **Identity/DNS/TLS owner:** provision the external IdP, DNS names, trusted certificates, secret manager and documented governance.
4. **DR/key custodians:** provide a separately administered off-host destination and independent offline key custody; approve retention and RPO/RTO; execute witnessed restore/failover drills.
5. **Operations owner:** name primary/secondary on-call, incident commander, SLO owner and escalation channel; configure and test alert delivery.
6. **Independent operator:** execute authenticated LIVE browser acceptance and sign the final go/no-go record.

Strict zero-purchase constraint: do not create paid resources, subscribe to hosted monitoring, purchase an audit, attach billing, or upgrade Render. Where a gate requires a service or assessor that is not available within existing free resources, record it as blocked rather than silently creating spend.

## 5. Repository-side closeout plan

The following work is safe to perform in-repository without claiming external acceptance:
- keep the Kubernetes templates and alert rules schema/lint validated;
- keep all secrets out of Git and ensure sample manifests contain no live credentials;
- maintain immutable image pinning and deployment provenance;
- add/maintain smoke and negative authorization tests for API/dashboard roles;
- add runbook checks for alert delivery, backup verification, restore, failover and rollback;
- add a machine-readable acceptance evidence index with immutable artifact hashes and owner fields;
- keep deployment docs explicit that local Compose, CI and Render showcase are not production;
- require exact release SHA and deployment image digest to match before sign-off.

Any repository changes must pass exact-head required checks and post-merge main validation. Do not weaken assertions or convert external gates to PASS.

## 6. Operator acceptance record — intentionally unsigned

**Environment:** [operator-provisioned LIVE environment]  
**Release commit / immutable image digests:** [exact values]  
**Assessment window:** [UTC start/end]  
**Independent security report:** [restricted evidence reference]  
**Identity/DNS/TLS governance record:** [restricted evidence reference]  
**DR drill record and measured RPO/RTO:** [restricted evidence reference]  
**Monitoring/SLO and alert-delivery record:** [restricted evidence reference]  
**Authenticated browser E2E report:** [restricted evidence reference]  
**Open security findings and risk exceptions:** [list, severity, owner, expiry]  
**Rollback and recovery procedure reviewed:** [yes/no and evidence]  
**Primary operator:** [name / organization / role]  
**Independent reviewer:** [name / organization / role]  
**Decision:** [GO / CONDITIONAL GO / NO-GO]  
**Signature and date:** [actual operator signature/date]

This template is not an approval. It must be completed and signed by the accountable operator after the evidence above exists.

## 7. Revalidation checklist

Before changing this document's verdict:
- [ ] All six gates have retained evidence and named owners.
- [ ] Independent security assessment and retest are complete.
- [ ] Production IdP, DNS, TLS, secrets and infrastructure governance are approved.
- [ ] Off-host backup, independent key custody, host-loss and multi-zone drills pass.
- [ ] Measured RPO/RTO meet operator-approved targets.
- [ ] External monitoring and alert delivery are tested; SLO and incident ownership are accepted.
- [ ] Authenticated LIVE browser E2E passes on the exact release image.
- [ ] Independent operator signs GO.
- [ ] Research/detection limitations are separately accepted; no unsupported efficacy claim is used to justify production.

**Current verdict remains: NO-GO for production LIVE.

## Latest exact-main local CI evidence — 2 January 2027, updated 06:50 UTC

Main SHA: `995eccbee2a79da5d605350603adfaac965971cf`. These runs improve repository-level handoff evidence only; they do not convert any external gate to PASS.

| Gate | Latest local evidence | Boundary retained |
|---|---|---|
| C1 — Independent security assessment | Dependency/security audit [#53260235876](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235876) passed. | Automated dependency/security checks are not an independent penetration test or assessor retest. **BLOCKED_EXTERNAL** remains. |
| C2 — Identity and infrastructure governance | Keycloak OIDC lifecycle/RBAC [#53260235922](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235922), artifact [#18449967849](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235922/artifacts), passed. | CI lifecycle evidence does not establish operator-owned production IdP, DNS, certificates, secret custody or tenant governance. **BLOCKED_EXTERNAL** remains. |
| C3 — Separate-host and multi-zone DR | Encrypted PostgreSQL backup and cross-runner restore [#53260235847](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235847) passed; backup artifact [#18449424071](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235847/artifacts). Three-broker Redpanda failover [#53260235888](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235888) passed with 900 acknowledged/observed records, zero missing acknowledgements, zero duplicate deliveries and 43-second recovery. | These are GitHub-hosted CI/cross-runner checks, not a separate customer host, multi-zone DR exercise, independent key custody or measured production RPO/RTO. **BLOCKED_EXTERNAL** remains. |
| C4 — Monitoring, incident response and SLO ownership | Local TLS reverse-proxy acceptance [#53260235706](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235706), CISA KEV compatibility [#53260235761](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235761), and Kubernetes manifest validation [#53260235689](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235689) passed. | No production alert routing, named on-call/escalation owner, incident exercise or externally accepted SLO/error budget. **PARTIAL / BLOCKED_EXTERNAL** remains. |
| C5 — Authenticated LIVE browser acceptance | Dual-runtime Compose [#53260235785](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235785) passed on this SHA. LIVE evidence [#18451017681](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235785/artifacts) (SHA-256 `616e3f1985228f8db8c2b1dbfcd4a61bf0ceddab01fa534a11833558bf40db7b`): dashboard HTTP 200, JWT revocation survived PostgreSQL/API restart, worker restart during sustained load, database/object-store outage recovery, and worker heartbeat recovery. DEMO evidence [#18450588526](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235785/artifacts) also passed. | This is a one-host Compose CI lab, not external browser acceptance, real-tenant/multi-tenant RBAC, production edge/TLS, real sensor traffic, multi-host HA or operator sign-off. **BLOCKED_EXTERNAL** remains. |
| C6 — Independent operator sign-off | The operator acceptance record remains intentionally unsigned. | No independent operator has accepted production operations. **BLOCKED_EXTERNAL** remains. |



### C4 repository-side improvement prepared, pending PR validation

The same working branch adds a bounded-cardinality `chain2wire_live_worker_ready` gauge, a warning alert for a missing/stale worker heartbeat, a dashboard panel, a LIVE API test for both ready/not-ready states, and positive/negative `promtool test rules` fixtures. The LIVE API no longer reports the ingestion outbox gauge as a fabricated zero. These changes are not yet merged or CI-validated; they do not supply alert delivery, acknowledgement, on-call ownership, production SLO approval or an incident exercise. C4 therefore remains PARTIAL / BLOCKED_EXTERNAL.

The 15/16 exact-main push workflow count at this snapshot includes research/engineering checks; only Bastet [#53260235692](https://github.com/Shrulex/chain2wire-soc/actions/runs/53260235692) remains in progress. Dual-runtime has passed. The release workflow is still waiting. No production gate is promoted based on these CI results.
** This is an evidence-based boundary, not a claim that the repository has no production-oriented engineering.


## 3.8 Track C revalidation against main snapshot b7c9c68285731ec82e54ac20a545d3b5de380919 (30 December 2026, 14:52 UTC)

This section records the repository and hosted-service state observed after the prior evidence refresh. The snapshot is the parent/main commit reviewed before this documentation-only refresh; workflow IDs below are tied to that exact SHA.

### Exact-main automated evidence

The following GitHub Actions runs completed successfully on `b7c9c68285731ec82e54ac20a545d3b5de380919`:

- Track C evidence-integrity check: [run #52774361385](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361385) — PASS.
- Keycloak OIDC identity lifecycle and RBAC integration: [run #52774361386](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361386) — PASS; disposable local Keycloak integration only.
- Off-host encrypted PostgreSQL backup and cross-runner restore: [run #52774361396](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361396) — PASS; the workflow's S3 endpoint is a local Moto emulator and the recovery runner is GitHub-hosted, not an independently administered production storage account or recovery host.
- Three-broker Redpanda HA/failover: [run #52774361372](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361372) — PASS; disposable CI broker cluster, not independent production zones.
- Local LIVE TLS reverse-proxy acceptance: [run #52774361500](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361500) — PASS; local/internal CA only.
- Kubernetes LIVE manifest validation: [run #52774361667](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361667) — PASS; schema/manifest validation, not a provisioned cluster.
- Dependency/security audit: [run #52774361378](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361378) — PASS; automated repository/dependency checks, not an independent penetration test.

The exact-main repository CI workflow [run #52774361536](https://github.com/Shrulex/chain2wire-soc/actions/runs/52774361536) FAILED. Its single failing assertion is in `tests/test_final_status_report.py::test_final_status_matches_machine_readable_ledger_and_git_metadata`: the final-status test expects PR identifiers {360, 363, 367}, while the machine-readable ledger's actual set differs. The run reports 1 failed, 1,004 passed and 46 skipped. This is a release/report consistency failure, not a Track C security-control failure; it remains a real red CI result and must be resolved by the owner of the final-status ledger before a clean release. It is not acceptable to weaken or skip the assertion.

The dashboard Chromium browser workflow was not triggered by this documentation-only main commit. The existing Playwright workflow exercises a local read-only DEMO API and checks that the LIVE page remains locked without an operator token. It does not yet constitute authenticated browser acceptance against an external LIVE deployment. Do not cite it as C5 production acceptance.

### Hosted Render state rechecked

Both Chain2Wire-SOC services remain on Render Free in Singapore with one instance and public IP allow-list `0.0.0.0/0`:

- Dashboard: `srv-dcd9ut3l550s73cnl4mg`, [public URL](https://chain2wire-soc-dashboard-y299.onrender.com), auto-deploy on checks passing.
- API service ID: `srv-dcd9udbl550s73cnj040`, [public URL](https://chain2wire-soc-api-y299.onrender.com), auto-deploy on checks passing.

The latest observed successful deploy/build events for both services still reference commit `9cb2db493f14fdb93ff1a53d33a380693114c9b9` (30 December 2026, 13:08–13:09 UTC), not the reviewed main SHA. Both remain a publicly reachable synthetic/read-only showcase; their configuration and deployment are not an authenticated LIVE target. No Render service settings were changed during this revalidation.

### Gate-state interpretation

This revalidation strengthens the repository evidence for C2/C3/C4 engineering but does not change any external gate state. CI's local Keycloak, TLS, Moto S3 and Redpanda exercises cannot prove external ownership, independent custody, multi-zone resilience, alert delivery/on-call ownership, independent security review or independent sign-off. C5 remains blocked because no operator-provisioned authenticated LIVE browser target was supplied.

**Verdict remains: NO-GO for production LIVE.**


## 3.8 Revalidation snapshot before TLS fix merge (30 December 2026, 19:52 UTC)

**Exact main snapshot reviewed:** `1120069cafec506699a8088b7c5c2468382be34e`. This supersedes the earlier main-SHA observations above for current repository/deployment state. The Track B external-validation handoff has since been merged to main; it does not itself satisfy any Track C external acceptance requirement.

### Latest exact-main workflow evidence

Successful on the exact main SHA:

- Core CI: [run #52826716785](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716785) — PASS.
- Kubernetes LIVE manifest validation: [run #52826716977](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716977) — PASS; schema/template validation only.
- Three-broker Redpanda failover: [run #52826716926](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716926) — PASS; CI-hosted brokers, not separate production zones.
- Keycloak OIDC/RBAC lifecycle: [run #52826717040](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826717040) — PASS; disposable local identity service, not operator-owned production IdP.
- Encrypted PostgreSQL backup/cross-runner restore: [run #52826716759](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716759) — PASS; synthetic fixture, ephemeral age key and local Moto S3 emulator, not independently administered off-site production storage.
- Dependency/security audit: [run #52826716889](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716889) — PASS; not an independent penetration test.
- Clean-clone release reproducibility: [run #52826716839](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716839) — PASS.

The exact-main local TLS acceptance workflow [run #52826716850](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716850) FAILED with `curl: (35) Send failure: Broken pipe`. Its job log shows the script waited for Caddy's root CA file, then immediately attempted strict HTTPS requests; the root CA file can exist before the host-specific leaf certificates have finished issuance. The retained artifact [#18272740560](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716850/artifacts/18272740560) contains the root certificate and empty response headers, so it is not acceptance evidence. A strict readiness fix is proposed in [PR #372](https://github.com/Shrulex/chain2wire-soc/pull/372): it waits for successful CA-validated HTTPS health responses from both virtual hosts before capturing evidence. At this 19:52 UTC snapshot the fix was still awaiting PR checks. PR #372 subsequently merged at 19:53:54 UTC after all checks passed; see section 3.9 for the successful strict TLS acceptance and retained artifact.

At the time of this snapshot, the following exact-main jobs were still running: dual-runtime Compose integration [#52826716829](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716829), TQH-C2 GraphSAGE evaluation [#52826716816](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716816), and Bastet ICJ evaluation [#52826716879](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716879). The TTA evaluation [#52826716975](https://github.com/Shrulex/chain2wire-soc/actions/runs/52826716975) had completed successfully. None of these research results substitutes for C1–C6 acceptance.

### Render deployment recheck

Render service settings were re-read on 30 December 2026 at 20:00 UTC; no settings or deployments were changed by this review.

- Dashboard: `srv-dcd9ut3l550s73cnl4mg`, Free plan, Singapore, one instance, public IP allow-list `0.0.0.0/0`, [URL](https://chain2wire-soc-dashboard-y299.onrender.com). Latest observed successful deploy event references `a66642fe80a14379405f66a683e52caa4d1be224` at 18:33:23 UTC.
- API: `srv-dcd9udbl550s73cnj040`, Free plan, Singapore, one instance, public IP allow-list `0.0.0.0/0`, [URL](https://chain2wire-soc-api-y299.onrender.com). Latest observed successful deploy event references the same `a66642fe80a14379405f66a683e52caa4d1be224` at 18:33:28 UTC.

The services are not suspended and still run an older commit than the reviewed main SHA `1120069cafec506699a8088b7c5c2468382be34e`. They remain a public synthetic/read-only showcase, not an authenticated LIVE acceptance environment. No production secrets, external IdP, private network boundary or multi-zone deployment was provisioned.

### Gate state

C1 remains `BLOCKED_EXTERNAL`; C2 remains `BLOCKED_EXTERNAL`; C3 remains `BLOCKED_EXTERNAL`; C4 remains `PARTIAL / BLOCKED_EXTERNAL`; C5 remains `BLOCKED_EXTERNAL`; C6 remains `BLOCKED_EXTERNAL`. The newer Track B reviewer and custodian templates do not alter these states. Production LIVE remains **NO-GO**.


## 3.9 TLS acceptance fix merged and revalidated (30 December 2026, 19:54 UTC)

The readiness race fix in [PR #372](https://github.com/Shrulex/chain2wire-soc/pull/372) was merged by squash at 19:53:54 UTC as commit `9b0e91965eeb87bf4fcf790c7465dad3d24ea854`. The PR head was `ea4df4ee0f1c529b5520dad870b70a0d699be50c`; all nine reported checks completed successfully, including Core CPU contract tests, dependency/security audits, artifact digest round-trip, Track C evidence integrity and local TLS acceptance.

The strict TLS job [#52827630192](https://github.com/Shrulex/chain2wire-soc/actions/runs/52827630192) passed on the final PR head. Its retained artifact [#18273215820](https://github.com/Shrulex/chain2wire-soc/actions/runs/52827630192/artifacts/18273215820) was downloaded and inspected. Both dashboard and API returned HTTP/2 200 through Caddy; the captured responses identify the expected `live-dashboard` and `live-api` upstreams. Both responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and the restrictive Permissions-Policy. The copied local CA root certificate SHA-256 is `48d2cfb65117b9d0583be2849507f77618d7ccfc470b85f6cc05e9374d109ee7`.

This is successful **local TLS reverse-proxy integration evidence only**. It does not establish a publicly trusted production certificate, external DNS, authenticated production LIVE deployment, independent identity governance or C5 browser acceptance. C1–C6 states therefore remain unchanged and production LIVE remains **NO-GO**.

**Post-merge main HEAD at this record:** `9b0e91965eeb87bf4fcf790c7465dad3d24ea854`. Main-push workflows were triggered for this commit and must be read by their exact run IDs before treating any post-merge workflow result as complete. The Render services had not yet reported a deploy of this new commit at the last observed event check; they remained on `a66642fe80a14379405f66a683e52caa4d1be224` and remain a synthetic/read-only showcase.


## 3.10 Exact-main validation refresh — 31 December 2026, 04:02 UTC

The current main baseline for this refresh is `663d31c5ccd56cc061fcdbb6932859dc3ef9583d`. All 15 mandatory push-triggered workflows completed with `success` on this exact SHA; their exact run IDs are recorded in the current-main status report and machine-readable ledger. The three runs that were still pending at the initial observation subsequently passed: [Dual-runtime Compose #52828357108](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828357108), [GraphSAGE #52828356828](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356828), and [Bastet ICJ #52828356720](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356720). The remaining 12 exact-main workflows also passed, including Core CI, dependency/security audit, Kubernetes validation, OIDC/RBAC, encrypted PostgreSQL backup/restore, Redpanda HA, local TLS, clean-clone reproduction, TTA and deterministic verification.

The exact-main security audit [#52828356810](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356810) succeeded: full-history Gitleaks returned zero findings; Trivy configuration scanning covered 17 targets with 384 successful checks and zero misconfiguration failures; the saved Trivy filesystem report contained no findings; Python dependency, dashboard dependency and Bandit high-severity audit jobs all passed. The report artifact is [#18271743407](https://github.com/Shrulex/chain2wire-soc/actions/runs/52828356810/artifacts/18271743407), ZIP SHA-256 `8f6b1f18ab2e5fedfb29f947823e2b442b48edc126e52f5f09ae834eb57c980b`. This automated scan is not a penetration test and does not replace the independent PII review.

The exact-main release gate [#52835770861](https://github.com/Shrulex/chain2wire-soc/actions/runs/52835770861) verified all 15 required workflows, then recorded `WAITING: 1 open pull request(s) remain; no tag will be created`. Its job succeeded because waiting is a non-failing gate outcome; the release-publication step was skipped. RC.7 remains at its original target SHA; no new release/tag was created. All successful local TLS, Keycloak, encrypted backup/restore and Redpanda workflows remain CI/lab evidence and do not close C1–C6.

