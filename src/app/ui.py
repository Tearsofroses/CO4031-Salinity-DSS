"""Shared page helpers: fixed colours per entity and the zone inputs every model page uses."""

import streamlit as st

from app.defaults import default_zones
from models.zone_plan import USE_NAMES, Zone

# Colour follows the entity on every page (validated categorical order, slots 1-5).
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
USE_COLORS = {name: c for name, c in zip(USE_NAMES.values(), PALETTE, strict=True)}
PROVINCE_COLORS = {"Cần Thơ": PALETTE[0], "Hậu Giang": PALETTE[1], "Sóc Trăng": PALETTE[2]}

ILLUSTRATIVE = (
    "Planning inputs (zones, probabilities, payoffs, limits) are the group's illustrative "
    "assumptions from the 1,000 ha Sóc Trăng worked case, not measured data. Edit them on the "
    "Crop Plan Optimizer page."
)


def zones() -> list[Zone]:
    """The zones as last edited on the Optimizer page, else the defaults (warehouse yields)."""
    return st.session_state.get("zones") or default_zones()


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
    st.dataframe(shown[["Pass", "Value", "Target"]], width="stretch")
