-- Authenticated, tenant-pinned and transactional LIVE TTA quarantine.

-- Persist distribution-only drift observations in the LIVE event ledger. These
-- are context records, never alerts or incident verdicts.
ALTER TABLE live_events
    DROP CONSTRAINT IF EXISTS live_events_event_type_check;

ALTER TABLE live_events
    ADD CONSTRAINT live_events_event_type_check
    CHECK (
        event_type IN (
            'security_telemetry',
            'code_alert',
            'flow_alert',
            'zeek_connection',
            'pull_request',
            'build_scenario',
            'flow_drift_observation'
        )
    );
CREATE TABLE IF NOT EXISTS live_tta_model_state (
    tenant_id TEXT PRIMARY KEY CHECK (tenant_id = 'LIVE'),
    model_id TEXT NOT NULL,
    model_version BIGINT NOT NULL DEFAULT 0 CHECK (model_version >= 0),
    initial_mean JSONB NOT NULL,
    initial_variance JSONB NOT NULL,
    feature_names JSONB NOT NULL CHECK (jsonb_typeof(feature_names) = 'array'),
    current_mean JSONB NOT NULL,
    current_variance JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS live_tta_candidates (
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    candidate_id CHAR(64) NOT NULL,
    source_event_id TEXT NOT NULL,
    drift_event_id TEXT NOT NULL,
    features JSONB NOT NULL,
    anomaly_score DOUBLE PRECISION NOT NULL CHECK (anomaly_score >= 0 AND anomaly_score <= 1),
    status TEXT NOT NULL CHECK (status IN ('pending','approved','rejected','rolled_back')),
    model_version_at_stage BIGINT NOT NULL CHECK (model_version_at_stage >= 0),
    reviewed_model_version BIGINT,
    reviewer_subject TEXT,
    reviewer_role TEXT,
    review_reason TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at TIMESTAMPTZ,
    PRIMARY KEY (tenant_id, candidate_id),
    UNIQUE (tenant_id, source_event_id),
    CONSTRAINT live_tta_candidates_source_event_fk
        FOREIGN KEY (tenant_id, source_event_id)
        REFERENCES live_events (tenant_id, event_id),
    CONSTRAINT live_tta_candidates_drift_event_fk
        FOREIGN KEY (tenant_id, drift_event_id)
        REFERENCES live_events (tenant_id, event_id),
    CONSTRAINT live_tta_candidates_distinct_events
        CHECK (source_event_id <> drift_event_id)
);
CREATE INDEX IF NOT EXISTS live_tta_candidates_status_idx
    ON live_tta_candidates (tenant_id, status, created_at);

CREATE TABLE IF NOT EXISTS live_tta_audit (
    sequence BIGSERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    candidate_id CHAR(64) NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('staged','approved','rejected','rollback')),
    actor_subject TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    model_version BIGINT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    previous_hash CHAR(64),
    entry_hash CHAR(64) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS live_tta_audit_tenant_sequence_idx
    ON live_tta_audit (tenant_id, sequence);

CREATE OR REPLACE FUNCTION live_tta_audit_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'LIVE TTA audit is append-only';
END;
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS live_tta_audit_no_update ON live_tta_audit;
CREATE TRIGGER live_tta_audit_no_update
BEFORE UPDATE OR DELETE ON live_tta_audit
FOR EACH ROW EXECUTE FUNCTION live_tta_audit_immutable();

INSERT INTO live_schema_migrations(version)
VALUES ('0007_live_tta_quarantine')
ON CONFLICT (version) DO NOTHING;