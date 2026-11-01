"""Risk Simulator page. Owner: Member 2.

Monte Carlo (models.zone_plan): each run draws the salinity scenario, price shocks and disease
outbreaks, first for one hectare of each land use, then for whole plans.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.insights import (  # noqa: E402
    LOSS_TARGET,
    kpi_checks,
    kpi_verdict,
    per_ha_sentence,
)
from app.ui import (  # noqa: E402
    PALETTE,
    USE_COLORS,
    input_sources,
    insight,
    question,
    source_tag,
    zones,
)
from models.zone_plan import (  # noqa: E402
    RICE_FLOOR_T,
    USE_NAMES,
    candidate_plans,
    plan_summary,
    simulate_per_ha,
    simulate_plan,
)

st.set_page_config(page_title="Risk Simulator", layout="wide")
st.title("Risk Simulator")
question("How bad can each land use, and each plan, get?")
st.caption(f"{source_tag('model')} computed from these inputs:")
input_sources()

zone_list = zones()
by_name = {z.name: z for z in zone_list}
rice_floor = st.session_state.get("rice_floor", RICE_FLOOR_T)
runs = st.select_slider(
    "Simulation runs",
    [1_000, 5_000, 10_000, 20_000],
    value=10_000,
    help="Each run is one simulated year. More runs give steadier percentages; the KPI "
    "scorecards on the other pages use 10,000.",
)

st.subheader("One hectare: would you plant shrimp everywhere?")
zone = by_name[st.selectbox("Zone", list(by_name), index=min(2, len(by_name) - 1))]
sims = pd.DataFrame(
    {USE_NAMES[u]: simulate_per_ha(u, zone.probabilities, runs) for u in zone.suitable}
)
stats = pd.DataFrame(
    {
        "Mean (million VND/ha)": sims.mean(),
        "Chance of a loss": (sims < 0).mean(),
        "Worst 5% (million VND/ha)": sims.quantile(0.05),
    }
)
long = sims.melt(var_name="land use", value_name="profit")
fig = px.box(
    long,
    x="profit",
    y="land use",
    color="land use",
    color_discrete_map=USE_COLORS,
    points=False,
    labels={"profit": "Profit per hectare (million VND/year)", "land use": ""},
)
fig.add_vline(x=0, line_color="gray", line_dash="dot", annotation_text="break-even")
fig.update_layout(showlegend=False)
st.plotly_chart(fig, width="stretch")
st.caption(
    "How to read it: the line inside each box is the typical year (median); the box holds the "
    "middle half of the simulated years; the whiskers reach the good and bad years beyond it. "
    "Anything left of the dotted line is a loss."
)
st.dataframe(
    stats.style.format(
        {
            "Mean (million VND/ha)": "{:,.1f}",
            "Chance of a loss": "{:.0%}",
            "Worst 5% (million VND/ha)": "{:,.1f}",
        }
    ),
    width="stretch",
)
insight(per_ha_sentence(stats, zone.name))

st.subheader("Whole plans: which one meets the targets?")
plans = candidate_plans(zone_list, rice_floor)
results = {name: simulate_plan(p, zone_list, runs) for name, p in plans.items()}
baseline = plan_summary(plans["Rice first"], zone_list)["Expected profit (bn VND)"]
checks = {
    # G1 compares with rice first, so rice first itself is only reported.
    name: kpi_checks(
        p, zone_list, rice_floor, results[name], None if name == "Rice first" else baseline
    )
    for name, p in plans.items()
}
pass_mark = {True: "✓", False: "✗"}
table = pd.DataFrame(
    {
        name: {
            "Mean profit (bn VND)": s.mean(),
            "Worst 5% (bn VND)": np.percentile(s, 5),
            "Chance of a loss": (s < 0).mean(),
            "Rice (t)": plan_summary(plans[name], zone_list)["Rice (t)"],
            f"G2 loss ≤ {LOSS_TARGET:.0%}": pass_mark[checks[name].Pass.iloc[1]],
            "G3 rice ≥ floor": pass_mark[checks[name].Pass.iloc[2]],
            "G4 within limits": pass_mark[checks[name].Pass.iloc[3]],
        }
        for name, s in results.items()
    }
).T
bars = table[["Mean profit (bn VND)", "Worst 5% (bn VND)"]].reset_index(names="plan")
fig = px.bar(
    bars.melt("plan", var_name="measure", value_name="bn VND"),
    x="bn VND",
    y="plan",
    color="measure",
    barmode="group",
    orientation="h",
    text_auto=",.0f",
    color_discrete_sequence=PALETTE,
    labels={"bn VND": "City profit (bn VND/year)", "plan": "", "measure": ""},
)
fig.add_vline(x=0, line_color="gray", line_dash="dot")
fig.update_layout(height=300, yaxis={"categoryorder": "array", "categoryarray": list(plans)[::-1]})
st.plotly_chart(fig, width="stretch")
st.dataframe(
    table.style.format(
        {
            "Mean profit (bn VND)": "{:,.1f}",
            "Worst 5% (bn VND)": "{:,.1f}",
            "Chance of a loss": "{:.1%}",
            "Rice (t)": "{:,.0f}",
        }
    ),
    width="stretch",
)
insight(" ".join(kpi_verdict(name, c) for name, c in checks.items()))
st.caption(
    f"Rice floor {rice_floor:,} t (set on the Crop Plan Optimizer). One draw per run sets the "
    "salinity year for every zone at once (a severe year is severe everywhere it can be); "
    "prices are shared; outbreaks are drawn per zone. 'Shrimp wherever possible' puts all "
    "brackish land into shrimp only; 'Rice first' ignores the water limits."
)
