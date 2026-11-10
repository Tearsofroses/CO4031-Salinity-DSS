"""Crop Plan Optimizer page. Owner: Member 4.

LP allocation per zone (models.zone_plan) with what-if inputs and goal seek.
"""

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.defaults import suggested_severe_probability  # noqa: E402
from app.insights import (  # noqa: E402
    floor_cost_sentence,
    kpi_checks,
    kpi_verdict,
    tradeoff_curve,
    tradeoff_sentence,
    why_lines,
)
from app.ui import (  # noqa: E402
    PADDY,
    REFERENCE,
    SHRIMP,
    USE_COLORS,
    input_sources,
    insight,
    kpi_scorecard,
    page_setup,
    plot,
    question,
    show_table,
    source_tag,
    zones,
)
from models.zone_plan import (  # noqa: E402
    DEFAULT_ZONES,
    RICE_FLOOR_T,
    USE_NAMES,
    USES,
    max_rice_for_profit,
    optimise,
    plan_summary,
    simulate_plan,
)

page_setup("Crop Plan Optimizer")
st.title("Crop Plan Optimizer")
question("What is the best feasible split of land in each zone this season?")
input_sources()

# What-if: every zone input is editable; the edited zones are shared with the other pages.
st.subheader("Zones and limits (what-if)")
inputs = pd.DataFrame(
    [
        {
            "zone": z.name,
            "area (ha)": z.area_ha,
            "P normal": z.probabilities[0],
            "P moderate": z.probabilities[1],
            "P severe": z.probabilities[2],
            "fresh water (million m3)": z.water_m3 / 1e6,
            "rice-shrimp cap (ha)": z.rice_shrimp_cap_ha,
            "shrimp-only cap (share)": z.shrimp_only_cap_share,
            "suitable uses": "".join(z.suitable),
        }
        for z in zones()
    ]
)
# Zone names as a locked column rather than the index, which Streamlit draws faded.
edited = st.data_editor(
    inputs,
    width="stretch",
    hide_index=True,
    disabled=["zone", "suitable uses"],
    column_config={
        "area (ha)": st.column_config.NumberColumn(
            min_value=0.0, help="Farm land in the zone to plan (G4 land limit)"
        ),
        "P normal": st.column_config.NumberColumn(
            min_value=0.0, max_value=1.0, help="Chance of a normal dry season (little salinity)"
        ),
        "P moderate": st.column_config.NumberColumn(
            min_value=0.0, max_value=1.0, help="Chance of a moderate salinity season"
        ),
        "P severe": st.column_config.NumberColumn(
            min_value=0.0,
            max_value=1.0,
            help="Chance of a 2016-type dry season; the OLAP Explorer's weather tab counts how "
            "often seasons were that dry",
        ),
        "fresh water (million m3)": st.column_config.NumberColumn(
            min_value=0.0, help="Confirmed dry-season fresh water for the zone (G4)"
        ),
        "rice-shrimp cap (ha)": st.column_config.NumberColumn(
            min_value=0.0, help="Most land the zone can rotate rice with shrimp"
        ),
        "suitable uses": st.column_config.TextColumn(
            help="Land uses allowed in the zone: A three rice crops, B two rice crops early, "
            "C rice-shrimp, D shrimp only, E rice-vegetable"
        ),
        "shrimp-only cap (share)": st.column_config.NumberColumn(
            min_value=0.0,
            max_value=1.0,
            step=0.05,
            help="Environmental cap on shrimp-only area, as a share of the zone",
        ),
    },
)
severe = suggested_severe_probability()
if severe is not None:
    st.caption(
        f"{source_tag('warehouse')} Suggested P severe for the Sóc Trăng zones: {severe:.2f}, "
        "the share of dry seasons since 2001 as dry as 2016 (OLAP Explorer, weather tab). "
        "A suggestion only; the table keeps your values."
    )
if st.button("Reset to the worked-case defaults"):
    st.session_state.pop("zones", None)
    st.rerun()

edited_zones = [
    replace(
        z,
        area_ha=float(r["area (ha)"]),
        probabilities=(float(r["P normal"]), float(r["P moderate"]), float(r["P severe"])),
        water_m3=float(r["fresh water (million m3)"]) * 1e6,
        rice_shrimp_cap_ha=float(r["rice-shrimp cap (ha)"]),
        shrimp_only_cap_share=float(r["shrimp-only cap (share)"]),
    )
    for z, (_, r) in zip(zones(), edited.iterrows(), strict=True)
]
if any(abs(sum(z.probabilities) - 1) > 1e-6 for z in edited_zones):
    st.warning("Each zone's probabilities should add up to 1; they are rescaled for now.")
st.session_state["zones"] = edited_zones

c1, c2 = st.columns(2)
with c1:
    rice_floor = st.slider(
        "City rice floor (t/year)",
        0,
        60_000,
        RICE_FLOOR_T,
        step=1_000,
        help="Food security (G3): minimum rice output over all zones.",
    )
    st.session_state["rice_floor"] = rice_floor
with c2:
    objective = st.radio(
        "Maximise",
        ["expected", "severe"],
        horizontal=True,
        format_func={"expected": "Expected profit", "severe": "Profit in a severe year"}.get,
    )

try:
    result = optimise(edited_zones, rice_floor, objective)
except ValueError:
    st.error("No plan meets every limit. Lower the rice floor or loosen a zone's limits.")
    st.stop()

