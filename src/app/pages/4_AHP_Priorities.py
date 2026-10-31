"""AHP Priorities page. Owner: Member 1.

Pairwise comparisons -> criterion weights and consistency ratio (models.ahp), then a weighted
score of the candidate plans (models.zone_plan.plan_criteria) and its sensitivity to the weights.
"""

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.insights import most_inconsistent_pair, weights_sentence  # noqa: E402
from app.ui import ILLUSTRATIVE, PALETTE, insight, question, zones  # noqa: E402
from models.ahp import contributions, priorities, reweight, score, winner_switch  # noqa: E402
from models.zone_plan import (  # noqa: E402
    CRITERIA,
    CRITERIA_BENEFIT,
    RICE_FLOOR_T,
    USE_NAMES,
    candidate_plans,
    criteria_table,
    limit_breaches,
    plan_criteria,
)

st.set_page_config(page_title="AHP Priorities", layout="wide")
st.title("AHP Priorities")
question("Do our priorities agree, and which option do they favour?")
st.caption(ILLUSTRATIVE)

# Saaty scale 1-9 as one slider per pair: position -8..-1 = the left criterion matters more
# (judgement 9..2), 0 = equal, 1..8 = the right one matters more.
POSITIONS = list(range(-8, 9))
# Group's starting judgements (case model): profit = risk > food security > resource use.
DEFAULTS = {
    ("Profit", "Downside risk"): 1,
    ("Profit", "Food security"): 2,
    ("Profit", "Resource use"): 3,
    ("Downside risk", "Food security"): 2,
    ("Downside risk", "Resource use"): 3,
    ("Food security", "Resource use"): 2,
}


def judgement(position: int) -> float:
    """How much more the left criterion matters than the right one."""
    return 1 - position if position <= 0 else 1 / (1 + position)


def show(position: int) -> str:
    # Labels must be unique: Streamlit maps a label back to its position on every rerun.
    if position == 0:
        return "equal"
    return f"← {1 - position}" if position < 0 else f"{1 + position} →"


st.subheader("1. Compare the criteria in pairs")
st.write(
    "Move each slider towards the criterion that matters more, and by how much (1 to 9): "
    "← 3 means the left one matters 3 times as much."
)
n = len(CRITERIA)
matrix = np.ones((n, n))
for i, j in combinations(range(n), 2):
    a, b = CRITERIA[i], CRITERIA[j]
    c1, c2, c3 = st.columns([2, 5, 2])
    c1.markdown(f"**{a}**")
    c3.markdown(f"**{b}**")
    pick = c2.select_slider(
        f"{a} vs {b}",
        POSITIONS,
        value=1 - DEFAULTS[a, b],
        format_func=show,
        label_visibility="collapsed",
        key=f"ahp_{i}_{j}",
    )
    matrix[i, j] = judgement(pick)
    matrix[j, i] = 1 / matrix[i, j]

raw_weights, cr = priorities(matrix)
weights = dict(zip(CRITERIA, raw_weights, strict=True))
c1, c2 = st.columns([3, 1])
with c1:
    fig = px.bar(
        x=list(weights.values()),
        y=list(weights),
        orientation="h",
        text_auto=".0%",
        labels={"x": "weight", "y": ""},
        color_discrete_sequence=[PALETTE[0]],
    )
    fig.update_layout(
        xaxis_tickformat=".0%",
        height=240,
        margin={"t": 10, "b": 10},
        yaxis={"categoryorder": "array", "categoryarray": list(CRITERIA)[::-1]},
    )
    st.plotly_chart(fig, width="stretch")
with c2:
    st.metric("Consistency ratio", f"{cr:.3f}")
    if cr <= 0.10:
        st.success("Consistent enough (CR ≤ 0.10).")
    else:
        st.error("Inconsistent judgements (CR > 0.10): revise the pairs.")
insight(weights_sentence(weights))
if cr > 0.10:
    st.warning(most_inconsistent_pair(matrix, raw_weights, CRITERIA))
with st.expander("Pairwise matrix"):
    st.dataframe(pd.DataFrame(matrix, index=CRITERIA, columns=CRITERIA).style.format("{:.2f}"))

st.subheader("2. Which plan do these priorities favour?")
zone_list = zones()
rice_floor = st.session_state.get("rice_floor", RICE_FLOOR_T)
plans = candidate_plans(zone_list, rice_floor)
values = plan_criteria(plans, zone_list)
parts = contributions(values, weights, CRITERIA_BENEFIT)
ranking = parts.sum(axis=1).sort_values(ascending=False)
winner, runner_up = ranking.index[0], ranking.index[1]

