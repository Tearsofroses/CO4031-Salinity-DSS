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
