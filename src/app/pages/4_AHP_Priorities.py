"""AHP Priorities page (AHP-P). Owner: Member 1.

AHP-P, the decision makers' priorities for the seasonal plan: pairwise comparisons -> criterion
weights and consistency ratio (models.ahp), saved in the warehouse (schema dss, app.db) so the
Crop Plan Optimizer can use them as LP objective weights; several people's sessions can be
combined by geometric mean. Then a weighted score of the candidate plans
(models.zone_plan.plan_criteria) and its sensitivity to the weights. AHP-S, the project team's
choice of solution (report Section 3.0), is shown read-only at the end.
"""

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db import (  # noqa: E402
    STORE_HELP,
    ahp_criteria,
    ahp_sessions,
    decision_makers,
    default_judgements,
    get_writer,
    save_ahp_session,
    session_judgements,
    session_weights,
)
from app.insights import most_inconsistent_pair, weights_sentence  # noqa: E402
from app.ui import (  # noqa: E402
    CRITERIA_COLORS,
    PADDY,
    input_sources,
    insight,
    page_setup,
    plot,
    question,
    show_table,
    zones,
)
from models.ahp import (  # noqa: E402
    combine,
    contributions,
    judgements_from_matrix,
    lambda_max,
    matrix_from_judgements,
    priorities,
    reweight,
    score,
    winner_switch,
)
from models.zone_plan import (  # noqa: E402
    CRITERIA,
    CRITERIA_BENEFIT,
    RICE_FLOOR_T,
    USE_NAMES,
    candidate_plans,
    criteria_table,
    limit_breaches,
    optimise,
    plan_criteria,
)

WEIGHTED = "AHP-weighted LP (these weights)"

page_setup("AHP Priorities")
st.title("AHP Priorities")
question("Do our priorities agree, and which option do they favour?")
st.info(
    "**AHP-P: the decision makers' priorities for this season's plan.** Each person compares "
    "the four plan goals in pairs; the weights are saved in the warehouse and the Crop Plan "
    "Optimizer can use them as its objective weights. This is not AHP-S, the comparison the "
    "project team used to choose the solution (report Section 3.0), shown read-only at the end."
)
input_sources()

store = get_writer()
if store is None:
    st.warning(STORE_HELP + " Until then the page starts from equal judgements.")
    defaults, makers, sessions = {}, [], None
else:
    stored = tuple(ahp_criteria(store, "plan").criterion)
    if stored != CRITERIA:
        st.error(f"Warehouse AHP-P criteria {stored} differ from the model's {CRITERIA}.")
        st.stop()
    defaults = default_judgements(store, "plan")
    makers = decision_makers(store, "plan")
    sessions = ahp_sessions(store, "plan")

# Saaty scale 1-9 as one slider per pair: position -8..-1 = the left criterion matters more
# (judgement 9..2), 0 = equal, 1..8 = the right one matters more.
POSITIONS = list(range(-8, 9))
PAIRS = list(combinations(range(len(CRITERIA)), 2))
DEFAULT_START = "default"


def judgement(position: int) -> float:
    """How much more the left criterion matters than the right one."""
    return 1 - position if position <= 0 else 1 / (1 + position)


def position(value: float) -> int:
    """Nearest slider position of a judgement (inverse of judgement())."""
    p = 1 - value if value >= 1 else 1 / value - 1
    return int(min(max(round(p), -8), 8))


def show(position: int) -> str:
    # Labels must be unique: Streamlit maps a label back to its position on every rerun.
    if position == 0:
        return "equal"
    return f"← {1 - position}" if position < 0 else f"{1 + position} →"


def session_label(row) -> str:
    """'#3 Director, 12 Nov 2026 09:30, CR 0.004' for a row of ahp_sessions()."""
    combined = " (combined)" if isinstance(row.combined_from, list) else ""
    return (
        f"#{row.session_id} {row.decision_maker}{combined}, {row.created_at:%d %b %Y %H:%M}, "
        f"CR {row.consistency_ratio:.3f}"
    )


labels = {DEFAULT_START: "Default judgements (warehouse seed)"}
if sessions is not None:
    labels |= {str(r.session_id): session_label(r) for r in sessions.itertuples()}


