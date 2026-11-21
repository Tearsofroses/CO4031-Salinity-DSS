"""Crop Plan Optimizer page. Owner: Member 4.

LP allocation per zone (models.zone_plan) with what-if inputs and goal seek. The objective is
expected profit, severe-year profit, or the AHP-P weighted sum of the four goals with the weights
of a session saved in the warehouse (AHP Priorities page). A plan can be saved to the warehouse
(dss.plan_run), where the Risk Simulator and Home read it.
"""

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db import (  # noqa: E402
    STORE_HELP,
    ahp_sessions,
    get_writer,
    save_plan_run,
    session_weights,
)
from app.defaults import suggested_severe_probability  # noqa: E402
from app.insights import (  # noqa: E402
    floor_cost_sentence,
    kpi_checks,
    kpi_verdict,
    tradeoff_curve,
    tradeoff_sentence,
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
    plot,
    question,
    show_table,
    source_tag,
    zones,
)
from models.zone_plan import (  # noqa: E402
    DEFAULT_ZONES,
    RICE_FIRST_ORDER,
    RICE_FLOOR_T,
    USE_NAMES,
    USES,
    max_rice_for_profit,
    optimise,
    plan_summary,
    rule_plan,
    simulate_plan,
)

page_setup("Crop Plan Optimizer")
st.title("Crop Plan Optimizer")
question("What is the best feasible split of land in each zone this season?")
input_sources()

ZONE_EDITOR = "zone_inputs"

# What-if: every zone input is editable; the edited zones are shared with the other pages.
st.subheader("Zones and limits (what-if)")
inputs = pd.DataFrame(
    [
        {
            "zone": z.name,
            "area (ha)": float(z.area_ha),
            "P normal": float(z.probabilities[0]),
            "P moderate": float(z.probabilities[1]),
            "P severe": float(z.probabilities[2]),
            "fresh water (million m3)": float(z.water_m3) / 1e6,
            "rice-shrimp cap (ha)": float(z.rice_shrimp_cap_ha),
            "shrimp-only cap (share)": float(z.shrimp_only_cap_share),
            "suitable uses": "".join(z.suitable),
        }
        for z in zones()
    ]
)
# Zone names as a locked column rather than the index, which Streamlit draws faded.
# The key and the float columns keep the editor's identity stable across reruns: without them the
# zones saved after an edit (floats) changed the table's data, Streamlit treated it as a new
# widget and dropped the next edit.
edited = st.data_editor(
    inputs,
    key=ZONE_EDITOR,
    width="stretch",
    hide_index=True,
    disabled=["zone", "suitable uses"],
    column_config={
        "area (ha)": st.column_config.NumberColumn(
            min_value=0.0, help="Farm land in the zone to plan (G4 land limit)"
        ),
        "P normal": st.column_config.NumberColumn(
            min_value=0.0, max_value=1.0, help="Chance of a normal dry season (little salinity)"
        ),
        "P moderate": st.column_config.NumberColumn(
            min_value=0.0, max_value=1.0, help="Chance of a moderate salinity season"
        ),
        "P severe": st.column_config.NumberColumn(
            min_value=0.0,
            max_value=1.0,
            help="Chance of a 2016-type dry season; the OLAP Explorer's weather tab counts how "
            "often seasons were that dry",
        ),
        "fresh water (million m3)": st.column_config.NumberColumn(
            min_value=0.0, help="Confirmed dry-season fresh water for the zone (G4)"
        ),
        "rice-shrimp cap (ha)": st.column_config.NumberColumn(
            min_value=0.0, help="Most land the zone can rotate rice with shrimp"
        ),
        "suitable uses": st.column_config.TextColumn(
            help="Land uses allowed in the zone: A three rice crops, B two rice crops early, "
            "C rice-shrimp, D shrimp only, E rice-vegetable"
        ),
        "shrimp-only cap (share)": st.column_config.NumberColumn(
            min_value=0.0,
            max_value=1.0,
            step=0.05,
            help="Environmental cap on shrimp-only area, as a share of the zone",
        ),
    },
)
severe = suggested_severe_probability()
if severe is not None:
    st.caption(
        f"{source_tag('warehouse')} Suggested P severe for the Sóc Trăng zones: {severe:.2f}, "
        "the share of dry seasons since 2001 as dry as 2016 (OLAP Explorer, weather tab). "
        "A suggestion only; the table keeps your values."
    )
if st.button("Reset to the worked-case defaults"):
    st.session_state.pop("zones", None)
    st.session_state.pop(ZONE_EDITOR, None)
    st.rerun()

