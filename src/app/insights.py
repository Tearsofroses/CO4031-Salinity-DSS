"""Generated sentences and KPI checks for the pages. Owner: Member 1.

Every figure in a sentence is computed here at run time from the warehouse marts or from
models/, never typed in. No Streamlit calls, so the logic is tested in tests/test_insights.py.
KPI ids G1-G4 follow report Table tab:goals-kpis.
"""

import numpy as np
import pandas as pd
import pulp

from models.zone_plan import (
    LABOUR_DAYS_HA,
    USE_NAMES,
    WATER_M3_HA,
    _build,
    goal_scales,
    optimise,
    plan_summary,
)

LOSS_TARGET = 0.15  # G2: chance of a loss at most 15%
TOL = 1e-6


def use_name(u: str) -> str:
    """Land use in running text: 'D Shrimp only' -> 'shrimp only'."""
    return {"B": "two early rice crops"}.get(u, USE_NAMES[u][2:].lower())


def pct(x: float) -> str:
    return f"{x:+.1%}".replace("-", "−")


# --- KPIs ------------------------------------------------------------------------------------


def limit_breaches(plan: pd.DataFrame, zones) -> list[str]:
    """G4: zones where the plan uses more land, fresh water or labour than available, or goes
    over the rice-shrimp or shrimp-only cap."""
    out = []
    for z in zones:
        row = plan.loc[z.name]
        used = {
            "land": (row.sum(), z.area_ha, "ha"),
            "fresh water": (
                sum(ha * WATER_M3_HA[u] for u, ha in row.items()) / 1e6,
                z.water_m3 / 1e6,
                "M m³",
            ),
            "labour": (sum(ha * LABOUR_DAYS_HA[u] for u, ha in row.items()), z.labour_days, "days"),
        }
        for name, (value, limit, unit) in used.items():
            if value > limit * 1.001 + TOL:  # plans are rounded to 0.1 ha
                out.append(f"{z.name} {name} {value:,.1f} of {limit:,.1f} {unit}")
        caps = {
            "rice-shrimp area": ("C", z.rice_shrimp_cap_ha),
            "shrimp-only area": ("D", z.shrimp_only_cap_share * z.area_ha),
        }
        for name, (use, cap) in caps.items():
            if row[use] > cap + 0.5:
                out.append(f"{z.name} {name} {row[use]:,.1f} of {cap:,.1f} ha cap")
    return out


def kpi_checks(
    plan: pd.DataFrame,
    zones,
    rice_floor_t: float,
    sims: np.ndarray,
    baseline_profit_bn: float | None = None,
    baseline_name: str = "Rice first",
) -> pd.DataFrame:
    """G1-G4 for one plan: value, target and pass (True/False, None when only reported)."""
    s = plan_summary(plan, zones)
    loss = float((sims < 0).mean())
    breaches = limit_breaches(plan, zones)
    water_cap = sum(z.water_m3 for z in zones) / 1e6
    rows = [
        {
            "KPI": "G1 Farm income",
            "Value": f"{s['Expected profit (bn VND)']:,.1f} bn VND expected profit",
            "Target": (
                f"above {baseline_name} ({baseline_profit_bn:,.1f} bn VND)"
                if baseline_profit_bn is not None
                else "reported"
            ),
            "Pass": (
                None
                if baseline_profit_bn is None
                else bool(s["Expected profit (bn VND)"] > baseline_profit_bn + TOL)
            ),
        },
        {
            "KPI": "G2 Risk",
            "Value": f"{loss:.1%} chance of a loss; worst 5% of years "
            f"{np.percentile(sims, 5):,.1f} bn VND",
            "Target": f"chance of a loss ≤ {LOSS_TARGET:.0%}",
            "Pass": bool(loss <= LOSS_TARGET),
        },
        {
            "KPI": "G3 Food security",
            "Value": f"{s['Rice (t)']:,.0f} t rice",
            "Target": f"≥ city floor {rice_floor_t:,.0f} t",
            "Pass": bool(s["Rice (t)"] >= rice_floor_t - 1),
        },
        {
            "KPI": "G4 Land, water, labour",
            "Value": f"{s['Fresh water (million m3)']:,.1f} of {water_cap:,.1f} M m³ fresh water; "
            + ("over: " + "; ".join(breaches) if breaches else "every zone within its limits"),
            "Target": "within each zone's land, water, labour and area caps",
            "Pass": not breaches,
        },
    ]
    return pd.DataFrame(rows)


