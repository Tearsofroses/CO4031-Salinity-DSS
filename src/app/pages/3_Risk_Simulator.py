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

from app.ui import ILLUSTRATIVE, PALETTE, USE_COLORS, zones  # noqa: E402
from models.zone_plan import (  # noqa: E402
    RICE_T_HA,
    USE_NAMES,
    optimise,
    simulate_per_ha,
    simulate_plan,
)

st.set_page_config(page_title="Risk Simulator", layout="wide")
st.title("Risk Simulator")
st.caption(ILLUSTRATIVE)

zone_list = zones()
by_name = {z.name: z for z in zone_list}
runs = st.select_slider("Simulation runs", [1_000, 5_000, 10_000, 20_000], value=10_000)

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
fig.add_vline(x=0, line_color="gray", line_dash="dot")
fig.update_layout(showlegend=False)
st.plotly_chart(fig, width="stretch")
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
if "D" in zone.suitable:
    d = stats.loc[USE_NAMES["D"]]
    st.info(
        f"Shrimp only earns the most on average ({d.iloc[0]:,.0f} million VND/ha) but loses "
        f"money in {d.iloc[1]:.0%} of runs, and the worst 5% lose {-d.iloc[2]:,.0f} million "
        "VND/ha or more. It also grows no rice."
    )

st.subheader("Whole plans")
recommended = optimise(zone_list)["plan_ha"]
shrimp = recommended.copy()
for z in zone_list:
    if "D" in z.suitable:  # all brackish land to shrimp only, ignoring the caps
        shrimp.loc[z.name] = 0.0
        shrimp.loc[z.name, "D"] = z.area_ha
rice_first = recommended * 0
for z in zone_list:
    rice_first.loc[z.name, "A" if "A" in z.suitable else "B"] = z.area_ha
plans = {
    "Recommended (LP)": recommended,
    "Shrimp wherever possible": shrimp,
    "Rice first": rice_first,
}
results = {name: simulate_plan(p, zone_list, runs) for name, p in plans.items()}
table = pd.DataFrame(
    {
        name: {
            "Mean profit (bn VND)": s.mean(),
            "Worst 5% (bn VND)": np.percentile(s, 5),
            "Chance of a loss": (s < 0).mean(),
            "Rice (t)": sum(plans[name][u].sum() * t for u, t in RICE_T_HA.items()),
        }
        for name, s in results.items()
    }
).T
long = pd.DataFrame(results).melt(var_name="plan", value_name="profit")
fig = px.histogram(
    long,
    x="profit",
    color="plan",
    barmode="overlay",
    nbins=80,
    opacity=0.6,
    color_discrete_sequence=PALETTE,
    labels={"profit": "City profit (bn VND/year)", "plan": ""},
)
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
st.caption(
    "One draw per run sets the salinity year for every zone at once (a severe year is severe "
    "everywhere it can be); prices are shared; outbreaks are drawn per zone. 'Shrimp wherever "
    "possible' puts all brackish land into shrimp only; 'Rice first' ignores the water limits."
)
