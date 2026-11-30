"""Per-zone land-use plan for merged Cần Thơ City: payoffs, LP, goal seek and Monte Carlo.

Extends the 1,000 ha Sóc Trăng worked case (report Section 2.4, models/worked_case.py) to the
planning zones of decision D1 option C: the three former provinces, with Sóc Trăng split into a
transition band and a coastal band. The profit rule and the simulation are ported from the
group's case-model scripts (model.py, perha.py in the project files).

The numbers here are the group's illustrative assumptions. Where the warehouse has the data,
models/defaults.py replaces them: rice yields per season and former province (Zone.rice_yield_t_ha)
and the rice price volatility (PRICE_SD["rice"]). The app shows every input as editable.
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

# Rice yield per crop (t/ha): winter-spring, summer-autumn, autumn-winter (case model). Zones carry
# their own, from the warehouse when it is reachable.
CASE_YIELDS = (6.0, 5.0, 4.5)
SEASONS = ("winter_spring", "summer_autumn", "autumn_winter")
# ST25 rice in the rice-shrimp rotation (t/ha): a speciality variety the NSO tables do not report.
ST25_T_HA = 4.5

# Annual coefficients per hectare (case model, Step 4). RICE_T_HA holds the case yields; use
# rice_t_ha(use, zone) for a zone's own.
RICE_T_HA = {"A": 15.5, "B": 11, "C": 4.5, "D": 0, "E": 5}
WATER_M3_HA = {"A": 7500, "B": 4500, "C": 0, "D": 0, "E": 3000}
LABOUR_DAYS_HA = {"A": 117, "B": 78, "C": 150, "D": 217, "E": 233}
INVESTMENT_MILLION_HA = {"A": 0, "B": 0, "C": 30, "D": 150, "E": 15}


def profit_per_ha(use, scenario, mult=None, outbreak=False, yields=CASE_YIELDS):
    """Net profit (million VND/ha/year) of a land use; scenario is an index or an index array.

    mult holds price multipliers (rice, st, shrimp, veg), scalars or arrays; outbreak a bool
    or bool array. Arrays broadcast, so one call evaluates a whole simulation. yields are the
    normal-year rice yields per crop (winter-spring, summer-autumn, autumn-winter, t/ha); the
    scenario factors cut them in salinity years.
    """
    m = {"rice": 1, "st": 1, "shrimp": 1, "veg": 1, **(mult or {})}
    i = np.asarray(scenario)
    ws, sa, aw = yields

    def by(values):  # value per scenario
        return np.take(values, i)

    if use == "A":
        rice = ws * by([1, 0.46, 0]) + sa * by([1, 1, 0.8]) + aw
        return rice * PADDY * m["rice"] - 3 * RICE_COST
    if use == "B":
        rice = ws * by([1, 0.9, 0.5]) + sa * by([1, 1, 0.8])
        return rice * PADDY * m["rice"] - 2 * RICE_COST
    if use == "C":
        shrimp = 0.5 * by([0.7, 1, 1]) * np.where(outbreak, OUTBREAK_KEEP["C"], 1)
        rice = ST25_T_HA * by([1, 1, 0.8])
        return shrimp * SHRIMP * m["shrimp"] - 35 + rice * ST25 * m["st"] - 20
    if use == "D":
        shrimp = 2.0 * by([0.6, 1, 1]) * np.where(outbreak, OUTBREAK_KEEP["D"], 1)
        return shrimp * SHRIMP * m["shrimp"] - 150
    if use == "E":  # one summer-autumn rice crop, then vegetables
        rice = sa * by([1, 1, 0.8])
        return rice * PADDY * m["rice"] - RICE_COST + 120 * by([1, 0.8, 0.4]) * m["veg"] - 60
    raise ValueError(f"Unknown land use {use}")


def rice_t_ha(use, zone=None) -> float:
    """Rice per hectare in a normal year (t), with the zone's yields (case yields if no zone)."""
    ws, sa, aw = zone.rice_yield_t_ha if zone else CASE_YIELDS
    return {"A": ws + sa + aw, "B": ws + sa, "C": ST25_T_HA, "D": 0.0, "E": sa}[use]


