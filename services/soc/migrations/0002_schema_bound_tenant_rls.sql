-- Harden the shared SOC engine's row-level security by binding policies to
-- the mode selected by the migration runner. The tenant is rendered as DEMO or
-- LIVE before this checksum-pinned migration is applied. A client-controlled
-- app.soc_tenant GUC is intentionally not used as the isolation authority.

DO $$
DECLARE
    tenant_value TEXT := '__SOC_TENANT__';
    schema_value TEXT := '__SOC_SCHEMA__';
    table_name TEXT;
BEGIN
    IF tenant_value NOT IN ('DEMO', 'LIVE') THEN
        RAISE EXCEPTION 'unsupported SOC tenant for RLS migration';
    END IF;

    FOREACH table_name IN ARRAY ARRAY[
        'soc_records',
        'soc_incidents',
        'soc_decisions',
        'soc_audit_log',
        'soc_demo_runs',
        'soc_demo_run_events',
        'soc_demo_state'
    ] LOOP
        EXECUTE format(
            'ALTER TABLE %I.%I ENABLE ROW LEVEL SECURITY',
            schema_value, table_name
        );
        EXECUTE format(
            'ALTER TABLE %I.%I FORCE ROW LEVEL SECURITY',
            schema_value, table_name
        );
        EXECUTE format(
            'DROP POLICY IF EXISTS soc_tenant_isolation ON %I.%I',
            schema_value, table_name
        );
        EXECUTE format(
            'CREATE POLICY soc_tenant_isolation ON %I.%I USING (tenant_id = %L) WITH CHECK (tenant_id = %L)',
            schema_value, table_name, tenant_value, tenant_value
        );
    END LOOP;
END $$;
