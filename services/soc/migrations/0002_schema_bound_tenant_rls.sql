-- Harden the shared SOC engine's row-level security by binding policies to
-- the mode and schema selected by the migration runner. The tenant and schema
-- are rendered from a closed DEMO/LIVE value set before this checksum-pinned
-- migration is applied. A client-controlled app.soc_tenant GUC is not trusted.

DO $$
DECLARE
    tenant_value TEXT := '__SOC_TENANT__';
    schema_value TEXT := '__SOC_SCHEMA__';
    table_name TEXT;
    existing_policy TEXT;
BEGIN
    IF tenant_value NOT IN ('DEMO', 'LIVE') THEN
        RAISE EXCEPTION 'unsupported SOC tenant for RLS migration';
    END IF;
    IF schema_value NOT IN ('demo', 'live') OR upper(schema_value) <> tenant_value THEN
        RAISE EXCEPTION 'SOC schema must match the fixed runtime tenant';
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
        -- Remove every older permissive policy, not just the previous policy
        -- name. PostgreSQL OR-combines permissive policies, so leaving a
        -- legacy GUC-based policy would let it widen visibility.
        FOR existing_policy IN
            SELECT policyname
            FROM pg_policies
            WHERE schemaname = schema_value
              AND tablename = table_name
        LOOP
            EXECUTE format(
                'DROP POLICY %I ON %I.%I',
                existing_policy, schema_value, table_name
            );
        END LOOP;

        EXECUTE format(
            'ALTER TABLE %I.%I ENABLE ROW LEVEL SECURITY',
            schema_value, table_name
        );
        EXECUTE format(
            'ALTER TABLE %I.%I FORCE ROW LEVEL SECURITY',
            schema_value, table_name
        );
        EXECUTE format(
            'CREATE POLICY soc_tenant_isolation ON %I.%I USING (tenant_id = %L) WITH CHECK (tenant_id = %L)',
            schema_value, table_name, tenant_value, tenant_value
        );
    END LOOP;
END $$;
