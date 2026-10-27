"""Data Quality page. Owner: Member 2.

Coverage of each source in the warehouse: rows, period and gaps, straight from the marts.
"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db import query  # noqa: E402

st.set_page_config(page_title="Data Quality", layout="wide")
st.title("Data Quality")

coverage = query(
    """
    select 'D1 NSO crops and aquaculture' as source, count(*) as rows,
           min(year) as first_year, max(year) as last_year,
           count(*) filter (where is_preliminary) as preliminary_rows
    from mart_crop_history
    union all
    select 'D2 NASA POWER weather (monthly)', count(*), min(year), max(year), 0
    from mart_weather_month
    union all
    select 'D4 WFP rice prices', count(*), min(year), max(year), 0
    from mart_rice_price
    """
)
st.dataframe(coverage.set_index("source"), width="stretch")

st.subheader("NSO measures: years with a value, per former province")
gaps = query(
    """
    select measure, unit, former_province, count(*) as years, min(year) as first_year,
           max(year) as last_year
    from mart_crop_history
    group by 1, 2, 3
    order by 1, 3
    """
)
pivot = gaps.pivot_table(index=["measure", "unit"], columns="former_province", values="years")
st.dataframe(pivot.style.format("{:.0f}"), width="stretch")
st.caption(
    "Hậu Giang has no rows before 2004: NSO reports it inside Cần Thơ until the 2004 split. "
    "NSO '..' (not available) is dropped in staging."
)