def kpi_verdict(name: str, checks: pd.DataFrame) -> str:
    """One sentence: which KPIs a plan meets and which it fails."""
    failed = checks.loc[checks.Pass.eq(False), "KPI"].str.split().str[0].tolist()
    met = checks.loc[checks.Pass.eq(True), "KPI"].str.split().str[0].tolist()
    if not failed:
        return f"**{name}** meets every target checked ({', '.join(met)})."
    return f"**{name}** fails {', '.join(failed)}" + (f"; meets {', '.join(met)}." if met else ".")


# --- LP explanations -------------------------------------------------------------------------

# Constraint name prefix -> (label, unit of the extra resource, factor from model units).
LIMITS = {
    "land": ("land", "ha", 1),
    "water": ("fresh water", "1,000 m³", 1000),
    "labour": ("labour", "day", 1),
    "investment": ("investment budget", "million VND", 1),
    "rice_shrimp_cap": ("rice-shrimp cap", "ha", 1),
    "shrimp_cap": ("shrimp-only cap", "ha", 1),
}


def binding_limits(
    zones, rice_floor_t, objective="expected", weights=None
) -> dict[str, list[tuple]]:
    """Per zone, the limits the LP uses up: (label, value of one more unit, unit), best first.

    Re-solves the same LP as models.zone_plan.optimise and reads each constraint's slack and
    dual value (pi): a limit binds when its slack is zero, and pi is the profit (million VND)
    one more unit of it would add. With the AHP-weighted objective pi is in score units, not
    VND, so only the binding limits are reported (value 0).
    """
    scales = goal_scales(zones, rice_floor_t) if objective == "weighted" else None
    prob, _ = _build(zones, rice_floor_t, objective, weights, scales)
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    out = {z.name: [] for z in zones}
    for name, c in prob.constraints.items():
        prefix, _, i = name.rpartition("_")
        if prefix not in LIMITS or abs(c.slack) > 1e-4:
            continue
        label, unit, factor = LIMITS[prefix]
        worth = 0.0 if objective == "weighted" else max(c.pi, 0.0) * factor
        out[zones[int(i)].name].append((label, worth, unit))
    for v in out.values():
        v.sort(key=lambda t: -t[1])
    return out


def why_lines(
    plan: pd.DataFrame, zones, rice_floor_t, objective="expected", weights=None
) -> list[str]:
    """One sentence per zone: what the LP plants there and which limits stop it doing more."""
    limits = binding_limits(zones, rice_floor_t, objective, weights)
    lines = []
    for z in zones:
        row = plan.loc[z.name]
        mix = ", ".join(
            f"{ha:,.0f} ha {use_name(u)}"
            for u, ha in row.sort_values(ascending=False).items()
            if ha
        )
        bound = limits[z.name]
        if bound:
            worth = "; ".join(f"{label} {v:,.2f} per {unit}" for label, v, unit in bound if v > TOL)
            why = "Limits used up: " + ", ".join(label for label, _, _ in bound) + "."
            if worth:
                why += f" One more unit would add (million VND): {worth}."
        else:
            why = "No limit is used up: this mix simply earns the most here."
        lines.append(f"**{z.name}**: {mix or 'nothing planted'}. {why}")
    return lines


def floor_cost_sentence(zones, rice_floor_t, objective, objective_million, step=5_000) -> str:
    """Rice floor in policy terms, by re-solving with a higher floor (exact, not the dual)."""
    try:
        higher = optimise(zones, rice_floor_t + step, objective)["objective_million"]
    except ValueError:
        return f"A floor {step:,} t higher cannot be met with these limits."
    cost = (objective_million - higher) / 1000
    if cost < TOL:
        return f"Raising the floor by {step:,} t would cost nothing: the plan already grows it."
    return f"Raising the floor by {step:,} t would cost about {cost:,.1f} bn VND a year."


