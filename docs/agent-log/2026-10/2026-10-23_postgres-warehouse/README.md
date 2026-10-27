# 2026-10-23: move the warehouse from DuckDB to PostgreSQL

- **Requested by:** Thành (Tearsofroses)
- **Branch / PR:** claude/project-thread-nlbmwe / not opened yet

## What was asked

The lecturer's feedback on the report was "giải pháp với DuckDB cần xem lại"; asked for details, she replied that DuckDB is SQLite-like, not a full-featured warehouse management system, and that the choice must be compared with other solutions. Six platforms were compared (DuckDB, PostgreSQL, SQL Server, ClickHouse, BigQuery, Snowflake) and the group chose PostgreSQL 16.

## What was done

- `docker-compose.yml` + `.env.example`: PostgreSQL 16 container; `src/warehouse/init/` creates schemas `raw`, `staging`, `dw`, `marts` and the read-only role `dss_reader` (reads `dw` and `marts` only).
- `src/ingestion/load_raw.py`: the explicit Load step, Parquet → `raw.<source>__<file>`; test in `src/tests/test_load_raw.py`.
- dbt: `dbt-postgres` profile from `AGRI_PG_*` variables, folder schemas via `macros/generate_schema_name.sql`, `dim_date` rewritten for PostgreSQL (`generate_series`, `extract`, `to_char`).
- `src/app/db.py`: SQLAlchemy engine as `dss_reader`, search path `marts, dw`, read-only transactions; `query()` now takes `:name` parameters as a dict.
- CI: PostgreSQL service, init script, `dbt build`, and a check that the app role can read `dw` but not `staging`.
- Report: new 3.3.2 "Choice of warehouse platform" with Table 3.7; DuckDB text replaced in 3.0, 3.1, 3.2, abstract, 4.7 TODO and the architecture figure; four `@online` entries in `ref.bib`.
- Docs: README, `src/README.md`, `src/data/README.md` (pg_dump / pg_restore for the demo), CLAUDE.md, WORKFLOW.md, .gitignore.

Checked locally against PostgreSQL 16: `dbt build` 13/13 pass (twice, grants survive rebuilds), loader round trip, app query as `dss_reader`, dump/restore, `pytest` 8 passed, `ruff check` clean, report builds (51 pp, no undefined references). `docker compose` itself was not run (no Docker daemon in the session); its config validates.

## Open items / to check by a human

- Run `docker compose up -d` once on a laptop and follow the README quick start.
- `\TBC` in 3.3.2: check Microsoft's SQL Server Express/Developer terms before submission.
- The shortened Ch1–3 draft (`agri-project/report-drafts/tighten-ch1-3/`) still says DuckDB; re-apply these edits if that patch is merged.
- In-class slides (due Tue Nov 3) should show PostgreSQL in the architecture and mention the platform comparison.
