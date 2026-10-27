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


def score(values: pd.DataFrame, weights: dict[str, float], benefit: dict[str, bool]) -> pd.Series:
    """Weighted score of each alternative (row) on the criteria (columns), highest first.

    Each criterion is rescaled to 0-1 across the alternatives (1 = best: the highest value of a
    benefit criterion, the lowest of a cost criterion), then weighted and summed.
    """
    total = pd.Series(0.0, index=values.index)
    for c, w in weights.items():
        x = values[c].astype(float)
        span = x.max() - x.min()
        scaled = (x - x.min()) / span if span else pd.Series(1.0, index=x.index)
        total += w * (scaled if benefit[c] else 1 - scaled)
    return total.sort_values(ascending=False)
