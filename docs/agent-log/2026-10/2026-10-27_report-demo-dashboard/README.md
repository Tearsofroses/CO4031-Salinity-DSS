# 2026-10-27: demo dashboard in the report

- **Requested by:** Thành (tearsofrose)
- **Branch / PR:** claude/project-thread-elw9au / see PR

## What was asked

Update the report on main to describe the Streamlit demo dashboard (PR #6) with its screenshots, label the demo planning inputs as illustrative, and replace remaining Open-Meteo and DuckDB mentions with the stack actually used (PostgreSQL, NASA POWER).

## What was done

- Chapter 4 written (4.1 to 4.7): pages and the decision each supports, the four planning zones and their illustrative inputs (with a `\TBC`), implementation choices, one section per page with five screenshots in `report/final/images/figures/app/`, and deployment steps.
- Numbers in 4.3 to 4.5 were produced by `src/models/zone_plan.py` from PR #6 with the default inputs (10,000 runs where simulated); the 2016 yield drop in 4.2 is from NSO table E06.17 in the dataset bundle.
- 5.1: short data-quality paragraph (bundle row counts; `dbt build` 39/39 from the PR #6 session).
- Weather source changed from Open-Meteo to NASA POWER in 3.0, 3.1, 3.2 and the architecture figure (rebuilt from `figures/src/architecture.tex`); `nasa-power` added to `ref.bib`; ET0-based deficit replaced by dry-season rainfall and dry days, since NASA POWER gives evapotranspiration energy flux, not ET0.
- DuckDB is kept only in the platform comparison of 3.2, where the lecturer asked for it.

## Open items / to check by a human

- PR #6 (the app itself) must be merged for the described pages to exist on main.
- Zone definitions, probabilities, water limits, caps and the 35,000 t rice floor are not agreed by the group (`\TBC` in 4.1.2).
- AHP weights do not yet feed the LP objective (`\TODO` in 4.5).
