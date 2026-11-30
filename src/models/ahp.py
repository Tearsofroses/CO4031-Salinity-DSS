"""AHP priorities with Saaty's consistency ratio. Owner: Member 1.

Used twice in the project, with the same method: AHP-P, the decision makers' priorities for the
seasonal plan (profit / downside risk / food security / resource use), whose weights become the
LP objective weights; and AHP-S, the project team's choice of solution (report Section 3.0).
Judgements and weights are stored in the warehouse (schema dss, see app/db.py).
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


def matrix_from_judgements(criteria, judgements: dict[tuple[str, str], float]) -> np.ndarray:
    """Reciprocal matrix from the upper-triangle judgements {(a, b): a_ab}; missing pairs = 1."""
    idx = {c: i for i, c in enumerate(criteria)}
    a = np.ones((len(criteria), len(criteria)))
    for (x, y), v in judgements.items():
        a[idx[x], idx[y]] = v
        a[idx[y], idx[x]] = 1 / v
    return a


def judgements_from_matrix(criteria, matrix: np.ndarray) -> dict[tuple[str, str], float]:
    """Upper-triangle judgements {(a, b): a_ab} of a reciprocal matrix, in criteria order."""
    n = len(criteria)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    return {(criteria[i], criteria[j]): float(matrix[i, j]) for i, j in pairs}


def lambda_max(matrix: np.ndarray) -> float:
    """Principal eigenvalue of a pairwise comparison matrix (n when fully consistent)."""
    return float(np.max(np.linalg.eigvals(np.asarray(matrix, dtype=float)).real))


def combine(matrices: list[np.ndarray]) -> np.ndarray:
    """Group judgement: element-wise geometric mean of several people's matrices.

    The geometric mean keeps the result reciprocal (a_ji = 1 / a_ij), which an arithmetic mean
    would not.
    """
    if not matrices:
        raise ValueError("No matrices to combine")
    stack = np.stack([np.asarray(m, dtype=float) for m in matrices])
    return np.exp(np.log(stack).mean(axis=0))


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