# Share of each crop's normal-year rice left in the severe scenario, as in profit_per_ha.
_SEVERE_RICE = {"A": (0, 0.8, 1), "B": (0.5, 0.8, 0), "E": (0, 0.8, 0)}


def severe_rice_t_ha(use, zone=None) -> float:
    """Rice per hectare in the severe (2016-type) scenario (t), same cuts as profit_per_ha."""
    if use == "C":
        return ST25_T_HA * 0.8
    if use == "D":
        return 0.0
    y = zone.rice_yield_t_ha if zone else CASE_YIELDS
    return float(sum(k * t for k, t in zip(_SEVERE_RICE[use], y, strict=True)))


def set_price_volatility(**sd) -> dict[str, float]:
    """Set the sd of price shocks (e.g. rice=0.12 from the warehouse); return the old values."""
    old = {k: PRICE_SD[k] for k in sd}
    PRICE_SD.update(sd)
    return old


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
    rice_yield_t_ha: tuple[float, float, float] = CASE_YIELDS  # per crop, see CASE_YIELDS
    note: str = field(default="", compare=False)


def zone_from_dict(d: dict) -> Zone:
    """A Zone from its saved fields (dss.plan_run.zones stores them as JSON lists)."""
    tuples = {"probabilities", "suitable", "rice_yield_t_ha"}
    return Zone(**{k: tuple(v) if k in tuples else v for k, v in d.items()})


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


def with_outbreaks(use: str, scenario, yields=CASE_YIELDS) -> float:
    """Profit per hectare in a scenario, averaged over the chance of a disease outbreak."""
    risk = OUTBREAK_RISK.get(use, 0)
    return float(
        (1 - risk) * profit_per_ha(use, scenario, yields=yields)
        + risk * profit_per_ha(use, scenario, outbreak=True, yields=yields)
    )


# City-wide minimum rice output over the four 1,000 ha blocks (illustrative; the worked case
# asks 7,000 t from one block).
RICE_FLOOR_T = 35_000


def expected_profit(zone: Zone) -> dict[str, float]:
    """Expected profit per hectare of each use: zone's scenario probabilities and outbreak risk."""
    p = np.asarray(zone.probabilities) / sum(zone.probabilities)
    y = zone.rice_yield_t_ha
    return {u: float(sum(p[k] * with_outbreaks(u, k, y) for k in range(3))) for u in USES}


def severe_profit(zone: Zone | None = None) -> dict[str, float]:
    """Profit per hectare in the severe scenario, with outbreak risk (case yields if no zone)."""
    y = zone.rice_yield_t_ha if zone else CASE_YIELDS
    return {u: with_outbreaks(u, 2, y) for u in USES}


# AHP-P criterion -> the LP goal it weights (report eq. lp-weighted): f1 expected profit, f2
# severe-year profit (downside risk), f3 rice output, f4 fresh water saved (minus water used).
LP_GOALS = {
    "Profit": "expected",
    "Downside risk": "severe",
    "Food security": "rice",
    "Resource use": "water_saved",
}


def _goal_coefficients(zone: Zone, goal: str) -> dict[str, float]:
    """Per-hectare coefficient of one LP goal for each suitable use of a zone."""
    if goal == "expected":
        values = expected_profit(zone)
    elif goal == "severe":
        values = severe_profit(zone)
    elif goal == "rice":
        values = {u: rice_t_ha(u, zone) for u in USES}
    elif goal == "water_saved":
        values = {u: -float(WATER_M3_HA[u]) for u in USES}
    else:
        raise ValueError(f"Unknown objective {goal}")
    return {u: values[u] for u in zone.suitable}


def goal_value(plan_ha: pd.DataFrame, zones, goal: str) -> float:
    """Value of one LP goal (f1-f4) for a plan of hectares per zone and use."""
    return float(
        sum(
            plan_ha.loc[z.name, u] * c
            for z in zones
            for u, c in _goal_coefficients(z, goal).items()
            if z.name in plan_ha.index
        )
    )


