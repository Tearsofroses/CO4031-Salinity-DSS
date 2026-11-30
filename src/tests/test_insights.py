from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app.insights import (
    binding_limits,
    kpi_checks,
    most_inconsistent_pair,
    tradeoff_curve,
    why_lines,
    yield_change,
)
from models.zone_plan import DEFAULT_ZONES, candidate_plans, optimise, simulate_plan

PAGES = Path(__file__).resolve().parents[1] / "app"


def test_kpi_checks_flag_the_plans_that_break_targets():
    plans = candidate_plans(DEFAULT_ZONES)
    passed = {
        name: kpi_checks(p, DEFAULT_ZONES, 35_000, simulate_plan(p, DEFAULT_ZONES)).Pass.tolist()
        for name, p in plans.items()
    }
    # G1 is only reported without a baseline; G2, G3, G4 follow.
    assert passed["Recommended (LP)"] == [None, True, True, True]
    # Shrimp first grows too little rice on the case yields and goes over the shrimp-only cap.
    assert passed["Shrimp wherever possible"][2:] == [False, False]
    # Rice first fills each zone within its limits, so it passes G3 and G4.
    assert passed["Rice first"][2:] == [True, True]


def test_binding_limits_match_the_lp_plan():
    plan = optimise(DEFAULT_ZONES)["plan_ha"]
    limits = binding_limits(DEFAULT_ZONES, 35_000)
    coastal = DEFAULT_ZONES[3]
    names = [label for label, _, _ in limits[coastal.name]]
    assert "rice-shrimp cap" in names
    assert plan.loc[coastal.name, "C"] == pytest.approx(coastal.rice_shrimp_cap_ha)
    # Every zone uses all its land, so land binds everywhere and has a positive value.
    for z in DEFAULT_ZONES:
        land = dict((label, v) for label, v, _ in limits[z.name])["land"]
        assert land > 0
    assert len(why_lines(plan, DEFAULT_ZONES, 35_000)) == len(DEFAULT_ZONES)


def test_tradeoff_curve_falls_as_the_profit_target_rises():
    best = optimise(DEFAULT_ZONES, 0)["objective_million"] / 1000
    curve = tradeoff_curve(DEFAULT_ZONES, best)
    assert len(curve) == 11
    assert (np.diff(curve.rice_t) <= 1e-6).all()


def test_most_inconsistent_pair_names_the_contradiction():
    # A > B and B > C, but C > A: the C-A judgement contradicts the other two.
    m = np.array([[1, 3, 1 / 5], [1 / 3, 1, 3], [5, 1 / 3, 1]], dtype=float)
    w = np.array([1, 1, 1]) / 3
    assert "inconsistent pair" in most_inconsistent_pair(m, w, ["A", "B", "C"])


def test_yield_change_against_the_previous_three_years():
    rice = pd.DataFrame(
        {
            "former_province": ["X"] * 4,
            "year": [2013, 2014, 2015, 2016],
            "production_kt": [60, 60, 60, 45],
            "planted_area_kha": [10, 10, 10, 10],
        }
    )
    assert yield_change(rice, "former_province", 2016)["X"] == pytest.approx(-0.25)


@pytest.mark.parametrize(
    "page", ["Home.py", "pages/2_Crop_Plan_Optimizer.py", "pages/3_Risk_Simulator.py"]
)
def test_model_pages_render_with_a_sentence_for_the_decision(page):
    at = AppTest.from_file(str(PAGES / page), default_timeout=120).run()
    assert not at.exception
    assert at.info  # at least one generated insight


def test_gap_closure_compares_the_plan_with_rice_first_on_each_goal():
    from app.insights import gap_closure, gap_closure_sentence
    from models.zone_plan import plan_summary

    plans = candidate_plans(DEFAULT_ZONES)
    summaries = {n: plan_summary(p, DEFAULT_ZONES) for n, p in plans.items()}
    sims = {n: simulate_plan(p, DEFAULT_ZONES) for n, p in plans.items()}
    water = sum(z.water_m3 for z in DEFAULT_ZONES)
    table = gap_closure(summaries, sims, "Recommended (LP)", "Rice first", 35_000, water)
    assert table.Goal.str.split().str[0].tolist() == ["G1", "G2", "G3", "G4", "G5", "G6"]
    g = table.set_index(table.Goal.str.split().str[0])
    # Rice first grows the most rice, so the LP plan gives up some G3 but keeps the floor.
    assert not g.loc["G3", "Better than rice first"] and g.loc["G3", "Meets target"]
    # Rice first's three crops lose the winter-spring crop in a severe year; the plan loses less.
    assert 0 < g.loc["G5", "Recommended"] < g.loc["G5", "Rice first"] < 100
    assert g.loc["G6", "Meets target"] is None
    assert "G5" in gap_closure_sentence(table, "the plan")


def test_severe_year_rice_follows_the_profit_rule():
    from models.zone_plan import CASE_YIELDS, ST25_T_HA, severe_rice_t_ha

    ws, sa, aw = CASE_YIELDS
    assert severe_rice_t_ha("A") == pytest.approx(0.8 * sa + aw)
    assert severe_rice_t_ha("B") == pytest.approx(0.5 * ws + 0.8 * sa)
    assert severe_rice_t_ha("C") == pytest.approx(0.8 * ST25_T_HA)
    assert severe_rice_t_ha("D") == 0
