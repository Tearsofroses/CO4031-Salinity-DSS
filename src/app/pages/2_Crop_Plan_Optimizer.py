"""Crop Plan Optimizer page. Owner: Member 4."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

st.title("Crop Plan Optimizer")
st.info("TODO: LP inputs, what-if sliders, goal seek (models.lp_allocation).")
