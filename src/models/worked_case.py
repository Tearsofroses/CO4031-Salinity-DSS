"""Reproduce Section 2.4's illustrative arithmetic and restricted B/C/E allocation.

Run from src/: python -m models.worked_case

Inputs come from the group's case analysis ("Business problem and solution
options", v3, 17 Oct 2026, Step 4 and Section 7) and its case-model script,
which are kept in the group's project files, not in this repository.

All inputs are illustrative assumptions. This script reproduces the payoff
table, the plan comparison and the restricted B/C/E allocation; it does not
reproduce the original Monte Carlo simulation or the disease screens.
"""

import json
from decimal import ROUND_HALF_UP, Decimal

import pulp

D = Decimal
PROBABILITIES = (D("0.5"), D("0.3"), D("0.2"))
PAYOFFS = {
    "A": (D("58.0"), D("32.1"), D("2.0")),
    "B": (D("44.0"), D("39.2"), D("12.0")),
    "C": (D("55.5"), D("85.5"), D("77.4")),
    "D": (D("90.0"), D("250.0"), D("250.0")),
    "E": (D("78.0"), D("54.0"), D("-2.0")),
}
PLANS = {
    "balanced": {"B": D("375"), "C": D("500"), "E": D("125")},
    "rice_first": {"A": D("500"), "B": D("500")},
}
# Group analysis, Step 4: annual coefficients, not severe-year rice guarantees.
RICE_T_HA = {"A": D("15.5"), "B": D("11"), "C": D("4.5"), "E": D("5")}
WATER_M3_HA = {"A": D("7500"), "B": D("4500"), "C": D("0"), "E": D("3000")}
LABOUR_DAYS_HA = {"A": D("117"), "B": D("78"), "C": D("150"), "E": D("233")}
INVESTMENT_MILLION_HA = {"A": D("0"), "B": D("0"), "C": D("30"), "E": D("15")}
# Group analysis, Section 7. A and D are excluded by assumed external screens.
SCREENED_USES = ("B", "C", "E")
AREA_HA = D("1000")
RICE_FLOOR_T = D("7000")
WATER_LIMIT_M3 = D("3000000")
LABOUR_LIMIT_DAYS = D("160000")
INVESTMENT_LIMIT_MILLION = D("40000")
RICE_SHRIMP_CAP_HA = D("500")


def expected_payoffs() -> dict[str, Decimal]:
    """Unrounded million VND/ha/year, using the supplied scenario probabilities."""
    if sum(PROBABILITIES) != 1:
        raise ValueError("Scenario probabilities must sum to one")
    return {
        use: sum(p * payoff for p, payoff in zip(PROBABILITIES, values, strict=True))
        for use, values in PAYOFFS.items()
    }


def coefficient_total(
    plan: dict[str, Decimal], coefficients: dict[str, Decimal]
) -> Decimal | None:
    """Return unknown rather than silently substitute zero for a missing input."""
    if any(use not in coefficients for use, area in plan.items() if area):
        return None
    return sum((area * coefficients[use] for use, area in plan.items() if area), D("0"))


def plan_metrics(plan: dict[str, Decimal]) -> dict:
    """Scenario and expected profits use unrounded per-hectare payoffs."""
    scenario_million = tuple(
        sum(area * PAYOFFS[use][scenario] for use, area in plan.items())
        for scenario in range(3)
    )
    return {
        "area_ha": sum(plan.values()),
        "scenario_profit_billion": tuple(value / 1000 for value in scenario_million),
        "expected_profit_billion": sum(
            p * value for p, value in zip(PROBABILITIES, scenario_million, strict=True)
        ) / 1000,
        "rice_t": coefficient_total(plan, RICE_T_HA),
        "water_m3": coefficient_total(plan, WATER_M3_HA),
        "labour_days": coefficient_total(plan, LABOUR_DAYS_HA),
        "investment_million": coefficient_total(plan, INVESTMENT_MILLION_HA),
    }


def solve_reconstruction(rice_floor_t: float = float(RICE_FLOOR_T)) -> dict:
    """Solve the B/C/E illustration; A and D are excluded by the assumed screens."""
    problem = pulp.LpProblem("illustrative_BCE_case", pulp.LpMaximize)
    areas = {use: pulp.LpVariable(f"area_{use}", lowBound=0) for use in SCREENED_USES}
    profits = expected_payoffs()
    problem += pulp.lpSum(float(profits[use]) * area for use, area in areas.items())
    problem += pulp.lpSum(areas.values()) <= float(AREA_HA), "land"
    problem += areas["C"] <= float(RICE_SHRIMP_CAP_HA), "rice_shrimp_cap"
    for name, coefficients, limit in (
        ("water", WATER_M3_HA, WATER_LIMIT_M3),
        ("labour", LABOUR_DAYS_HA, LABOUR_LIMIT_DAYS),
        ("investment", INVESTMENT_MILLION_HA, INVESTMENT_LIMIT_MILLION),
    ):
        problem += (
            pulp.lpSum(float(coefficients[use]) * area for use, area in areas.items())
            <= float(limit),
            name,
        )
    problem += (
        pulp.lpSum(float(RICE_T_HA[use]) * area for use, area in areas.items()) >= rice_floor_t,
        "rice_floor",
    )
    problem.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[problem.status] != "Optimal":
        raise ValueError(f"Reconstruction is {pulp.LpStatus[problem.status]}")
    return {
        "allocation_ha": {use: area.value() for use, area in areas.items()},
        "expected_profit_million": pulp.value(problem.objective),
        "rice_floor_marginal_cost_million_per_t": -problem.constraints["rice_floor"].pi,
    }


def one_decimal(value: Decimal) -> str:
    """Use explicit half-up rounding for the report, including 54.85 and 42.95."""
    return str(value.quantize(D("0.1"), rounding=ROUND_HALF_UP))


def main() -> None:
    metrics = {name: plan_metrics(plan) for name, plan in PLANS.items()}
    output = {
        "status": "conditional reproduction from illustrative assumptions",
        "expected_payoffs_unrounded_million": expected_payoffs(),
        "expected_payoffs_report_million": {
            use: one_decimal(value) for use, value in expected_payoffs().items()
        },
        "plan_metrics_unrounded": metrics,
        "plan_profits_report_billion": {
            name: {
                "expected": one_decimal(values["expected_profit_billion"]),
                "severe": one_decimal(values["scenario_profit_billion"][2]),
            } for name, values in metrics.items()
        },
        "restricted_reconstruction": solve_reconstruction(),
        "not_reproduced": "original simulation, disease screens and priority calculations",
    }
    print(json.dumps(output, indent=2, default=str))


if __name__ == "__main__":
    main()
