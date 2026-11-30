# 2026-11-30: Second pass on the lecturer's notes of 10 Nov (items 1-4, 7, 9)

- **Requested by:** Nguyễn Duy Thành (approved items 1-4, 7 and 9 of the follow-up plan after merging PR #14)
- **Branch / PR:** claude/project-thread-5n0xbs

## What was asked
The four notes (AHP weights into the warehouse; dashboard AHP vs slide AHP; problems from stakeholders; problem = gap) were already answered in PR #14. This pass closes the weak spots: (1) one recommendation everywhere, (2) show which gaps the plan closes, (3) problem statement in gap form, (4) stakeholders before problems, (7) show the weights in the database during the demo, (9) say that the AHP plan score is partly built in.

## What was done
- App: with no saved plan, Home and the Risk Simulator solve the AHP-weighted LP (newest accepted AHP-P session, else the seed judgements) instead of the profit-only LP (`app/ui.py`: `default_priorities`, `plans_to_test`). New Home block "Which gaps the plan closes" (`insights.gap_closure`): gap today from `mart_kpi_gap` beside the same KPI in the model for rice first and the recommended plan; G5 = rice lost in a severe year (`zone_plan.severe_rice_t_ha`, new `Severe-year rice (t)` in `plan_summary`). `report_numbers` prints it. Two tests added.
- Report: 2.4 (G3 is met, so it is a constraint), 4.1 (Home recommendation), 4.5 (score is a consistency check), new 5.2.5 with Table `tab:gap-closure`.
- Slides (project files, final-submission/slides, v3): new stakeholder power/interest slide, gap-form problem statement, Home slide numbers, live SQL line, new gap-closure slide, notes with demo steps.

## Checks
ruff clean; pytest 52 passed; dbt build 64 PASS (local PostgreSQL 16, rebuilt from the dataset bundle); report builds (85 pp), no undefined references. Numbers unchanged: 258.1 / 182.2 / 174.4 / 39,249 t; new: severe-year rice loss 43.2% (rice first) vs 34.6% (plan).

## Open items
- Demo video (22 min) still shows the old Home page; re-record the Home and AHP parts.
- Power/interest placement is the group's reading; confirm.
- Items 5 (first-hand interviews), 6 (decision store in the star schema/OLAP) and 8 (redo AHP-S judgements) were not done.
