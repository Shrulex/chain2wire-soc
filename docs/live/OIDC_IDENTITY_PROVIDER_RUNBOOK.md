# External OIDC identity provider runbook (LIVE)

## Scope and status

Chain2Wire LIVE can validate externally issued asymmetric OIDC access tokens using a provider's HTTPS JWKS endpoint. Keycloak 26.3.3 is exercised as a self-hosted reference provider in CI; other conforming OIDC providers must be validated against the same issuer, audience, role and tenant contract before use.

This is an integration runbook, not an identity-provider certification or a claim that a production IdP has been provisioned. The realm file at config/keycloak/chain2wire-realm.json is an **ephemeral CI fixture only**. Its client secret and user passwords are deliberately test-only and must never be copied into a deployment.

## Required LIVE environment

Set these values in the secret manager or deployment environment (never commit credentials):

| Variable | Meaning |
|---|---|
| SOC_AUTH_MODE=jwt | Require JWT authentication for LIVE |
| SOC_JWT_ISSUER | Exact issuer URI in the access-token iss claim |
| SOC_JWT_AUDIENCE | Expected audience in the access-token aud claim |
| SOC_JWT_JWKS_URL | Provider's HTTPS JWKS URI |
| SOC_JWT_ROLE_CLAIM=role | Claim containing the SOC role |
| SOC_JWT_TENANT_CLAIM=tenant_id | Claim containing the tenant identifier |

The verifier accepts RS256, ES256 and EdDSA OIDC signatures, validates issuer/audience/time claims, requires a subject and token ID, and binds the configured role and tenant claims to the request context. JWKS keys are cached for five minutes. HTTP JWKS is permitted only on loopback for local tests; a remote issuer must use HTTPS.

The role claim must map to one of the supported SOC roles: Admin, Analyst, Ingestor, or Read-Only. The tenant_id claim must match the tenant context. Do not grant the Admin role to service or analyst identities. Keep provider-side role and tenant attributes under administrator-only view/edit permissions.

## Keycloak reference setup

1. Create a dedicated confidential OIDC client for Chain2Wire LIVE.
2. Configure an audience mapper so the access token includes the exact SOC_JWT_AUDIENCE.
3. Map a managed user attribute (for example soc_role) to the role access-token claim.
4. Map a managed user attribute (for example tenant_id) to the tenant_id access-token claim.
5. Restrict both attributes to administrator-only view/edit permissions. Keep unmanaged attributes under the provider's admin-only policy.
6. Configure short-lived access tokens and a documented user disable/delete process.
7. Configure the LIVE service with the provider's production issuer and HTTPS JWKS URL. Keep client credentials and any service-account secrets in the external secret manager; Chain2Wire validates access tokens and does not need the user's password.

The test realm is configured for a five-minute access token and test-only direct grant to make CI lifecycle tests deterministic. Production authorization-code/PKCE or an approved service-to-service grant should be selected by the operator and the IdP security policy; do not copy the test grant or fixture secrets.

### Optional local Keycloak development profile

For a self-hosted, disposable local IdP, start the separate identity-dev Compose profile. It binds only to loopback and uses a dedicated PostgreSQL volume:

```bash
export KEYCLOAK_ADMIN='local-admin'
export KEYCLOAK_ADMIN_PASSWORD='[strong local-only password]'
export KEYCLOAK_DB_NAME='keycloak'
export KEYCLOAK_DB_USER='keycloak'
export KEYCLOAK_DB_PASSWORD='[strong local-only database password]'
docker compose -f compose.keycloak.dev.yaml --profile identity-dev up -d
```

The imported realm includes test-only credentials and a direct-grant client; it is a local integration fixture, not a production realm. Open the admin console at http://127.0.0.1:8081. The local OIDC issuer is http://127.0.0.1:8081/realms/chain2wire and its JWKS endpoint is http://127.0.0.1:8081/realms/chain2wire/protocol/openid-connect/certs. These loopback HTTP URLs are accepted for local tests only. Remote deployment must use HTTPS.

Stop the profile with `docker compose -f compose.keycloak.dev.yaml --profile identity-dev down`. Add `--volumes` only when intentionally deleting the local Keycloak database.

## Lifecycle and revocation semantics

- A role change affects newly issued tokens. Existing access tokens remain valid until expiry unless their JWT ID (jti) is explicitly revoked.
- Disabling/deleting a Keycloak user prevents new token issuance. It does not retroactively invalidate a self-contained JWT already issued by the provider.
- For immediate deprovisioning, an active Admin must revoke the affected token's jti through POST /v1/auth/revocations. Revocation persistence is backed by the LIVE repository in deployment; the Keycloak lifecycle harness uses an in-memory repository for the identity-provider contract and separate PostgreSQL tests cover durable revocation storage.
- Authenticated non-Admin callers are forbidden from revoking tokens (HTTP 403). Invalid/expired/untrusted tokens fail authentication (HTTP 401).
- During JWKS rotation, publish the new public key before issuing tokens with its kid; retain the old key until all old access tokens have expired or been revoked, then remove it. The integration test proves acceptance before rotation and rejection after old-key removal, subject to the verifier's JWKS cache TTL.

## Reproducible integration evidence

The Keycloak 26.3.3 lifecycle workflow is .github/workflows/keycloak-oidc-lifecycle.yml. It exercises token issuance/signature/issuer/audience, Analyst RBAC, tenant isolation, role change semantics, disable/delete, immediate jti revocation, Admin-only revocation, and JWKS key rotation.

- Workflow: [run #51537655257](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537655257)
- Metadata-only report artifact SHA-256: bd6799a56f7c88603cd02f37dcfe25a6fff674af3002666babe3b69a0c6d0a18
- This run launched the optional PostgreSQL-backed Keycloak identity-dev Compose profile and passed the complete lifecycle suite.
- Provider: Keycloak 26.3.3
- All lifecycle checks passed; the report explicitly records that role changes require a new token and that the revocation exercise uses an in-memory repository.

## Production deployment checklist

- [ ] Provision a production OIDC realm/tenant and dedicated LIVE client.
- [ ] Configure HTTPS issuer and JWKS endpoints with correct issuer/audience/role/tenant claims.
- [ ] Store all client credentials and service secrets in an external secret manager.
- [ ] Set managed SOC role/tenant attributes to administrator-only view/edit.
- [ ] Verify short token TTL, user deprovisioning, JWKS rotation overlap and operational alerting.
- [ ] Verify PostgreSQL-backed revocation in the actual target deployment.
- [ ] Run an independent IdP configuration/security review before production authorization.

The repository and CI can verify the integration contract without payment or a hosted identity subscription. Production IdP provisioning, secret custody and external review remain operator-side deployment gates.
