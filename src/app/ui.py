"""Shared page helpers: the agricultural colours and chart template, fixed colours per entity,
and the zone inputs every model page uses."""

from collections.abc import Callable

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from app.defaults import default_zones
from models.zone_plan import (
    CRITERIA,
    USE_NAMES,
    Zone,
    candidate_plans,
    optimise,
    zone_from_dict,
)

# Page colours, the same as .streamlit/config.toml. Built for a projector: near-black ink on a
# warm rice-paper page (16:1).
PAGE = "#fbfaf5"
INK = "#17200f"
GRID = "#d5dcc6"  # recessive on purpose: tick labels and axis lines carry the reading
AXIS = "#5d6450"
INK_SOFT = "#3d4733"  # captions, 9.4:1
REFERENCE = "#4a4036"  # dotted reference lines (salinity years, median, break-even), 9.7:1

# Agricultural hues. Every one is >= 3:1 on the page, and every pair that is drawn side by side
# (stacked land uses, AHP criteria, province lines) stays apart under protanopia and
# deuteranopia (OKLab delta E >= 8, checked with the dataviz palette validator).
PADDY = "#2b9f4a"  # rice paddy green
HARVEST = "#805307"  # ripe rice / alluvium brown
BRACKISH = "#2fa094"  # brackish water teal
SHRIMP = "#f25820"  # shrimp orange; also salinity stress and losses
WATER = "#0b4da8"  # fresh-water blue
EGGPLANT = "#5f28b2"  # vegetable purple

# Categorical order for entities without a meaning of their own (provinces, seasons, markets).
# The first three stay apart in every pair, so crossing lines remain readable.
PALETTE = [WATER, SHRIMP, PADDY, HARVEST, EGGPLANT, BRACKISH]
# Colour follows the entity on every page, and says what the land is used for.
USE_COLORS = dict(
    zip(USE_NAMES.values(), [PADDY, HARVEST, BRACKISH, SHRIMP, EGGPLANT], strict=True)
)
CRITERIA_COLORS = dict(zip(CRITERIA, [HARVEST, SHRIMP, PADDY, WATER], strict=True))
PROVINCE_COLORS = {"Cần Thơ": PALETTE[0], "Hậu Giang": PALETTE[1], "Sóc Trăng": PALETTE[2]}

FONT = '"Source Sans", "Source Sans Pro", "Segoe UI", sans-serif'
_axis = {
    "gridcolor": GRID,
    "linecolor": AXIS,
    "tickcolor": AXIS,
    "zerolinecolor": AXIS,
    "showline": True,
    "ticks": "outside",
    "tickfont": {"size": 15, "color": INK},
    "title": {"font": {"size": 17, "color": INK}},
    "automargin": True,
}
pio.templates["agri"] = go.layout.Template(
    layout={
        "font": {"family": FONT, "size": 16, "color": INK},
        "paper_bgcolor": PAGE,
        "plot_bgcolor": PAGE,
        "colorway": PALETTE,
        "xaxis": _axis,
        "yaxis": _axis,
        "legend": {"font": {"size": 15, "color": INK}},
        "hoverlabel": {
            "font": {"family": FONT, "size": 15, "color": INK},
            "bgcolor": "#ffffff",
            "bordercolor": AXIS,
        },
        "shapedefaults": {"line": {"color": REFERENCE, "width": 2}},
        # A page-coloured box keeps reference-line labels readable where they cross a bar.
        "annotationdefaults": {
            "font": {"size": 15, "color": INK},
            "bgcolor": "rgba(251, 250, 245, 0.9)",
        },
    },
    data={
        "scatter": [go.Scatter(line={"width": 3}, marker={"size": 9})],
        # A 2 px page-coloured gap between stacked or adjacent bars; labels stay horizontal.
        "bar": [
            go.Bar(marker={"line": {"color": PAGE, "width": 2}}, textfont={"size": 15}, textangle=0)
        ],
        "box": [go.Box(line={"width": 2})],
    },
)
pio.templates.default = "plotly_white+agri"


# Streamlit draws captions at 60 % opacity (about 4.4:1 on this page): too faint on a projector.
_READABLE_CAPTIONS = (
    f"<style>[data-testid='stCaptionContainer'] {{opacity: 1; color: {INK_SOFT};}}</style>"
)


def page_setup(title: str) -> None:
    """Page title, wide layout and full-contrast captions; call first on every page."""
    st.set_page_config(page_title=title, layout="wide")
    st.html(_READABLE_CAPTIONS)


