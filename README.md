# Salinity-aware crop planning DSS (CO4031, HCMUT, semester 261)

Group project for **CO4031 Data Warehouses and Decision Support Systems** (lecturer: Assoc. Prof. Dr. Võ Thị Ngọc Châu).

Before each season, the Department of Agriculture and Environment of Cần Thơ City (merged with Sóc Trăng and Hậu Giang in 2025) decides how many hectares go to each land use (2-rice, 3-rice, rice–shrimp, shrimp, vegetables, fruit) in each zone. The application gives it a data warehouse of crop, weather and price history plus four decision tools: **OLAP Explorer**, **Crop Plan Optimizer** (LP + what-if + goal seek), **Risk Simulator** (Monte Carlo) and **AHP Priorities**.

## Repository layout

| Folder | What |
|---|---|
| `report/final/` | Final report (LaTeX, XeLaTeX + biber) |
| `report/slides-inclass/` | In-class presentation (Beamer), due one week before our talk |
| `report/slides-final/` | Final presentation (Beamer), same structure as the report |
| `src/` | Application: `ingestion/` → `warehouse/` (dbt + PostgreSQL) → `models/` (LP, Monte Carlo, AHP) → `app/` (Streamlit) |
| `docs/` | `WORKFLOW.md` (how we work), meeting notes, reference material, agent logs |
| `video/` | Demo video storyline and scripts (the video itself is on Drive) |

## Quick start

```bash
# Report (needs TeX Live or MiKTeX with XeLaTeX, latexmk and biber)
cd report/final && latexmk main.tex          # -> report/final/main.pdf
cd report/slides-inclass && latexmk main.tex

# Warehouse: PostgreSQL 16 in Docker (copy .env.example to .env to change settings)
docker compose up -d
# Database created before the decision store existed? Add the dss schema and dss_writer once:
#   docker compose exec -T warehouse sh /docker-entrypoint-initdb.d/02-decision-store.sh

# Application (Python 3.11+)
cd src
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m ingestion.load_raw                         # data/raw/*.parquet -> raw.* tables
cd warehouse && dbt build --profiles-dir . && cd ..  # staging, star schema, marts, tests
python -m app.record_solution_ahp                    # once: store AHP-S in the decision store
streamlit run app/Home.py
pytest
```

The demo always runs from a restored warehouse dump (`src/data/README.md`), never from live APIs.

## Deliverables and dates

| What | Our target | Hard deadline |
|---|---|---|
| In-class slides (PDF) | ~Sun Nov 8 | 1 week before our in-class talk |
| Final report (PDF) | ~Sun Nov 29 | 23:00 Sun Dec 20, 2026 |
| Final slides (PDF) + demo video (20–30 min) | early Dec | 23:00 Sun Dec 20, 2026 |

Team, roles and weekly tasks: [TASKS.md](TASKS.md). How we work: [docs/WORKFLOW.md](docs/WORKFLOW.md).
