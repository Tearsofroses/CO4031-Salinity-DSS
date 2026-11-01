# 2026-10-30: ground the models in warehouse data (PR B)

- **Requested by:** Thành (tearsofrose)
- **Branch / PR:** claude/project-thread-yhe3lf / see PR
- **Plan:** project files `agri-project/defense-prep/pr-plans-2026-10-30.md`, "PR B" (prep doc Fix 3.2, Fix 3.5, D8)

## What was asked

Make the warehouse feed the models (yields, rice price volatility, severe-year frequency), make AHP score whole candidate plans so it changes the decision, and show that the Monte Carlo has converged.

## What was done

- `models/defaults.py` (new, no UI code): computes the defaults from mart rows passed in as DataFrames. Rules are in its docstring.
- `models/zone_plan.py`: zones carry their own rice yields per crop (`Zone.rice_yield_t_ha`, case 6 / 5 / 4.5 t/ha by default) and every profit, LP and simulation function uses them; `rice_t_ha(use, zone)`, `set_price_volatility()`, `candidate_plans()`, `resource_shares()`, `limit_breaches()`, `plan_criteria()`, `convergence()`. `_build`'s signature, constraint names and `plan_summary` keys are unchanged (the dashboard thread reads them).
- `models/ahp.py`: `contributions()` (score split by criterion), `reweight()`, `winner_switch()`.
- `app/defaults.py` (new): reads the three marts once, falls back to the case values when the warehouse is down, and exposes `sources()` and `suggested_severe_probability()`. `app/ui.py zones()` now starts from these zones.
- AHP page section 2: ranks the three candidate plans, says why the winner wins, warns about plans that break zone limits, and gives a one-weight-at-a-time sensitivity line. The land-use ranking moved into an expander (table only).
- `mart_rice_season` gained `is_preliminary` so 2025 is excluded from yields.
- Tests: `tests/test_defaults.py` (fixture frames), new tests in `tests/test_zone_plan.py` (plans, limits, AHP plan scoring, convergence), `tests/conftest.py` restores the price sd between tests.

## Results (warehouse built from co4031-datasets.zip, 19 Oct bundle)

See the PR description for every figure; they come from `models/defaults.py` and `models/zone_plan.py` run against the built marts.

## Open items / to check by a human

- Rainfall is a weak proxy for salinity: the 2016-rule flags 2005, 2014, 2016, 2024 but not 2020, the second record salinity year (low Mekong flow, not low local rain). The suggested probability is shown, never applied.
- NSO has no autumn-winter rice for Cần Thơ or Hậu Giang after 1998, so their third crop (use A) keeps the case 4.5 t/ha.
- With warehouse yields the city makes 37,892 t of rice, so the illustrative 35,000 t floor no longer binds (shadow price 0). The group should set the floor from a real target.
- WFP prices are wholesale milled rice; only their volatility is used, the paddy price (8 million VND/t) stays a case assumption.