def load_start() -> None:
    """Move the sliders to the chosen starting judgements."""
    pick = st.session_state["ahp_start"]
    source = defaults if pick == DEFAULT_START else session_judgements(store, int(pick))
    for i, j in PAIRS:
        st.session_state[f"ahp_{i}_{j}"] = position(source.get((CRITERIA[i], CRITERIA[j]), 1))


st.subheader("1. Compare the criteria in pairs")
c1, c2 = st.columns(2)
maker = c1.selectbox(
    "Who is judging",
    makers or ["(decision store not reachable)"],
    help="Roles from the warehouse (dw.decision_maker). Each saved session records who and when.",
)
c2.selectbox(
    "Start from",
    list(labels),
    format_func=labels.get,
    key="ahp_start",
    on_change=load_start,
    help="Load the judgements of a saved session, or the group's default starting point.",
)
st.write(
    "Move each slider towards the criterion that matters more, and by how much (1 to 9): "
    "← 3 means the left one matters 3 times as much."
)
n = len(CRITERIA)
matrix = np.ones((n, n))
for i, j in PAIRS:
    a, b = CRITERIA[i], CRITERIA[j]
    c1, c2, c3 = st.columns([2, 5, 2])
    c1.markdown(f"**{a}**")
    c3.markdown(f"**{b}**")
    key = f"ahp_{i}_{j}"
    start = {} if key in st.session_state else {"value": position(defaults.get((a, b), 1))}
    pick = c2.select_slider(
        f"{a} vs {b}",
        POSITIONS,
        format_func=show,
        label_visibility="collapsed",
        key=key,
        **start,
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
        color_discrete_sequence=[PADDY],
    )
    fig.update_layout(
        xaxis_tickformat=".0%",
        height=240,
        margin={"t": 10, "b": 10},
        yaxis={"categoryorder": "array", "categoryarray": list(CRITERIA)[::-1]},
    )
    plot(fig)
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
    show_table(pd.DataFrame(matrix, index=CRITERIA, columns=CRITERIA), "{:.2f}")

if store is not None:
    note = st.text_input("Note for this session (optional)", key="ahp_note")
    if st.button(
        f"Save this session for {maker}",
        disabled=cr > 0.10,
        help="Only consistent judgements (CR ≤ 0.10) can be saved and used by the optimizer.",
    ):
        sid = save_ahp_session(
            store,
            "plan",
            maker,
            judgements_from_matrix(CRITERIA, matrix),
            weights,
            lambda_max(matrix),
            cr,
            note=note or None,
        )
        st.session_state["ahp_session_id"] = sid
        st.success(
            f"Saved as session #{sid}. The Crop Plan Optimizer can now maximise with these "
            "weights (objective: AHP-weighted)."
        )
        sessions = ahp_sessions(store, "plan")

    with st.expander("Combine several people's judgements (geometric mean)"):
        st.write(
            "Pick the saved sessions of the people taking part. Each judgement of the group is "
            "the geometric mean of theirs, which keeps the matrix reciprocal."
        )
        own = sessions[sessions.accepted & sessions.combined_from.isna()]
        own_labels = {int(r.session_id): session_label(r) for r in own.itertuples()}
        chosen = st.multiselect("Sessions to combine", list(own_labels), format_func=own_labels.get)
        if len(chosen) >= 2:
            group = combine(
                [matrix_from_judgements(CRITERIA, session_judgements(store, s)) for s in chosen]
            )
            g_weights, g_cr = priorities(group)
            g = dict(zip(CRITERIA, g_weights, strict=True))
            people = pd.DataFrame(
                {f"#{s}": session_weights(store, s) for s in chosen} | {"Group": g}
            ).loc[list(CRITERIA)]
            show_table(people, "{:.0%}")
            st.write(f"Group consistency ratio: {g_cr:.3f}. " + weights_sentence(g))
            if st.button("Save the group's session", disabled=g_cr > 0.10):
                sid = save_ahp_session(
                    store,
                    "plan",
                    "Group (combined)",
                    judgements_from_matrix(CRITERIA, group),
                    g,
                    lambda_max(group),
                    g_cr,
                    combined_from=chosen,
                )
                st.session_state["ahp_session_id"] = sid
                st.success(f"Saved the group's session as #{sid}.")
        else:
            st.caption("Choose at least two saved, consistent sessions.")

