"""Data Quality page. Owner: Member 2.

Pass/fail checks on the star schema, then the coverage of each source, straight from the
warehouse. Serves R7: say where data is missing and what is assumed instead.
"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db import query  # noqa: E402
from app.ui import insight, question, source_tag  # noqa: E402

st.set_page_config(page_title="Data Quality", layout="wide")
st.title("Data Quality")
question("Which numbers can the Department trust, and where is data missing? (R7)")

# Plausible paddy yield range for one season in the Mekong Delta (t/ha), a sanity bound only.
YIELD_RANGE = (2.0, 10.0)
CHECKS = [
    (
        "Crop facts: one row per province, year and NSO table",
        "select count(*) from (select province_key, year, table_id from fact_crop_year "
        "group by 1, 2, 3 having count(*) > 1) d",
    ),
    (
        "Weather facts: one row per point and day",
        "select count(*) from (select point_key, date_key from fact_weather_daily "
        "group by 1, 2 having count(*) > 1) d",
    ),
    (
        "Weather facts: no missing day between each point's first and last day",
        "select count(*) from (select f.point_key from fact_weather_daily f "
        "join dim_date d using (date_key) group by 1 "
        "having count(*) <> max(d.date) - min(d.date) + 1) d",
    ),
    (
        "Price facts: one row per market and month",
        "select count(*) from (select market, date_key from fact_rice_price_month "
        "group by 1, 2 having count(*) > 1) d",
    ),
    (
        f"Rice yield (production / area) within {YIELD_RANGE[0]:g}-{YIELD_RANGE[1]:g} t/ha "
        "in every province, year and season",
        "select count(*) from mart_rice_season where planted_area_kha > 0 and "
        f"production_kt / planted_area_kha not between {YIELD_RANGE[0]} and {YIELD_RANGE[1]}",
    ),
    (
        "Hậu Giang rice starts in 2004 (inside Cần Thơ before the split)",
        "select count(*) from mart_rice_season where former_province = 'Hậu Giang' and year < 2004",
    ),
    (
        "Every 2025 NSO value is flagged preliminary",
        "select count(*) from mart_crop_history where year = 2025 and not is_preliminary",
    ),
]
results = [(name, int(query(sql).iloc[0, 0])) for name, sql in CHECKS]
table = (
    pd.DataFrame(results, columns=["Check", "Failing rows"])
    .assign(Result=lambda d: d["Failing rows"].map(lambda n: "✓ pass" if n == 0 else "✗ fail"))
    .set_index("Check")[["Result", "Failing rows"]]
)
st.dataframe(table, width="stretch")
passed = int((table["Failing rows"] == 0).sum())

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
st.caption(source_tag("warehouse"))

# Known gaps, read from the same coverage numbers.
ends = coverage.set_index("source").last_year
markets = query(
    "select market, min(date) as first from mart_rice_price group by 1 order by 2 desc limit 1"
)
gaps = [
    f"rice prices end in {ends['D4 WFP rice prices']}, and {markets.market[0]} starts only in "
    f"{pd.to_datetime(markets['first'][0]).year}",
    f"{coverage.preliminary_rows[0]:,} NSO rows are preliminary",
    "Hậu Giang is reported inside Cần Thơ before 2004",
    "salinity itself is not measured here: it enters the models as named scenarios with "
    "assumed probabilities (Crop Plan Optimizer)",
]
insight(f"{passed} of {len(table)} checks pass. Known gaps: " + "; ".join(gaps) + ".")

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
