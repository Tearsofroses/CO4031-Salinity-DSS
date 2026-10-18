# data/ (gitignored)

- `raw/`: Parquet written by `ingestion/` (one folder per source).
- `agri.duckdb`: built by `cd ../warehouse && dbt build --profiles-dir .`.

Prebuilt `agri.duckdb` for the demo: Drive link \TBC. The demo always runs from it, never from live APIs.
