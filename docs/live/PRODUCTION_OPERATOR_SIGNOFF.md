# Chain2Wire-SOC LIVE production operator sign-off

**Purpose:** a mandatory human-controlled checklist before any real tenant telemetry is accepted. A CI pass, release tag, local Compose test, or schema-valid Kubernetes manifest is not an operator sign-off. Do not mark a gate passed without retaining the named evidence.

## 0. Release and scope freeze

- [ ] Record the exact immutable application image digests, Git commit and release tag.
- [ ] Review the threat model, trust boundaries, data classification, retention obligations and incident response contacts.
- [ ] Confirm this is a single-tenant deployment unless multi-tenant isolation has been independently assessed and accepted.
- [ ] Confirm DEMO and LIVE use separate databases, broker topics/ACL principals, object buckets, credentials, namespaces and reset paths.
- [ ] Confirm SOAR remains dry-run; do not enable enforcement actions without a separate approval and rollback procedure.

## 1. Infrastructure and identity

- [ ] Provision PostgreSQL HA/PITR, multi-node Kafka/Redpanda, encrypted/versioned S3-compatible storage and a Kubernetes cluster with a policy-enforcing CNI.
- [ ] Confirm failure domains, capacity, resource quotas, node anti-affinity and cluster upgrade policy.
- [ ] Provision the production OIDC client/issuer. Verify exact issuer, audience, HTTPS JWKS, role/tenant claims, key rotation, token expiry, disable/delete and immediate token-revocation procedures.
- [ ] Provision production DNS and a publicly trusted or approved enterprise TLS certificate. Test renewal, HSTS policy, ingress restrictions and certificate expiry alerts.
- [ ] Store secrets in an external secret manager. Record owner, rotation interval, break-glass custody and revocation steps. Never place secrets in Git, ConfigMaps, logs or support tickets.
- [ ] Confirm distinct least-privilege database identities for migration, API and worker; distinct Kafka API/worker mTLS certificates and ACLs; distinct object-store credentials.

## 2. Deployment and hardening

- [ ] Render and schema-validate `deploy/kubernetes/live`; replace all example image references, issuer endpoints, DNS names and TEST-NET egress CIDRs.
- [ ] Verify immutable image digests and image provenance/SBOM; scan images and dependencies against the organisation's policy.
- [ ] Create runtime, migration, Kafka-client, registry-pull and TLS secrets out-of-band.
- [ ] Run the one-shot migration Job with the migration-only database identity; inspect logs and verify migration version before starting API/worker.
- [ ] Apply the Kustomize overlay and verify API, worker and dashboard rollout, HPA, PDB, NetworkPolicy and ingress.
- [ ] Confirm the API and worker run as non-root, read-only root filesystem, no privilege escalation, dropped capabilities and restricted seccomp profile.
- [ ] Confirm network policies block default ingress/egress and permit only DNS, dashboard-to-API, ingress-controller traffic and approved database/broker/S3 destinations.
- [ ] Confirm the dashboard has no database, broker, object-store or signing-key credentials.

## 3. Telemetry, monitoring and alerting

- [ ] Configure Prometheus scrape targets and Grafana data source/dashboard from `deploy/observability/live`.
- [ ] Route alert rules to an operator-owned receiver and test delivery/acknowledgement; verify escalation and on-call coverage.
- [ ] Monitor API health, worker heartbeat/lag, broker availability, database pool/replication, object-store errors, ingestion rejects/quarantine, disk/memory/CPU, TLS expiry, OIDC/JWKS failures, backup age and restore status.
- [ ] Verify time synchronisation, audit log retention, log redaction and evidence-object integrity monitoring.
- [ ] Run an alert storm/rate-limit check and confirm alerts do not leak secrets or raw sensitive payloads.

## 4. Backup, restore and key custody

- [ ] Verify that the off-site destination is in a separately administered account/tenant and recovery region, not merely a second bucket under the LIVE administrator.
- [ ] Enable versioning, block public access, TLS-only access, server-side encryption, retention/Object Lock where required, and a separate restore identity.
- [ ] Keep age private identities and KMS recovery material offline or in an independently controlled secret vault. Record custodians and dual-control procedures.
- [ ] Publish an encrypted PostgreSQL backup and encrypted object snapshot; verify remote version IDs, byte counts and SHA-256 read-back.
- [ ] Restore to an isolated recovery host and scratch environment using the separate restore identity. Verify schema, tenant boundaries, audit-chain continuity, evidence object hashes and application startup.
- [ ] Run repeated host-loss restore drills and record measured RPO/RTO, backup age, data loss, restore duration and operator.
- [ ] Confirm backup failure, age key loss, bucket deletion and compromised credentials have tested response procedures.

## 5. Security and application acceptance

- [ ] Run authenticated browser E2E for login, role boundaries, tenant isolation, dashboard/API data consistency and logout/revocation.
- [ ] Test valid/invalid telemetry, replay/idempotency, malformed payloads, size/rate limits, evidence integrity, late context and incident identity.
- [ ] Test broker, database, object-store, OIDC/JWKS and DNS outages; verify bounded retries, fail-closed behaviour, recovery and no duplicate/missing acknowledged events.
- [ ] Run an independent penetration test and remediate all critical/high findings; retain the signed report and retest evidence.
- [ ] Validate detector thresholds and false-positive/false-negative behaviour on independently labelled data representative of the intended environment. Do not treat synthetic DEMO, CESNET benign-only data, or current R1–R4 baselines as production effectiveness proof.
- [ ] Confirm quarantine/review actions are authenticated, durably audited, idempotent, rollback-capable and tested under process crash/restart.

## 6. Go/no-go decision

**NO-GO** if any of the following is true: no independent off-site restore, no key custody, no production OIDC/TLS, no alert delivery, no browser E2E, unresolved critical/high security finding, no tenant-isolation evidence, no operator/on-call coverage, or no approved detection effectiveness/false-positive operating point.

Record the sign-off only after all required evidence is attached:

| Sign-off field | Required record |
|---|---|
| Deployment commit/tag and immutable image digests | |
| Environment, region and cluster failure domains | |
| OIDC issuer/audience/JWKS and TLS certificate expiry | |
| PostgreSQL/Kafka/S3 service owners | |
| Off-site backup bucket/account and restore drill evidence | |
| Measured RPO/RTO and restore date | |
| Monitoring receiver and on-call contact | |
| Independent penetration test reference and remediation status | |
| Browser E2E and tenant-isolation evidence | |
| Approved detection metrics, scope and known limitations | |
| Operator name, role, date/time and approval record | |
| Security/engineering approver and date/time | |

**Current repository status:** this is a runbook/template only. No production cluster, separately administered off-site destination, independent penetration test or operator approval is claimed by the repository.
