# Application source

```
ingestion/  →  data/raw/*.parquet  →  load_raw.py  →  PostgreSQL raw.*  →  warehouse/ (dbt)  →  dw.*, marts.*  →  models/ + app/
```

| Folder | What | Owner |
|---|---|---|
| `ingestion/` | `datasets_zip.py` (the group's dataset bundle: NSO, NASA POWER, WFP); downloaders `nso.py`, `open_meteo.py`, `prices.py` (stubs); `load_raw.py` (Parquet → `raw` schema); `quality/` data checks | Member 2 |
| `warehouse/` | dbt-core project on PostgreSQL 16: `seeds/`, `models/staging`, `dims`, `facts`, `marts`, `tests/`; `init/` creates the schemas and the read-only role | Member 3 |
| `models/` | `zone_plan.py` (per-zone LP, goal seek, Monte Carlo of the worked case), `lp_allocation.py`, `monte_carlo.py`, `ahp.py`, `worked_case.py`. Pure Python, no Streamlit. | Members 4, 2, 1 |
| `app/` | Streamlit: `Home.py`, `pages/`, `db.py` (the only place that connects to the warehouse) | Member 3 + page owners |
| `notebooks/` | Prototypes; clear outputs before committing | all |
| `tests/` | pytest for `models/` and `ingestion/` | Member 4 leads |
| `data/` | Gitignored. `raw/`, `agri.dump` | — |

## Setup

```bash
cd src
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Run

```bash
docker compose up -d                              # from the repo root: PostgreSQL 16 on localhost:5432
python -m ingestion.datasets_zip path/to/co4031-datasets.zip   # the group's real downloads -> data/raw/*.parquet
python -m ingestion.load_raw                      # copies data/raw/*.parquet into raw.* tables
cd warehouse && dbt build --profiles-dir . && cd ..   # seeds + models + tests -> staging, dw, marts
streamlit run app/Home.py
pytest -q && ruff check .
```

Connection settings are the `AGRI_PG_*` variables in `.env.example` (repo root); the defaults match the Docker container. dbt and the loader write as the owner account; the app reads as `dss_reader`, which can only `SELECT` from `dw` and `marts`. Pages write unqualified table names (`dim_land_use`); the app's search path is `marts, dw`.
