# C5 authenticated LIVE browser acceptance procedure

**State:** executable acceptance protocol; no external LIVE browser acceptance is claimed by this document.

This procedure is for an operator-provisioned LIVE environment with a real external identity provider, trusted TLS, production data services and approved test tenants. The existing [Dashboard Chromium E2E workflow](../../.github/workflows/dashboard-browser-e2e.yml) runs a local read-only synthetic DEMO API with a CI-only test read token. It is useful frontend regression coverage, but it is **not** authenticated LIVE acceptance. The existing browser test verifies that the LIVE workspace remains locked until a user supplies a token; it does not log into a real OIDC provider or validate production role/tenant boundaries.

## 1. Entry criteria

Do not start acceptance until the operator records:

- Exact source commit, release tag and immutable container image digests for API, worker and dashboard.
- Environment, region, DNS name, ingress endpoint and certificate chain; verify the browser trusts the actual deployment certificate.
- OIDC issuer, audience, JWKS endpoint, signing algorithms and role/tenant claim mapping. Do not place private keys, client secrets or bearer tokens in this repository.
- Named operator and independent tester, authorized test window, test tenant names/IDs, emergency stop contact and rollback version.
- Test accounts provisioned through the real IdP: Tenant A administrator, analyst/investigator, ingestor and read-only user; Tenant B analyst; and one disabled/revoked account.
- Synthetic test telemetry and harmless evidence fixtures only. No customer telemetry or production attack payload is required.

Record hashes for the test plan, test fixtures, browser version, Playwright version, test output and screenshots/trace archive.

## 2. Browser and transport checks

1. Open the operator-owned HTTPS LIVE origin in a clean browser profile. Confirm the hostname, certificate chain, expiry, HSTS behavior and redirect policy.
2. Inspect browser network requests. All API calls must use same-origin dashboard routes and the intended server-side LIVE API endpoint; no database, broker, object-store or signing credentials may be returned to the browser.
3. Before authentication, verify the LIVE workspace shows a locked state and does not disclose incident, telemetry, tenant or user data.
4. Attempt direct navigation to every protected dashboard route and direct requests to the same-origin proxy without authentication. Expect denial and no data leakage.
5. Verify error, debug and browser console output do not contain bearer tokens, cookies, authorization headers, raw telemetry or secret configuration.
6. Confirm browser mutation routes reject missing, malformed, null, mismatched and cross-origin Origin values, and reject cross-site Fetch Metadata. Verify same-origin behavior is consistent with the deployed CSRF policy.

## 3. Authentication, claims and lifecycle

Using accounts issued by the actual OIDC provider:

1. Authenticate Tenant A administrator and connect the LIVE workspace with a short-lived access token. Confirm the workspace shows only Tenant A scope and the expected role.
2. Repeat for Tenant A analyst/investigator and ingestor. Confirm allowed read/write actions match the approved permission matrix.
3. Use the read-only account. Confirm permitted reads work and ingestion, context mutation, review, quarantine, administrative and configuration actions are denied.
4. Present invalid, expired, not-yet-valid, wrong-issuer, wrong-audience, wrong-signature and unsupported-algorithm tokens. Expect fail-closed denial without exposing validation internals.
5. Rotate the IdP signing key/JWKS entry using the provider's approved procedure. Verify new tokens are accepted after the documented cache interval and retired keys are rejected after the documented rollover policy.
6. Disable or revoke the test account/session at the IdP. Verify the application rejects subsequent requests within the operator-approved revocation window; logout must clear the browser's in-memory token and prevent subsequent protected reads.
7. Confirm tokens are not persisted into localStorage, sessionStorage, IndexedDB, URLs, browser logs or application telemetry unless a separately approved design explicitly requires it. The default acceptance expectation is memory-only handling.

## 4. Role and tenant isolation matrix

Use only synthetic fixtures and retain request IDs/statuses, not raw tokens.

