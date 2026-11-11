#!/bin/sh
# Decision store: the dss schema keeps what decision makers enter and choose in the app
# (AHP judgements and weights, saved plans), with the time and the person, so every plan can be
# traced back to the priorities that produced it.
#
# Docker runs this once, when the database volume is first created. On an existing volume, run
# it by hand (it is safe to run again):
#   docker compose exec -T warehouse sh /docker-entrypoint-initdb.d/02-decision-store.sh
#
# dbt never writes here (a dbt build would drop saved decisions). The app writes with the
# dss_writer role, which can insert into dss only and read dw and marts like dss_reader.
set -e
psql -v ON_ERROR_STOP=1 -v writer_password="${AGRI_PG_WRITER_PASSWORD:-dss_writer}" \
    --username "${POSTGRES_USER:-agri}" --dbname "${POSTGRES_DB:-agri}" <<'SQL'
create schema if not exists dss;

-- One AHP session: one person's (or the group's combined) pairwise judgements at one time.
-- purpose 'plan' = AHP-P, the decision makers' priorities for the seasonal plan (AHP page);
-- purpose 'solution' = AHP-S, the project team's choice of solution (report Section 3.0).
create table if not exists dss.ahp_session (
    session_id        serial primary key,
    purpose           text not null check (purpose in ('plan', 'solution')),
    decision_maker    text not null,
    created_at        timestamptz not null default now(),
    lambda_max        double precision not null,
    consistency_ratio double precision not null,
    accepted          boolean not null,           -- CR <= 0.10
    combined_from     integer[],                  -- sessions merged by geometric mean, if any
    note              text
);

-- Grain: session x ordered pair of criteria (upper triangle only; a_ji = 1 / a_ij).
create table if not exists dss.ahp_judgement (
    session_id  integer not null references dss.ahp_session on delete cascade,
    criterion_a text not null,
    criterion_b text not null,
    value       double precision not null check (value > 0),
    primary key (session_id, criterion_a, criterion_b)
);

-- Grain: session x criterion.
create table if not exists dss.ahp_weight (
    session_id integer not null references dss.ahp_session on delete cascade,
    criterion  text not null,
    weight     double precision not null check (weight between 0 and 1),
    rank       integer not null,
    primary key (session_id, criterion)
);

-- One saved plan: how it was solved and with which AHP-P session (if weighted).
create table if not exists dss.plan_run (
    run_id             serial primary key,
    created_at         timestamptz not null default now(),
    saved_by           text not null,
    objective          text not null check (objective in ('expected', 'severe', 'weighted')),
    ahp_session_id     integer references dss.ahp_session,
    rice_floor_t       double precision not null,
    expected_profit_bn double precision not null,
    severe_profit_bn   double precision not null,
    rice_t             double precision not null,
    fresh_water_mm3    double precision not null,
    zones              jsonb not null,            -- the zone inputs (what-if values) used
    note               text,
    check (objective <> 'weighted' or ahp_session_id is not null)
);

-- Grain: plan run x zone x land use.
create table if not exists dss.plan_allocation (
    run_id   integer not null references dss.plan_run on delete cascade,
    zone     text not null,
    land_use text not null,
    ha       double precision not null check (ha >= 0),
    primary key (run_id, zone, land_use)
);

do $$
begin
    if not exists (select from pg_roles where rolname = 'dss_writer') then
        create role dss_writer login;
    end if;
end
$$;
alter role dss_writer password :'writer_password';

grant connect on database :"DBNAME" to dss_writer;
grant usage on schema dw, marts, dss to dss_writer;
grant select on all tables in schema dw, marts to dss_writer;
alter default privileges in schema dw, marts grant select on tables to dss_writer;
-- Insert and read only: saved decisions are a history, never edited or deleted from the app.
grant select, insert on all tables in schema dss to dss_writer;
grant usage on all sequences in schema dss to dss_writer;

-- The read-only role may read saved decisions too (OLAP over past sessions and plans).
do $$
begin
    if exists (select from pg_roles where rolname = 'dss_reader') then
        grant usage on schema dss to dss_reader;
        grant select on all tables in schema dss to dss_reader;
    end if;
end
$$;
SQL
