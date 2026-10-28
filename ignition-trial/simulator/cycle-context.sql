-- Executed through CloudDB as the existing table owner, ignition_writer.
-- Supabase's migration runner could not SET ROLE to this writer.
ALTER TABLE ac12.sim_cycle_log
  ADD COLUMN row_id text GENERATED ALWAYS AS
    ("RunId" || chr(58) || "Counter"::text) STORED,
  ADD COLUMN ingested_at timestamptz DEFAULT clock_timestamp();
-- Existing rows receive the ALTER time: exclude them from latency calculations.
