# Salinity-aware crop planning DSS: CO4031 group project (HCMUT, HK261)

A decision support system for the Department of Agriculture and Environment of merged Cần Thơ City: a data warehouse of crop, weather and price history, and a Streamlit app with OLAP Explorer, Crop Plan Optimizer (PuLP LP + what-if + goal seek), Risk Simulator (Monte Carlo) and AHP Priorities. This repo holds the **report and slides** (`report/`) and the **application** (`src/`).

- **Team (4):** see `TASKS.md` §1 (roles: coordinator + business analyst, data engineer, DW architect, DSS modeller). Repo owner: @Tearsofroses.
- **Lecturer:** Assoc. Prof. Dr. Võ Thị Ngọc Châu.

## Layout
- `report/final/main.tex`: preamble, macros and `\input` of every section; `sections/<N>.<Chapter>/<N.M>.<Name>.tex`, one file per (sub)section. Changing the outline means editing `main.tex`.
- `report/final/sections/ref.bib`: the single bibliography, also used by both slide decks.
- `report/final/images/figures/`: figures; `figures/src/` holds their sources (SVG, drawio, Python). Regenerate the PNG from the source rather than editing it. Slides reuse these figures.
- `report/slides-inclass/`, `report/slides-final/`: Beamer decks, one file per part in `sections/`.
- `src/ingestion/`: downloaders (NSO PX-Web crops, Open-Meteo weather, prices) writing Parquet to `src/data/raw/`; `quality/` data checks.
- `src/warehouse/`: dbt-core project on PostgreSQL 16 (`seeds/`, `models/{staging,dims,facts,marts}`, `tests/`, `init/` schemas and roles). The database runs from `docker-compose.yml`; `src/ingestion/load_raw.py` copies the raw Parquet into its `raw` schema.
- `src/models/`: decision models without UI code (`lp_allocation.py`, `monte_carlo.py`, `ahp.py`), tested in `src/tests/`.
- `src/app/`: Streamlit (`Home.py`, `pages/`, `db.py` with the shared `get_conn()`).
- `docs/WORKFLOW.md`: branches, weekly cycle, commit format, where files go. `docs/meetings/YYYY-MM-DD/`: check-in notes. `docs/agent-log/YYYY-MM/YYYY-MM-DD_<topic>/`: one folder per agent session.

## Build
- Report: `cd report/final && latexmk main.tex` (XeLaTeX via `latexmkrc`; pdfLaTeX cannot typeset Vietnamese). Same for each slide deck.
- App: `docker compose up -d` (repo root), `cd src && pip install -e ".[dev]"`, `python -m ingestion.load_raw`, then `cd warehouse && dbt build --profiles-dir .`, then `streamlit run app/Home.py`; `pytest` from `src/`.

## Report structure (CO4031 project description, 2026-09-21)
1 Introduction → 2 Business problem definition → 3 Proposed solution → 4 Application development → 5 Evaluation → 6 Conclusion → References → Appendix 1 Teamwork report (activities + each member's contribution). The final slides follow the same structure. The in-class slides follow: Introduction · Business problem · Proposed solution · Work done so far · Plan to complete · Extras. Keep new content inside these outlines.

## Writing conventions
- English body text; Vietnamese only in names, place names and titles of Vietnamese sources.
- Citations: biblatex numeric, `\cite{key}`; every key in `ref.bib` with complete, verifiable details, or a `note` field if incomplete.
- Labels: `chapter:`, `sec:`, `tab:`, `fig:`, `eq:`, `app:` + kebab-case; keep them unique.
- Open items: `\TODO{…}` for work still to do, `\TBC{…}` for a statement awaiting confirmation by the lecturer or the group.
- Tie the design to the course: DW architecture and star schema (ch. 2–3), Simon's phases and DSS components (ch. 4–6), what-if, goal seek, LP, simulation, AHP (ch. 7), SDLC (ch. 8).

## Rules for Claude
- Edit source files only (`.tex`, `.bib`, figure sources, Python, SQL, YAML, Markdown). Treat PDFs and build outputs as read-only; rebuild to verify.
- Cite only sources you have actually seen; mark uncertain details with `\TBC{…}` or a `note` and tell the user.
- Never fabricate data or results. Numbers in the report come from the DW or a script in `src/`; say which.
- Never commit data (`src/data/`, `*.parquet`, database dumps), secrets (`.env`) or recordings.
- Git: work on a feature branch `<member>/<topic>`, never commit or push to `main` (changes reach it by pull request with one reviewer). Commit messages: `type(scope): what [owner]` (see `docs/WORKFLOW.md`). Commit on request; push only when the user asks.
- Ask before large restructuring (outline changes in `main.tex`, renaming folders, deleting content).
- Log each substantial session under `docs/agent-log/`.