def show_table(
    df: pd.DataFrame,
    fmt: str | dict | None = None,
    row_css: Callable[[pd.Series], str] | None = None,
    **format_kwargs,
) -> None:
    """st.dataframe with the row labels as an ordinary column.

    Streamlit draws index cells faded (about 4.4:1 on this page) and ignores Styler colours on
    them; an ordinary column is drawn in full ink. A string fmt applies to every column but the
    labels; row_css(row) returns the CSS for a whole row.
    """
    # An unnamed single index becomes a blank header rather than "index".
    if df.index.nlevels == 1 and df.index.name is None:
        df = df.rename_axis("")
    shown = df.reset_index()
    styler = shown.style
    if isinstance(fmt, str):
        styler = styler.format(fmt, subset=list(df.columns), **format_kwargs)
    elif fmt:
        styler = styler.format(fmt, **format_kwargs)
    if row_css:
        styler = styler.apply(lambda r: [row_css(r)] * len(r), axis=1)
    st.dataframe(styler, hide_index=True, width="stretch")


def _luminance(hex_color: str) -> float:
    rgb = [int(hex_color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def label_color(fill: str) -> str:
    """Ink or white, whichever reads better on a bar of this colour (WCAG contrast)."""
    lum = _luminance(fill)
    return INK if (lum + 0.05) / (_luminance(INK) + 0.05) >= 1.05 / (lum + 0.05) else "#ffffff"


def plot(fig: go.Figure) -> None:
    """Show a Plotly figure in the agricultural template, with readable labels inside bars."""
    for trace in fig.data:
        color = getattr(trace.marker, "color", None) if trace.type == "bar" else None
        if isinstance(color, str) and color.startswith("#"):
            trace.insidetextfont = {"color": label_color(color)}
            trace.outsidetextfont = {"color": INK}
    # theme=None keeps the template above instead of Streamlit's own chart theme.
    st.plotly_chart(fig, width="stretch", theme=None)


ILLUSTRATIVE = (
    "Planning inputs (zones, probabilities, payoffs, limits) are the group's illustrative "
    "assumptions from the 1,000 ha Sóc Trăng worked case, not measured data. Edit them on the "
    "Crop Plan Optimizer page."
)


def zones() -> list[Zone]:
    """The zones as last edited on the Optimizer page, else the defaults (warehouse yields)."""
    return st.session_state.get("zones") or default_zones()


def default_priorities() -> tuple[dict[str, float], str] | None:
    """AHP-P weights for the recommended plan when no plan is saved, and where they come from.

    The newest accepted AHP-P session in the decision store, else the default judgements (the
    warehouse seed dw.ahp_default_judgement). None only without a warehouse.
    """
    import sqlalchemy as sa

    from app.db import (
        ahp_sessions,
        connect_store,
        default_judgements,
        get_writer,
        session_weights,
        warehouse_url,
    )
    from models.ahp import matrix_from_judgements, priorities

    store = get_writer()
    if store is not None:
        sessions = ahp_sessions(store, "plan")
        accepted = sessions[sessions.accepted]
        if len(accepted):
            row = accepted.iloc[0]
            return (
                session_weights(store, int(row.session_id)),
                f"AHP-P session #{row.session_id} ({row.decision_maker})",
            )
    engine = store or connect_store(warehouse_url())
    if engine is None:
        return None
    try:
        judged = default_judgements(engine, "plan")
    except sa.exc.SQLAlchemyError:
        return None
    if not judged:
        return None
    raw, _ = priorities(matrix_from_judgements(CRITERIA, judged))
    weights = dict(zip(CRITERIA, map(float, raw), strict=True))
    return weights, "the default AHP-P judgements (warehouse seed, not yet saved by anyone)"


# Name of the recommended plan when it is solved now rather than read from the store.
WEIGHTED_NOW = "AHP-weighted plan"


def plans_to_test(zone_list, rice_floor, run_id=None):
    """The candidate plans; the first is the recommended plan.

    Returns (plans, zones, rice floor, run_id or None). With a saved plan (run_id, else the one
    saved in this session, else the newest), the zones and rice floor it was solved with are
    used for every plan, so the comparison runs under the conditions of that decision. Without
    one, the recommended plan is the AHP-weighted LP solved now from the current inputs and the
    newest accepted AHP-P weights (or the default judgements), so Home, the Optimizer and the
    report recommend the same kind of plan; the profit-only LP is used only without a warehouse.
    """
    from app.db import get_writer, plan_allocation, plan_run_zones, plan_runs

    store = get_writer()
    runs = plan_runs(store) if store is not None else None
    if runs is not None and len(runs):
        ids = runs.run_id.astype(int).tolist()
        wanted = run_id or st.session_state.get("plan_run_id")
        run_id = wanted if wanted in ids else ids[0]
        row = runs.set_index("run_id").loc[run_id]
        zone_list = [zone_from_dict(d) for d in plan_run_zones(store, run_id)]
        rice_floor = float(row.rice_floor_t)
        saved = plan_allocation(store, run_id)
        others = candidate_plans(zone_list, rice_floor)
        others.pop("Recommended (LP)")
        return {f"Saved plan #{run_id}": saved} | others, zone_list, rice_floor, run_id
    plans = candidate_plans(zone_list, rice_floor)
    found = default_priorities()
    if found is not None:
        weighted = optimise(zone_list, rice_floor, "weighted", found[0])["plan_ha"]
        plans = {WEIGHTED_NOW: weighted} | {
            k: v for k, v in plans.items() if k != "Recommended (LP)"
        }
    return plans, zone_list, rice_floor, None


def saved_objective(run_id) -> tuple[str, dict | None]:
    """The objective (and AHP-P weights) of the recommended plan: saved, else as solved now."""
    from app.db import get_writer, plan_runs, session_weights

    if run_id is None:
        found = default_priorities()
        return ("weighted", found[0]) if found else ("expected", None)
    store = get_writer()
    row = plan_runs(store).set_index("run_id").loc[run_id]
    if row.objective != "weighted":
        return row.objective, None
    return "weighted", session_weights(store, int(row.ahp_session_id))


def saved_plan_caption(run_id) -> str:
    """One line on where the first plan came from."""
    from app.db import get_writer, plan_runs

    if run_id is None:
        found = default_priorities()
        if found is None:
            return (
                f"{SOURCES['model']} No warehouse: the recommended plan is the profit-only LP "
                "solved now from the current inputs."
            )
        return (
            f"{SOURCES['model']} No plan saved in the warehouse yet: the recommended plan is the "
            f"AHP-weighted LP solved now with the weights of {found[1]}. Save one on the Crop "
            "Plan Optimizer."
        )
    row = plan_runs(get_writer()).set_index("run_id").loc[run_id]
    how = {
        "expected": "expected profit",
        "severe": "severe-year profit",
        "weighted": f"AHP-weighted goals, session #{row.ahp_session_id} ({row.ahp_decision_maker})",
    }[row.objective]
    return (
        f"{SOURCES['warehouse']} Saved plan #{run_id}: saved by {row.saved_by} on "
        f"{row.created_at:%d %b %Y %H:%M}, maximising {how}, rice floor {row.rice_floor_t:,.0f} t. "
        "All plans below use the zone inputs it was saved with."
    )


# Where a number comes from (dashboard rule: every number says whether it is measured).
SOURCES = {
    "warehouse": ":blue-badge[from the warehouse]",
    "assumption": ":orange-badge[assumption, editable]",
    "model": ":violet-badge[model output]",
}


def source_tag(kind: str) -> str:
    """Small label for a caption or metric row: 'warehouse', 'assumption' or 'model'."""
    return SOURCES[kind]


def input_sources() -> None:
    """One caption line per model input: measured in the warehouse or an editable assumption."""
    from app.defaults import sources  # reads the warehouse once per session

    lines = []
    for name, text in sources().items():
        kind, _, detail = text.partition(": ")
        tag = source_tag("warehouse" if kind.startswith("warehouse") else "assumption")
        lines.append(f"{tag} **{name}**: {detail}")
    st.caption("  \n".join(lines))


def question(text: str) -> None:
    """The decision question a page answers, shown under its title."""
    st.markdown(f"**{text}**")


def insight(text: str) -> None:
    """A generated sentence that reads a chart or table for the decision maker."""
    st.info(text, icon=":material/lightbulb:")


def kpi_scorecard(checks) -> None:
    """KPI checks from app.insights.kpi_checks as a table with ✓ / ✗."""
    shown = checks.assign(
        Pass=[{True: "✓ meets", False: "✗ fails"}.get(p, "reported") for p in checks.Pass]
    ).set_index("KPI")
    show_table(shown[["Pass", "Value", "Target"]])
