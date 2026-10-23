#!/bin/sh
# Creates the warehouse schemas and the read-only role the app logs in with.
# Docker runs this once, when the database volume is first created; CI runs it by hand.
set -e
psql -v ON_ERROR_STOP=1 -v reader_password="${AGRI_PG_READER_PASSWORD:-dss_reader}" \
    --username "${POSTGRES_USER:-agri}" --dbname "${POSTGRES_DB:-agri}" <<'SQL'
-- raw: Parquet copied unchanged by ingestion/load_raw.py; staging: dbt views and seeds;
-- dw: dimensions and facts; marts: one view per app page.
create schema if not exists raw;
create schema if not exists staging;
create schema if not exists dw;
create schema if not exists marts;

do $$
begin
    if not exists (select from pg_roles where rolname = 'dss_reader') then
        create role dss_reader login;
    end if;
end
$$;
alter role dss_reader password :'reader_password';

-- Decision makers read the star schema and the marts only, never raw or staging data.
grant connect on database :"DBNAME" to dss_reader;
grant usage on schema dw, marts to dss_reader;
grant select on all tables in schema dw, marts to dss_reader;
alter default privileges in schema dw, marts grant select on tables to dss_reader;
SQL
