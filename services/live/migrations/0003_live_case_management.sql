-- Case management and semantic alert deduplication for LIVE.
ALTER TABLE live_alerts
    ADD COLUMN IF NOT EXISTS dedup_key CHAR(64);

CREATE UNIQUE INDEX IF NOT EXISTS idx_live_alerts_dedup
    ON live_alerts (tenant_id, dedup_key)
    WHERE dedup_key IS NOT NULL;

ALTER TABLE live_incidents
    ADD COLUMN IF NOT EXISTS severity TEXT NOT NULL DEFAULT 'medium',
    ADD COLUMN IF NOT EXISTS severity_score DOUBLE PRECISION NOT NULL DEFAULT 0.5,
    ADD COLUMN IF NOT EXISTS case_status TEXT NOT NULL DEFAULT 'NEW',
    ADD COLUMN IF NOT EXISTS assigned_to TEXT,
    ADD COLUMN IF NOT EXISTS assigned_by TEXT,
    ADD COLUMN IF NOT EXISTS sla_due_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS acknowledged_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS resolved_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS last_operator_update_at TIMESTAMPTZ;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'live_incidents_severity_check'
          AND conrelid = 'live_incidents'::regclass
    ) THEN
        ALTER TABLE live_incidents
            ADD CONSTRAINT live_incidents_severity_check
            CHECK (severity IN ('critical', 'high', 'medium', 'low', 'informational'));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'live_incidents_case_status_check'
          AND conrelid = 'live_incidents'::regclass
    ) THEN
        ALTER TABLE live_incidents
            ADD CONSTRAINT live_incidents_case_status_check
            CHECK (case_status IN ('NEW', 'ACKNOWLEDGED', 'INVESTIGATING', 'ESCALATED', 'RESOLVED', 'CLOSED'));
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_live_incidents_case_queue
    ON live_incidents (tenant_id, case_status, severity, sla_due_at);
CREATE INDEX IF NOT EXISTS idx_live_incidents_assignee
    ON live_incidents (tenant_id, assigned_to, updated_at DESC);
