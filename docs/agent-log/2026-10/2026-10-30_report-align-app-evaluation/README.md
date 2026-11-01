# 2026-10-30: align the report with the app and add evaluation (PR C)

- **Requested by:** Thành (tearsofrose)
- **Branch / PR:** claude/project-thread-x0oksk / see PR
- **Plan:** project files `agri-project/defense-prep/pr-plans-2026-10-30.md` (PR C) and §4 of `defense-prep-2026-10-30.md`.

## What was done

- 3.2: bus matrix, fact-grain and dimension tables now separate what is built in `src/warehouse/` (fact_crop_year, fact_weather_daily, fact_rice_price_month; dim_date, dim_province, dim_weather_point, dim_land_use) from what is planned (agg_weather_season, fact_salinity_event, dim_crop/scenario/zone/market). The generic `measure` column of fact_crop_year is explained. The mart list is the four built marts plus the three planned model marts. Star schema figure redrawn (solid built, dashed planned). Weather row count from 5.1 (142,455) replaces the old estimate; dim_date range 1985–2030.
- 3.0: meeting steps 3, 4, 6 and R3, R6, R7 now describe what the app does; price/yield what-if, AHP steering the LP and saving scenarios are listed as planned.
- 3.1: D5 (Pink Sheet) marked as downloaded but not loaded, moved to future work; licence TBC kept.
- 3.3: influence diagram (new figure, source `images/figures/src/influence-diagram.tex`); the stale "current implementation" paragraphs now describe `models/zone_plan.py`.
- 5.2: LP hand check of the worked case (moved here from the cut 2.4 text), checked against `models/worked_case.py` and `tests/test_worked_case.py`; zone-plan shadow price checked by re-solving at 35,100 t (1.923 M VND/t, computed in this session with `zone_plan.optimise`); Monte Carlo convergence and 2016 back-test with placeholders.
- 5.3: usability test design (participants, five tasks, measures, acceptance), results TODO.
- 6.2: limitations and future work.
- In-class Beamer deck filled (17 pages) from the 16-slide v2 plan of 27 Oct, with current status.

## Placeholders waiting on other PRs

`\TODO` markers name the "explain every number" (PR A) and "ground models in warehouse data" (PR B) changes: 3.0 steps, 3.2 marts, 3.3 AHP, 5.2 convergence and defaults, 5.3 results, 6.2, last slide numbers.

## Open items / to check by a human

- Usability acceptance thresholds (SUS ≥ 68) are a proposal (`\TBC`).
- Slide title, group number, member names and date are being filled by the TBC-research PR.

## 2026-11-01: refresh after #12 (with #10) and #13 merged

- Merged main (#12, #13) into the branch. Rebuilt the warehouse locally (PostgreSQL 16, dataset bundle of 19 Oct, `dbt build` 39/39) and reran `models/zone_plan.py` with `models/defaults.py` on the marts; every Ch4/Ch5/slide number now comes from that run (scratch script, not committed).
- Applied the review in project files `agri-project/pr-reports/review-prs-10-11-12-2026-10-31.md`: 4.3/4.4/slides numbers (286.7 / 143.1 / 37,892 t; plan table 286.1 / 180.6), infeasibility of the two alternatives stated, 5.2 shadow-price check redone at a binding 40,000 t floor (0.800 M VND/t both ways), back-test against the 2013–15 mean (−7.6 %, −6.1 %) and the city's −1.1 % / +1.0 %.
- Filled the PR B placeholders: 3.2 marts → model defaults, 3.3 AHP plan scoring and rice price sd, 5.2 convergence table (PR #10's figures), 3.0 steps.
- 4.5 rewritten for plan scoring (0.65 / 0.61 / 0.35, sensitivity); 4.6 lists the seven pass/fail checks (7/7 pass); report screenshots replaced by crops of `demo-dashboard/after-pr-a/`.
- Left open: 5.2 back-test on affected land (needs D3 by province; the five compiled event rows are delta-wide), 5.3 usability results (test not run).