edited_zones = [
    replace(
        z,
        area_ha=float(r["area (ha)"]),
        probabilities=(float(r["P normal"]), float(r["P moderate"]), float(r["P severe"])),
        water_m3=float(r["fresh water (million m3)"]) * 1e6,
        rice_shrimp_cap_ha=float(r["rice-shrimp cap (ha)"]),
        shrimp_only_cap_share=float(r["shrimp-only cap (share)"]),
    )
    for z, (_, r) in zip(zones(), edited.iterrows(), strict=True)
]
if any(abs(sum(z.probabilities) - 1) > 1e-6 for z in edited_zones):
    st.warning("Each zone's probabilities should add up to 1; they are rescaled for now.")
st.session_state["zones"] = edited_zones

c1, c2 = st.columns(2)
with c1:
    rice_floor = st.slider(
        "City rice floor (t/year)",
        0,
        60_000,
        RICE_FLOOR_T,
        step=1_000,
        help="Food security (G3): minimum rice output over all zones.",
    )
    st.session_state["rice_floor"] = rice_floor
store = get_writer()
sessions = ahp_sessions(store, "plan") if store is not None else None
accepted = sessions[sessions.accepted] if sessions is not None else None
with c2:
    has_weights = accepted is not None and len(accepted) > 0
    choices = ["expected", "severe"] + (["weighted"] if has_weights else [])
    objective = st.radio(
        "Maximise",
        choices,
        horizontal=True,
        format_func={
            "expected": "Expected profit",
            "severe": "Profit in a severe year",
            "weighted": "AHP-weighted goals",
        }.get,
        help="AHP-weighted: the weighted sum of expected profit, severe-year profit, rice and "
        "fresh water saved, each divided by its own best value, with the weights of a saved "
        "AHP-P session (AHP Priorities page).",
    )
    if store is None:
        st.caption(STORE_HELP)
    elif accepted is None or not len(accepted):
        st.caption("Save a consistent session on the AHP Priorities page to maximise with it.")

weights, ahp_session_id = None, None
if objective == "weighted":
    ids = accepted.session_id.astype(int).tolist()
    wanted = st.session_state.get("ahp_session_id")
    ahp_session_id = st.selectbox(
        "AHP-P session (from the warehouse)",
        ids,
        index=ids.index(wanted) if wanted in ids else 0,
        format_func=lambda sid: (
            lambda r: (
                f"#{sid} {r.decision_maker}, {r.created_at:%d %b %Y %H:%M}, "
                f"CR {r.consistency_ratio:.3f}"
            )
        )(accepted.set_index("session_id").loc[sid]),
    )
    weights = session_weights(store, ahp_session_id)
    st.caption(
        f"{source_tag('warehouse')} Weights of session #{ahp_session_id}: "
        + ", ".join(f"{c} {w:.0%}" for c, w in weights.items())
    )

try:
    result = optimise(edited_zones, rice_floor, objective, weights)
except ValueError:
    st.error("No plan meets every limit. Lower the rice floor or loosen a zone's limits.")
    st.stop()

plan = result["plan_ha"]
summary = plan_summary(plan, edited_zones)
# What-if: keep the previous different result so each metric shows what the last edit changed.
runs = st.session_state.setdefault("optimizer_runs", [])
if not runs or not runs[-1].equals(summary):
    runs[:] = [*runs[-1:], summary]
previous = runs[0] if len(runs) == 2 else None

st.subheader("Recommended plan")
METRICS = [
    ("Expected profit", "Expected profit (bn VND)", "{:,.1f}", " bn VND"),
    ("Severe-year profit", "Severe-year profit (bn VND)", "{:,.1f}", " bn VND"),
    ("Rice", "Rice (t)", "{:,.0f}", " t"),
    ("Fresh water", "Fresh water (million m3)", "{:,.1f}", " M m³"),
]
cols = st.columns(4)
for col, (label, key, fmt, unit) in zip(cols, METRICS, strict=True):
    delta = None if previous is None else fmt.format(summary[key] - previous[key]) + unit
    col.metric(
        f"{label} ({unit.strip()})",  # unit in the label so the value is never cut off
        fmt.format(summary[key]),
        delta=delta,
        delta_color="off" if key.startswith("Fresh") else "normal",
    )
