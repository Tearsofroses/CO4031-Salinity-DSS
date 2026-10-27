"""Home page. Run: streamlit run app/Home.py (from src/). Owner: Member 1."""

import sys
from pathlib import Path

import numpy as np
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so pages can import app.*, models.*

from app.ui import ILLUSTRATIVE, zones  # noqa: E402
from models.zone_plan import USE_NAMES, optimise, plan_summary, simulate_plan  # noqa: E402

st.set_page_config(page_title="Salinity-aware crop planning DSS", layout="wide")
st.title("Salinity-aware crop planning DSS")
st.write(
    "For the Department of Agriculture and Environment of Cần Thơ City: decide how many hectares "
    "go to each land use in each zone before the season."
)

st.subheader("Would you plant shrimp everywhere? It earns the most.")
result = optimise(zones())
plan = result["plan_ha"]
summary = plan_summary(plan, zones())
sims = simulate_plan(plan, zones())
cols = st.columns(4)
cols[0].metric("Expected profit", f"{summary['Expected profit (bn VND)']:.1f} bn VND")
cols[1].metric("Severe-year profit", f"{summary['Severe-year profit (bn VND)']:.1f} bn VND")
cols[2].metric("Rice", f"{summary['Rice (t)']:,.0f} t")
cols[3].metric("Worst 5% of years", f"{np.percentile(sims, 5):.1f} bn VND")

st.write(
    "No. With the default inputs, the recommended plan keeps rice inland, where fresh water is "
    "reliable, and puts rice-shrimp rotation in the Sóc Trăng bands, with shrimp-only farming "
    "capped: it pays the most per hectare but loses money in about 3 years in 10 when disease "
    "hits (Risk Simulator)."
)
shown = plan.rename(columns=USE_NAMES)
st.dataframe(
    shown.loc[:, shown.sum() > 0].style.format("{:,.0f}"),
    width="stretch",
)
st.caption(f"Hectares per zone and land use, from the linear program. {ILLUSTRATIVE}")

st.markdown(
    """
- **OLAP Explorer**: crop, weather and price history by former province, year and season
- **Crop Plan Optimizer**: LP allocation per zone with what-if inputs and goal seek
- **Risk Simulator**: Monte Carlo on single land uses and on whole plans
- **AHP Priorities**: weigh profit, downside risk, food security and resource use
- **Data Quality**: coverage of each source in the warehouse
"""
)
