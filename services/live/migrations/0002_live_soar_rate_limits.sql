-- Durable SOAR rate controls. Rows are append-only until the hourly
-- cleanup window expires; no response execution state is stored in this table.
CREATE TABLE IF NOT EXISTS live_soar_rate_limits (
    rate_id BIGSERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    playbook_id TEXT NOT NULL,
    operation TEXT NOT NULL CHECK (operation IN ('plan', 'execute')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_live_soar_rate_limits_window
    ON live_soar_rate_limits (tenant_id, playbook_id, operation, created_at);