long = (
    parts.loc[ranking.index]
    .reset_index(names="plan")
    .melt(id_vars="plan", var_name="criterion", value_name="points")
)
fig = px.bar(
    long,
    x="points",
    y="plan",
    color="criterion",
    orientation="h",
    category_orders={"plan": list(ranking.index), "criterion": list(CRITERIA)},
    color_discrete_sequence=PALETTE,
    labels={"points": "AHP score (0 to 1), split by criterion", "plan": ""},
)
fig.update_layout(height=260, margin={"t": 10, "b": 10}, legend_title_text="")
st.plotly_chart(fig, width="stretch")

gap = parts.loc[winner] - parts.loc[runner_up]
gains = [c for c in gap.sort_values(ascending=False).index if gap[c] > 0.005][:2]
losses = [c for c in gap.sort_values().index if gap[c] < -0.005][:1]
text = (
    f"With these weights, **{winner}** scores best ({ranking[winner]:.2f}, against "
    f"{ranking[runner_up]:.2f} for {runner_up})"
)
if gains:
    text += ". It gains most on " + " and ".join(
        f"{c.lower()} (+{gap[c]:.2f} points)" for c in gains
    )
if losses:
    c = losses[0]
    text += f", while {runner_up} does better on {c.lower()} ({-gap[c]:.2f} points)"
st.info(text + ".")

breaches = {name: limit_breaches(p, zone_list) for name, p in plans.items()}
for name, found in breaches.items():
    if found:
        st.warning(
            f"{name} needs more than the zones have ({'; '.join(found)}), so it cannot be "
            "carried out as it stands."
        )

risk = "Downside risk"
doubled = min(2 * weights[risk], 1.0)
top = score(values, reweight(weights, risk, doubled), CRITERIA_BENEFIT).index[0]
lines = [
    f"If the weight on downside risk doubled ({weights[risk]:.0%} → {doubled:.0%}), "
    + (f"{winner} would still win." if top == winner else f"{top} would win instead.")
]
for c in CRITERIA:
    switch = winner_switch(values, weights, CRITERIA_BENEFIT, c)
    if switch:
        move = "rises" if switch[0] > weights[c] else "falls"
        lines.append(f"{switch[1]} wins if the {c.lower()} weight {move} to {switch[0]:.0%}")
    else:
        lines.append(f"no {c.lower()} weight from 0% to 100% changes the winner")
st.write(lines[0] + " Sensitivity, one weight at a time: " + "; ".join(lines[1:]) + ".")

st.dataframe(
    values.style.format(
        {
            "Profit": "{:,.1f}",
            "Downside risk": "{:.1%}",
            "Food security": "{:,.0f}",
            "Resource use": "{:.0%}",
        }
    ),
    width="stretch",
)
st.caption(
    "Profit: expected city profit (bn VND/year). Downside risk: simulated chance the city makes "
    "a loss in a year. Food security: rice in a normal year (t). Resource use: share of each "
    "zone's fresh water, labour and investment limit the plan uses, averaged. Each criterion is "
    "rescaled 0-1 across the three plans before weighting; the other weights keep their ratios "
    f"when one changes. Rice floor for the recommended plan: {rice_floor:,.0f} t."
)

with st.expander("Land uses in one zone, per hectare"):
    by_name = {z.name: z for z in zone_list}
    zone = by_name[st.selectbox("Zone", list(by_name), index=min(2, len(by_name) - 1))]
    per_ha = criteria_table(zone)
    use_scores = score(per_ha, weights, CRITERIA_BENEFIT)
    shown = per_ha.loc[use_scores.index].assign(**{"AHP score": use_scores}).rename(index=USE_NAMES)
    st.dataframe(
        shown.style.format(
            {
                "Profit": "{:,.1f}",
                "Downside risk": "{:.0%}",
                "Food security": "{:.1f}",
                "Resource use": "{:.2f}",
                "AHP score": "{:.2f}",
            }
        ),
        width="stretch",
    )
    st.caption(
        "Profit: expected million VND/ha. Downside risk: simulated chance of a loss. Food "
        "security: rice t/ha. Resource use: water, labour and investment rescaled 0-1 over the "
        "five uses and averaged."
    )
