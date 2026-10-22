"""Check report arithmetic, missing-input handling and restricted sensitivity."""

from decimal import Decimal

import pytest

from models.worked_case import (
    PLANS,
    WATER_M3_HA,
    coefficient_total,
    one_decimal,
    plan_metrics,
    solve_reconstruction,
)


def test_plan_totals_use_unrounded_payoffs_and_explicit_report_rounding():
    balanced = plan_metrics(PLANS["balanced"])
    rice_first = plan_metrics(PLANS["rice_first"])
    assert balanced["expected_profit_billion"] == Decimal("54.85")
    assert rice_first["expected_profit_billion"] == Decimal("37.595")
    assert balanced["scenario_profit_billion"][2] == Decimal("42.95")
    assert rice_first["scenario_profit_billion"][2] == Decimal("7")
    assert one_decimal(balanced["expected_profit_billion"]) == "54.9"
    assert one_decimal(balanced["scenario_profit_billion"][2]) == "43.0"
    assert balanced["rice_t"] == Decimal("7000")
    assert balanced["water_m3"] == Decimal("2062500")


def test_rice_first_resource_use():
    rice_first = plan_metrics(PLANS["rice_first"])
    assert rice_first["water_m3"] == Decimal("6000000")
    assert rice_first["rice_t"] == Decimal("13250")


def test_missing_coefficient_remains_unknown():
    assert coefficient_total({"D": Decimal("100")}, WATER_M3_HA) is None


def test_restricted_allocation_and_shadow_price_agree_with_a_tighter_floor():
    base = solve_reconstruction()
    tighter = solve_reconstruction(rice_floor_t=7006)
    assert base["allocation_ha"] == pytest.approx({"B": 375, "C": 500, "E": 125})
    assert tighter["allocation_ha"] == pytest.approx({"B": 376, "C": 500, "E": 124})
    observed_cost = (base["expected_profit_million"] - tighter["expected_profit_million"]) / 6
    assert observed_cost == pytest.approx(18.64 / 6)
    assert base["rice_floor_marginal_cost_million_per_t"] == pytest.approx(observed_cost)
