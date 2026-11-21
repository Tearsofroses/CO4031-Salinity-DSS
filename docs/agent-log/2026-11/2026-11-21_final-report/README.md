# 2026-11-21: Final report PDF

- **Requested by:** Nguyễn Duy Thành (after the in-class talk of 10 Nov: "implement the rest of everything for our submission")
- **Branch / PR:** claude/project-thread-kk3ifv, stacked on toan/lecturer-feedback (Toan's 9 commits are included)

## What was done

**App fix (the known open item "Home/AHP compare against plans that break zone limits")**
- `models/zone_plan.py`: `rule_plan()` fills each zone use by use within land, fresh water, labour, investment and the caps (whole hectares, never over a limit). "Rice first" (A, B, E, C) is now feasible and is the G1 baseline; "Shrimp wherever possible" keeps the LP plan inland and fills the Sóc Trăng bands with D, C, B, E, ignoring only the shrimp-only cap. Before, rice first needed 450% of the coastal water and shrimp 375% of the investment budget.
- `limit_breaches` (model and G4 in `app/insights.py`) also check the rice-shrimp and shrimp-only caps; Home warns about any plan that breaks a limit; the Optimizer's G1 baseline uses `rule_plan`.
- Plan-level AHP "Downside risk" is profit at risk (mean minus worst 5%), because no plan within the limits makes a city-wide loss (chance of a loss was 0 for all). Seed `ahp_criterion` description updated.
- AHP page scores a fourth plan, "AHP-weighted LP (these weights)"; profit-only LP is labelled as such there.
- Metric labels carry the unit so values are not cut off (Home, Optimizer).
- `app/report_numbers.py` prints every model number the report quotes, plus the 2016 back-test.
- Video thread's patch applied: Optimizer zone table keeps edits (data_editor key).

**Report**
- Ch4: new screenshots (all six pages; saved plan #1 = AHP-weighted plan from the director's default session), weighted-plan table, risk table and AHP table with the new numbers, decision store in deployment.
- Ch5: 5.1 final test counts (dbt 64/64, pytest 50/50, 7/7 checks); 5.2.3 first 2016 back-test (51% loss on damaged land vs 50% in the model for two-crop rice); new 5.2.4 decision value against the rules of thumb; 5.3 results table left empty for the group.
- 6.1 Achievements written (goals G1-G6 and R1-R7 table); 6.2 updated; abstract evaluation sentence; Appendix A dated activities and member contributions from the repository history.

**Checks:** ruff clean; pytest 50 passed; dbt build 64 PASS; report builds (84 pp) with no undefined references.

## Open items / to check by a human

- Usability test (5.3): not run; table and summary are `\TODO`. Do not estimate results.
- Appendix A: roles per member, check-in day, shares (must add to 100%), contributions outside the repository, Đặng Sinh Hùng's name spelling, in-class submission date.
- Group decisions still `\TBC`: demo zone inputs and 35,000 t floor (4.1.2), KPI targets (2.5), 2-10 t/ha yield bound (5.1), weighted-objective scaling (3.3), fifth AHP criterion (3.3), zones vs provinces (2.1), current practice (2.1), Implementation phase (2.6, 3.0), D5 licence and classification rule (3.1), candidate list of AHP-S (3.0), "the group acts for the Department" (1.2).
- The back-test uses one cited figure (28,000 ha, whole 2015-16 dry season, Nhân Dân 2023); load D3 for a proper one.
