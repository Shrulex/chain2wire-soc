-- Unified, mode-scoped SOC engine tables. The same SQL is applied into
-- separate DEMO and LIVE schemas. RLS requires the request transaction to set
-- app.soc_tenant; runtime roles must not own these tables or have BYPASSRLS.
CREATE TABLE IF NOT EXISTS soc_schema_migrations (
    version TEXT PRIMARY KEY,
    checksum_sha256 CHAR(64) NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS soc_records (
    tenant_id TEXT NOT NULL CHECK (tenant_id IN ('DEMO', 'LIVE')),
    record_id TEXT NOT NULL,
    record_type TEXT NOT NULL CHECK (record_type IN (
        'pull_request', 'build_scenario', 'zeek_connection', 'code_alert',
        'code_static_candidate', 'flow_alert', 'flow_drift_observation',
        'security_telemetry', 'sigma_rule_match', 'sandbox_verdict'
    )),
    scenario_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    payload_sha256 CHAR(64) NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, record_id)
);
CREATE INDEX IF NOT EXISTS soc_records_scenario_idx ON soc_records (tenant_id, scenario_id, created_at DESC);
CREATE INDEX IF NOT EXISTS soc_records_type_idx ON soc_records (tenant_id, record_type, created_at DESC);
CREATE INDEX IF NOT EXISTS soc_records_payload_gin_idx ON soc_records USING GIN (payload jsonb_path_ops);

CREATE TABLE IF NOT EXISTS soc_incidents (
    tenant_id TEXT NOT NULL CHECK (tenant_id IN ('DEMO', 'LIVE')),
    incident_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, incident_id)
);
CREATE INDEX IF NOT EXISTS soc_incidents_created_idx ON soc_incidents (tenant_id, created_at DESC);

CREATE TABLE IF NOT EXISTS soc_decisions (
    tenant_id TEXT NOT NULL CHECK (tenant_id IN ('DEMO', 'LIVE')),
    incident_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, incident_id),
    FOREIGN KEY (tenant_id, incident_id) REFERENCES soc_incidents(tenant_id, incident_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS soc_audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL CHECK (tenant_id IN ('DEMO', 'LIVE')),
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    record_id TEXT,
    payload_sha256 CHAR(64),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    previous_hash CHAR(64),
    entry_hash CHAR(64) NOT NULL CHECK (entry_hash ~ '^[0-9a-f]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS soc_audit_tenant_created_idx ON soc_audit_log (tenant_id, created_at DESC);

CREATE TABLE IF NOT EXISTS soc_demo_runs (
    tenant_id TEXT NOT NULL DEFAULT 'DEMO' CHECK (tenant_id = 'DEMO'),
    run_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    scenario TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', 'RESET')),
    result JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, run_id)
);
CREATE INDEX IF NOT EXISTS soc_demo_runs_created_idx ON soc_demo_runs (created_at DESC);

CREATE TABLE IF NOT EXISTS soc_demo_run_events (
    tenant_id TEXT NOT NULL DEFAULT 'DEMO' CHECK (tenant_id = 'DEMO'),
    run_id TEXT NOT NULL,
    sequence BIGINT GENERATED ALWAYS AS IDENTITY,
    stage TEXT NOT NULL,
    status TEXT NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, run_id, sequence),
    FOREIGN KEY (tenant_id, run_id) REFERENCES soc_demo_runs(tenant_id, run_id) ON DELETE CASCADE
);

DO $$
DECLARE
    table_name TEXT;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'soc_records', 'soc_incidents', 'soc_decisions',
        'soc_audit_log', 'soc_demo_runs', 'soc_demo_run_events'
    ] LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', table_name);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', table_name);
        IF NOT EXISTS (
            SELECT 1 FROM pg_policies
            WHERE schemaname = current_schema()
              AND tablename = table_name
              AND policyname = 'soc_tenant_isolation'
        ) THEN
            EXECUTE format(
                'CREATE POLICY soc_tenant_isolation ON %I USING (tenant_id = current_setting(''app.soc_tenant'', true)) WITH CHECK (tenant_id = current_setting(''app.soc_tenant'', true))',
                table_name
            );
        END IF;
    END LOOP;
END $$;

CREATE OR REPLACE FUNCTION soc_audit_append_only()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'SOC audit log is append-only';
END;
$$;
DROP TRIGGER IF EXISTS soc_audit_no_update ON soc_audit_log;
CREATE TRIGGER soc_audit_no_update
    BEFORE UPDATE OR DELETE ON soc_audit_log
    FOR EACH ROW EXECUTE FUNCTION soc_audit_append_only();

CREATE TABLE IF NOT EXISTS soc_demo_state (
    tenant_id TEXT PRIMARY KEY DEFAULT 'DEMO' CHECK (tenant_id = 'DEMO'),
    epoch BIGINT NOT NULL DEFAULT 1 CHECK (epoch >= 1),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
INSERT INTO soc_demo_state(tenant_id, epoch)
VALUES ('DEMO', 1)
ON CONFLICT (tenant_id) DO NOTHING;
ALTER TABLE soc_demo_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE soc_demo_state FORCE ROW LEVEL SECURITY;
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname=current_schema() AND tablename='soc_demo_state'
          AND policyname='soc_tenant_isolation'
    ) THEN
        CREATE POLICY soc_tenant_isolation ON soc_demo_state
        USING (tenant_id = current_setting('app.soc_tenant', true))
        WITH CHECK (tenant_id = current_setting('app.soc_tenant', true));
    END IF;
END $$;