def goal_scales(zones, rice_floor_t) -> dict[str, float]:
    """|f_k*|: the best value of each goal optimised alone, to put the goals on one scale.

    When a best value is 0 (e.g. no fresh water needed at all), the goal is scaled by the largest
    value it takes at the other goals' optima instead, so it cannot dominate the sum.
    """
    best, plans = {}, {}
    for goal in LP_GOALS.values():
        res = optimise(zones, rice_floor_t, goal)
        best[goal], plans[goal] = abs(res["objective_million"]), res["plan_ha"]
    scales = {}
    for goal, b in best.items():
        if b > 1e-6:
            scales[goal] = b
        else:
            other = max(abs(goal_value(p, zones, goal)) for p in plans.values())
            scales[goal] = other if other > 1e-6 else 1.0
    return scales


def _build(zones, rice_floor_t, objective, weights=None, scales=None):
    """LP over x[zone, use]; objective is 'expected', 'severe', 'rice', 'water_saved' or
    'weighted' (AHP-P weights by criterion, see LP_GOALS, each goal divided by scales[goal])."""
    prob = pulp.LpProblem("zone_plan", pulp.LpMaximize)
    x = {
        (z.name, u): pulp.LpVariable(f"x_{i}_{u}", lowBound=0)
        for i, z in enumerate(zones)
        for u in z.suitable
    }
    coef = {}
    for z in zones:
        if objective == "weighted":
            per_goal = {
                c: _goal_coefficients(z, g) for c, g in LP_GOALS.items() if weights.get(c, 0)
            }
            for u in z.suitable:
                coef[z.name, u] = sum(
                    weights[c] * per_goal[c][u] / scales[LP_GOALS[c]] for c in per_goal
                )
        else:
            for u, v in _goal_coefficients(z, objective).items():
                coef[z.name, u] = v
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
    by_name = {z.name: z for z in zones}
    prob += (
        pulp.lpSum(rice_t_ha(u, by_name[z]) * x[z, u] for z, u in x) >= rice_floor_t,
        "rice_floor",
    )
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


def optimise(
    zones=DEFAULT_ZONES, rice_floor_t=RICE_FLOOR_T, objective="expected", weights=None
) -> dict:
    """Best plan: hectares per zone and use, its value and the rice floor's shadow price.

    objective 'weighted' maximises the AHP-P weighted sum of the four goals (report eq.
    lp-weighted); weights maps the AHP-P criteria (LP_GOALS) to weights. Its objective value is
    a unitless score (1 would mean every goal at its own best at once).
    Raises ValueError when the limits cannot all be met (for example a rice floor too high).
    """
    scales = None
    if objective == "weighted":
        if not weights:
            raise ValueError("The weighted objective needs AHP-P weights")
        unknown = set(weights) - set(LP_GOALS)
        if unknown:
            raise ValueError(f"Not AHP-P criteria: {sorted(unknown)}")
        scales = goal_scales(zones, rice_floor_t)
    prob, x = _build(zones, rice_floor_t, objective, weights, scales)
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[prob.status] != "Optimal":
        raise ValueError(f"No feasible plan ({pulp.LpStatus[prob.status]})")
    plan = _plan_frame(zones, {k: v.value() or 0.0 for k, v in x.items()})
    result = {
        "plan_ha": plan.round(1),
        "objective_million": pulp.value(prob.objective),
        # Profit lost per extra tonne of rice required (million VND/t); 0 if the floor is slack.
        # For the weighted objective it is in score units instead.
        "rice_floor_shadow_price": -prob.constraints["rice_floor"].pi,
    }
    if scales is not None:
        result["scales"] = scales
    return result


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
    by_name = {z.name: z for z in zones}
    severe = {z.name: severe_profit(z) for z in zones}
    ev = {z.name: expected_profit(z) for z in zones}
    cells = [(z, u, plan_ha.loc[z, u]) for z in plan_ha.index for u in plan_ha.columns]
    return pd.Series(
        {
            "Expected profit (bn VND)": sum(ha * ev[z][u] for z, u, ha in cells) / 1000,
            "Severe-year profit (bn VND)": sum(ha * severe[z][u] for z, u, ha in cells) / 1000,
            "Rice (t)": sum(ha * rice_t_ha(u, by_name[z]) for z, u, ha in cells),
            "Fresh water (million m3)": sum(ha * WATER_M3_HA[u] for z, u, ha in cells) / 1e6,
            "Shrimp-only area (ha)": plan_ha["D"].sum(),
            "Severe-year rice (t)": sum(ha * severe_rice_t_ha(u, by_name[z]) for z, u, ha in cells),
        }
    )


