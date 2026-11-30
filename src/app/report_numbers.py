"""Print every model number the final report quotes, computed as the app pages compute them.

Run from src/ after dbt build: python -m app.report_numbers > report-numbers.json
Uses the warehouse defaults (models.defaults), the default AHP-P judgements from the warehouse
seed, the 35,000 t rice floor and the fixed simulation seed of the pages.
"""

import json

import numpy as np
import pandas as pd
import sqlalchemy as sa

from app.db import warehouse_url
from app.defaults import MARTS
from app.insights import gap_closure
from models import zone_plan as zp
from models.ahp import matrix_from_judgements, priorities, reweight, score, winner_switch
from models.defaults import from_marts

# Back-test of the severe scenario (report Section 5.2.3): Sóc Trăng winter-spring rice in 2016
# against its 2013-2015 yield, and the damaged area cited in the gap analysis (dw seed).
SEASON_SQL = (
    "select year, planted_area_kha, production_kt from marts.mart_rice_season "
    "where former_province = 'Sóc Trăng' and season = 'winter_spring' "
    "and year between 2013 and 2016"
)
DAMAGE_SQL = (
    "select value from dw.kpi_evidence where kpi_code = 'G5_rice_damaged_share' and dw_year = 2016"
)
JUDGEMENTS_SQL = (
    "select criterion_a, criterion_b, value from dw.ahp_default_judgement where purpose = 'plan'"
)


def main() -> None:
    engine = sa.create_engine(warehouse_url())
    with engine.connect() as conn:
        frames = {k: pd.read_sql(sa.text(sql), conn) for k, sql in MARTS.items()}
        judged = pd.read_sql(sa.text(JUDGEMENTS_SQL), conn)
        season = pd.read_sql(sa.text(SEASON_SQL), conn).set_index("year")
        damaged_ha = float(pd.read_sql(sa.text(DAMAGE_SQL), conn).value.iloc[0])
    defaults = from_marts(**frames)
    zp.set_price_volatility(rice=defaults.rice_price_sd)
    zones, floor = defaults.apply(zp.DEFAULT_ZONES), zp.RICE_FLOOR_T

    judgements = {(r.criterion_a, r.criterion_b): float(r.value) for r in judged.itertuples()}
    raw, cr = priorities(matrix_from_judgements(zp.CRITERIA, judgements))
    weights = dict(zip(zp.CRITERIA, map(float, raw), strict=True))

    candidates = zp.candidate_plans(zones, floor)
    plans = {
        "AHP-weighted LP": zp.optimise(zones, floor, "weighted", weights)["plan_ha"],
        "Profit-only LP": candidates["Recommended (LP)"],
        "Shrimp wherever possible": candidates["Shrimp wherever possible"],
        "Rice first": candidates["Rice first"],
    }
    out = {"ahp_p_weights": weights, "ahp_p_cr": cr, "plans": {}}
    for name, plan in plans.items():
        s = zp.plan_summary(plan, zones)
        sims = zp.simulate_plan(plan, zones)
        out["plans"][name] = {
            "expected_bn": round(float(s["Expected profit (bn VND)"]), 1),
            "severe_bn": round(float(s["Severe-year profit (bn VND)"]), 1),
            "simulated_mean_bn": round(float(sims.mean()), 1),
            "worst5_bn": round(float(np.percentile(sims, 5)), 1),
            "loss_chance": float((sims < 0).mean()),
            "rice_t": round(float(s["Rice (t)"])),
            "fresh_water_mm3": round(float(s["Fresh water (million m3)"]), 2),
            "shrimp_only_ha": round(float(s["Shrimp-only area (ha)"]), 1),
            "limit_breaches": zp.limit_breaches(plan, zones),
            "plan_ha": plan.round(1).to_dict(orient="index"),
        }
    summaries = {n: zp.plan_summary(p, zones) for n, p in plans.items()}
    sims = {n: zp.simulate_plan(p, zones) for n, p in plans.items()}
    closure = gap_closure(
        summaries,
        sims,
        "AHP-weighted LP",
        "Rice first",
        floor,
        sum(z.water_m3 for z in zones),
    )
    out["gap_closure"] = (
        closure.drop(columns="City today").round(1).set_index("Goal").to_dict(orient="index")
    )
    values = zp.plan_criteria(plans, zones)
    out["ahp_plan_values"] = values.round(3).to_dict(orient="index")
    out["ahp_plan_scores"] = score(values, weights, zp.CRITERIA_BENEFIT).round(3).to_dict()
    out["ahp_winner_switch"] = {
        c: winner_switch(values, weights, zp.CRITERIA_BENEFIT, c) for c in zp.CRITERIA
    }
    doubled = reweight(weights, "Downside risk", min(2 * weights["Downside risk"], 1.0))
    out["ahp_winner_if_risk_doubled"] = score(values, doubled, zp.CRITERIA_BENEFIT).index[0]
    best = zp.optimise(zones, floor)["objective_million"]
    higher = zp.optimise(zones, floor + 5_000)["objective_million"]
    out["cost_of_5000t_more_floor_bn"] = round((best - higher) / 1000, 2)
    out["goal_seek_max_rice_t"] = round(zp.max_rice_for_profit(zones, 0)["rice_t"])
    out["backtest_2016"] = backtest(season, damaged_ha)
    print(json.dumps(out, indent=1, ensure_ascii=False, default=str))


def backtest(season: pd.DataFrame, damaged_ha: float) -> dict:
    """Observed 2016 winter-spring loss on damaged land in Sóc Trăng, against the model's rule."""
    yields = season.production_kt / season.planted_area_kha  # t/ha
    base = float(yields.loc[2013:2015].mean())
    expected_kt = float(season.loc[2016, "planted_area_kha"]) * base
    shortfall_t = (expected_kt - float(season.loc[2016, "production_kt"])) * 1000
    per_damaged_ha = shortfall_t / damaged_ha
    return {
        "base_yield_t_ha": round(base, 3),
        "yield_2016_t_ha": round(float(yields.loc[2016]), 3),
        "yield_change": round(float(yields.loc[2016]) / base - 1, 4),
        "shortfall_t": round(shortfall_t),
        "damaged_ha": damaged_ha,
        "damaged_share_of_planted": round(
            damaged_ha / (season.loc[2016, "planted_area_kha"] * 1000), 4
        ),
        "loss_t_per_damaged_ha": round(per_damaged_ha, 2),
        "loss_share_on_damaged_land": round(per_damaged_ha / base, 3),
        "model_severe_ws_loss": {"A three crops": 1.0, "B two crops, early": 0.5},
    }


if __name__ == "__main__":
    main()
