"""Land allocation LP (PuLP): hectares per land use that maximise expected profit. Owner: Member 4.

Starting point only: one zone, total-area and per-use bounds. Add salinity, water and
food-security constraints, AHP-weighted objectives, what-if and goal seek here.
"""

from dataclasses import dataclass

import pulp


@dataclass
class LandUse:
    name: str
    profit_per_ha: float
    min_ha: float = 0.0
    max_ha: float | None = None


def allocate(uses: list[LandUse], total_ha: float) -> dict[str, float]:
    """Return hectares per land use for the profit-maximising plan."""
    prob = pulp.LpProblem("land_allocation", pulp.LpMaximize)
    x = {u.name: pulp.LpVariable(u.name, lowBound=u.min_ha, upBound=u.max_ha) for u in uses}
    prob += pulp.lpSum(u.profit_per_ha * x[u.name] for u in uses)
    prob += pulp.lpSum(x.values()) <= total_ha, "total_area"
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[prob.status] != "Optimal":
        raise ValueError(f"LP is {pulp.LpStatus[prob.status]}")
    return {name: var.value() for name, var in x.items()}