def tradeoff_curve(zones, best_profit_bn: float, points=10) -> pd.DataFrame:
    """Goal seek along the frontier: the most rice for profit targets from 0 to the best."""
    from models.zone_plan import max_rice_for_profit

    rows = []
    targets = np.linspace(0, best_profit_bn, points + 1)
    targets[-1] -= 1e-3  # the exact optimum can fail the solver's tolerance
    for target in targets:
        try:
            rice = max_rice_for_profit(zones, target * 1000)["rice_t"]
        except ValueError:
            continue
        rows.append({"profit_bn": float(target), "rice_t": float(rice)})
    return pd.DataFrame(rows)


def tradeoff_sentence(curve: pd.DataFrame, rice_at_best_t: float, give_up=0.10) -> str:
    """How much rice giving up a share of the best expected profit buys."""
    best = curve.profit_bn.max()
    rice = float(np.interp(best * (1 - give_up), curve.profit_bn, curve.rice_t))
    return (
        f"Giving up {give_up:.0%} of the best expected profit ({best * give_up:,.1f} bn VND) "
        f"lets the city grow up to {rice:,.0f} t of rice, {rice - rice_at_best_t:,.0f} t more "
        f"than the most profitable plan ({rice_at_best_t:,.0f} t). The curve bends down: each "
        "extra tonne costs more profit than the one before."
    )


# --- Risk ------------------------------------------------------------------------------------


def per_ha_sentence(stats: pd.DataFrame, zone_name: str) -> str:
    """Name the highest-earning, the safest and the riskiest land use in a zone."""
    mean, loss, worst = stats.columns[:3]
    top = stats[mean].idxmax()
    safest = stats.sort_values([loss, worst], ascending=[True, False]).index[0]
    risky = stats.sort_values([loss, worst], ascending=[False, True]).index[0]
    text = (
        f"In {zone_name}, **{top[2:]}** earns the most on average "
        f"({stats.loc[top, mean]:,.0f} million VND/ha)"
    )
    if risky == top and stats.loc[top, loss] > 0:
        text += (
            f" but is also the riskiest: it loses money in {stats.loc[top, loss]:.0%} of runs "
            f"and the worst 5% lose {-stats.loc[top, worst]:,.0f} million VND/ha or more"
        )
    elif stats.loc[risky, loss] > 0:
        text += f"; the riskiest is **{risky[2:]}** ({stats.loc[risky, loss]:.0%} chance of a loss)"
    text += (
        f". The safest is **{safest[2:]}** ({stats.loc[safest, loss]:.0%} chance of a loss, "
        f"worst 5% {stats.loc[safest, worst]:,.0f} million VND/ha)."
    )
    return text


# --- AHP -------------------------------------------------------------------------------------


def weights_sentence(weights: dict[str, float]) -> str:
    ranked = sorted(weights.items(), key=lambda kv: -kv[1])
    (a, wa), (b, wb), *rest = ranked
    tail = " and ".join(f"{c} {w:.0%}" for c, w in rest)
    if round(wa, 2) == round(wb, 2):
        head = f"Your judgements put **{a}** and **{b}** first ({wa:.0%} each)"
    else:
        head = f"Your judgements put **{a}** first ({wa:.0%}) and **{b}** second ({wb:.0%})"
    return f"{head}; {tail}."


def most_inconsistent_pair(matrix: np.ndarray, weights: list[float], criteria) -> str:
    """The judgement furthest from what the weights imply (largest |log(a_ij w_j / w_i)|)."""
    a = np.asarray(matrix, dtype=float)
    w = np.asarray(weights, dtype=float)
    n = len(w)
    i, j = max(
        ((i, j) for i in range(n) for j in range(i + 1, n)),
        key=lambda ij: abs(np.log(a[ij] * w[ij[1]] / w[ij[0]])),
    )
    implied = w[i] / w[j]
    return (
        f"The most inconsistent pair is **{criteria[i]} vs {criteria[j]}**: your slider says "
        f"{_ratio(a[i, j])}, but your other judgements imply about {_ratio(implied)}. "
        "Move that slider first."
    )


