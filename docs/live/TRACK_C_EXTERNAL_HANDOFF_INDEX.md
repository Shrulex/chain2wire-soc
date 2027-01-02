# Track C external acceptance — handoff index

**Audit baseline:** main `ec02b28eb751a10737966e71e48b36063e408dd2` after PR #387; all 17 exact-SHA push workflows passed. PR #388 remains open. Its prior observed head `fb606f763f5f4879a29cfffd53031bce98a87b8a` passed four applicable PR workflows; this docs refresh requires new-head checks. No review submissions or review threads were recorded on the observed PR #388 head. The rulesets API returned an empty list, but branch-protection reads returned HTTP 403; required review/check settings are unverified.

**Release:** RC.7 is latest (target `9cb2db493f14fdb93ff1a53d33a380693114c9b9`, unsigned, `immutable=false`); RC.8 absent. Gate [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) waited for open PR #388 after all exact-main workflows passed; publish skipped.

**Research:** R1 request prepared but not sent/responded; R2 custodian handoff prepared but no independent groups/reviews/attestation received. R3/R4 negative findings preserved. Graph results are not evidence of the cross-layer thesis. M5/M6 synthetic only.

**Production LIVE: NO-GO.** C1-C6 statuses and required evidence remain listed below.

## C1 — Independent security assessment

**State: BLOCKED_EXTERNAL.** Provide [the independent assessor handoff](SECURITY_ASSESSMENT_HANDOFF.md), [the production operator sign-off checklist](PRODUCTION_OPERATOR_SIGNOFF.md), [API security context](../security/API_ACCESS_AND_RATE_LIMITS.md), [Kafka security context](../security/REDPANDA_MTLS_AND_ACLS.md), [SBOM context](../security/SBOM_VULNERABILITY_CONTEXT.md), and [source provenance limits](../security/SIGSTORE_SOURCE_PROVENANCE.md) to an independent assessor. Closure requires signed scope, signed report, finding register, remediation commits and independent retest. Automated Gitleaks/Trivy/dependency/Bandit CI is not a penetration test.

## C2 — Identity and infrastructure governance

**State: BLOCKED_EXTERNAL.** Use [OIDC identity-provider runbook](OIDC_IDENTITY_PROVIDER_RUNBOOK.md), [TLS reverse-proxy runbook](TLS_REVERSE_PROXY_RUNBOOK.md) and [operator sign-off](PRODUCTION_OPERATOR_SIGNOFF.md). The operator must provide the real IdP, issuer/audience/JWKS lifecycle, production DNS/TLS, secret custody, role and tenant lifecycle, revocation, break-glass and platform ownership evidence. Local Keycloak and TLS CI are test evidence only.

## C3 — Disaster recovery and key custody

**State: BLOCKED_EXTERNAL.** Use [off-site backup runbook](OFFSITE_BACKUP_RUNBOOK.md), [key custody and rotation](KEY_CUSTODY_AND_ROTATION.md) and [operator sign-off](PRODUCTION_OPERATOR_SIGNOFF.md). Closure requires a separately administered destination, independently controlled/offline recovery keys, access/retention policy, separate-host restore and repeated witnessed host/zone-loss drills with measured RPO/RTO. Moto and cross-runner CI evidence do not satisfy this gate.

## C4 — Monitoring, incident response and SLOs

**State: PARTIAL / BLOCKED_EXTERNAL.** Use [monitoring and incident-response runbook](INCIDENT_RESPONSE_AND_MONITORING_RUNBOOK.md), [service metrics](../operations/SERVICE_METRICS.md) and [operator sign-off](PRODUCTION_OPERATOR_SIGNOFF.md). Repository rules and dashboard are local/single-host foundations. The operator must configure an external receiver, alert delivery/escalation, SLOs, durable log retention, named on-call owners and incident drills.

## C5 — Authenticated LIVE browser acceptance

**State: BLOCKED_EXTERNAL.** Run the browser acceptance procedure in [operator sign-off](PRODUCTION_OPERATOR_SIGNOFF.md) against the actual operator-provisioned LIVE deployment with trusted TLS, external IdP users, tenant/role boundary tests, expiry/revocation and retained evidence. Local/CI browser, JWT, Keycloak and Compose passes are not external LIVE acceptance.

## C6 — Independent operator sign-off

**State: BLOCKED_EXTERNAL.** The accountable operator must complete [operator sign-off](PRODUCTION_OPERATOR_SIGNOFF.md), review C1–C5 evidence and residual risks, confirm rollback and recovery readiness, and record an independently attributable go/no-go decision. A repository maintainer cannot attest for an external operator.

## Evidence register

| Gate | Owner outside repository | Required artifact | Status |
|---|---|---|---|
| C1 | Independent security assessor and risk owner | Signed scope/report, findings, remediation and retest | Not received |
| C2 | Infrastructure/identity operator | IdP/DNS/TLS/secret inventory, role/revocation and governance evidence | Not received |
| C3 | Backup and key custodians | Separate destination proof, custody register, restore/host-loss drill and RPO/RTO | Not received |
| C4 | Service owner, SRE/on-call and incident commander | Approved SLOs, alert routing tests, rota, durable monitoring and incident exercise | Partial; external records not received |
| C5 | LIVE environment owner and independent tester | Authenticated browser/tenant acceptance artifact on deployed LIVE | Not received |
| C6 | Independent operator and security approver | Completed signed sign-off with residual risk and go/no-go | Not received |

Do not mark any row complete based on a template, a local emulator, GitHub Actions alone or a developer self-attestation. Do not paste secrets, private keys or raw customer telemetry into this repository.
