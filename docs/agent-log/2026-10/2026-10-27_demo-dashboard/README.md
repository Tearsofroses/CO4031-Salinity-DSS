# 2026-10-27: demo dashboard for the in-class talk

- **Requested by:** Thành (tearsofrose)
- **Branch / PR:** claude/project-thread-tm08r4 / see PR

## What was asked

A basic working Streamlit demo for the Group 3 in-class talk (Tue 10 Nov 2026, about 1:30 of live demo), on the PostgreSQL 16 warehouse: at least an AHP page and a "would you plant shrimp everywhere?" per-zone recommendation built on the 1,000 ha Sóc Trăng worked case. Run locally, real data, no DuckDB.

## What was done

- **Data in.** `ingestion/datasets_zip.py` turns the group's `co4031-datasets.zip` (19 Oct 2026 downloads) into Parquet; `load_raw.py` copies it to `raw.*`.
- **Warehouse.** dbt staging views over `raw.*`; `dim_weather_point`; facts `fact_crop_year` (NSO measure × former province × year, joined to the SCD2 province row valid on 1 January), `fact_weather_daily` (NASA POWER, 142,455 rows), `fact_rice_price_month` (WFP); marts `mart_rice_season`, `mart_crop_history`, `mart_weather_month`, `mart_rice_price`. `dim_date` now starts in 1985 (NSO goes back to 1988). Seed `province_mapping` gained `nso_area`. `dbt build`: 39/39 pass on the real data.
- **Models.** `models/zone_plan.py` ports the case-model scripts (profit rule, per-hectare Monte Carlo) and extends the worked case to four zones (decision D1 option C: Cần Thơ inland, Hậu Giang inland, Sóc Trăng transition, Sóc Trăng coastal): LP with a city rice floor, goal seek (most rice for a profit target), plan Monte Carlo, AHP criteria table. `ahp.score()` ranks alternatives. Tests in `tests/test_zone_plan.py` check that the profit rule reproduces the report's payoff table and that shrimp-only loses money in about 30% of runs (slide 26).
- **App.** Home (recommended plan per zone and the shrimp question), OLAP Explorer (roll-up city/former provinces, slice by season, dice, yield recomputed from additive measures, dry-season weather drill-down, WFP prices), Crop Plan Optimizer (editable zones, rice floor, objective, shadow price, goal seek), Risk Simulator, AHP Priorities (pairwise sliders, CR, per-zone ranking), Data Quality.
- **CI.** `dbt build` on the empty CI warehouse excludes models that read `raw.*` (the bundle is not in git).

## Open items / to check by a human

- Zone definitions, probabilities, water limits, caps and the 35,000 t city rice floor are illustrative assumptions made for the demo (extending the worked case), not Department data. They are editable on the Optimizer page; the group should agree them before they go in the report.
- Expected profit in the LP includes the case model's disease-outbreak risk (shrimp only 30%, rice-shrimp 10%), so D's expected value (102.8 M VND/ha in the transition band) is below the report's no-outbreak 170.0.
- World Bank Pink Sheet prices and the compiled salinity events are not yet in the warehouse.