def _shocks(rng, runs):
    return {k: rng.normal(1, sd, runs) for k, sd in PRICE_SD.items()}


def simulate_per_ha(
    use: str, probabilities, runs=20_000, seed=11, yields=CASE_YIELDS
) -> np.ndarray:
    """Simulated profit per hectare of one use: scenario, prices and outbreaks drawn per run."""
    rng = np.random.default_rng(seed)
    scenario = rng.choice(3, size=runs, p=np.asarray(probabilities) / sum(probabilities))
    outbreak = rng.random(runs) < OUTBREAK_RISK.get(use, 0)
    return profit_per_ha(use, scenario, _shocks(rng, runs), outbreak, yields)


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
                total += ha * profit_per_ha(use, scenario, mult, outbreak, z.rice_yield_t_ha)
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
    y = zone.rice_yield_t_ha
    sims = {u: simulate_per_ha(u, zone.probabilities, runs, yields=y) for u in zone.suitable}
    rows = {
        u: {
            "Profit": ev[u],
            "Downside risk": float((sims[u] < 0).mean()),
            "Food security": rice_t_ha(u, zone),
            "Resource use": (water[u] + labour[u] + invest[u]) / 3,
        }
        for u in zone.suitable
    }
    return pd.DataFrame.from_dict(rows, orient="index")


# Rules of thumb the Department could follow without the DSS: each zone is filled with the
# first suitable use in the list until a limit stops it, then the next one. Land no use can
# take within the limits is left fallow.
RICE_FIRST_ORDER = ("A", "B", "E", "C")  # most rice per hectare first
SHRIMP_FIRST_ORDER = ("D", "C", "B", "E")  # most profit per hectare in brackish zones first


def rule_plan(zones, order, honour_shrimp_cap=True, keep=None) -> pd.DataFrame:
    """A plan filled use by use in `order` within every zone limit (land, fresh water, labour,
    investment, rice-shrimp cap and, unless honour_shrimp_cap is False, the shrimp-only cap).

    Zones in `keep` (name -> row of hectares) are copied unchanged.
    """
    values = {}
    for z in zones:
        if keep is not None and z.name in keep:
            values.update({(z.name, u): float(keep[z.name][u]) for u in USES})
            continue
        left = {
            "land": z.area_ha,
            "water": z.water_m3,
            "labour": z.labour_days,
            "investment": z.investment_million,
        }
        need = {"water": WATER_M3_HA, "labour": LABOUR_DAYS_HA, "investment": INVESTMENT_MILLION_HA}
        for u in order:
            if u not in z.suitable:
                continue
            bounds = [left["land"]]
            bounds += [left[r] / coef[u] for r, coef in need.items() if coef[u] > 0]
            if u == "C":
                bounds.append(z.rice_shrimp_cap_ha)
            if u == "D" and honour_shrimp_cap:
                bounds.append(z.shrimp_only_cap_share * z.area_ha)
            ha = max(0.0, float(np.floor(min(bounds) + 1e-6)))  # whole ha, never over a limit
            values[z.name, u] = ha
            left["land"] -= ha
            for r, coef in need.items():
                left[r] -= ha * coef[u]
    return _plan_frame(zones, values).fillna(0.0)


def candidate_plans(zones=DEFAULT_ZONES, rice_floor_t=RICE_FLOOR_T) -> dict[str, pd.DataFrame]:
    """The plans the Department compares: the LP's, and two rules of thumb (see rule_plan).

    'Shrimp wherever possible' keeps the LP plan in the fresh-water zones and fills the brackish
    ones with shrimp first, as far as land, labour and investment allow; it ignores only the
    environmental cap on shrimp-only area, the policy the comparison is about.
    'Rice first' fills every zone with its most intensive rice use first, within all limits;
    it is the G1 baseline, the plan the zones would follow without the DSS.
    Neither rule needs to meet the rice floor.
    """
    recommended = optimise(zones, rice_floor_t)["plan_ha"]
    fresh = {z.name: recommended.loc[z.name] for z in zones if "D" not in z.suitable}
    return {
        "Recommended (LP)": recommended,
        "Shrimp wherever possible": rule_plan(
            zones, SHRIMP_FIRST_ORDER, honour_shrimp_cap=False, keep=fresh
        ),
        "Rice first": rule_plan(zones, RICE_FIRST_ORDER),
    }