| Test | Principal | Action | Expected result |
|---|---|---|---|
| Tenant A analyst reads Tenant A incident | Tenant A analyst | Read permitted incident | Allowed |
| Tenant A analyst reads Tenant B incident by guessed ID | Tenant A analyst | Cross-tenant read | Denied; no metadata disclosure |
| Tenant A ingestor submits permitted telemetry | Tenant A ingestor | Ingest authorized fixture | Allowed and durably acknowledged |
| Tenant A read-only user submits telemetry | Tenant A read-only | Ingest | Denied |
| Tenant A analyst changes tenant ID in body/header/path | Tenant A analyst | Spoof tenant scope | Denied or server binds scope to authenticated claim |
| Tenant A principal requests operator-only control | Tenant A analyst/ingestor | Privileged action | Denied |
| Disabled Tenant A account uses an unexpired prior token | Revoked principal | Protected read/mutation | Denied within documented revocation policy |
| Tenant B principal reads Tenant A incident | Tenant B analyst | Cross-tenant read | Denied |

A 403 response is not sufficient by itself. Verify response bodies, counts, search suggestions, dashboard state and object access do not reveal another tenant's data. Include database/RLS evidence and API authorization audit references where available.

## 5. End-to-end data path and persistence

1. Submit a bounded synthetic telemetry fixture with a Tenant A ingestor JWT.
2. Record the API acknowledgement and generated request ID. Verify the dashboard only displays the data to authorized Tenant A users.
3. Submit the exact same input again. Confirm documented idempotency and stable evidence identity; no duplicate trusted record should be created.
4. Reuse an event ID with different content. Confirm conflict handling and quarantine behavior; no silent overwrite is permitted.
5. Submit a typed context record using an allowed identity and shared scenario ID. Confirm the provenance UI shows typed evidence references, not inferred causal links from timestamps, hostnames or IP matches alone.
6. Attempt an unauthorized review, quarantine release or administrative action with a lower-privilege principal. Confirm denial and no audit mutation.
7. Restart the API/worker only under the authorized test plan. Verify acknowledged records are durable, replay remains idempotent, and the dashboard reflects the expected state after reconnect.
8. Confirm raw evidence and event content are not exposed to another tenant through object keys, signed URLs, search endpoints, exports, errors or caches.

Keep SOAR enforcement disabled/dry-run unless separately authorized with a rollback plan.

## 6. Evidence and pass/fail criteria

Required retained evidence:

- Signed operator authorization, scope and test account/role inventory.
- Exact commit, release tag, image digests and deployment configuration digest.
- DNS/TLS certificate chain and expiry evidence.
- IdP issuer/audience/JWKS/key-rotation and role-claim mapping record, redacted of secrets.
- Browser version, Playwright version, exact test command and exit code.
- Test matrix with expected/actual result, status, request ID, UTC time and tester.
- Sanitized screenshots and browser trace with tokens/cookies/PII removed.
- API/IdP/RLS audit references and tenant-isolation results.
- Revocation/logout results and measured propagation time.
- Findings, remediation commit/image digests, independent retest and accountable operator decision.

Fail the gate on cross-tenant disclosure, unauthorized mutation, unexpected access, missing token revocation, credential leakage, untrusted TLS, accepted invalid token, token persistence contrary to policy, broken idempotency/evidence integrity, or unbounded error/debug disclosure. Record failed outcomes honestly and remediate; do not downgrade expected results to obtain a pass.

| Field | Operator/tester record |
|---|---|
| Environment and LIVE URL | |
| Commit / release / image digests | |
| OIDC issuer and audience (non-secret values only) | |
| Test accounts and role/tenant matrix reference | |
| Browser / Playwright versions | |
| Test window UTC | |
| Test report and trace hashes | |
| Cross-tenant denial outcome | |
| Revocation propagation time | |
| Findings/remediation/retest references | |
| Independent tester name/date | |
| Operator go/no-go decision | |

**Current C5 status: BLOCKED_EXTERNAL.** This procedure is ready for an operator and independent tester, but no operator-provisioned LIVE environment or actual external authentication evidence is asserted.
