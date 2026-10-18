"""AHP priorities with Saaty's consistency ratio. Owner: Member 1.

The weights (profit / risk / food security / water) become the LP objective weights.
"""

import numpy as np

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