RESOURCES = {
    "fresh water": (WATER_M3_HA, "water_m3"),
    "labour": (LABOUR_DAYS_HA, "labour_days"),
    "investment": (INVESTMENT_MILLION_HA, "investment_million"),
}


def resource_shares(plan_ha: pd.DataFrame, zones=DEFAULT_ZONES) -> pd.DataFrame:
    """Share of each zone's fresh water, labour and investment limit a plan uses (1 = all)."""
    rows = {}
    for z in zones:
        row = {}
        for name, (coef, limit) in RESOURCES.items():
            used = sum(plan_ha.loc[z.name, u] * coef[u] for u in USES)
            available = getattr(z, limit)
            row[name] = used / available if available else (np.inf if used else 0.0)
        rows[z.name] = row
    return pd.DataFrame.from_dict(rows, orient="index")


def limit_breaches(plan_ha: pd.DataFrame, zones=DEFAULT_ZONES) -> list[str]:
    """The zone limits a plan exceeds, e.g. 'Sóc Trăng coastal: fresh water 450%'.

    Covers fresh water, labour, investment and the rice-shrimp and shrimp-only caps.
    """
    shares = resource_shares(plan_ha, zones)
    out = [
        f"{zone}: {name} {share:.0%}"
        for zone, row in shares.iterrows()
        for name, share in row.items()
        if share > 1.005  # plans are rounded to 0.1 ha
    ]
    for z in zones:
        caps = {
            "rice-shrimp cap": ("C", z.rice_shrimp_cap_ha),
            "shrimp-only cap": ("D", z.shrimp_only_cap_share * z.area_ha),
        }
        for name, (use, cap) in caps.items():
            ha = float(plan_ha.loc[z.name, use])
            if ha > cap + 0.5:
                out.append(
                    f"{z.name}: {name} {ha / cap:.0%}"
                    if cap
                    else f"{z.name}: {name} (0 ha allowed)"
                )
    return out


def plan_criteria(plans: dict[str, pd.DataFrame], zones=DEFAULT_ZONES, runs=10_000) -> pd.DataFrame:
    """AHP inputs for whole plans, one row per plan (same criteria as criteria_table).

    Profit: expected city profit (bn VND/year). Downside risk: profit at risk, how far the worst
    5% of simulated years fall below the expected profit (bn VND; the chance of a city-wide loss
    is near zero for every plan within the limits, so it would not tell the plans apart).
    Food security: rice in a normal year (t). Resource use: share of each zone's fresh water,
    labour and investment limit used, averaged over zones and resources (above 1
    means the plan needs more than the zones have).
    """
    rows = {}
    for name, plan in plans.items():
        summary = plan_summary(plan, zones)
        sims = simulate_plan(plan, zones, runs)
        rows[name] = {
            "Profit": summary["Expected profit (bn VND)"],
            "Downside risk": float(np.mean(sims) - np.percentile(sims, 5)),
            "Food security": summary["Rice (t)"],
            "Resource use": float(resource_shares(plan, zones).to_numpy().mean()),
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def convergence(
    plan_ha: pd.DataFrame, zones=DEFAULT_ZONES, runs=(1_000, 5_000, 10_000, 20_000), seeds=range(20)
) -> pd.DataFrame:
    """How much the simulated mean and worst 5% move between seeds, per number of runs.

    One row per run count: the average over the seeds, and the sd over the seeds as a share of
    that average (the run-to-run noise a user would see).
    """
    rows = {}
    for n in runs:
        sims = [simulate_plan(plan_ha, zones, n, seed) for seed in seeds]
        mean = np.array([s.mean() for s in sims])
        p5 = np.array([np.percentile(s, 5) for s in sims])
        rows[n] = {
            "mean (bn VND)": mean.mean(),
            "mean sd (share)": mean.std(ddof=1) / abs(mean.mean()),
            "worst 5% (bn VND)": p5.mean(),
            "worst 5% sd (share)": p5.std(ddof=1) / abs(p5.mean()),
        }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("runs")
