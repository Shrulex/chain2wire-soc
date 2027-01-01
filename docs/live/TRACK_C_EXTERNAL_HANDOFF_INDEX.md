# Track C external acceptance — handoff index

**Audit baseline:**

**Live branch resolution:** use GitHub `main` to resolve the current commit; this document deliberately avoids a self-referential “current SHA” claim. **Last fully audited source-code baseline:** `b5b215f02df3486af704369d40ba4e5261da12ab`, with all 16 push-triggered workflows successful (15 mandatory release gates plus deterministic synthetic SOC ablations): 16 success, 0 in progress, 0 pending, 0 failed. The exact run IDs are listed in the preceding dated snapshot and the repository Actions history.

**Documentation-only overlay:** PR #387 merged as `ec02b28eb751a10737966e71e48b36063e408dd2`; its diff changes documentation/ledger files only. PR #387 exact-head checks passed 4/4. No push-triggered workflow runs were returned for the documentation-only merge commit, so the 16/16 result is attributed to source baseline `b5b215f02df3486af704369d40ba4e5261da12ab`, not to the overlay SHA. Do not use this as a production acceptance claim. See the [exact-main workflow matrix](https://github.com/Shrulex/chain2wire-soc/actions).

**PR closeout:** #378, #381, #382, #383, #384 and #386 merged. #379, #380 and #385 closed unmerged as superseded. PR #386 restores the stable full GraphSAGE checkpoint filename after the downstream CESNET consumer regression; the current-main GraphSAGE rerun passed.

**Release:** RC.7 remains latest and targets `9cb2db493f14fdb93ff1a53d33a380693114c9b9`. No RC.8 is published. Release gate [#53191084569](https://github.com/Shrulex/chain2wire-soc/actions/runs/53191084569) correctly refused to tag the stale `baf1fa26` snapshot after main had advanced to `b5b215f0`; no tag was moved or created. Release gate [#53195508831](https://github.com/Shrulex/chain2wire-soc/actions/runs/53195508831) checked all 15 mandatory gates on source baseline `b5b215f0`, confirmed all observed exact-baseline push workflows were non-failing, and stopped with `WAITING` because PR #387 was open at that time. PR #387 is now merged as a documentation-only overlay; no push-triggered workflow runs were returned for that overlay SHA. No RC.8 tag or release was created. The gate must not publish until the exact current-main SHA has its own complete matrix.

**Research:** M6 synthetic ablations passed on exact main twice with identical fixture, results and summary content hashes. TQH-C2 feature-family ablations produced a primary-stage artifact on `baf1fa26`; the downstream CESNET consumer failed on a checkpoint-name mismatch, now fixed by PR #386 and rerunning. The matched-feature results show no stable GraphSAGE advantage. R1/R2 remain externally blocked; TQH-C2 does not test cross-layer PR/build/container provenance.

**Production LIVE: NO-GO.** C1–C6 external acceptance remains outstanding. Local Compose, CI, OIDC, TLS, backup/restore and monitoring artifacts are laboratory/repository evidence only, not independent production acceptance.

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
