"""Shared warehouse access for every page. Owner: Member 3.

Pages call query() (or get_conn()) and never connect to PostgreSQL themselves. The app logs in
as the read-only role dss_reader, which can only SELECT from the dw and marts schemas.
"""

import os

import pandas as pd
import sqlalchemy as sa
import streamlit as st


def warehouse_url() -> sa.URL:
    """Read-only account from the AGRI_PG_* variables (defaults match .env.example)."""
    return sa.URL.create(
        "postgresql+psycopg",
        username=os.environ.get("AGRI_PG_READER", "dss_reader"),
        password=os.environ.get("AGRI_PG_READER_PASSWORD", "dss_reader"),
        host=os.environ.get("AGRI_PG_HOST", "localhost"),
        port=int(os.environ.get("AGRI_PG_PORT", "5432")),
        database=os.environ.get("AGRI_PG_DB", "agri"),
    )


@st.cache_resource
def get_conn() -> sa.Engine:
    """Read-only connection pool to the warehouse built by dbt."""
    # Unqualified names resolve to marts first, then the star schema.
    engine = sa.create_engine(
        warehouse_url(),
        connect_args={"options": "-c search_path=marts,dw -c default_transaction_read_only=on"},
    )
    try:
        with engine.connect():
            pass
    except sa.exc.OperationalError:
        st.error(
            "Cannot reach the warehouse. Start it with `docker compose up -d` (repo root), "
            "then build it: cd src/warehouse && dbt build --profiles-dir ."
        )
        st.stop()
    return engine


@st.cache_data
def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run a query and return a DataFrame (cached per SQL + params). Use :name placeholders."""
    with get_conn().connect() as conn:
        return pd.read_sql(sa.text(sql), conn, params=params)
