"""AHP priorities with Saaty's consistency ratio. Owner: Member 1.

The weights (profit / risk / food security / water) become the LP objective weights.
"""

import numpy as np
import pandas as pd

# Saaty's random consistency index for n = 1..10.
RANDOM_INDEX = [0.0, 0.0, 0.58, 0.90, 1.12, 1.24, 1.32, 1.41, 1.45, 1.49]


def priorities(matrix: np.ndarray) -> tuple[np.ndarray, float]:
    """Return (weights, consistency ratio) for a reciprocal pairwise comparison matrix."""
    a = np.asarray(matrix, dtype=float)
    n = a.shape[0]
    eigvals, eigvecs = np.linalg.eig(a)
    k = int(np.argmax(eigvals.real))
    w = np.abs(eigvecs[:, k].real)
    w = w / w.sum()
    if n <= 2:
        return w, 0.0
    ci = (eigvals[k].real - n) / (n - 1)
    return w, ci / RANDOM_INDEX[n - 1]


def contributions(
    values: pd.DataFrame, weights: dict[str, float], benefit: dict[str, bool]
) -> pd.DataFrame:
    """Weighted points each alternative (row) earns on each criterion (column); rows sum to score.

    Each criterion is rescaled to 0-1 across the alternatives (1 = best: the highest value of a
    benefit criterion, the lowest of a cost criterion), then multiplied by its weight.
    """
    out = pd.DataFrame(index=values.index)
    for c, w in weights.items():
        x = values[c].astype(float)
        span = x.max() - x.min()
        scaled = (x - x.min()) / span if span else pd.Series(1.0, index=x.index)
        out[c] = w * (scaled if benefit[c] else 1 - scaled)
    return out


def score(values: pd.DataFrame, weights: dict[str, float], benefit: dict[str, bool]) -> pd.Series:
    """Weighted score of each alternative (row) on the criteria (columns), highest first."""
    return contributions(values, weights, benefit).sum(axis=1).sort_values(ascending=False)


def reweight(weights: dict[str, float], criterion: str, new_weight: float) -> dict[str, float]:
    """Give one criterion a new weight and scale the others so all still sum to 1."""
    rest = 1 - weights[criterion]
    factor = (1 - new_weight) / rest if rest else 0.0
    return {c: new_weight if c == criterion else w * factor for c, w in weights.items()}


def winner_switch(
    values: pd.DataFrame,
    weights: dict[str, float],
    benefit: dict[str, bool],
    criterion: str,
    steps: int = 200,
) -> tuple[float, str] | None:
    """Weight on `criterion` nearest the current one at which another alternative wins.

    Moves the weight up and down from its current value (others rescaled, see reweight) and
    returns (weight, new winner), or None if the winner holds for every weight from 0 to 1.
    """
    current = weights[criterion]
    first = score(values, weights, benefit).index[0]
    grid = np.linspace(0, 1, steps + 1)
    for w in sorted(grid, key=lambda g: abs(g - current)):
        top = score(values, reweight(weights, criterion, w), benefit).index[0]
        if top != first:
            return float(w), top
    return None
