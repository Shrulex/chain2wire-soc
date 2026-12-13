-- LIVE-only schema. The DEMO service has a separate SQLite store and never connects here.
CREATE TABLE IF NOT EXISTS live_schema_migrations (
    version TEXT PRIMARY KEY,
    checksum_sha256 CHAR(64),
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE live_schema_migrations
    ADD COLUMN IF NOT EXISTS checksum_sha256 CHAR(64);

CREATE TABLE IF NOT EXISTS live_events (
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    event_id TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type IN ('security_telemetry', 'code_alert', 'flow_alert')),
    scenario_id TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    payload JSONB NOT NULL,
    raw_bucket TEXT NOT NULL,
    raw_object_key TEXT NOT NULL,
    raw_sha256 CHAR(64) NOT NULL CHECK (raw_sha256 ~ '^[0-9a-f]{64}$'),
    raw_size_bytes BIGINT NOT NULL CHECK (raw_size_bytes > 0),
    processing_status TEXT NOT NULL DEFAULT 'PROCESSED'
        CHECK (processing_status IN ('PROCESSED', 'QUARANTINED')),
    PRIMARY KEY (tenant_id, event_id)
);

CREATE INDEX IF NOT EXISTS live_events_received_at_idx ON live_events (received_at DESC);
CREATE INDEX IF NOT EXISTS live_events_scenario_idx ON live_events (scenario_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS live_events_type_idx ON live_events (event_type, occurred_at DESC);
CREATE INDEX IF NOT EXISTS live_events_provenance_gin_idx ON live_events USING GIN (payload jsonb_path_ops);

CREATE TABLE IF NOT EXISTS live_alerts (
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    alert_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    alert_type TEXT NOT NULL CHECK (alert_type IN ('code_alert', 'flow_alert')),
    scenario_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    raw_bucket TEXT NOT NULL,
    raw_object_key TEXT NOT NULL,
    raw_sha256 CHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, alert_id),
    UNIQUE (tenant_id, event_id),
    FOREIGN KEY (tenant_id, event_id) REFERENCES live_events (tenant_id, event_id)
);

CREATE INDEX IF NOT EXISTS live_alerts_type_idx ON live_alerts (alert_type, created_at DESC);
CREATE INDEX IF NOT EXISTS live_alerts_payload_gin_idx ON live_alerts USING GIN (payload jsonb_path_ops);

CREATE TABLE IF NOT EXISTS live_incidents (
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    incident_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'NEEDS_HUMAN'
        CHECK (status IN ('NEEDS_HUMAN', 'ESCALATE_BLOCK', 'DISMISS_FP')),
    title TEXT NOT NULL,
    rationale TEXT NOT NULL,
    confidence NUMERIC(4,3) NOT NULL DEFAULT 0.500 CHECK (confidence >= 0 AND confidence <= 1),
    matched_keys JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, incident_id)
);

CREATE INDEX IF NOT EXISTS live_incidents_status_idx ON live_incidents (status, created_at DESC);

CREATE TABLE IF NOT EXISTS live_incident_evidence (
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    incident_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    evidence_role TEXT NOT NULL CHECK (evidence_role IN ('code_alert', 'flow_alert', 'telemetry_context')),
    matched_keys JSONB NOT NULL DEFAULT '[]'::jsonb,
    linked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, incident_id, event_id),
    FOREIGN KEY (tenant_id, incident_id) REFERENCES live_incidents (tenant_id, incident_id),
    FOREIGN KEY (tenant_id, event_id) REFERENCES live_events (tenant_id, event_id)
);

CREATE TABLE IF NOT EXISTS live_audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    action TEXT NOT NULL,
    actor_scope TEXT NOT NULL,
    actor_fingerprint CHAR(64),
    event_id TEXT,
    payload_sha256 CHAR(64),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    previous_hash CHAR(64),
    entry_hash CHAR(64) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS live_audit_log_created_idx ON live_audit_log (created_at DESC);
CREATE INDEX IF NOT EXISTS live_audit_log_event_idx ON live_audit_log (event_id) WHERE event_id IS NOT NULL;

CREATE OR REPLACE FUNCTION live_audit_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'LIVE audit log is append-only';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS live_audit_no_update ON live_audit_log;
CREATE TRIGGER live_audit_no_update
BEFORE UPDATE OR DELETE ON live_audit_log
FOR EACH ROW EXECUTE FUNCTION live_audit_immutable();

CREATE TABLE IF NOT EXISTS live_rate_limits (
    scope_fingerprint CHAR(64) NOT NULL,
    window_start BIGINT NOT NULL,
    request_count INTEGER NOT NULL CHECK (request_count >= 1),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (scope_fingerprint, window_start)
);

CREATE TABLE IF NOT EXISTS live_worker_heartbeats (
    worker_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT 'LIVE' CHECK (tenant_id = 'LIVE'),
    last_seen TIMESTAMPTZ NOT NULL DEFAULT now(),
    processed_count BIGINT NOT NULL DEFAULT 0,
    quarantined_count BIGINT NOT NULL DEFAULT 0,
    last_event_id TEXT,
    last_error_class TEXT
);

INSERT INTO live_schema_migrations(version)
VALUES ('0001_live_durable_ingestion')
ON CONFLICT (version) DO NOTHING;
