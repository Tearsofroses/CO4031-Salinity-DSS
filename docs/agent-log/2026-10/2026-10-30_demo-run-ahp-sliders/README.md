# 2026-10-30: demo run from a fresh setup, AHP slider fix

- **Requested by:** Thành (tearsofrose)
- **Branch / PR:** thanh/ahp-slider-labels / not opened yet

## What was asked

Set up the app from README.md and docs/WORKFLOW.md on latest main (PRs #5–#7), load the dataset bundle, run `dbt build` and pytest, start Streamlit, check every page, and rehearse the demo path (OLAP → Home → Risk Simulator → AHP). Fix anything that fails on a new branch.

## What was done

- Python 3.12 venv (system Python is 3.14) with `uv`; PuLP 3.3.2, dbt-core 1.12.6, dbt-postgres 1.11.0, Streamlit 1.66.1.
- `datasets_zip` + `load_raw`: 5 raw tables (NSO 52,055 rows, NASA POWER 142,455 daily rows, WFP 311). `dbt build`: PASS=39 (2 seeds, 15 models, 22 tests). pytest 16 passed, ruff clean. All six pages ran without exceptions under `streamlit.testing.v1.AppTest`.
- **Bug fixed (AHP page):** slider labels were the same on both sides ("3" for left 3× and right 3×). Streamlit maps a select_slider label back to its value through a dict, so on every rerun each untouched slider leaning left flipped to the right: moving one pair silently reversed three others. Labels are now `← 3` / `3 →`; regression test `src/tests/test_ahp_page.py`. Default weights and CR = 0.004 in report 4.5 are unchanged.
- Checked the demo claims against `mart_rice_season`: the 2016 Winter-Spring drop is visible in all three former provinces (production and yield); in 2020 only Sóc Trăng production drops (1,293 → 1,186 kt), Cần Thơ and Hậu Giang rise.

## Open items / to check by a human

- Retake the AHP screenshot in report 4.5 after the merge (new slider labels).
- Demo script: do not claim a city-wide 2020 Winter-Spring dip; it is Sóc Trăng only.
- `zone_plan.py:232` and `worked_case.py:113` use `prob.constraints[...]`, deprecated in PuLP 3.3 and removed in PuLP 4 (107 pytest warnings). The `<4` pin covers it for now.
