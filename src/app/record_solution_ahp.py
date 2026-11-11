"""Store AHP-S (the project team's choice of solution, report Section 3.0) in the warehouse.

Run once from src/ after dbt has loaded the seeds: python -m app.record_solution_ahp
Computes the weights from the seed judgements (dw.ahp_default_judgement, purpose 'solution')
and saves them as a session of the project team in dss.ahp_session, next to the decision
makers' AHP-P sessions. Does nothing if a solution session already exists.
"""

import sys

from app.db import (
    STORE_HELP,
    ahp_criteria,
    ahp_sessions,
    connect_store,
    default_judgements,
    save_ahp_session,
)
from models.ahp import judgements_from_matrix, lambda_max, matrix_from_judgements, priorities

TEAM = "Project team (Group 3)"


def main() -> int:
    store = connect_store()
    if store is None:
        print(STORE_HELP)
        return 1
    existing = ahp_sessions(store, "solution")
    if len(existing):
        print(f"AHP-S already stored as session #{existing.session_id.iloc[0]}.")
        return 0
    criteria = tuple(ahp_criteria(store, "solution").criterion)
    matrix = matrix_from_judgements(criteria, default_judgements(store, "solution"))
    weights, cr = priorities(matrix)
    sid = save_ahp_session(
        store,
        "solution",
        TEAM,
        judgements_from_matrix(criteria, matrix),
        dict(zip(criteria, weights, strict=True)),
        lambda_max(matrix),
        cr,
        note="Weights of the solution scores, report Table tab:solution-scores",
    )
    print(f"Stored AHP-S as session #{sid}: CR {cr:.4f}, weights {weights.round(3)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
