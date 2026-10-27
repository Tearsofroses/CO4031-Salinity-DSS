"""Per-zone land-use plan for merged Cần Thơ City: payoffs, LP, goal seek and Monte Carlo.

Extends the 1,000 ha Sóc Trăng worked case (report Section 2.4, models/worked_case.py) to the
planning zones of decision D1 option C: the three former provinces, with Sóc Trăng split into a
transition band and a coastal band. The profit rule and the simulation are ported from the
group's case-model scripts (model.py, perha.py in the project files).

Every number here is an illustrative group assumption, not measured data. The app shows them
as editable inputs so the Department can replace them.
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import pulp

USES = ("A", "B", "C", "D", "E")
USE_NAMES = {
    "A": "A Three rice crops",
    "B": "B Two rice crops, early",
    "C": "C Rice-shrimp rotation",
    "D": "D Shrimp only",
    "E": "E Rice-vegetable",
}
SCENARIOS = ("normal", "moderate", "severe")

# Case-model prices and costs (million VND): paddy and ST25 rice per tonne, rice cost per crop,
# shrimp per tonne.
PADDY, ST25, RICE_COST, SHRIMP = 8, 9, 22, 200
# Share of runs with a disease outbreak, and the share of the shrimp harvest that survives it.
OUTBREAK_RISK = {"C": 0.10, "D": 0.30}
OUTBREAK_KEEP = {"C": 0.5, "D": 0.3}
# Price shocks: sd of a multiplier around 1, drawn once per run for the whole city.
PRICE_SD = {"rice": 0.10, "st": 0.10, "shrimp": 0.15, "veg": 0.25}

# Annual coefficients per hectare (case model, Step 4).
RICE_T_HA = {"A": 15.5, "B": 11, "C": 4.5, "D": 0, "E": 5}
WATER_M3_HA = {"A": 7500, "B": 4500, "C": 0, "D": 0, "E": 3000}
LABOUR_DAYS_HA = {"A": 117, "B": 78, "C": 150, "D": 217, "E": 233}
INVESTMENT_MILLION_HA = {"A": 0, "B": 0, "C": 30, "D": 150, "E": 15}


def profit_per_ha(use, scenario, mult=None, outbreak=False):
    """Net profit (million VND/ha/year) of a land use; scenario is an index or an index array.

    mult holds price multipliers (rice, st, shrimp, veg), scalars or arrays; outbreak a bool
    or bool array. Arrays broadcast, so one call evaluates a whole simulation.
    """
    m = {"rice": 1, "st": 1, "shrimp": 1, "veg": 1, **(mult or {})}
    i = np.asarray(scenario)

    def by(values):  # value per scenario
        return np.take(values, i)

    if use == "A":
        rice = 6 * by([1, 0.46, 0]) + 5 * by([1, 1, 0.8]) + 4.5
        return rice * PADDY * m["rice"] - 3 * RICE_COST
    if use == "B":
        rice = 6 * by([1, 0.9, 0.5]) + 5 * by([1, 1, 0.8])
        return rice * PADDY * m["rice"] - 2 * RICE_COST
    if use == "C":
        shrimp = 0.5 * by([0.7, 1, 1]) * np.where(outbreak, OUTBREAK_KEEP["C"], 1)
        rice = 4.5 * by([1, 1, 0.8])
        return shrimp * SHRIMP * m["shrimp"] - 35 + rice * ST25 * m["st"] - 20
    if use == "D":
        shrimp = 2.0 * by([0.6, 1, 1]) * np.where(outbreak, OUTBREAK_KEEP["D"], 1)
        return shrimp * SHRIMP * m["shrimp"] - 150
    if use == "E":
        rice = 5 * by([1, 1, 0.8])
        return rice * PADDY * m["rice"] - RICE_COST + 120 * by([1, 0.8, 0.4]) * m["veg"] - 60
    raise ValueError(f"Unknown land use {use}")


def payoff_table() -> pd.DataFrame:
    """Profit per hectare by scenario, no shocks or outbreaks (report Table tab:case-payoff)."""
    return pd.DataFrame(
        {s: [float(profit_per_ha(u, k)) for u in USES] for k, s in enumerate(SCENARIOS)},
        index=list(USES),
    )


@dataclass
class Zone:
    """One planning zone and the Department's limits for it (illustrative defaults)."""

    name: str
    former_province: str
    area_ha: float
    probabilities: tuple[float, float, float]  # normal, moderate, severe
    suitable: tuple[str, ...]
    water_m3: float
    labour_days: float = 160_000
    investment_million: float = 40_000
    rice_shrimp_cap_ha: float = 500
    shrimp_only_cap_share: float = 0.0  # environmental cap on D, as a share of the zone
    note: str = field(default="", compare=False)


