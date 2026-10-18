"""OLAP Explorer page. Owner: Member 3."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

st.title("OLAP Explorer")
from app.db import query  # noqa: E402

st.dataframe(query("select * from dim_land_use"))
st.info("TODO: drill-down by zone / year / season once the facts are built.")
