# Application source

```
ingestion/  →  data/raw/*.parquet  →  warehouse/ (dbt + DuckDB)  →  data/agri.duckdb  →  models/ + app/
```

| Folder | What | Owner |
|---|---|---|
| `ingestion/` | Downloaders: `nso.py` (NSO PX-Web crop tables), `open_meteo.py` (daily weather), `prices.py`; `quality/` data checks | Member 2 |
| `warehouse/` | dbt-core project on DuckDB: `seeds/`, `models/staging`, `dims`, `facts`, `marts`, `tests/` | Member 3 |
| `models/` | `lp_allocation.py` (PuLP, what-if, goal seek), `monte_carlo.py`, `ahp.py`. Pure Python, no Streamlit. | Members 4, 2, 1 |
| `app/` | Streamlit: `Home.py`, `pages/`, `db.py` (the only place that opens the DuckDB file) | Member 3 + page owners |
| `notebooks/` | Prototypes; clear outputs before committing | all |
| `tests/` | pytest for `models/` and `ingestion/` | Member 4 leads |
| `data/` | Gitignored. `raw/`, `agri.duckdb` | — |

## Setup

```bash
cd src
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Run

```bash
python -m ingestion.nso                           # etc.: writes data/raw/*.parquet (needs internet)
cd warehouse && dbt build --profiles-dir . && cd ..   # seeds + models + tests -> data/agri.duckdb
streamlit run app/Home.py
pytest -q && ruff check .
```

The DuckDB path defaults to `src/data/agri.duckdb`; override it with the `AGRI_DUCKDB` environment variable. The app opens it read-only.
