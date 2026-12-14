-- Persistent revocation state for LIVE JWTs. The raw jti is never stored.
CREATE TABLE IF NOT EXISTS live_token_revocations (
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    jti_sha256 CHAR(64) NOT NULL CHECK (jti_sha256 ~ '^[0-9a-f]{64}$'),
    revoked_by_sha256 CHAR(64) NOT NULL CHECK (revoked_by_sha256 ~ '^[0-9a-f]{64}$'),
    reason TEXT NOT NULL DEFAULT '' CHECK (length(reason) <= 256),
    revoked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (tenant_id, jti_sha256),
    CHECK (expires_at > revoked_at)
);

CREATE INDEX IF NOT EXISTS live_token_revocations_expiry_idx
    ON live_token_revocations (expires_at);
