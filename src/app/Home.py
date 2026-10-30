"""Home page. Run: streamlit run app/Home.py (from src/). Owner: Member 1."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so pages can import app.*, models.*

from app.insights import comparison_plans, kpi_checks, kpi_verdict, why_lines  # noqa: E402
from app.ui import (  # noqa: E402
    ILLUSTRATIVE,
    USE_COLORS,
    insight,
    kpi_scorecard,
    question,
    source_tag,
    zones,
)
from models.zone_plan import (  # noqa: E402
    RICE_FLOOR_T,
    USE_NAMES,
    expected_profit,
    plan_summary,
    simulate_per_ha,
    simulate_plan,
)

st.set_page_config(page_title="Salinity-aware crop planning DSS", layout="wide")
st.title("Salinity-aware crop planning DSS")
st.write(
    "For the Department of Agriculture and Environment of Cần Thơ City: decide how many hectares "
    "go to each land use in each zone before the season."
)
question("Would you plant shrimp everywhere? It earns the most per hectare.")

zone_list = zones()
rice_floor = st.session_state.get("rice_floor", RICE_FLOOR_T)
plans = comparison_plans(zone_list)
summaries = {name: plan_summary(p, zone_list) for name, p in plans.items()}
sims = {name: simulate_plan(p, zone_list) for name, p in plans.items()}
rec, shrimp, rice_first = (summaries[n] for n in plans)
rec_sims, shrimp_sims = sims["Recommended (LP)"], sims["Shrimp wherever possible"]

# The shrimp question, answered from the simulation of the zone where shrimp pays most.
shrimp_zones = [z for z in zone_list if "D" in z.suitable]
if shrimp_zones:
    z = max(shrimp_zones, key=lambda z: expected_profit(z)["D"])
    d = simulate_per_ha("D", z.probabilities)
    st.write(
        f"No. Shrimp only pays the most per hectare in {z.name} "
        f"({expected_profit(z)['D']:,.0f} million VND/ha expected), but loses money in "
        f"{(d < 0).mean():.0%} of simulated years there when disease or a bad season hits. "
        "Below, the recommended plan is compared with putting all brackish land into shrimp."
    )

st.subheader("Recommended plan, compared with shrimp wherever possible")
cols = st.columns(4)
for col, (label, key, fmt) in zip(
    cols,
    [
        ("Expected profit", "Expected profit (bn VND)", "{:,.1f} bn VND"),
        ("Severe-year profit", "Severe-year profit (bn VND)", "{:,.1f} bn VND"),
        ("Rice", "Rice (t)", "{:,.0f} t"),
    ],
    strict=False,
):
    col.metric(
        label,
        fmt.format(rec[key]),
        delta=fmt.format(rec[key] - shrimp[key]).replace("bn VND", "").strip() + " vs shrimp",
    )
cols[3].metric(
    "Worst 5% of years",
    f"{np.percentile(rec_sims, 5):,.1f} bn VND",
    delta=f"{np.percentile(rec_sims, 5) - np.percentile(shrimp_sims, 5):,.1f} vs shrimp",
)
st.caption(f"{source_tag('model')} computed from {source_tag('assumption')} inputs. {ILLUSTRATIVE}")
gap = rec["Expected profit (bn VND)"] - shrimp["Expected profit (bn VND)"]
insight(
    f"The recommended plan expects {abs(gap):,.1f} bn VND a year "
    f"{'more' if gap >= 0 else 'less'} than shrimp wherever possible, grows "
    f"{rec['Rice (t)'] - shrimp['Rice (t)']:,.0f} t more rice, and loses money in "
    f"{(rec_sims < 0).mean():.1%} of simulated years against {(shrimp_sims < 0).mean():.1%}. "
    f"Against rice first it expects "
    f"{rec['Expected profit (bn VND)'] - rice_first['Expected profit (bn VND)']:+,.1f} bn VND."
)

st.subheader("KPI scorecard of the recommended plan")
checks = kpi_checks(
    plans["Recommended (LP)"],
    zone_list,
    rice_floor,
    rec_sims,
    baseline_profit_bn=rice_first["Expected profit (bn VND)"],
)
kpi_scorecard(checks)
insight(
    kpi_verdict("Recommended (LP)", checks)
    + " G1 compares with rice first, the plan the zones would follow without the DSS."
)

st.subheader("Where each land use goes, and why")
plan = plans["Recommended (LP)"]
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
st.markdown("\n".join(f"- {line}" for line in why_lines(plan, zone_list, rice_floor)))
st.caption(
    "Read from the linear program: a limit is used up when nothing of it is left; the value "
    "of one more unit is its shadow price."
)

st.subheader("The planning meeting, page by page")
st.dataframe(
    pd.DataFrame(
        [
            ("Intelligence", "OLAP Explorer", "Where and when did salinity hurt rice before?"),
            ("Intelligence", "Data Quality", "Which data can we trust, and what is assumed?"),
            ("Design", "Crop Plan Optimizer", "What is the best feasible split of land?"),
            ("Choice", "Risk Simulator", "How bad can each plan get?"),
            ("Choice", "AHP Priorities", "Do our priorities agree, and which plan fits them?"),
        ],
        columns=["Phase (Simon)", "Page", "Question it answers"],
    ),
    hide_index=True,
    width="stretch",
)
