"""Data Quality page. Owner: Member 2."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

st.title("Data Quality")
st.info("TODO: coverage, missing values and freshness per source (ingestion.quality).")
