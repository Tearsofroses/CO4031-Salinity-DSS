"""AHP Priorities page. Owner: Member 1.

Pairwise comparisons -> criterion weights and consistency ratio (models.ahp), then a weighted
ranking of the land uses suitable in a zone.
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
from app.ui import ILLUSTRATIVE, PALETTE, USE_COLORS, insight, question, zones  # noqa: E402
from models.ahp import priorities, score  # noqa: E402
from models.zone_plan import CRITERIA, CRITERIA_BENEFIT, USE_NAMES, criteria_table  # noqa: E402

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

st.subheader("2. Rank the land uses in a zone")
by_name = {z.name: z for z in zones()}
zone = by_name[st.selectbox("Zone", list(by_name), index=min(2, len(by_name) - 1))]
values = criteria_table(zone)
ranking = score(values, weights, CRITERIA_BENEFIT)
ranked = pd.DataFrame({"land use": [USE_NAMES[u] for u in ranking.index], "score": ranking.values})
fig = px.bar(
    ranked,
    x="score",
    y="land use",
    color="land use",
    orientation="h",
    text_auto=".2f",
    color_discrete_map=USE_COLORS,
    labels={"score": "AHP score (0 to 1)", "land use": ""},
)
fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
st.plotly_chart(fig, width="stretch")
shown = values.rename(index=USE_NAMES)
st.dataframe(
    shown.style.format(
        {
            "Profit": "{:,.1f}",
            "Downside risk": "{:.0%}",
            "Food security": "{:.1f}",
            "Resource use": "{:.2f}",
        }
    ),
    width="stretch",
)
st.caption(
    "Profit: expected million VND/ha. Downside risk: simulated chance of a loss. Food security: "
    "rice t/ha. Resource use: water, labour and investment rescaled 0-1 and averaged. Each "
    "criterion is rescaled 0-1 across the uses in the zone before weighting."
)
