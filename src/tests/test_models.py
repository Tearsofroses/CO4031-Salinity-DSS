import numpy as np
import pytest

from models.ahp import priorities
from models.lp_allocation import LandUse, allocate
from models.monte_carlo import simulate_profit


def test_ahp_consistent_matrix_has_zero_cr():
    w = np.array([0.5, 0.3, 0.2])
    weights, cr = priorities(np.outer(w, 1 / w))
    assert weights == pytest.approx(w)
    assert cr == pytest.approx(0.0, abs=1e-9)


def test_lp_fills_best_use_up_to_its_bound():
    uses = [LandUse("rice_2", 10, max_ha=600), LandUse("shrimp", 30, max_ha=300)]
    plan = allocate(uses, total_ha=1000)
    assert plan == pytest.approx({"rice_2": 600, "shrimp": 300})


def test_monte_carlo_mean_close_to_expected():
    sims = simulate_profit({"rice_2": 100}, {"rice_2": 20}, {"rice_2": 5}, runs=20_000)
    assert sims.mean() == pytest.approx(2000, rel=0.01)
