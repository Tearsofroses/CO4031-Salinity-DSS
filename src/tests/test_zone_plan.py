import numpy as np
import pandas as pd
import pytest

from models.ahp import contributions, reweight, score, winner_switch
from models.worked_case import PAYOFFS
from models.zone_plan import (
    CRITERIA,
    CRITERIA_BENEFIT,
    DEFAULT_ZONES,
    candidate_plans,
    convergence,
    criteria_table,
    limit_breaches,
    max_rice_for_profit,
    optimise,
    payoff_table,
    plan_criteria,
    plan_summary,
    resource_shares,
    rule_plan,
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


def test_candidate_plans_keep_the_risk_page_rules():
    plans = candidate_plans(DEFAULT_ZONES)
    assert list(plans) == ["Recommended (LP)", "Shrimp wherever possible", "Rice first"]
    for z in DEFAULT_ZONES:
        assert plans["Rice first"].loc[z.name].sum() <= z.area_ha + 0.1
        if "D" in z.suitable:
            # Shrimp first: as much shrimp as the zone's investment and labour allow.
            assert plans["Shrimp wherever possible"].loc[z.name, "D"] > 0
            assert plans["Rice first"].loc[z.name, "D"] == 0
    assert plans["Rice first"].loc["Cần Thơ inland", "A"] == 1000


def test_rule_plans_fill_in_order_within_the_limits():
    plan = rule_plan(DEFAULT_ZONES, ("A", "B", "E", "C"))
    # Hậu Giang has water for 800 ha of three crops (6,000,000 / 7,500) and none left after.
    assert plan.loc["Hậu Giang inland", "A"] == 800
    assert plan.loc["Hậu Giang inland"].sum() == 800
    shares = resource_shares(plan, DEFAULT_ZONES)
    assert (shares.to_numpy() <= 1 + 1e-6).all()


def test_only_shrimp_first_breaks_a_limit_and_only_the_shrimp_cap():
    plans = candidate_plans(DEFAULT_ZONES)
    assert limit_breaches(plans["Recommended (LP)"]) == []
    assert limit_breaches(plans["Rice first"]) == []
    found = limit_breaches(plans["Shrimp wherever possible"])
    assert found and all("shrimp-only cap" in b for b in found)


def test_plan_criteria_and_ahp_score_the_whole_plans():
    plans = candidate_plans(DEFAULT_ZONES)
    values = plan_criteria(plans, DEFAULT_ZONES, runs=5_000)
    assert list(values.columns) == list(CRITERIA)
    assert values["Food security"].idxmax() == "Rice first"
    # Within the zone limits, no rule of thumb beats the LP on expected profit.
    assert values["Profit"].idxmax() == "Recommended (LP)"
    weights = {"Profit": 0.35, "Downside risk": 0.35, "Food security": 0.19, "Resource use": 0.11}
    parts = contributions(values, weights, CRITERIA_BENEFIT)
    pd.testing.assert_series_equal(
        parts.sum(axis=1).sort_values(ascending=False),
        score(values, weights, CRITERIA_BENEFIT),
    )
    # Within the limits, rice first carries less profit at risk than the profit-only LP.
    assert (
        values.loc["Rice first", "Downside risk"] < values.loc["Recommended (LP)", "Downside risk"]
    )
    # All weight on profit: the most profitable plan must win.
    assert score(values, reweight(weights, "Profit", 1.0), CRITERIA_BENEFIT).index[0] == (
        "Recommended (LP)"
    )
    # Enough weight on food security hands the win to rice first, and the switch is reported.
    assert score(values, reweight(weights, "Food security", 1.0), CRITERIA_BENEFIT).index[0] == (
        "Rice first"
    )
    switch = winner_switch(values, weights, CRITERIA_BENEFIT, "Profit")
    assert switch is not None
    w, new_winner = switch
    assert score(values, reweight(weights, "Profit", w), CRITERIA_BENEFIT).index[0] == new_winner


def test_reweight_keeps_the_other_ratios_and_sums_to_one():
    w = reweight({"a": 0.5, "b": 0.3, "c": 0.2}, "a", 0.8)
    assert sum(w.values()) == pytest.approx(1)
    assert w["b"] / w["c"] == pytest.approx(1.5)


def test_monte_carlo_has_converged_at_10000_runs():
    # Report Section 5.2 (D8): run-to-run noise of the recommended plan over 20 seeds.
    table = convergence(optimise(DEFAULT_ZONES)["plan_ha"], runs=(10_000, 20_000))
    assert table.loc[10_000, "mean sd (share)"] < 0.005
    assert table.loc[10_000, "worst 5% sd (share)"] < 0.01
    for col in ("mean (bn VND)", "worst 5% (bn VND)"):
        assert table.loc[10_000, col] == pytest.approx(table.loc[20_000, col], rel=0.01)
