# Independent security assessment — external assessor handoff

**Status:** preparation package only. No independent penetration test, security sign-off, customer environment access or retest is represented by this document.

**Exact-main audit — 2 January 2027.** GitHub `main` resolved to `ec02b28eb751a10737966e71e48b36063e408dd2`. All 17 push-triggered workflow runs returned for this exact SHA have that same `head_sha` and completed successfully (**17/17; zero failed, cancelled, skipped, pending or in progress**). The 17 comprise the 15 mandatory release gates plus deterministic synthetic-ablation and Track C evidence-integrity workflows. This is repository/CI evidence, not production acceptance. Guarded release evaluation [#53204290490](https://github.com/Shrulex/chain2wire-soc/actions/runs/53204290490) passed workflow checks but withheld tag creation because PR #388 remained open; its publish step was skipped.

PR #387 is merged; PR #388 remains the outstanding documentation closeout. Its prior observed head `fb606f763f5f4879a29cfffd53031bce98a87b8a` passed four applicable PR workflows; this documentation refresh requires new-head checks. No review submissions or review threads were recorded on the observed PR #388 head. The rulesets API returned an empty list, but branch-protection reads returned HTTP 403; required review/check settings are unverified. RC.7 remains unsigned and `immutable=false`; RC.8 was not published.

**Assessment boundary:** this packet is preparatory only. There is no independent penetration test, deployed customer environment assessment, signed report, finding register or retest evidence in the repository.

## 1. Engagement objective

Commission an assessor who is independent of the implementation team to evaluate the deployed Chain2Wire-SOC security boundary, verify remediation, and provide a signed report. The assessment is an application and deployment security exercise, not a certification of detector efficacy or a substitute for the separate research-validation process.

The assessor must disclose conflicts and confirm that they did not implement, configure or materially design the components under test. The assessor must work from a frozen commit/image inventory and retain tool versions, test dates, scope, exclusions, evidence references and reproducible findings.

## 2. Scope to agree before testing

The operator and assessor must freeze the actual deployed environment and authorize each reachable target. Scope should include, where deployed:

- LIVE ingestion API and its authenticated write boundary, including JWT validation, tenant scoping, quotas, replay/idempotency and parser/body limits.
- Dashboard server-side proxy and authenticated browser flows, including same-origin mutation enforcement, role boundaries, session/logout and token revocation.
- PostgreSQL authorization and row-level tenant isolation, migration/runtime/worker identities, backup/restore roles and audit persistence.
- Redpanda/Kafka listener TLS, client identity mapping, topic and consumer-group ACLs, broker management-plane exposure and rotation/revocation.
- Object-store bucket/prefix isolation, versioning, backup publisher and separate restore identity, retention controls and encryption boundaries.
- Evidence/provenance verification, SARIF/export and artifact access controls; handling of malformed, oversized, replayed, conflicting and late-arriving evidence.
- Kubernetes manifests and operator-supplied ingress, network policy, secret mounts, service accounts, RBAC, pod security settings and egress policy.
- CI/release supply-chain controls, pinned dependencies, SBOM, provenance workflows and published candidate integrity.

The assessor should explicitly identify which elements are not deployed or are out of scope. Do not scan third-party services, GitHub infrastructure, Render platform infrastructure, Zenodo, public data providers or any unowned target without separate written authorization.

## 3. Repository security context and evidence to review

Use these repository documents as design context, not as proof of production effectiveness:

- [Production operator sign-off](PRODUCTION_OPERATOR_SIGNOFF.md) — deployment and acceptance checklist.
- [Production readiness gates](PRODUCTION_READINESS.md) — C1–C6 NO-GO boundary and external prerequisites.
- [LIVE operations](OPERATIONS.md) — single-host lab versus production scope.
- [OIDC identity-provider runbook](OIDC_IDENTITY_PROVIDER_RUNBOOK.md) — operator-owned issuer/audience/JWKS and lifecycle.
- [TLS reverse-proxy runbook](TLS_REVERSE_PROXY_RUNBOOK.md) — local TLS proxy evidence and its limits.
- [Off-site backup runbook](OFFSITE_BACKUP_RUNBOOK.md) and [key custody/rotation](KEY_CUSTODY_AND_ROTATION.md) — encrypted backup workflow and missing independent custody.
- [API access and rate limits](../security/API_ACCESS_AND_RATE_LIMITS.md) — credential boundary, body caps, privacy logging and process-local rate-limit limitations.
- [Redpanda mTLS and ACLs](../security/REDPANDA_MTLS_AND_ACLS.md) — local/CI certificate and ACL setup; explicitly not enterprise PKI or multi-broker production.
- [SBOM vulnerability context](../security/SBOM_VULNERABILITY_CONTEXT.md) — local analysis and optional disclosure to OSV.
- [Source provenance](../security/SIGSTORE_SOURCE_PROVENANCE.md) — current optional keyless signing boundary and public Rekor disclosure decision.
- [Security audit evidence](../validation/SECURITY_AUDIT_2026-12-24.md) and the exact-main workflow artifact linked from the current final status report.

The post-PR-#386 exact-source-baseline automated dependency/security workflow [#53190235211](https://github.com/Shrulex/chain2wire-soc/actions/runs/53190235211) passed on source baseline `b5b215f02df3486af704369d40ba4e5261da12ab`. The December 31 exact-main automated security workflow recorded zero Gitleaks matches and passed its Trivy configuration, filesystem, Python dependency, dashboard dependency and high-severity Bandit jobs. The Trivy configuration pass covered 17 targets and 384 successful checks. This is automated scanning evidence only. It is not a penetration test, does not establish absence of vulnerabilities, does not replace manual authorization testing, and is not an independent PII review. Reconfirm that run and commit against the actual assessment baseline.

## 4. Minimum assessment activities

The assessor should adapt the following to the frozen deployed system and document any inapplicability.

### Identity, authentication and authorization
- Test missing, malformed, expired, not-yet-valid, wrong-issuer, wrong-audience, wrong-signature and key-rotation JWT cases.
- Verify tenant identity is derived from authenticated claims and cannot be overridden by caller input, headers, path identifiers or cross-tenant object references.
- Verify role enforcement for Ingestor, Investigator, Challenger, Judge, reviewer and operator paths actually present in the deployment.
- Test logout, account disable/delete, token expiry/revocation and JWKS rotation propagation.
- Confirm non-browser clients cannot bypass backend bearer authentication and that browser CSRF/origin checks are enforced for privileged proxies.

### API and ingestion resilience
- Test authorization boundaries, HTTP method restrictions, request-body caps, malformed and duplicate headers, parser bombs, oversized compressed inputs where supported, rate-limits, replay, conflicting idempotency keys and concurrent retries.
- Verify that rejected or quarantined records cannot silently enter trusted scoring or trigger unsafe SOAR actions.
- Test exception and diagnostic paths for token, payload, PII and internal topology disclosure.

### Persistence, messaging and object storage
- Verify DB roles, migrations, RLS tenant boundaries, transaction/idempotency semantics, audit retention and least-privilege worker access.
- Test Kafka listener authentication, ACLs, topic/group boundaries, certificate expiry/rotation, unauthorized management-plane access and failure recovery.
- Test object-store tenant/prefix restrictions, signed URL policies (if used), public access blocks, versioning, overwrite/conflict handling and restore identities.
- Test that backup encryption keys and application credentials are separate and are not accessible to ordinary runtime services.

### Deployment and supply chain
- Inspect exact deployed image digests and the provenance chain from commit to image; verify signatures only where a valid signed bundle actually exists.
- Review container privilege, writable filesystems, capabilities, host mounts, network exposure, egress and secret injection.
- Inspect SBOM and dependency findings, secret-scanning history and workflow/release permissions.
- Confirm runtime logging does not expose authorization headers, raw telemetry, IP addresses, query strings or personal data.

### Monitoring and response
- Validate that critical/warning alerts reach the operator-owned notification endpoint, are acknowledged and escalated, and can be correlated to privacy-safe request IDs.
- Test audit-evidence preservation, access review, incident containment and recovery procedures.
- Validate the off-site backup and key-custody boundary only against independently controlled operator resources; a local emulator or CI artifact is not a production DR assessment.

## 5. Rules of engagement and safety

Before testing, the operator must provide written authorization, named contacts, time window, source IPs, test accounts, tenant fixtures, allowed techniques, rate ceilings, emergency stop mechanism, data handling rules and explicit out-of-scope assets.

Use an isolated staging environment with representative synthetic or approved test data. Do not test against customer telemetry or production tenants unless the operator and assessor have separately approved a narrowly scoped production window and rollback plan. Do not exfiltrate real secrets or personal data; demonstrate access with inert canary values where possible. Do not destroy data, disable backups, persist access, launch denial-of-service tests or trigger real SOAR actions without explicit scope approval.

Keep a timestamped activity log. Store evidence encrypted with restricted access. Redact tokens, private keys, personal data and raw customer telemetry from the final report. Findings must include minimal reproducible evidence, not bulk sensitive dumps.

## 6. Required assessor deliverables

The engagement is not complete until the operator receives:

1. A signed scope and rules-of-engagement record naming the assessor, organization, independence/conflict declaration, authorized assets, dates and exclusions.
2. A methodology and tooling inventory with versions, test accounts/roles, source IPs and environment/commit/image identifiers.
3. A signed report with executive summary, attack-surface map, finding IDs, severity rationale, affected components, reproducible steps, impact, evidence hashes, remediation guidance and residual risk.
4. A finding register with owner, remediation target, status, compensating controls and accepted-risk authority.
5. A retest report linked to each original finding, including exact fixed commit/image and pass/fail evidence.
6. A statement of limitations and anything not tested.

A scanner export alone, an unsigned checklist, a developer self-assessment or a GitHub Actions pass does not satisfy C1.

## 7. Remediation and closure criteria

- Triage every finding; do not suppress severity merely to meet a release date.
- Fix critical/high findings before production acceptance unless the accountable risk authority documents a specific, time-limited exception and compensating controls.
- Run tests on the exact remediation commit and deployed image, not merely a nearby branch.
- Require independent retest for all critical/high findings and any finding affecting authentication, authorization, tenant isolation, secrets or evidence integrity.
- Attach the signed final report, finding register, remediation commits, retest evidence and acceptance decision to the restricted operator evidence store.
- Record unresolved findings and expiry dates; do not label C1 complete while any required retest or sign-off is missing.

## 8. External owner fields

| Required field | Operator/assessor record |
|---|---|
| Independent assessor organization and lead | |
| Independence and conflict declaration | |
| Written authorization / rules-of-engagement reference | |
| Environment, region and authorized asset inventory | |
| Exact commit, release tag and immutable image digests | |
| Test window, source IPs and emergency stop contact | |
| Report identifier, signature and evidence-store reference | |
| Critical/high finding count and remediation status | |
| Independent retest report and date | |
| Accountable risk owner and production go/no-go | |

**Current C1 state: BLOCKED_EXTERNAL.** This repository package is ready to hand to an independently selected assessor, but it does not constitute an engagement, assessment or approval.

## Render hosted-service observation — 2 January 2027

Read-only inspection of the connected Render workspace found two Chain2Wire services:

| Service | Plan / region | Branch / auto-deploy | Health-check path | Latest live deployment |
|---|---|---|---|---|
| [Dashboard](https://chain2wire-soc-dashboard-y299.onrender.com) | Free / Singapore | main / checksPass | /api/health | b5b215f02df3486af704369d40ba4e5261da12ab |
| [API](https://chain2wire-soc-api-y299.onrender.com) | Free / Singapore | main / checksPass | /healthz | b5b215f02df3486af704369d40ba4e5261da12ab |

Both are one-instance public web services with an IP allow-list of 0.0.0.0/0. The latest Render deployment for each was marked live. GitHub's compare API shows the deployed b5b215f commit is the direct parent of audited main ec02b28 and that the single intervening PR #387 commit changed documentation files only. The deployed application code therefore matches the code tree at that audited main snapshot, even though the deployment SHA itself is b5b215f.

Render returned two sparse CPU/memory sample points around 20:40Z and 20:45Z on 1 January 2027; it returned no HTTP request-count, HTTP latency or instance-count series in that query. The WARN/ERROR application-log query over its returned seven-day window contained no entries. These empty/absent series do not demonstrate alert delivery, complete telemetry coverage, absence of incidents, SLO attainment or tested incident response. No service settings, environment variables, deployments or infrastructure were changed during this inspection.

**Acceptance interpretation:** this confirms a live free-tier showcase deployment and configured platform health-check paths. It does not close C2 production identity/key governance, C4 monitoring/alert/SLO acceptance or C5 authenticated browser/RBAC/tenant/revocation acceptance. The public services remain a showcase, not evidence of production approval.