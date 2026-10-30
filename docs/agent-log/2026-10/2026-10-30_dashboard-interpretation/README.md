# 2026-10-30: explain every number on the dashboard (PR A)

- **Requested by:** Thành (tearsofrose)
- **Branch / PR:** claude/project-thread-ede6vp / see PR

## What was asked

Close the app items of the dashboard audit in the defense prep doc (project files `agri-project/defense-prep/defense-prep-2026-10-30.md`, sections 3.1, 3.3, 3.6; plan "PR A" in `pr-plans-2026-10-30.md`): every number on screen has a meaning, every chart a computed sentence, nothing extra. Models and the warehouse belong to PR B; only the top section of the AHP page is in this PR.

## What was done

- `app/insights.py` (new, no Streamlit): KPI checks G1–G4 per plan, LP "why" lines from each constraint's slack and dual (re-solves `zone_plan._build`), exact cost of raising the rice floor, goal-seek trade-off curve, and the sentences for the OLAP, Risk and AHP pages. Every figure in a sentence is computed at run time.
- `app/ui.py`: `question()`, `insight()`, `source_tag()` (warehouse / assumption / model output) and `kpi_scorecard()`.
- Home: shrimp answer from the simulation (no fixed "3 years in 10"), metrics against shrimp wherever possible, KPI scorecard, stacked bar with one "why" line per zone, pages listed in Simon's phases.
- OLAP: labelled 2016/2020 lines and a 2016/2020 yield-change sentence for the chosen seasons and level; crops tab limited to rice, aquaculture area and shrimp (all measures behind a checkbox) with a trend sentence; weather median line, 2016 vs median sentence, count of seasons as dry as 2016, months under 10 mm highlighted; temperature dropped; price statistics and volatility against the simulator's price sd.
- Optimizer: help text on every input, deltas since the previous edit, why lines, floor cost by re-solving +5,000 t, KPI scorecard, trade-off curve with a sentence.
- Risk: safest/riskiest sentence for any zone, box plot explained, overlapping histogram replaced by mean and worst-5% bars per plan, KPI pass/fail columns and a verdict per plan.
- AHP (top section): weights sentence; when CR > 0.10, the most inconsistent pair.
- Data Quality: seven pass/fail checks on the facts and marts and a "N of M pass; known gaps" line (R7).
- `tests/test_insights.py`: KPI checks, binding limits, trade-off curve, inconsistent pair, yield change, and the three model pages render with a sentence.

## Result

ruff clean; pytest 25 passed; dbt build PASS=39 on a local PostgreSQL 16 loaded from the dataset bundle. Screenshots in project files `agri-project/demo-dashboard/after-pr-a/`.

## Open items / to check by a human

- G1's target ("above a comparable previous-season plan") has no data; the app compares with "Rice first" as the plan without the DSS. Confirm with the group.
- The plausible-yield bound on the Data Quality page (2–10 t/ha per season) is a sanity range chosen here, not a cited figure.
- After PR B merges: switch the Risk page to `candidate_plans()`, take source tags from `app/defaults.py`, and show the warehouse's suggested severe probability next to the weather sentence.
