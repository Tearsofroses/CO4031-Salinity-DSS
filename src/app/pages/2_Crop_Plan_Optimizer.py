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

from app.ui import ILLUSTRATIVE, USE_COLORS, zones  # noqa: E402
from models.zone_plan import (  # noqa: E402
    DEFAULT_ZONES,
    RICE_FLOOR_T,
    USE_NAMES,
    USES,
    max_rice_for_profit,
    optimise,
    plan_summary,
)

st.set_page_config(page_title="Crop Plan Optimizer", layout="wide")
st.title("Crop Plan Optimizer")
st.caption(ILLUSTRATIVE.replace(" Edit them on the Crop Plan Optimizer page.", ""))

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
).set_index("zone")
edited = st.data_editor(
    inputs,
    width="stretch",
    disabled=["suitable uses"],
    column_config={
        "P severe": st.column_config.NumberColumn(help="Chance of a 2016-type dry season"),
        "shrimp-only cap (share)": st.column_config.NumberColumn(
            min_value=0.0,
            max_value=1.0,
            step=0.05,
            help="Environmental cap on shrimp-only area, as a share of the zone",
        ),
    },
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
        help="Food security: minimum rice output over all zones.",
    )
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
st.subheader("Recommended plan")
cols = st.columns(4)
cols[0].metric("Expected profit", f"{summary['Expected profit (bn VND)']:.1f} bn VND")
cols[1].metric("Severe-year profit", f"{summary['Severe-year profit (bn VND)']:.1f} bn VND")
cols[2].metric("Rice", f"{summary['Rice (t)']:,.0f} t")
cols[3].metric("Fresh water", f"{summary['Fresh water (million m3)']:.1f} M m³")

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
st.plotly_chart(fig, width="stretch")

price = result["rice_floor_shadow_price"]
if price > 1e-6:
    st.info(
        f"The rice floor binds: each extra tonne of rice required costs about {price:.2f} "
        "million VND of profit (shadow price)."
    )
else:
    st.info("The rice floor does not bind: the best plan already grows more rice than required.")

st.subheader("Goal seek")
st.write("How much rice can the city grow while keeping expected profit at a target?")
best = optimise(edited_zones, 0, "expected")["objective_million"] / 1000
target = st.slider(
    "Expected profit target (bn VND)",
    0.0,
    float(round(best, 1)),
    float(round(best * 0.8, 1)),
    step=0.5,
)
seek = max_rice_for_profit(edited_zones, target * 1000)
st.metric("Most rice at that profit", f"{seek['rice_t']:,.0f} t")
with st.expander("Plan that achieves it (ha)"):
    st.dataframe(seek["plan_ha"].rename(columns=USE_NAMES).style.format("{:,.0f}"), width="stretch")

with st.expander("Model and coefficients"):
    st.markdown(
        "Maximise expected (or severe-year) profit over hectares per zone and land use, subject "
        "to each zone's land, fresh water, labour (160,000 days), investment (40 bn VND), "
        "rice-shrimp and shrimp-only caps, and the city's rice floor. Expected profit per "
        "hectare uses the zone's scenario probabilities and the chance of a shrimp disease "
        "outbreak. Defaults: " + "; ".join(f"{z.name}: {z.note}" for z in DEFAULT_ZONES)
    )
    st.write(f"Land uses: {', '.join(USE_NAMES[u] for u in USES)}.")
