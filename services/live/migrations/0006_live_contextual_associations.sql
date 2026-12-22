-- Persist analyst-only network context associations with the LIVE incident.
ALTER TABLE live_incidents
    ADD COLUMN IF NOT EXISTS contextual_associations JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE live_incidents
    DROP CONSTRAINT IF EXISTS live_incidents_contextual_associations_array_check;

ALTER TABLE live_incidents
    ADD CONSTRAINT live_incidents_contextual_associations_array_check
    CHECK (jsonb_typeof(contextual_associations) = 'array');
