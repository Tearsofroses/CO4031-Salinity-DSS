"""Shared DuckDB access for every page. Owner: Member 3.

Pages call get_conn() and never open the database file themselves.
"""

import os
from pathlib import Path

import duckdb
import streamlit as st

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "agri.duckdb"


def db_path() -> Path:
    return Path(os.environ.get("AGRI_DUCKDB", DEFAULT_DB))


@st.cache_resource
def get_conn() -> duckdb.DuckDBPyConnection:
    """Read-only connection to the warehouse built by dbt."""
    path = db_path()
    if not path.exists():
        st.error(
            f"Warehouse not found at {path}. "
            "Build it: cd src/warehouse && dbt build --profiles-dir ."
        )
        st.stop()
    return duckdb.connect(str(path), read_only=True)


@st.cache_data
def query(sql: str, params: tuple = ()):
    """Run a query and return a DataFrame (cached per SQL + params)."""
    return get_conn().execute(sql, params).df()
