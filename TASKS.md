# Tasks per member

> Roles and owned deliverables are fixed for the whole project. Detailed tasks are picked each week at the 30-minute check-in (day/time: \TBC) and ticked here on your own branch. Source: group meeting of 2026-10-18 (`docs/meetings/2026-10-18/`).

**Target dates:** in-class slides ~Sun Nov 8 · full report ~Sun Nov 29 · final package (report, final slides, 20–30 min demo video) **23:00 Sun Dec 20, 2026**. In-class presentation date: \TBC.

## 1. Who owns what

| | Member 1 | Member 2 | Member 3 | Member 4 |
|---|---|---|---|---|
| **Name / GitHub** | ______ | ______ | ______ | ______ |
| **Role** | Coordinator + business analyst | Data engineer | DW architect | DSS modeller |
| **Owns (code)** | `src/models/ahp.py`, `app/pages/4_AHP_Priorities.py`, `app/Home.py` | `src/ingestion/`, `src/models/monte_carlo.py`, `app/pages/3_Risk_Simulator.py`, `app/pages/5_Data_Quality.py` | `src/warehouse/`, `app/db.py`, `app/pages/1_OLAP_Explorer.py`, packaging, CI | `src/models/lp_allocation.py`, `app/pages/2_Crop_Plan_Optimizer.py`, `src/tests/` lead |
| **Owns (report)** | 1, 2, 6, Appendix 1, AHP in 3.3; report editor | 3.1, Monte Carlo in 3.3, data quality in 5 | 3.2, 4 (app shell + deployment) | LP / what-if / goal seek in 3.3, 5 Evaluation |
| **In-class talk (~2.5 min)** | Intro, problem, decision makers; AHP demo | Data sources, pipeline, Data Quality page | Architecture, star schema, OLAP drill-down | Optimizer demo, work done, plan to complete |
| **Reviews** | Ch. 4, 6 | Ch. 3.2 | Ch. 1, 3.1, 5 | Ch. 2 |

Everyone writes the report text for their own page in chapter 4 and records their own part of the video.

## 2. Weekly milestones

| Week | Dates | Member 1 | Member 2 | Member 3 | Member 4 | Done when |
|---|---|---|---|---|---|---|
| 1 | Oct 19–25 | Group agreement, repo/chat/task board; one-page problem statement + KPI list | Test-download one table from NSO, Open-Meteo and a price source; start weather bulk download | Bus matrix, grain, star schema v1 | LP formulation on paper; coefficient table from the Sóc Trăng paper | **Data go/no-go Wed Oct 21** (fallback: FAOSTAT); schema reviewed by all |
| 2 | Oct 26–Nov 1 | AHP prototype (notebook, CR check) | All raw data as Parquet; staging cleaned; province mapping seed | dbt dims + facts v1; table names + `get_conn()` shared by Oct 28 | LP prototype with hard-coded numbers | DW v1 builds; each model runs once |
| 3 | Nov 2–8 | **Lead in-class slides**; AHP page | Data Quality page; Monte Carlo prototype | OLAP Explorer page reads the DW | Optimizer page with sliders | **Slides submitted ~Nov 8**; two timed 10-min rehearsals |
| 4 | Nov 9–15 | AHP weights → LP | Risk Simulator page tests the LP plan | Integration, caching, packaging | Goal seek + scenario compare | AHP → LP → Monte Carlo works end to end |
| 5 | Nov 16–22 | Draft ch. 1, 2 | Draft 3.1, MC part | Draft 3.2, 4 | Evaluation: 2016 salinity back-test, LP hand check, usability test | Full report draft |
| 6 | Nov 23–29 | Edit report, Appendix 1, final slides | Fix review notes | Fix review notes | Fix review notes | **Report submitted ~Nov 29** |
| After | Nov 30–Dec 20 | Video storyline | Record own part | Edit video (≤ 30 min) | Record own part | Final package in by 23:00 Dec 20 |

## 3. Handoffs

- Member 3 → all: DW table/view names and `get_conn()` in `src/app/db.py`, by Wed Oct 28.
- Member 1 → Member 4: AHP weights (profit / risk / food security / water) become the LP objective weights.
- Member 2 → Member 4: mean and sd of yield and price from the DW feed the LP defaults and the Monte Carlo.
- Member 4 → Member 2: the chosen LP plan is what the Risk Simulator stress-tests.

## 4. This week (Oct 19–25)

- [ ] Member 1: group agreement; one-page problem statement + KPI list (`report/final/sections/2.BusinessProblem/`)
- [ ] Member 2: test downloads in `src/ingestion/` (NSO, Open-Meteo, prices); go/no-go Wed Oct 21
- [ ] Member 3: bus matrix, grain, star schema v1 (`src/warehouse/`, figure in `report/final/images/figures/src/`)
- [ ] Member 4: LP formulation on paper → `report/final/sections/3.ProposedSolution/3.3.Decision-models.tex`
- [ ] Everyone: send GitHub login to the repo owner; fill in your name in §1