def _ratio(r: float) -> str:
    return f"{r:.1f}× as important" if r >= 1 else f"1/{1 / r:.1f} as important"


# --- OLAP ------------------------------------------------------------------------------------


def yield_change(rice: pd.DataFrame, by: str, year: int, base=3) -> pd.Series:
    """Yield in a year vs the mean yield of the previous base years, per group (share)."""
    years = rice[rice.year.between(year - base, year)]
    agg = years.groupby([by, "year"])[["production_kt", "planted_area_kha"]].sum()
    y = (agg.production_kt / agg.planted_area_kha).unstack("year")
    if year not in y or y.shape[1] < base + 1:
        return pd.Series(dtype=float)
    return (y[year] / y.drop(columns=year).mean(axis=1) - 1).dropna()


def yield_sentence(rice: pd.DataFrame, by: str, season_label: str) -> str:
    parts = []
    for year in (2016, 2020):
        ch = yield_change(rice, by, year)
        if ch.empty:
            continue
        ch = ch.sort_values()
        listed = ", ".join(f"{g} {pct(v)}" for g, v in ch.items())
        parts.append(f"in **{year}** yield vs its previous 3-year mean: {listed}")
    if not parts:
        return "No severe year (2016, 2020) with three earlier years in the data for this slice."
    return (
        f"{season_label}: " + "; ".join(parts) + ". These measured changes are "
        "the check on the severe scenario's rice loss (G5: salinity losses)."
    )


def trend_sentence(series: pd.DataFrame, by: str, label: str, start=2010) -> str:
    """Change of a measure from start (or the first later year) to the latest year, per group."""
    parts = []
    for g, d in series[series.year >= start].groupby(by):
        d = d.sort_values("year")
        if len(d) < 2 or not d.value.iloc[0]:
            continue
        first, last = d.iloc[0], d.iloc[-1]
        parts.append(
            f"{g} {_num(first.value)} in {first.year} → {_num(last.value)} in {last.year} "
            f"({pct(last.value / first.value - 1)})"
        )
    if not parts:
        return f"Not enough years since {start} to show a trend."
    return f"{label}: " + "; ".join(parts) + "."


def _num(x: float) -> str:
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:,.1f}"


def dry_season_sentence(season: pd.DataFrame, place: str, year=2016) -> str:
    """A severe dry season against the median of all seasons at a weather point."""
    if year not in set(season.dry_season_year):
        return ""
    row = season.set_index("dry_season_year").loc[year]
    med_rain, med_dry = season.rain_mm.median(), season.dry_days.median()
    # Same rule as models.defaults: rain at most 2016's or dry days at least 2016's.
    as_dry = int(((season.rain_mm <= row.rain_mm) | (season.dry_days >= row.dry_days)).sum())
    first, last = season.dry_season_year.min(), season.dry_season_year.max()
    return (
        f"At {place}, the {year} dry season had {row.rain_mm:,.0f} mm of rain, "
        f"{pct(row.rain_mm / med_rain - 1)} against the {first}–{last} median of "
        f"{med_rain:,.0f} mm, and {row.dry_days:,.0f} days under 1 mm (median {med_dry:,.0f}). "
        f"At this point {as_dry} of {len(season)} seasons were at least as dry (rain at most, "
        f"or dry days at least, {year}'s): compare with the severe-year probability on the Crop "
        "Plan Optimizer."
    )


def dry_months_sentence(months: pd.DataFrame, year: int, threshold=10) -> str:
    dry = months[months.rain_mm < threshold]
    if dry.empty:
        return f"No month of the {year} dry season had under {threshold} mm of rain."
    return (
        f"{len(dry)} of the {len(months)} months of the {year} dry season had under "
        f"{threshold} mm of rain (highlighted), from {dry.month.iloc[0]} to {dry.month.iloc[-1]}."
    )


