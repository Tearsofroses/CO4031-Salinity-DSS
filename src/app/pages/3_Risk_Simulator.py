"""Risk Simulator page. Owner: Member 2."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

st.title("Risk Simulator")
st.info("TODO: Monte Carlo on the chosen plan (models.monte_carlo).")