st.caption(f"{source_tag('model')} Deltas: change since the previous edit of the inputs.")
if previous is not None:
    changes = [
        f"{label.lower()} {fmt.replace('{:', '{:+').format(summary[key] - previous[key])}{unit}"
        for label, key, fmt, unit in METRICS
        if abs(summary[key] - previous[key]) > 1e-3
    ]
    insight("Your last edit changed " + ", ".join(changes) + ".")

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
st.markdown(
    "\n".join(f"- {line}" for line in why_lines(plan, edited_zones, rice_floor, objective, weights))
)

price = result["rice_floor_shadow_price"]
floor_cost = (
    ""
    if objective == "weighted"
    else floor_cost_sentence(edited_zones, rice_floor, objective, result["objective_million"])
)
if objective == "weighted":
    insight(
        f"The plan maximises the AHP-weighted score ({result['objective_million']:.3f}; 1 would "
        "mean every goal at its own best at once). Shadow prices are in score units here, so "
        "they are not shown; switch to expected profit to read the cost of the rice floor."
    )
elif price > 1e-6:
    insight(
        f"The rice floor binds: each extra tonne of rice required costs about {price:.2f} "
        f"million VND of profit (shadow price). {floor_cost}"
    )
else:
    insight(
        "The rice floor does not bind: the best plan already grows more rice than required. "
        + floor_cost
    )

if store is not None:
    c1, c2 = st.columns([3, 1])
    plan_note = c1.text_input("Note for this plan (optional)", key="plan_note")
    saved_by = c2.text_input("Saved by", value="Head of Crop Production", key="plan_saved_by")
    if st.button("Save this plan to the warehouse"):
        run_id = save_plan_run(
            store,
            plan,
            summary,
            objective,
            rice_floor,
            edited_zones,
            saved_by or "unknown",
            ahp_session_id,
            plan_note or None,
        )
        st.session_state["plan_run_id"] = run_id
        st.success(
            f"Saved as plan #{run_id}. The Risk Simulator and Home now test this saved plan."
        )

st.subheader("KPI scorecard")
rice_first = rule_plan(edited_zones, RICE_FIRST_ORDER)  # G1 baseline, within every limit
checks = kpi_checks(
    plan,
    edited_zones,
    rice_floor,
    simulate_plan(plan, edited_zones),
    baseline_profit_bn=plan_summary(rice_first, edited_zones)["Expected profit (bn VND)"],
)
kpi_scorecard(checks)
insight(kpi_verdict("This plan", checks) + " G2 uses 10,000 simulated years (Risk Simulator).")

st.subheader("Goal seek")
st.write("How much rice can the city grow while keeping expected profit at a target?")
most_profitable = optimise(edited_zones, 0, "expected")
best = most_profitable["objective_million"] / 1000
target = st.slider(
    "Expected profit target (bn VND)",
    0.0,
    float(round(best, 1)),
    float(round(best * 0.8, 1)),
    step=0.5,
)
seek = max_rice_for_profit(edited_zones, target * 1000)
st.metric("Most rice at that profit", f"{seek['rice_t']:,.0f} t")
curve = tradeoff_curve(edited_zones, best)
fig = px.line(
    curve,
    x="profit_bn",
    y="rice_t",
    markers=True,
    labels={"profit_bn": "Expected profit target (bn VND/year)", "rice_t": "Most rice (t/year)"},
    color_discrete_sequence=[PADDY],
)
fig.add_scatter(
    x=[target],
    y=[seek["rice_t"]],
    mode="markers",
    marker={"size": 14, "color": SHRIMP},
    name="your target",
)
fig.add_hline(y=rice_floor, line_dash="dot", line_color=REFERENCE, annotation_text="rice floor")
fig.update_layout(height=320, showlegend=False)
plot(fig)
rice_at_best = plan_summary(most_profitable["plan_ha"], edited_zones)["Rice (t)"]
insight(tradeoff_sentence(curve, rice_at_best))
with st.expander("Plan that achieves it (ha)"):
    show_table(seek["plan_ha"].rename(columns=USE_NAMES), "{:,.0f}")

with st.expander("Model and coefficients"):
    st.markdown(
        "Maximise expected (or severe-year) profit over hectares per zone and land use, subject "
        "to each zone's land, fresh water, labour (160,000 days), investment (40 bn VND), "
        "rice-shrimp and shrimp-only caps, and the city's rice floor. Expected profit per "
        "hectare uses the zone's scenario probabilities and the chance of a shrimp disease "
        "outbreak. Defaults: " + "; ".join(f"{z.name}: {z.note}" for z in DEFAULT_ZONES)
    )
    st.write(f"Land uses: {', '.join(USE_NAMES[u] for u in USES)}.")
