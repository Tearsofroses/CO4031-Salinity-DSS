# data/ (gitignored)

- `raw/`: Parquet written by `ingestion/` (one folder per source), copied into the warehouse by `python -m ingestion.load_raw`.
- `agri.dump`: a dump of the built warehouse, for the demo and for teammates who do not want to download everything.

```bash
# make the dump (after dbt build)
docker compose exec -T warehouse pg_dump -U agri -Fc agri > src/data/agri.dump
# restore it into a fresh container
docker compose exec -T warehouse pg_restore -U agri -d agri --clean --if-exists < src/data/agri.dump
```

Prebuilt `agri.dump` for the demo: Drive link \TBC. The demo always runs from it, never from live APIs.