DEFAULT_ZONES = [
    Zone(
        "Cần Thơ inland",
        "Cần Thơ",
        1000,
        (0.9, 0.1, 0.0),
        ("A", "B", "E"),
        7_500_000,
        rice_shrimp_cap_ha=0,
        note="Fresh water all year; no brackish water for shrimp.",
    ),
    Zone(
        "Hậu Giang inland",
        "Hậu Giang",
        1000,
        (0.8, 0.15, 0.05),
        ("A", "B", "E"),
        6_000_000,
        rice_shrimp_cap_ha=0,
        note="Mostly fresh; salinity reaches it only in severe years.",
    ),
    Zone(
        "Sóc Trăng transition",
        "Sóc Trăng",
        1000,
        (0.5, 0.3, 0.2),
        ("B", "C", "D", "E"),
        3_000_000,
        shrimp_only_cap_share=0.1,
        note="The worked case of Section 2.4.",
    ),
    Zone(
        "Sóc Trăng coastal",
        "Sóc Trăng",
        1000,
        (0.2, 0.4, 0.4),
        ("B", "C", "D", "E"),
        1_000_000,
        rice_shrimp_cap_ha=700,
        shrimp_only_cap_share=0.3,
        note="Brackish most dry seasons; little fresh water.",
    ),
]


def with_outbreaks(use: str, scenario) -> float:
    """Profit per hectare in a scenario, averaged over the chance of a disease outbreak."""
    risk = OUTBREAK_RISK.get(use, 0)
    return float(
        (1 - risk) * profit_per_ha(use, scenario)
        + risk * profit_per_ha(use, scenario, outbreak=True)
    )


# City-wide minimum rice output over the four 1,000 ha blocks (illustrative; the worked case
# asks 7,000 t from one block).
RICE_FLOOR_T = 35_000


def expected_profit(zone: Zone) -> dict[str, float]:
    """Expected profit per hectare of each use: zone's scenario probabilities and outbreak risk."""
    p = np.asarray(zone.probabilities) / sum(zone.probabilities)
    return {u: float(sum(p[k] * with_outbreaks(u, k) for k in range(3))) for u in USES}


def severe_profit() -> dict[str, float]:
    """Profit per hectare in the severe scenario, with outbreak risk."""
    return {u: with_outbreaks(u, 2) for u in USES}


def _build(zones, rice_floor_t, objective):
    """LP over x[zone, use]; objective is 'expected', 'severe' or 'rice'."""
    prob = pulp.LpProblem("zone_plan", pulp.LpMaximize)
    x = {
        (z.name, u): pulp.LpVariable(f"x_{i}_{u}", lowBound=0)
        for i, z in enumerate(zones)
        for u in z.suitable
    }
    severe = severe_profit()
    coef = {}
    for z in zones:
        ev = expected_profit(z)
        for u in z.suitable:
            coef[z.name, u] = {"expected": ev[u], "severe": severe[u], "rice": RICE_T_HA[u]}[
                objective
            ]
    prob += pulp.lpSum(coef[k] * v for k, v in x.items())
    for i, z in enumerate(zones):
        xs = {u: x[z.name, u] for u in z.suitable}
        prob += pulp.lpSum(xs.values()) <= z.area_ha, f"land_{i}"
        prob += pulp.lpSum(WATER_M3_HA[u] * v for u, v in xs.items()) <= z.water_m3, f"water_{i}"
        prob += (
            pulp.lpSum(LABOUR_DAYS_HA[u] * v for u, v in xs.items()) <= z.labour_days,
            f"labour_{i}",
        )
        prob += (
            pulp.lpSum(INVESTMENT_MILLION_HA[u] * v for u, v in xs.items()) <= z.investment_million,
            f"investment_{i}",
        )
        if "C" in xs:
            prob += xs["C"] <= z.rice_shrimp_cap_ha, f"rice_shrimp_cap_{i}"
        if "D" in xs:
            prob += xs["D"] <= z.shrimp_only_cap_share * z.area_ha, f"shrimp_cap_{i}"
    prob += pulp.lpSum(RICE_T_HA[u] * x[z, u] for z, u in x) >= rice_floor_t, "rice_floor"
    return prob, x


def _plan_frame(zones, values: dict) -> pd.DataFrame:
    rows = [
        {"zone": z.name, "use": u, "ha": values.get((z.name, u), 0.0)} for z in zones for u in USES
    ]
    return (
        pd.DataFrame(rows)
        .pivot(index="zone", columns="use", values="ha")
        .loc[[z.name for z in zones], list(USES)]
    )


def optimise(zones=DEFAULT_ZONES, rice_floor_t=RICE_FLOOR_T, objective="expected") -> dict:
    """Best plan: hectares per zone and use, its value and the rice floor's shadow price.

    Raises ValueError when the limits cannot all be met (for example a rice floor too high).
    """
    prob, x = _build(zones, rice_floor_t, objective)
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[prob.status] != "Optimal":
        raise ValueError(f"No feasible plan ({pulp.LpStatus[prob.status]})")
    plan = _plan_frame(zones, {k: v.value() or 0.0 for k, v in x.items()})
    return {
        "plan_ha": plan.round(1),
        "objective_million": pulp.value(prob.objective),
        # Profit lost per extra tonne of rice required (million VND/t); 0 if the floor is slack.
        "rice_floor_shadow_price": -prob.constraints["rice_floor"].pi,
    }


