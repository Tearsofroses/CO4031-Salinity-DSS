"""Home page. Run: streamlit run app/Home.py (from src/). Owner: Member 1."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so pages can import app.*, models.*

from app.db import kpi_gap_table  # noqa: E402
from app.insights import (  # noqa: E402
    gap_closure,
    gap_closure_sentence,
    gap_sentence,
    kpi_checks,
    kpi_verdict,
    why_lines,
)
from app.ui import (  # noqa: E402
    PADDY,
    REFERENCE,
    SHRIMP,
    USE_COLORS,
    input_sources,
    insight,
    kpi_scorecard,
    page_setup,
    plans_to_test,
    plot,
    question,
    saved_objective,
    saved_plan_caption,
    show_table,
    source_tag,
    zones,
)
from models.zone_plan import (  # noqa: E402
    RICE_FLOOR_T,
    USE_NAMES,
    expected_profit,
    limit_breaches,
    plan_summary,
    simulate_per_ha,
    simulate_plan,
)

page_setup("Salinity-aware crop planning DSS")
st.title("Salinity-aware crop planning DSS")
st.write(
    "For the Department of Agriculture and Environment of Cần Thơ City: decide how many hectares "
    "go to each land use in each zone before the season."
)

st.subheader("Why plan differently: where the city stands against its targets")
gaps = kpi_gap_table()
if gaps is None:
    st.caption("The gap analysis needs the warehouse (marts.mart_kpi_gap).")
else:
    numeric = gaps.dropna(subset=["current_value", "target_value"]).copy()
    numeric["label"] = numeric.kpi_code.str.split("_").str[0] + " " + numeric.period
    # Same measure as report Figure fig:gap-chart: above 1 = target missed by that factor.
    ratio = numeric.current_value / numeric.target_value
    numeric["factor"] = ratio.where(numeric.direction == "at_most", 1 / ratio)
    numeric["status"] = numeric.met.map({True: "target met", False: "target missed"})
    fig = px.bar(
        numeric,
        x="factor",
        y="label",
        color="status",
        orientation="h",
        text=numeric.apply(lambda r: f"{r.current_value:g} vs {r.target_value:g} {r.unit}", 1),
        color_discrete_map={"target met": PADDY, "target missed": SHRIMP},
        labels={"factor": "how far from the target (above 1 = missed by that factor)", "label": ""},
    )
    fig.add_vline(x=1, line_dash="dot", line_color=REFERENCE, annotation_text="target")
    fig.update_layout(height=300, legend_title_text="", xaxis_type="log")
    plot(fig)
    insight(gap_sentence(gaps))
    show_table(
        gaps.assign(
            status=gaps.met.map({True: "✓ met", False: "✗ missed"}).fillna("no number"),
        )[
            [
                "goal",
                "kpi",
                "scope",
                "period",
                "current_value",
                "target_value",
                "unit",
                "status",
                "evidence_id",
            ]
        ].rename(columns={"evidence_id": "evidence"}),
        {"current_value": "{:,.2f}", "target_value": "{:,.0f}"},
    )
    st.caption(
        f"{source_tag('warehouse')} marts.mart_kpi_gap: current values cited from public "
        "sources (evidence log, docs/reference/stakeholder-evidence.md, E-numbers) or, for "
        "rice damaged, cited hectares divided by the NSO planted area in the warehouse. Targets "
        "are the group's proposals, except the city's own rice plan (G3). G2 is not measured "
        "for the current practice: the Risk Simulator estimates it for any plan."
    )

question("Would you plant shrimp everywhere? It earns the most per hectare.")

zone_list = zones()
rice_floor = st.session_state.get("rice_floor", RICE_FLOOR_T)
plans, zone_list, rice_floor, run_id = plans_to_test(zone_list, rice_floor)
REC = next(iter(plans))  # the saved plan, or the LP plan solved now
summaries = {name: plan_summary(p, zone_list) for name, p in plans.items()}
sims = {name: simulate_plan(p, zone_list) for name, p in plans.items()}
rec, shrimp, rice_first = (summaries[n] for n in plans)
rec_sims, shrimp_sims = sims[REC], sims["Shrimp wherever possible"]

# The shrimp question, answered from the simulation of the zone where shrimp pays most.
shrimp_zones = [z for z in zone_list if "D" in z.suitable]
if shrimp_zones:
    z = max(shrimp_zones, key=lambda z: expected_profit(z)["D"])
    d = simulate_per_ha("D", z.probabilities)
    st.write(
        f"No. Shrimp only pays the most per hectare in {z.name} "
        f"({expected_profit(z)['D']:,.0f} million VND/ha expected), but loses money in "
        f"{(d < 0).mean():.0%} of simulated years there when disease or a bad season hits. "
        "Below, the recommended plan is compared with putting all brackish land into shrimp."
    )

st.subheader("Recommended plan, compared with shrimp wherever possible")
st.caption(saved_plan_caption(run_id))
cols = st.columns(4)
for col, (label, key, fmt) in zip(
    cols,
    [
        ("Expected profit (bn VND)", "Expected profit (bn VND)", "{:,.1f}"),
        ("Severe-year profit (bn VND)", "Severe-year profit (bn VND)", "{:,.1f}"),
        ("Rice (t)", "Rice (t)", "{:,.0f}"),
    ],
    strict=False,
):
    col.metric(
        label,
        fmt.format(rec[key]),
        delta=fmt.format(rec[key] - shrimp[key]) + " vs shrimp",
    )
cols[3].metric(
    "Worst 5% of years (bn VND)",
    f"{np.percentile(rec_sims, 5):,.1f}",
    delta=f"{np.percentile(rec_sims, 5) - np.percentile(shrimp_sims, 5):,.1f} vs shrimp",
)
st.caption(f"{source_tag('model')} computed from these inputs:")
input_sources()
gap = rec["Expected profit (bn VND)"] - shrimp["Expected profit (bn VND)"]
loss_rec, loss_shrimp = (rec_sims < 0).mean(), (shrimp_sims < 0).mean()
tail = np.percentile(rec_sims, 5) - np.percentile(shrimp_sims, 5)
risk_text = (
    f"keeps {tail:,.1f} bn VND {'more' if tail >= 0 else 'less'} in the worst 5% of years "
    "(neither plan makes a city-wide loss in any simulated year)"
    if max(loss_rec, loss_shrimp) < 0.0005
    else f"loses money in {loss_rec:.1%} of simulated years against {loss_shrimp:.1%}"
)
insight(
    f"The recommended plan expects {abs(gap):,.1f} bn VND a year "
    f"{'more' if gap >= 0 else 'less'} than shrimp wherever possible, grows "
    f"{rec['Rice (t)'] - shrimp['Rice (t)']:,.0f} t more rice, and {risk_text}. "
    f"Against rice first it expects "
    f"{rec['Expected profit (bn VND)'] - rice_first['Expected profit (bn VND)']:+,.1f} bn VND."
)

for name, found in ((n, limit_breaches(p, zone_list)) for n, p in plans.items()):
    if found:
        st.warning(
            f"{name} goes over a zone limit ({'; '.join(found)}); it is shown only to measure "
            "what that limit costs or saves, not as a plan the Department could adopt."
        )

st.subheader("KPI scorecard of the recommended plan")
checks = kpi_checks(
    plans[REC],
    zone_list,
    rice_floor,
    rec_sims,
    baseline_profit_bn=rice_first["Expected profit (bn VND)"],
)
kpi_scorecard(checks)
insight(
    kpi_verdict(REC, checks)
    + " G1 compares with rice first, the plan the zones would follow without the DSS."
)

st.subheader("Which gaps the plan closes")
closure = gap_closure(
    summaries,
    sims,
    REC,
    "Rice first",
    rice_floor,
    sum(z.water_m3 for z in zone_list),
    gaps,
)
insight(gap_closure_sentence(closure, REC))
# st.table wraps the long cells (the gap today), so all columns fit on a projector.
st.table(
    closure.assign(
        **{
            "Better than rice first": closure["Better than rice first"].map(
                {True: "✓ better", False: "✗ worse"}
            ),
            "Meets target": closure["Meets target"].map({True: "✓ meets", False: "✗ not yet"}),
        }
    )
    .fillna({"Better than rice first": "–", "Meets target": "–"})
    .set_index("Goal")
    .style.format({"Rice first": "{:,.1f}", "Recommended": "{:,.1f}"}, na_rep="–")
)
st.caption(
    f"{source_tag('warehouse')} City today: marts.mart_kpi_gap (the gaps above). "
    f"{source_tag('model')} Rice first and the recommended plan: the same KPI computed by the "
    "models for the four planning zones (illustrative inputs), with rice first standing in for "
    "the practice without the DSS. A severe year is the 2016-type scenario in every zone."
)

st.subheader("Where each land use goes, and why")
plan = plans[REC]
long = (
    plan.rename(columns=USE_NAMES).reset_index().melt("zone", var_name="land use", value_name="ha")
)
fig = px.bar(
    long[long.ha > 0.05],
    y="zone",
    x="ha",
    color="land use",
    orientation="h",
    color_discrete_map=USE_COLORS,
    category_orders={"land use": list(USE_NAMES.values())},
    labels={"ha": "hectares", "zone": "", "land use": ""},
    text_auto=".0f",
)
fig.update_layout(yaxis={"categoryorder": "array", "categoryarray": list(plan.index)[::-1]})
plot(fig)
objective, weights = saved_objective(run_id)
lines = why_lines(plan, zone_list, rice_floor, objective, weights)
st.markdown("\n".join(f"- {line}" for line in lines))
st.caption(
    "Read from the linear program: a limit is used up when nothing of it is left; the value "
    "of one more unit is its shadow price."
)

st.subheader("The planning meeting, page by page")
st.dataframe(
    pd.DataFrame(
        [
            ("Intelligence", "OLAP Explorer", "Where and when did salinity hurt rice before?"),
            ("Intelligence", "Data Quality", "Which data can we trust, and what is assumed?"),
            ("Design", "Crop Plan Optimizer", "What is the best feasible split of land?"),
            ("Choice", "Risk Simulator", "How bad can each plan get?"),
            ("Choice", "AHP Priorities", "Do our priorities agree, and which plan fits them?"),
        ],
        columns=["Phase (Simon)", "Page", "Question it answers"],
    ),
    hide_index=True,
    width="stretch",
)
