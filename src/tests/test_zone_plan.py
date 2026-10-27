import numpy as np
import pandas as pd
import pytest

from models.ahp import score
from models.worked_case import PAYOFFS
from models.zone_plan import (
    CRITERIA_BENEFIT,
    DEFAULT_ZONES,
    criteria_table,
    max_rice_for_profit,
    optimise,
    payoff_table,
    plan_summary,
    simulate_per_ha,
    simulate_plan,
)


def test_profit_rule_reproduces_the_report_payoff_table():
    expected = pd.DataFrame(
        {s: [float(PAYOFFS[u][k]) for u in "ABCDE"] for k, s in enumerate(payoff_table())},
        index=list("ABCDE"),
    )
    pd.testing.assert_frame_equal(payoff_table().round(1), expected)


def test_shrimp_only_loses_money_about_three_years_in_ten():
    # Slide 26: about 30% chance of a loss in the transition band (case-model perha.py).
    sims = simulate_per_ha("D", (0.5, 0.3, 0.2))
    assert (sims < 0).mean() == pytest.approx(0.30, abs=0.02)


def test_plan_respects_land_rice_floor_and_shrimp_caps():
    plan = optimise(DEFAULT_ZONES, rice_floor_t=35_000)["plan_ha"]
    summary = plan_summary(plan)
    assert summary["Rice (t)"] >= 35_000 - 1
    for z in DEFAULT_ZONES:
        assert plan.loc[z.name].sum() <= z.area_ha + 1e-6
        assert plan.loc[z.name, "D"] <= z.shrimp_only_cap_share * z.area_ha + 1e-6
        assert all(plan.loc[z.name, u] == 0 for u in "ABCDE" if u not in z.suitable)


def test_tighter_rice_floor_costs_profit():
    loose = optimise(DEFAULT_ZONES, rice_floor_t=20_000)
    tight = optimise(DEFAULT_ZONES, rice_floor_t=40_000)
    assert tight["objective_million"] < loose["objective_million"]
    assert tight["rice_floor_shadow_price"] > 0


def test_impossible_rice_floor_is_reported():
    with pytest.raises(ValueError):
        optimise(DEFAULT_ZONES, rice_floor_t=1_000_000)


def test_goal_seek_meets_the_profit_target():
    target = 200_000  # million VND
    seek = max_rice_for_profit(DEFAULT_ZONES, target)
    assert plan_summary(seek["plan_ha"])["Expected profit (bn VND)"] >= target / 1000 - 1e-3


def test_shrimp_everywhere_has_a_worse_bad_year_than_the_recommended_plan():
    recommended = optimise(DEFAULT_ZONES)["plan_ha"]
    shrimp = recommended.copy()
    for z in DEFAULT_ZONES:
        if "D" in z.suitable:
            shrimp.loc[z.name] = 0.0
            shrimp.loc[z.name, "D"] = z.area_ha
    assert np.percentile(simulate_plan(shrimp), 5) < np.percentile(simulate_plan(recommended), 5)


def test_ahp_score_ranks_shrimp_last_in_the_transition_band():
    weights = {"Profit": 0.35, "Downside risk": 0.35, "Food security": 0.19, "Resource use": 0.11}
    ranking = score(criteria_table(DEFAULT_ZONES[2], runs=5_000), weights, CRITERIA_BENEFIT)
    assert ranking.index[-1] == "D"
