"""Model defaults from the warehouse marts, with the case-model fallback. Owner: Member 4.

warehouse_defaults() reads the three marts once per session and computes the defaults
(models.defaults). If the warehouse cannot be reached the app keeps working on the case-model
assumptions, and sources() says which values are in use.
"""

import pandas as pd
import sqlalchemy as sa
import streamlit as st

from app.db import warehouse_url
from models import zone_plan
from models.defaults import Defaults, from_marts

MARTS = {
    "season": "select * from marts.mart_rice_season",
    "prices": "select market, year, month, price_vnd_per_kg from marts.mart_rice_price",
    "weather": "select * from marts.mart_weather_month where dry_season_year is not null",
}


@st.cache_data(ttl=3600)
def warehouse_defaults() -> Defaults:
    """Defaults computed from the marts; empty Defaults (case values) if the warehouse is down."""
    try:
        engine = sa.create_engine(warehouse_url())
        with engine.connect() as conn:
            frames = {k: pd.read_sql(sa.text(sql), conn) for k, sql in MARTS.items()}
    except (sa.exc.SQLAlchemyError, pd.errors.DatabaseError) as e:  # pandas wraps SQL errors
        return Defaults(errors=[f"warehouse unreachable: {type(e).__name__}"])
    return from_marts(**frames)


def default_zones() -> list[zone_plan.Zone]:
    """The default zones with warehouse yields, and the warehouse rice price volatility set."""
    d = warehouse_defaults()
    zone_plan.set_price_volatility(rice=d.rice_price_sd)
    return d.apply(zone_plan.DEFAULT_ZONES)


def sources() -> dict[str, str]:
    """Model input -> 'warehouse: ...' or 'assumption: ...', for source tags and captions."""
    return warehouse_defaults().sources()


def suggested_severe_probability() -> float | None:
    """Share of Sóc Trăng dry seasons as dry as 2016 (a suggestion), or None without data."""
    severe = warehouse_defaults().severe
    return severe["probability"] if severe else None
