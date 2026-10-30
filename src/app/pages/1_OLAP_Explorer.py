"""OLAP Explorer page. Owner: Member 3.

Slice, dice, roll up and drill down the warehouse marts: rice by season, other NSO crop and
aquaculture measures, dry-season weather and rice prices. All numbers come from the warehouse.
"""

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db import query  # noqa: E402
from app.insights import (  # noqa: E402
    dry_months_sentence,
    dry_season_sentence,
    price_sentence,
    price_stats,
    trend_sentence,
    yield_sentence,
)
from app.ui import PALETTE, PROVINCE_COLORS, insight, question, source_tag  # noqa: E402
from models.zone_plan import PRICE_SD  # noqa: E402

st.set_page_config(page_title="OLAP Explorer", layout="wide")
st.title("OLAP Explorer")
question("Where and when did salinity hurt rice before, and what changed on the land?")
st.caption(
    source_tag("warehouse")
    + " Merged Cần Thơ City = former Cần Thơ + Hậu Giang + Sóc Trăng (2025 merger, SCD Type 2 "
    "province dimension). Sources: NSO PX-Web, NASA POWER, WFP."
)

SEASONS = {
    "winter_spring": "Winter-Spring (Đông Xuân)",
    "summer_autumn": "Summer-Autumn (Hè Thu)",
    "autumn_winter": "Autumn-Winter (Thu Đông)",
}
CITY = "Merged Cần Thơ City"
LEVEL_COLORS = {**PROVINCE_COLORS, CITY: "#52514e"}
SEASON_COLORS = dict(zip(SEASONS.values(), PALETTE, strict=False))
# NSO tables for the land uses in the plan: rice area and production, aquaculture water surface,
# shrimp production.
PLAN_MEASURES = ["E06.13", "E06.15", "E06.58", "E06.70"]


def level_picker(key: str) -> str:
    """Roll-up (merged city) or drill-down (former provinces)."""
    level = st.radio(
        "Level",
        ["Merged city", "Former provinces"],
        horizontal=True,
        key=key,
        help="Roll up to the merged city or drill down to the three former provinces.",
    )
    return "city" if level == "Merged city" else "former_province"


rice_tab, crops_tab, weather_tab, price_tab = st.tabs(
    ["Rice by season", "Crops and aquaculture", "Dry-season weather", "Rice prices"]
)

with rice_tab:
    rice = query("select * from mart_rice_season").replace({"city": {"Cần Thơ": CITY}})
    c1, c2, c3 = st.columns([2, 3, 2])
    with c1:
        by = level_picker("rice_level")
    with c2:
        seasons = st.multiselect(
            "Seasons (slice)", list(SEASONS), default=list(SEASONS), format_func=SEASONS.get
        )
    with c3:
        measure = st.radio("Measure", ["Planted area", "Production", "Yield"], horizontal=True)
    split = st.checkbox("Split by season (dice)", value=False)
    years = st.slider("Years", 1995, 2025, (2000, 2025))

    cube = rice[rice.season.isin(seasons) & rice.year.between(*years)].copy()
    cube["season"] = cube.season.map(SEASONS)
    dims = ["year", by] + (["season"] if split else [])
    agg = cube.groupby(dims, as_index=False)[["planted_area_kha", "production_kt"]].sum()
    # Area and production are additive; yield is not, so it is recomputed after the roll-up.
    agg["Yield"] = agg.production_kt / agg.planted_area_kha
    column, unit = {
        "Planted area": ("planted_area_kha", "thousand ha"),
        "Production": ("production_kt", "thousand t"),
        "Yield": ("Yield", "t/ha"),
    }[measure]
    color = "season" if split else by
    fig = px.line(
        agg,
        x="year",
        y=column,
        color=color,
        # Diced by season: one small chart per former province, so colour stays the season.
        facet_col=by if split and by == "former_province" else None,
        markers=True,
        color_discrete_map=SEASON_COLORS if split else LEVEL_COLORS,
        labels={column: f"{measure} ({unit})", "year": "", by: "", "season": ""},
    )
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    for severe in (2016, 2020):
        if years[0] <= severe <= years[1]:
            fig.add_vline(
                x=severe,
                line_dash="dot",
                line_color="gray",
                annotation_text=f"{severe} salinity",
                annotation_position="top left",
            )
    fig.update_traces(line_width=2)
    st.plotly_chart(fig, width="stretch")
    pivot = agg.pivot_table(index="year", columns=[c for c in dims if c != "year"], values=column)
    with st.expander("Pivot table"):
        st.dataframe(pivot.style.format("{:,.1f}"), width="stretch")
    st.caption(
        "Dotted lines: the severe salinity dry seasons of 2016 and 2020. Yield = production / "
        "planted area at the chosen level, never an average of yields."
    )
    picked = rice[rice.season.isin(seasons)]
    label = (
        "All seasons"
        if len(seasons) == len(SEASONS)
        else " + ".join(SEASONS[x].split(" (")[0] for x in seasons) or "No season"
    )
    insight(yield_sentence(picked, by, label))

