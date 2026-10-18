"""Monte Carlo risk simulation of a land-use plan. Owner: Member 2.

Profit per hectare of each use is drawn from a normal distribution (mean and sd from the DW).
"""

import numpy as np


def simulate_profit(
    plan_ha: dict[str, float],
    mean: dict[str, float],
    sd: dict[str, float],
    runs: int = 10_000,
    seed: int | None = 0,
) -> np.ndarray:
    """Return `runs` simulated total profits of the plan."""
    rng = np.random.default_rng(seed)
    total = np.zeros(runs)
    for use, ha in plan_ha.items():
        total += ha * rng.normal(mean[use], sd[use], runs)
    return total
