# 2026-10-18: repository setup

- **Requested by:** repo owner (@Tearsofroses)
- **Branch / PR:** initial commit on `main`

## What was asked
Set up the course project repo with one folder for the LaTeX report (built locally) and one for the application source, with a structure similar to the DACN repo.

## What was done
- `report/final/`: XeLaTeX + biber report skeleton following the CO4031 outline (1–6, Appendix 1 Teamwork); `report/slides-inclass/`, `report/slides-final/`: Beamer skeletons sharing `ref.bib` and figures.
- `src/`: `pyproject.toml`; ingestion stubs; dbt-core + DuckDB project with seeds (land uses, Cần Thơ province merger rows) and `dim_date`, `dim_land_use`, `dim_province`; minimal working `ahp.py`, `lp_allocation.py`, `monte_carlo.py` with tests; Streamlit `Home.py` + five page stubs; shared `db.py`.
- `CLAUDE.md`, `TASKS.md` (from the 2026-10-18 task assignment), `docs/WORKFLOW.md`, PR template, CI (ruff, pytest, dbt build).

## Open items / to check by a human
- Member names and GitHub logins (`TASKS.md` §1), then invite them as collaborators.
- `seeds/province_mapping.csv` holds only the three units merged into Cần Thơ City; Member 2/3 extend it to all 63 → 34.
- The model code is a starting point with toy numbers; real coefficients come from the DW.