with crops_tab:
    crops = query(
        "select former_province, city, year, table_id, measure, unit, value "
        "from mart_crop_history where is_additive"
    )
    names = crops.drop_duplicates("table_id").set_index("table_id")
    labels = {t: f"{r.measure} ({r.unit})" for t, r in names.iterrows()}
    # Measures tied to a land use in the plan: rice (A, B, C, E), aquaculture and shrimp (C, D).
    plan_measures = [t for t in PLAN_MEASURES if t in labels]
    c1, c2 = st.columns([3, 2])
    with c1:
        show_all = st.checkbox(
            f"Show all {len(labels)} additive NSO measures",
            help="The others (maize, sugar-cane, ...) are not land uses in the plan.",
        )
        options = list(labels) if show_all else plan_measures
        table = st.selectbox(
            "Measure",
            options,
            format_func=labels.get,
            index=options.index("E06.70") if "E06.70" in options else 0,
        )
    with c2:
        by = level_picker("crop_level")
    sel = crops[crops.table_id == table].replace({"city": {"Cần Thơ": CITY}})
    agg = sel.groupby(["year", by], as_index=False).value.sum()
    fig = px.bar(
        agg,
        x="year",
        y="value",
        color=by,
        color_discrete_map=LEVEL_COLORS,
        labels={"value": labels[table], "year": "", by: ""},
    )
    st.plotly_chart(fig, width="stretch")
    insight(
        trend_sentence(agg.rename(columns={by: "group"}), "group", labels[table])
        + (" 2025 values are preliminary." if agg.year.max() == 2025 else "")
    )
    st.caption(
        "Only additive measures are listed; NSO notes that Hậu Giang is included in Cần Thơ "
        "before 2004. 2025 values are preliminary."
    )

with weather_tab:
    weather = query("select * from mart_weather_month where dry_season_year is not null")
    points = weather.drop_duplicates("point_id").sort_values("in_merged_can_tho", ascending=False)
    city_points = points[points.in_merged_can_tho]
    point = st.selectbox(
        "Weather point",
        list(points.point_id),
        format_func=lambda p: (
            f"{points.set_index('point_id').place[p]} "
            f"({points.set_index('point_id').former_province[p]})"
        ),
        index=list(points.point_id).index("soc_trang")
        if "soc_trang" in set(points.point_id)
        else 0,
    )
    w = weather[(weather.point_id == point) & weather.dry_season_year.between(2001, 2025)]
    season = w.groupby("dry_season_year", as_index=False).agg(
        rain_mm=("rain_mm", "sum"),
        dry_days=("dry_days", "sum"),
    )
    # Rain and dry days drive how far salt water moves inland; temperature is not used.
    metric = st.radio(
        "Measure",
        ["rain_mm", "dry_days"],
        horizontal=True,
        format_func={"rain_mm": "Rainfall (mm)", "dry_days": "Days under 1 mm"}.get,
    )
    season["year type"] = season.dry_season_year.map(
        lambda y: "Severe salinity year" if y in (2016, 2020) else "Other year"
    )
    fig = px.bar(
        season,
        x="dry_season_year",
        y=metric,
        color="year type",
        color_discrete_map={"Severe salinity year": PALETTE[1], "Other year": PALETTE[0]},
        labels={
            "dry_season_year": "Dry season (December to April, ending in)",
            metric: "",
            "year type": "",
        },
    )
    fig.add_hline(
        y=season[metric].median(),
        line_dash="dot",
        line_color="gray",
        annotation_text="median",
    )
    st.plotly_chart(fig, width="stretch")
    place = points.set_index("point_id").place[point]
    insight(dry_season_sentence(season, place))
    drill = st.selectbox(
        "Drill down to the months of",
        sorted(season.dry_season_year, reverse=True),
        index=sorted(season.dry_season_year, reverse=True).index(2016),
    )
    months = w[w.dry_season_year == drill].sort_values(["year", "month"])
    months["month"] = months.year.astype(str) + "-" + months.month.astype(str).str.zfill(2)
    st.dataframe(
        months[["month", "rain_mm", "dry_days"]]
        .set_index("month")
        .style.format({"rain_mm": "{:,.1f}", "dry_days": "{:,.0f}"})
        .apply(
            lambda r: ["background-color: #eda10033" if r.rain_mm < 10 else ""] * len(r), axis=1
        ),
        width="stretch",
    )
    st.write(dry_months_sentence(months, drill))
    st.caption(
        "NASA POWER daily data (0.5° grid), summed per month in the warehouse. "
        f"{len(city_points)} of the {len(points)} points lie in merged Cần Thơ City."
    )

with price_tab:
    prices = query("select date, market, price_vnd_per_kg from mart_rice_price order by date")
    fig = px.line(
        prices,
        x="date",
        y="price_vnd_per_kg",
        color="market",
        color_discrete_sequence=PALETTE,
        labels={"price_vnd_per_kg": "Wholesale rice price (VND/kg)", "date": "", "market": ""},
    )
    fig.update_traces(line_width=2)
    st.plotly_chart(fig, width="stretch")
    pstats = price_stats(prices)
    st.dataframe(
        pstats.style.format(
            {
                "Mean (VND/kg)": "{:,.0f}",
                "Min (VND/kg)": "{:,.0f}",
                "Max (VND/kg)": "{:,.0f}",
                "Year-to-year sd": "{:.1%}",
            },
            na_rep="too short",
        ),
        width="stretch",
    )
    insight(price_sentence(pstats, PRICE_SD["rice"]))
    st.caption(
        "WFP monthly wholesale rice prices, January 2008 to June 2022 (markets near the city)."
    )
