"""Home page. Run: streamlit run app/Home.py (from src/). Owner: Member 1."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so pages can import app.*, models.*

st.set_page_config(page_title="Salinity-aware crop planning DSS", layout="wide")
st.title("Salinity-aware crop planning DSS")
st.write(
    "For the Department of Agriculture and Environment of Cần Thơ City: decide how many hectares "
    "go to each land use in each zone before the season."
)
st.markdown(
    """
- **OLAP Explorer**: crop, weather and price history by zone, year and season
- **Crop Plan Optimizer**: LP allocation with what-if sliders and goal seek
- **Risk Simulator**: Monte Carlo on the chosen plan
- **AHP Priorities**: weigh profit, risk, food security and water use
- **Data Quality**: coverage and freshness of each source
"""
)