plan = result["plan_ha"]
summary = plan_summary(plan, edited_zones)
# What-if: keep the previous different result so each metric shows what the last edit changed.
runs = st.session_state.setdefault("optimizer_runs", [])
if not runs or not runs[-1].equals(summary):
    runs[:] = [*runs[-1:], summary]
previous = runs[0] if len(runs) == 2 else None

st.subheader("Recommended plan")
METRICS = [
    ("Expected profit", "Expected profit (bn VND)", "{:,.1f}", " bn VND"),
    ("Severe-year profit", "Severe-year profit (bn VND)", "{:,.1f}", " bn VND"),
    ("Rice", "Rice (t)", "{:,.0f}", " t"),
    ("Fresh water", "Fresh water (million m3)", "{:,.1f}", " M m³"),
]
cols = st.columns(4)
for col, (label, key, fmt, unit) in zip(cols, METRICS, strict=True):
    delta = None if previous is None else fmt.format(summary[key] - previous[key]) + unit
    col.metric(
        label,
        fmt.format(summary[key]) + unit,
        delta=delta,
        delta_color="off" if key.startswith("Fresh") else "normal",
    )
st.caption(f"{source_tag('model')} Deltas: change since the previous edit of the inputs.")
if previous is not None:
    changes = [
        f"{label.lower()} {fmt.replace('{:', '{:+').format(summary[key] - previous[key])}{unit}"
        for label, key, fmt, unit in METRICS
        if abs(summary[key] - previous[key]) > 1e-3
    ]
    insight("Your last edit changed " + ", ".join(changes) + ".")

long = (
    plan.rename(columns=USE_NAMES).reset_index().melt("zone", var_name="land use", value_name="ha")
)
fig = px.bar(
    long[long.ha > 0.05],
    y="zone",
    x="ha",
    color="land use",
    orientation="h",
    color_discrete_map=USE_COLORS,
    category_orders={"land use": list(USE_NAMES.values())},
    labels={"ha": "hectares", "zone": "", "land use": ""},
    text_auto=".0f",
)
fig.update_layout(yaxis={"categoryorder": "array", "categoryarray": list(plan.index)[::-1]})
plot(fig)
st.markdown("\n".join(f"- {line}" for line in why_lines(plan, edited_zones, rice_floor, objective)))

price = result["rice_floor_shadow_price"]
floor_cost = floor_cost_sentence(edited_zones, rice_floor, objective, result["objective_million"])
if price > 1e-6:
    insight(
        f"The rice floor binds: each extra tonne of rice required costs about {price:.2f} "
        f"million VND of profit (shadow price). {floor_cost}"
    )
else:
    insight(
        "The rice floor does not bind: the best plan already grows more rice than required. "
        + floor_cost
    )

st.subheader("KPI scorecard")
rice_first = plan * 0
for z in edited_zones:
    rice_first.loc[z.name, "A" if "A" in z.suitable else "B"] = z.area_ha
checks = kpi_checks(
    plan,
    edited_zones,
    rice_floor,
    simulate_plan(plan, edited_zones),
    baseline_profit_bn=plan_summary(rice_first, edited_zones)["Expected profit (bn VND)"],
)
kpi_scorecard(checks)
insight(kpi_verdict("This plan", checks) + " G2 uses 10,000 simulated years (Risk Simulator).")

st.subheader("Goal seek")
st.write("How much rice can the city grow while keeping expected profit at a target?")
most_profitable = optimise(edited_zones, 0, "expected")
best = most_profitable["objective_million"] / 1000
target = st.slider(
    "Expected profit target (bn VND)",
    0.0,
    float(round(best, 1)),
    float(round(best * 0.8, 1)),
    step=0.5,
)
seek = max_rice_for_profit(edited_zones, target * 1000)
st.metric("Most rice at that profit", f"{seek['rice_t']:,.0f} t")
curve = tradeoff_curve(edited_zones, best)
fig = px.line(
    curve,
    x="profit_bn",
    y="rice_t",
    markers=True,
    labels={"profit_bn": "Expected profit target (bn VND/year)", "rice_t": "Most rice (t/year)"},
    color_discrete_sequence=[PADDY],
)
fig.add_scatter(
    x=[target],
    y=[seek["rice_t"]],
    mode="markers",
    marker={"size": 14, "color": SHRIMP},
    name="your target",
)
fig.add_hline(y=rice_floor, line_dash="dot", line_color=REFERENCE, annotation_text="rice floor")
fig.update_layout(height=320, showlegend=False)
plot(fig)
rice_at_best = plan_summary(most_profitable["plan_ha"], edited_zones)["Rice (t)"]
insight(tradeoff_sentence(curve, rice_at_best))
with st.expander("Plan that achieves it (ha)"):
    show_table(seek["plan_ha"].rename(columns=USE_NAMES), "{:,.0f}")

with st.expander("Model and coefficients"):
    st.markdown(
        "Maximise expected (or severe-year) profit over hectares per zone and land use, subject "
        "to each zone's land, fresh water, labour (160,000 days), investment (40 bn VND), "
        "rice-shrimp and shrimp-only caps, and the city's rice floor. Expected profit per "
        "hectare uses the zone's scenario probabilities and the chance of a shrimp disease "
        "outbreak. Defaults: " + "; ".join(f"{z.name}: {z.note}" for z in DEFAULT_ZONES)
    )
    st.write(f"Land uses: {', '.join(USE_NAMES[u] for u in USES)}.")
