begin;
do $$ begin
  if not exists (select from pg_roles where rolname = 'sitrep_app') then
    create role sitrep_app nologin;
  end if;
end $$;

create schema if not exists sitrep;
create table if not exists sitrep.dashboards (
    id uuid primary key,
    name text not null check (btrim(name) <> '')
);
create unique index if not exists sitrep_dashboard_name_unique
    on sitrep.dashboards (lower(name));

create table if not exists sitrep.reports (
    id uuid primary key,
    dashboard_id uuid not null references sitrep.dashboards(id),
    name text not null check (btrim(name) <> ''),
    book jsonb not null,
    meta jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now()
);
create unique index if not exists sitrep_report_name_unique
    on sitrep.reports (dashboard_id, lower(name));

revoke all on schema sitrep from public, anon, authenticated;
revoke all on all tables in schema sitrep from public, anon, authenticated;
grant usage on schema sitrep to sitrep_app;
grant select, insert, update, delete on sitrep.dashboards to sitrep_app;
grant select, insert, update, delete on sitrep.reports to sitrep_app;
alter table sitrep.dashboards enable row level security;
alter table sitrep.reports enable row level security;
drop policy if exists sitrep_app_access on sitrep.dashboards;
create policy sitrep_app_access on sitrep.dashboards for all to sitrep_app using (true) with check (true);
drop policy if exists sitrep_app_access on sitrep.reports;
create policy sitrep_app_access on sitrep.reports for all to sitrep_app using (true) with check (true);
commit;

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