def price_stats(prices: pd.DataFrame) -> pd.DataFrame:
    """Per market: mean, min, max and the sd of year-to-year changes of the annual mean price.

    Only years with all 12 months count for the annual mean, so the volatility is comparable
    with the annual price shock the Risk Simulator draws.
    """
    rows = {}
    for market, d in prices.groupby("market"):
        d = d.assign(year=pd.to_datetime(d.date).dt.year)
        full = d.groupby("year").filter(lambda g: len(g) == 12).groupby("year").price_vnd_per_kg
        annual = full.mean()
        change = np.log(annual).diff().dropna()
        rows[market] = {
            "Months": len(d),
            "From": str(pd.to_datetime(d.date).min().date())[:7],
            "To": str(pd.to_datetime(d.date).max().date())[:7],
            "Mean (VND/kg)": d.price_vnd_per_kg.mean(),
            "Min (VND/kg)": d.price_vnd_per_kg.min(),
            "Max (VND/kg)": d.price_vnd_per_kg.max(),
            "Year-to-year sd": change.std() if len(change) >= 3 else np.nan,
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def price_sentence(stats: pd.DataFrame, model_sd: float) -> str:
    s = stats.dropna(subset=["Year-to-year sd"])
    if s.empty:
        return ""
    longest = s["Months"].idxmax()
    r = s.loc[longest]
    return (
        f"{longest} has the longest series ({r.From} to {r.To}): mean {r['Mean (VND/kg)']:,.0f} "
        f"VND/kg, between {r['Min (VND/kg)']:,.0f} and {r['Max (VND/kg)']:,.0f}. Its annual "
        f"mean price moves by {r['Year-to-year sd']:.0%} a year (sd of year-to-year changes); "
        f"the Risk Simulator draws rice price shocks with an sd of {model_sd:.0%}."
    )


def gap_sentence(gaps: pd.DataFrame) -> str:
    """Which KPIs miss their target and by how much (rows of marts.mart_kpi_gap)."""
    numeric = gaps.dropna(subset=["current_value", "target_value"])
    missed = numeric[numeric.met == False]  # noqa: E712 (met is a nullable boolean)
    met = numeric[numeric.met == True]  # noqa: E712
    word = {"at_most": "at most", "at_least": "at least"}

    def one(r) -> str:
        goal = r.kpi_code.split("_")[0]
        return (
            f"{goal} {r.kpi.lower()} was {r.current_value:g} {r.unit} ({r.period}, {r.scope}) "
            f"against {word.get(r.direction, '')} {r.target_value:g}"
        )

    text = f"{len(missed)} of the {len(numeric)} measured values miss their target"
    if len(missed):
        text += ": " + "; ".join(one(r) for r in missed.itertuples())
    if len(met):
        text += ". Met: " + "; ".join(one(r) for r in met.itertuples())
    qualitative = gaps[gaps.current_value.isna()].kpi_code.str.split("_").str[0].unique()
    if len(qualitative):
        text += f". No number for {', '.join(qualitative)}"
    return text + "."


# --- Gap closure: does the plan move each KPI towards its target? ------------------------------


def _today(gaps: pd.DataFrame | None, goal: str) -> str:
    """The city's measured gap for one goal (marts.mart_kpi_gap), as short text."""
    if gaps is None:
        return "warehouse not reachable"
    rows = gaps[gaps.kpi_code.str.startswith(goal + "_")].dropna(subset=["current_value"])
    if rows.empty:
        return "not measured"
    word = {"at_most": "≤", "at_least": "≥"}
    return "; ".join(
        f"{r.current_value:g} vs {word.get(r.direction, '')} {r.target_value:g} {r.unit}, "
        f"{'met' if r.met else 'missed'} ({r.period.split(' (')[0]})"
        for r in rows.itertuples()
    )


def gap_closure(
    summaries: dict[str, pd.Series],
    sims: dict[str, np.ndarray],
    rec: str,
    baseline: str,
    rice_floor_t: float,
    water_m3: float,
    gaps: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """For each goal: the city's gap today, and the same KPI in the model for the baseline
    (rice first, the practice without the DSS) and for the recommended plan.

    'Meets target' is True when the plan is on the right side of the model target, False when
    it is not, and None when the KPI is not modelled. The model covers four illustrative
    1,000 ha zones, not the whole city.
    """
    s_rec, s_base = summaries[rec], summaries[baseline]

    def lost(s: pd.Series) -> float:  # rice lost in a severe year, share of normal-year rice
        return 1 - s["Severe-year rice (t)"] / s["Rice (t)"] if s["Rice (t)"] else 0.0

    def tail(name: str) -> float:
        return float(np.percentile(sims[name], 5))

    water_cap = water_m3 / 1e6
    rows = [
        (
            "G1 Farm income",
            "Expected profit (bn VND/year)",
            "above rice first",
            s_base["Expected profit (bn VND)"],
            s_rec["Expected profit (bn VND)"],
            True,
            bool(s_rec["Expected profit (bn VND)"] > s_base["Expected profit (bn VND)"] + TOL),
        ),
        (
            "G2 Risk",
            "Worst 5% of years (bn VND); chance of a loss",
            f"chance of a loss ≤ {LOSS_TARGET:.0%}",
            tail(baseline),
            tail(rec),
            True,
            bool((sims[rec] < 0).mean() <= LOSS_TARGET),
        ),
        (
            "G3 Food security",
            "Rice in a normal year (t)",
            f"≥ floor {rice_floor_t:,.0f} t",
            s_base["Rice (t)"],
            s_rec["Rice (t)"],
            True,
            bool(s_rec["Rice (t)"] >= rice_floor_t - 1),
        ),
        (
            "G4 Resources",
            "Fresh water used (M m³)",
            f"≤ {water_cap:,.1f} M m³ available",
            s_base["Fresh water (million m3)"],
            s_rec["Fresh water (million m3)"],
            False,
            bool(s_rec["Fresh water (million m3)"] <= water_cap + 1e-6),
        ),
        (
            "G5 Salinity losses",
            "Rice lost in a severe year (% of normal-year rice)",
            "≤ 1% (city target)",
            100 * lost(s_base),
            100 * lost(s_rec),
            False,
            bool(100 * lost(s_rec) <= 1),
        ),
    ]
    out = []
    for goal, kpi, target, base, plan, higher_better, closes in rows:
        better = plan > base + TOL if higher_better else plan < base - TOL
        out.append(
            {
                "Goal": goal,
                "City today": _today(gaps, goal.split()[0]),
                "KPI in the model": kpi,
                "Model target": target,
                "Rice first": base,
                "Recommended": plan,
                "Better than rice first": bool(better),
                "Meets target": closes,
            }
        )
    out.append(
        {
            "Goal": "G6 Plan followed",
            "City today": _today(gaps, "G6"),
            "KPI in the model": "not modelled: the app shows the reasons for each plan",
            "Model target": "≤ 5% off the plan",
            "Rice first": np.nan,
            "Recommended": np.nan,
            "Better than rice first": None,
            "Meets target": None,
        }
    )
    return pd.DataFrame(out)


def gap_closure_sentence(table: pd.DataFrame, rec: str) -> str:
    """Which gaps the recommended plan closes, narrows or leaves open."""
    modelled = table.dropna(subset=["Recommended"])
    flag = modelled["Better than rice first"].astype(bool)
    better = modelled[flag].Goal.str.split().str[0].tolist()
    worse = modelled[~flag].Goal.str.split().str[0].tolist()
    g5 = table.set_index(table.Goal.str.split().str[0]).loc["G5"]
    text = (
        f"Against rice first, **{rec}** moves {', '.join(better) or 'no KPI'} towards the target"
        + (
            f" and gives up some {', '.join(worse)}"
            + (
                " while still meeting its target"
                if modelled[~flag]["Meets target"].fillna(False).all()
                else ""
            )
            if worse
            else ""
        )
        + f". Salinity losses (G5) fall from {g5['Rice first']:.0f}% to "
        f"{g5['Recommended']:.0f}% of normal-year rice in a severe year: "
    )
    text += (
        "the plan meets the 1% target."
        if g5["Meets target"]
        else "the plan narrows this gap but cannot close it alone; the rest needs sowing dates, "
        "storage and sluices, which the plan does not decide."
    )
    return text + " G6 (plan followed) is not modelled; the app addresses it by showing why."
