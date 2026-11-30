"""AHP-P weights in the warehouse: the model side, the decision store, and AHP -> LP -> MC.

The database tests need the warehouse with the dss schema (warehouse/init/02-decision-store.sh)
and the seeds (dbt build); they are skipped when it cannot be reached. They delete what they
saved afterwards, with the owner account (the app's role can only insert).
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import sqlalchemy as sa
from streamlit.testing.v1 import AppTest

from app import db
from models import zone_plan as zp
from models.ahp import (
    combine,
    judgements_from_matrix,
    lambda_max,
    matrix_from_judgements,
    priorities,
)

PAGES = Path(__file__).resolve().parents[1] / "app" / "pages"
CASE_WEIGHTS = {"Profit": 0.35, "Downside risk": 0.35, "Food security": 0.19, "Resource use": 0.11}


# ---------------------------------------------------------------- models, no database
def test_judgements_round_trip_and_reciprocal():
    crit = ("a", "b", "c")
    m = matrix_from_judgements(crit, {("a", "b"): 3, ("a", "c"): 5, ("b", "c"): 2})
    assert m[1, 0] == pytest.approx(1 / 3)
    assert judgements_from_matrix(crit, m) == {("a", "b"): 3, ("a", "c"): 5, ("b", "c"): 2}
    assert lambda_max(np.ones((3, 3))) == pytest.approx(3)


def test_geometric_mean_keeps_the_matrix_reciprocal():
    crit = ("a", "b", "c")
    m1 = matrix_from_judgements(crit, {("a", "b"): 3, ("a", "c"): 5, ("b", "c"): 2})
    m2 = matrix_from_judgements(crit, {("a", "b"): 1 / 3, ("a", "c"): 1, ("b", "c"): 4})
    g = combine([m1, m2])
    assert g[0, 1] == pytest.approx(1.0)  # sqrt(3 * 1/3)
    assert g[1, 2] == pytest.approx(np.sqrt(8))
    assert np.allclose(g * g.T, 1)
    with pytest.raises(ValueError):
        combine([])


def test_weighted_lp_with_all_weight_on_profit_is_the_profit_lp():
    plain = zp.optimise(objective="expected")["plan_ha"]
    weighted = zp.optimise(objective="weighted", weights={"Profit": 1.0})["plan_ha"]
    assert weighted.equals(plain)


def test_weights_steer_the_plan():
    profit = zp.plan_summary(zp.optimise(objective="weighted", weights={"Profit": 1.0})["plan_ha"])
    food = zp.plan_summary(
        zp.optimise(objective="weighted", weights={"Profit": 0.1, "Food security": 0.9})["plan_ha"]
    )
    risk = zp.plan_summary(zp.optimise(objective="weighted", weights=CASE_WEIGHTS)["plan_ha"])
    assert food["Rice (t)"] > profit["Rice (t)"] + 1000
    assert risk["Severe-year profit (bn VND)"] > profit["Severe-year profit (bn VND)"]
    assert risk["Expected profit (bn VND)"] <= profit["Expected profit (bn VND)"] + 1e-6


def test_weighted_lp_needs_plan_criteria():
    with pytest.raises(ValueError):
        zp.optimise(objective="weighted")
    with pytest.raises(ValueError):
        zp.optimise(objective="weighted", weights={"Usability": 1.0})


def test_zone_survives_a_json_round_trip():
    import json
    from dataclasses import asdict

    z = zp.DEFAULT_ZONES[2]
    assert zp.zone_from_dict(json.loads(json.dumps(asdict(z)))) == z


# ---------------------------------------------------------------- decision store
@pytest.fixture(scope="module")
def store():
    engine = db.connect_store()
    if engine is None:
        pytest.skip("decision store (schema dss) not reachable")
    yield engine
    engine.dispose()


@pytest.fixture
def cleanup(store):
    """Delete the sessions and plans a test saved, with the owner account."""
    saved = {"sessions": [], "runs": []}
    yield saved
    owner = sa.create_engine(
        db.warehouse_url().set(
            username=os.environ.get("AGRI_PG_USER", "agri"),
            password=os.environ.get("AGRI_PG_PASSWORD", "agri"),
        )
    )
    with owner.begin() as conn:
        for r in saved["runs"]:
            conn.execute(sa.text("delete from dss.plan_run where run_id = :r"), {"r": r})
        for s in saved["sessions"]:
            conn.execute(sa.text("delete from dss.ahp_session where session_id = :s"), {"s": s})
    owner.dispose()


def _save_default_session(store, cleanup, maker="Director"):
    crit = tuple(db.ahp_criteria(store, "plan").criterion)
    m = matrix_from_judgements(crit, db.default_judgements(store, "plan"))
    w, cr = priorities(m)
    weights = dict(zip(crit, w, strict=True))
    sid = db.save_ahp_session(
        store, "plan", maker, judgements_from_matrix(crit, m), weights, lambda_max(m), cr
    )
    cleanup["sessions"].append(sid)
    return sid, weights, cr


def test_seeds_hold_both_ahp_uses(store):
    assert tuple(db.ahp_criteria(store, "plan").criterion) == zp.CRITERIA
    solution = tuple(db.ahp_criteria(store, "solution").criterion)
    m = matrix_from_judgements(solution, db.default_judgements(store, "solution"))
    w, cr = priorities(m)
    # The weights and CR of the solution scores in report Section 3.0.
    assert np.round(w, 3).tolist() == [0.327, 0.188, 0.188, 0.099, 0.099, 0.099]
    assert cr < 0.01


def test_session_round_trip(store, cleanup):
    sid, weights, cr = _save_default_session(store, cleanup)
    row = db.ahp_sessions(store, "plan").set_index("session_id").loc[sid]
    assert bool(row.accepted) and row.consistency_ratio == pytest.approx(cr)
    assert db.session_weights(store, sid) == pytest.approx(weights)
    assert db.session_judgements(store, sid) == db.default_judgements(store, "plan")


def test_app_role_cannot_change_saved_decisions(store, cleanup):
    sid, _, _ = _save_default_session(store, cleanup)
    with pytest.raises(sa.exc.ProgrammingError), store.begin() as conn:
        conn.execute(sa.text("delete from dss.ahp_session where session_id = :s"), {"s": sid})


def test_ahp_to_lp_to_monte_carlo(store, cleanup):
    """End to end: a saved AHP-P session steers the LP; the simulator reads the saved plan."""
    from app.ui import plans_to_test, saved_objective

    sid, _, _ = _save_default_session(store, cleanup)
    weights = db.session_weights(store, sid)
    zones = zp.DEFAULT_ZONES
    result = zp.optimise(zones, zp.RICE_FLOOR_T, "weighted", weights)
    summary = zp.plan_summary(result["plan_ha"], zones)
    run_id = db.save_plan_run(
        store, result["plan_ha"], summary, "weighted", zp.RICE_FLOOR_T, zones, "pytest", sid
    )
    cleanup["runs"].append(run_id)

    plans, zone_list, floor, picked = plans_to_test(zones, zp.RICE_FLOOR_T, run_id)
    assert picked == run_id and floor == zp.RICE_FLOOR_T and zone_list == zones
    saved = plans[f"Saved plan #{run_id}"]
    assert np.allclose(saved.to_numpy(), result["plan_ha"].to_numpy())
    assert saved_objective(run_id) == ("weighted", pytest.approx(weights))
    sims = zp.simulate_plan(saved, zone_list, runs=2_000)
    assert sims.mean() == pytest.approx(summary["Expected profit (bn VND)"], rel=0.05)


def test_pages_run_with_a_saved_plan(store, cleanup):
    sid, weights, _ = _save_default_session(store, cleanup)
    zones = zp.DEFAULT_ZONES
    plan = zp.optimise(zones, zp.RICE_FLOOR_T, "weighted", weights)["plan_ha"]
    run_id = db.save_plan_run(
        store, plan, zp.plan_summary(plan, zones), "weighted", zp.RICE_FLOOR_T, zones, "pytest", sid
    )
    cleanup["runs"].append(run_id)
    for page in ("2_Crop_Plan_Optimizer.py", "3_Risk_Simulator.py", "4_AHP_Priorities.py"):
        at = AppTest.from_file(str(PAGES / page), default_timeout=120)
        at.session_state["plan_run_id"] = run_id
        at.session_state["ahp_session_id"] = sid
        at.run()
        assert not at.exception, (page, at.exception)


# ---------------------------------------------------------------- gap analysis (workstream B)
def test_gap_sentence_names_missed_and_met_kpis():
    import pandas as pd

    from app.insights import gap_sentence

    gaps = pd.DataFrame(
        [
            ("G1_income", "Income", "City", "2025", None, None, "VND", "qualitative", None),
            ("G5_rice_damaged_share", "Damage", "ST", "2016", 14.79, 1, "%", "at_most", False),
            ("G3_ws_output_vs_plan", "Output", "City", "2026", 107.06, 100, "%", "at_least", True),
        ],
        columns="kpi_code kpi scope period current_value target_value unit direction met".split(),
    )
    text = gap_sentence(gaps)
    assert text.startswith("1 of the 2 measured values miss their target")
    assert "G5 damage was 14.79 %" in text and "at most 1" in text
    assert "Met: G3" in text and "No number for G1" in text


def test_gap_mart_matches_its_sources(store):
    try:
        gaps = db.read(store, "select * from marts.mart_kpi_gap")
    except (sa.exc.ProgrammingError, pd.errors.DatabaseError):  # pandas wraps SQL errors
        pytest.skip("mart_kpi_gap not built (needs the raw NSO data, as in CI)")
    g5 = gaps[gaps.kpi_code == "G5_rice_damaged_share"].set_index("period")
    # 28,000 ha damaged (cited) over the 189.3 thousand ha NSO winter-spring area of 2016.
    assert g5.loc["Dry season 2015-16", "current_value"] == pytest.approx(14.79, abs=0.01)
    assert not g5.met.any()
    assert gaps.set_index("kpi_code").loc["G3_ws_output_vs_plan", "met"]
