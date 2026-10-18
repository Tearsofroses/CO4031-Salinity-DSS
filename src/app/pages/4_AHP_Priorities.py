"""AHP Priorities page. Owner: Member 1."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

st.title("AHP Priorities")
st.info("TODO: pairwise comparisons and consistency ratio (models.ahp).")