st.subheader("2. Which plan do these priorities favour?")
zone_list = zones()
rice_floor = st.session_state.get("rice_floor", RICE_FLOOR_T)
# The plan the LP builds from these weights (Equation lp-weighted), next to the profit-only LP
# and the two rules of thumb: the weights then both build a plan and choose among plans.
candidates = candidate_plans(zone_list, rice_floor)
plans = {"Profit-only LP": candidates.pop("Recommended (LP)")} | candidates
try:
    weighted = optimise(zone_list, rice_floor, "weighted", weights)["plan_ha"]
    plans = {WEIGHTED: weighted} | plans
except ValueError:
    pass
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
    color_discrete_map=CRITERIA_COLORS,
    labels={"points": "AHP score (0 to 1), split by criterion", "plan": ""},
)
fig.update_layout(height=260, margin={"t": 10, "b": 10}, legend_title_text="")
plot(fig)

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
            f"{name} goes over a zone limit ({'; '.join(found)}), so it cannot be "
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

show_table(
    values,
    {
        "Profit": "{:,.1f}",
        "Downside risk": "{:,.1f}",
        "Food security": "{:,.0f}",
        "Resource use": "{:.0%}",
    },
)
st.caption(
    "Profit: expected city profit (bn VND/year). Downside risk: profit at risk, how far the "
    "worst 5% of simulated years fall below the expected profit (bn VND). Food security: rice "
    "in a normal year (t). Resource use: share of each "
    "zone's fresh water, labour and investment limit the plan uses, averaged. Each criterion is "
    "rescaled 0-1 across the plans before weighting; the other weights keep their ratios "
    "when one changes. The sensitivity keeps the AHP-weighted plan fixed: with other weights "
    f"the LP would build a different plan. Rice floor of both LP plans: {rice_floor:,.0f} t."
)

with st.expander("Land uses in one zone, per hectare"):
    by_name = {z.name: z for z in zone_list}
    zone = by_name[st.selectbox("Zone", list(by_name), index=min(2, len(by_name) - 1))]
    per_ha = criteria_table(zone)
    use_scores = score(per_ha, weights, CRITERIA_BENEFIT)
    shown = per_ha.loc[use_scores.index].assign(**{"AHP score": use_scores}).rename(index=USE_NAMES)
    show_table(
        shown,
        {
            "Profit": "{:,.1f}",
            "Downside risk": "{:.0%}",
            "Food security": "{:.1f}",
            "Resource use": "{:.2f}",
            "AHP score": "{:.2f}",
        },
    )
    st.caption(
        "Profit: expected million VND/ha. Downside risk: simulated chance of a loss. Food "
        "security: rice t/ha. Resource use: water, labour and investment rescaled 0-1 over the "
        "five uses and averaged."
    )

with st.expander("AHP-S: how the project team chose the solution (read-only)"):
    if store is None:
        st.caption(STORE_HELP)
    else:
        solution = ahp_sessions(store, "solution")
        crit = ahp_criteria(store, "solution")
        if len(solution):
            row = solution.iloc[0]
            s_weights = session_weights(store, int(row.session_id))
            st.caption(f"Stored in the warehouse as {session_label(row)}.")
        else:
            s_matrix = matrix_from_judgements(
                tuple(crit.criterion), default_judgements(store, "solution")
            )
            raw, s_cr = priorities(s_matrix)
            s_weights = dict(zip(crit.criterion, raw, strict=True))
            st.caption(
                f"Computed from the seed judgements (CR {s_cr:.3f}); not yet stored as a "
                "session. Store it with: python -m app.record_solution_ahp (from src/)."
            )
        show_table(
            crit.set_index("criterion")[["description"]].assign(weight=pd.Series(s_weights)),
            {"weight": "{:.3f}"},
        )
        st.write(
            "Different purpose, people and options from AHP-P above: the student team, while "
            "designing the project, weighed six criteria to choose among solutions S0-S5 "
            "(current process, warehouse with dashboards, spreadsheet LP, forecasting, compound "
            "DSS, national platforms). The compound DSS, this application, scored highest. Same "
            "method and code (Saaty scale, eigenvector, CR < 0.10)."
        )
