from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app.insights import (
    binding_limits,
    comparison_plans,
    kpi_checks,
    most_inconsistent_pair,
    tradeoff_curve,
    why_lines,
    yield_change,
)
from models.zone_plan import DEFAULT_ZONES, optimise, simulate_plan

PAGES = Path(__file__).resolve().parents[1] / "app"


def test_kpi_checks_flag_the_plans_that_break_targets():
    plans = comparison_plans(DEFAULT_ZONES)
    passed = {
        name: kpi_checks(p, DEFAULT_ZONES, 35_000, simulate_plan(p, DEFAULT_ZONES)).Pass.tolist()
        for name, p in plans.items()
    }
    # G1 is only reported without a baseline; G2, G3, G4 follow.
    assert passed["Recommended (LP)"] == [None, True, True, True]
    # All brackish land in shrimp grows too little rice and needs more labour than available.
    assert passed["Shrimp wherever possible"][2:] == [False, False]
    # Three rice crops inland and two in Sóc Trăng need more fresh water than the zones have.
    assert passed["Rice first"][3] is False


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
