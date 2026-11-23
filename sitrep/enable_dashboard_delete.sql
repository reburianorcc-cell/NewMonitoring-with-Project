-- Run once in Supabase SQL Editor if your connection uses sitrep_app.
-- Existing sitrep_app_access policies already allow DELETE.
GRANT DELETE ON sitrep.reports, sitrep.dashboards TO sitrep_app;
