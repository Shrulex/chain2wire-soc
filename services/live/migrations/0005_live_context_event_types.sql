-- Add typed network and supply-chain context to the LIVE event ledger.
-- Existing migrations are immutable; this is a forward-only constraint update.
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
            'build_scenario'
        )
    );