def max_rice_for_profit(zones=DEFAULT_ZONES, min_expected_profit_million=0.0) -> dict:
    """Goal seek: the most rice the zones can grow while expected profit stays above a target."""
    prob, x = _build(zones, 0, "rice")
    ev = {z.name: expected_profit(z) for z in zones}
    prob += (
        pulp.lpSum(ev[z][u] * v for (z, u), v in x.items()) >= min_expected_profit_million,
        "profit_target",
    )
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[prob.status] != "Optimal":
        raise ValueError(f"Target cannot be reached ({pulp.LpStatus[prob.status]})")
    return {
        "plan_ha": _plan_frame(zones, {k: v.value() or 0.0 for k, v in x.items()}).round(1),
        "rice_t": pulp.value(prob.objective),
    }


def plan_summary(plan_ha: pd.DataFrame, zones=DEFAULT_ZONES) -> pd.Series:
    """Rice, water, expected and severe-year profit of a plan (hectares per zone and use)."""
    severe = severe_profit()
    ev = {z.name: expected_profit(z) for z in zones}
    cells = [(z, u, plan_ha.loc[z, u]) for z in plan_ha.index for u in plan_ha.columns]
    return pd.Series(
        {
            "Expected profit (bn VND)": sum(ha * ev[z][u] for z, u, ha in cells) / 1000,
            "Severe-year profit (bn VND)": sum(ha * severe[u] for z, u, ha in cells) / 1000,
            "Rice (t)": sum(ha * RICE_T_HA[u] for z, u, ha in cells),
            "Fresh water (million m3)": sum(ha * WATER_M3_HA[u] for z, u, ha in cells) / 1e6,
            "Shrimp-only area (ha)": plan_ha["D"].sum(),
        }
    )


def _shocks(rng, runs):
    return {k: rng.normal(1, sd, runs) for k, sd in PRICE_SD.items()}


def simulate_per_ha(use: str, probabilities, runs=20_000, seed=11) -> np.ndarray:
    """Simulated profit per hectare of one use: scenario, prices and outbreaks drawn per run."""
    rng = np.random.default_rng(seed)
    scenario = rng.choice(3, size=runs, p=np.asarray(probabilities) / sum(probabilities))
    outbreak = rng.random(runs) < OUTBREAK_RISK.get(use, 0)
    return profit_per_ha(use, scenario, _shocks(rng, runs), outbreak)


def simulate_plan(plan_ha: pd.DataFrame, zones=DEFAULT_ZONES, runs=10_000, seed=7) -> np.ndarray:
    """Simulated city profit of a plan (bn VND). One salinity year hits every zone at once.

    A single uniform draw per run sets every zone's scenario through its own probabilities,
    so a severe year is severe everywhere it can be; prices are shared; outbreaks are per zone.
    """
    rng = np.random.default_rng(seed)
    u = rng.random(runs)
    mult = _shocks(rng, runs)
    total = np.zeros(runs)
    for z in zones:
        scenario = np.searchsorted(np.cumsum(z.probabilities) / sum(z.probabilities), u, "right")
        scenario = np.minimum(scenario, 2)
        for use in USES:
            ha = plan_ha.loc[z.name, use] if z.name in plan_ha.index else 0
            if ha:
                outbreak = rng.random(runs) < OUTBREAK_RISK.get(use, 0)
                total += ha * profit_per_ha(use, scenario, mult, outbreak)
    return total / 1000


CRITERIA = ("Profit", "Downside risk", "Food security", "Resource use")
# True: more is better; False: less is better.
CRITERIA_BENEFIT = {
    "Profit": True,
    "Downside risk": False,
    "Food security": True,
    "Resource use": False,
}


def criteria_table(zone: Zone, runs=20_000) -> pd.DataFrame:
    """AHP inputs per suitable land use in a zone (per hectare).

    Profit: expected profit (million VND/ha). Downside risk: simulated chance of a loss.
    Food security: rice (t/ha). Resource use: water, labour and investment, each rescaled to
    0-1 over the five uses and averaged (0 = uses least).
    """

    def rescaled(coef):
        x = np.array([coef[u] for u in USES], dtype=float)
        return dict(zip(USES, (x - x.min()) / (x.max() - x.min()), strict=True))

    water, labour, invest = (
        rescaled(c) for c in (WATER_M3_HA, LABOUR_DAYS_HA, INVESTMENT_MILLION_HA)
    )
    ev = expected_profit(zone)
    rows = {
        u: {
            "Profit": ev[u],
            "Downside risk": float((simulate_per_ha(u, zone.probabilities, runs) < 0).mean()),
            "Food security": RICE_T_HA[u],
            "Resource use": (water[u] + labour[u] + invest[u]) / 3,
        }
        for u in zone.suitable
    }
    return pd.DataFrame.from_dict(rows, orient="index")
