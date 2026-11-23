BEGIN;
CREATE TABLE IF NOT EXISTS sitrep.activity_history (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 created_at timestamptz NOT NULL DEFAULT now(),
 action text NOT NULL,
 dashboard_name text NOT NULL,
 report_name text,
 details jsonb NOT NULL DEFAULT '{}'::jsonb
);
ALTER TABLE sitrep.activity_history ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON sitrep.activity_history FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON sitrep.activity_history TO sitrep_app;
GRANT USAGE, SELECT ON SEQUENCE sitrep.activity_history_id_seq TO sitrep_app;
GRANT DELETE ON sitrep.reports, sitrep.dashboards TO sitrep_app;
DROP POLICY IF EXISTS sitrep_history_read ON sitrep.activity_history;
CREATE POLICY sitrep_history_read ON sitrep.activity_history FOR SELECT TO sitrep_app USING (true);
DROP POLICY IF EXISTS sitrep_history_insert ON sitrep.activity_history;
CREATE POLICY sitrep_history_insert ON sitrep.activity_history FOR INSERT TO sitrep_app WITH CHECK (true);
COMMIT;
