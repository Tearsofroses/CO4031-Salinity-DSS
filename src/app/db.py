"""Shared warehouse access for every page. Owner: Member 3.

Pages call query() (or get_conn()) and never connect to PostgreSQL themselves. The app reads as
the read-only role dss_reader (dw, marts, dss). Saving AHP sessions and plans goes through
get_writer() (role dss_writer, which can insert into the dss schema only) and the decision-store
functions at the end of this file.
"""

import json
import os
from dataclasses import asdict

import pandas as pd
import sqlalchemy as sa
import streamlit as st


def warehouse_url() -> sa.URL:
    """Read-only account from the AGRI_PG_* variables (defaults match .env.example)."""
    return sa.URL.create(
        "postgresql+psycopg",
        username=os.environ.get("AGRI_PG_READER", "dss_reader"),
        password=os.environ.get("AGRI_PG_READER_PASSWORD", "dss_reader"),
        host=os.environ.get("AGRI_PG_HOST", "localhost"),
        port=int(os.environ.get("AGRI_PG_PORT", "5432")),
        database=os.environ.get("AGRI_PG_DB", "agri"),
    )


@st.cache_resource
def get_conn() -> sa.Engine:
    """Read-only connection pool to the warehouse built by dbt."""
    # Unqualified names resolve to marts first, then the star schema.
    engine = sa.create_engine(
        warehouse_url(),
        connect_args={"options": "-c search_path=marts,dw -c default_transaction_read_only=on"},
    )
    try:
        with engine.connect():
            pass
    except sa.exc.OperationalError:
        st.error(
            "Cannot reach the warehouse. Start it with `docker compose up -d` (repo root), "
            "then build it: cd src/warehouse && dbt build --profiles-dir ."
        )
        st.stop()
    return engine


@st.cache_data
def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run a query and return a DataFrame (cached per SQL + params). Use :name placeholders."""
    with get_conn().connect() as conn:
        return pd.read_sql(sa.text(sql), conn, params=params)


@st.cache_data(ttl=3600)
def kpi_gap_table() -> pd.DataFrame | None:
    """Current value against target per KPI (marts.mart_kpi_gap), or None without the warehouse.

    Read without get_conn() so the Home page still opens when the warehouse is down.
    """
    try:
        engine = sa.create_engine(warehouse_url())
        with engine.connect() as conn:
            return pd.read_sql(
                sa.text("select * from marts.mart_kpi_gap order by kpi_code, period"), conn
            )
    except (sa.exc.SQLAlchemyError, pd.errors.DatabaseError):  # pandas wraps SQL errors
        return None


# ---------------------------------------------------------------- decision store (schema dss)
# What decision makers enter and choose is data too: AHP judgements and weights, and saved
# plans, with who and when (warehouse/init/02-decision-store.sh). Reads here are not cached, so
# a session saved on one page shows at once on the others. The functions take an engine so the
# tests can pass their own.


def writer_url() -> sa.URL:
    """Account that may insert into the dss schema (defaults match .env.example)."""
    return warehouse_url().set(
        username=os.environ.get("AGRI_PG_WRITER", "dss_writer"),
        password=os.environ.get("AGRI_PG_WRITER_PASSWORD", "dss_writer"),
    )


def connect_store(url: sa.URL | None = None) -> sa.Engine | None:
    """Engine for the decision store, or None if the database or the dss schema is missing."""
    engine = sa.create_engine(url or writer_url(), pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(sa.text("select 1 from dss.ahp_session limit 1"))
            conn.execute(sa.text("select 1 from dw.ahp_criterion limit 1"))
    except sa.exc.SQLAlchemyError:
        engine.dispose()
        return None
    return engine


@st.cache_resource(ttl=60)
def get_writer() -> sa.Engine | None:
    """The app's decision-store engine (role dss_writer), or None if it cannot be reached."""
    return connect_store()


STORE_HELP = (
    "The decision store (schema dss) is not reachable, so sessions and plans cannot be saved. "
    "Start the warehouse (docker compose up -d), run warehouse/init/02-decision-store.sh once "
    "on an existing database, and dbt seed (cd src/warehouse && dbt build --profiles-dir .)."
)


def read(engine: sa.Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Uncached query (decision data changes while the app runs)."""
    with engine.connect() as conn:
        df = pd.read_sql(sa.text(sql), conn, params=params)
    if "created_at" in df:  # stored in UTC; shown in Vietnam time
        df["created_at"] = pd.to_datetime(df.created_at, utc=True).dt.tz_convert(LOCAL_TZ)
    return df


LOCAL_TZ = "Asia/Ho_Chi_Minh"


def ahp_criteria(engine: sa.Engine, purpose: str) -> pd.DataFrame:
    """Criteria of one AHP use ('plan' = AHP-P, 'solution' = AHP-S), in order (seed in dw)."""
    return read(
        engine,
        "select criterion, is_benefit, derived_from, description from dw.ahp_criterion "
        "where purpose = :p order by sort_order",
        {"p": purpose},
    )


def default_judgements(engine: sa.Engine, purpose: str) -> dict[tuple[str, str], float]:
    """Starting judgements {(a, b): a_ab} of one AHP use (seed dw.ahp_default_judgement)."""
    df = read(
        engine,
        "select criterion_a, criterion_b, value from dw.ahp_default_judgement where purpose = :p",
        {"p": purpose},
    )
    return {(r.criterion_a, r.criterion_b): float(r.value) for r in df.itertuples()}


def decision_makers(engine: sa.Engine, purpose: str = "plan") -> list[str]:
    """Roles that save sessions of one AHP use (seed dw.decision_maker)."""
    df = read(
        engine,
        "select decision_maker from dw.decision_maker where uses = :p order by decision_maker",
        {"p": purpose},
    )
    return df.decision_maker.tolist()


def save_ahp_session(
    engine: sa.Engine,
    purpose: str,
    decision_maker: str,
    judgements: dict[tuple[str, str], float],
    weights: dict[str, float],
    lambda_max: float,
    cr: float,
    combined_from: list[int] | None = None,
    note: str | None = None,
) -> int:
    """Store one AHP session (judgements, weights, CR) in one transaction; return its id."""
    ranks = {c: i + 1 for i, c in enumerate(sorted(weights, key=weights.get, reverse=True))}
    with engine.begin() as conn:
        session_id = conn.execute(
            sa.text(
                "insert into dss.ahp_session (purpose, decision_maker, lambda_max, "
                "consistency_ratio, accepted, combined_from, note) "
                "values (:purpose, :dm, :lmax, :cr, :ok, :combined, :note) returning session_id"
            ),
            {
                "purpose": purpose,
                "dm": decision_maker,
                "lmax": float(lambda_max),
                "cr": float(cr),
                "ok": bool(cr <= 0.10),
                "combined": combined_from,
                "note": note,
            },
        ).scalar_one()
        conn.execute(
            sa.text(
                "insert into dss.ahp_judgement (session_id, criterion_a, criterion_b, value) "
                "values (:s, :a, :b, :v)"
            ),
            [{"s": session_id, "a": a, "b": b, "v": float(v)} for (a, b), v in judgements.items()],
        )
        conn.execute(
            sa.text(
                "insert into dss.ahp_weight (session_id, criterion, weight, rank) "
                "values (:s, :c, :w, :r)"
            ),
            [{"s": session_id, "c": c, "w": float(w), "r": ranks[c]} for c, w in weights.items()],
        )
    return int(session_id)


def ahp_sessions(engine: sa.Engine, purpose: str) -> pd.DataFrame:
    """Saved sessions of one AHP use, newest first."""
    return read(
        engine,
        "select session_id, decision_maker, created_at, consistency_ratio, accepted, "
        "combined_from, note from dss.ahp_session where purpose = :p order by session_id desc",
        {"p": purpose},
    )


def session_judgements(engine: sa.Engine, session_id: int) -> dict[tuple[str, str], float]:
    """Pairwise judgements {(a, b): a_ab} of a saved session."""
    df = read(
        engine,
        "select criterion_a, criterion_b, value from dss.ahp_judgement where session_id = :s",
        {"s": session_id},
    )
    return {(r.criterion_a, r.criterion_b): float(r.value) for r in df.itertuples()}


def session_weights(engine: sa.Engine, session_id: int) -> dict[str, float]:
    """Criterion weights of a saved session, highest first."""
    df = read(
        engine,
        "select criterion, weight from dss.ahp_weight where session_id = :s order by rank",
        {"s": session_id},
    )
    return dict(zip(df.criterion, df.weight.astype(float), strict=True))


def save_plan_run(
    engine: sa.Engine,
    plan_ha: pd.DataFrame,
    summary: pd.Series,
    objective: str,
    rice_floor_t: float,
    zones: list,
    saved_by: str,
    ahp_session_id: int | None = None,
    note: str | None = None,
) -> int:
    """Store a plan (hectares per zone and use) with how it was solved; return its id."""
    with engine.begin() as conn:
        run_id = conn.execute(
            sa.text(
                "insert into dss.plan_run (saved_by, objective, ahp_session_id, rice_floor_t, "
                "expected_profit_bn, severe_profit_bn, rice_t, fresh_water_mm3, zones, note) "
                "values (:by, :obj, :sid, :floor, :ev, :sev, :rice, :water, "
                "cast(:zones as jsonb), :note) returning run_id"
            ),
            {
                "by": saved_by,
                "obj": objective,
                "sid": ahp_session_id,
                "floor": float(rice_floor_t),
                "ev": float(summary["Expected profit (bn VND)"]),
                "sev": float(summary["Severe-year profit (bn VND)"]),
                "rice": float(summary["Rice (t)"]),
                "water": float(summary["Fresh water (million m3)"]),
                "zones": json.dumps([asdict(z) for z in zones], ensure_ascii=False),
                "note": note,
            },
        ).scalar_one()
        conn.execute(
            sa.text(
                "insert into dss.plan_allocation (run_id, zone, land_use, ha) "
                "values (:r, :z, :u, :ha)"
            ),
            [
                {"r": run_id, "z": z, "u": u, "ha": float(plan_ha.loc[z, u])}
                for z in plan_ha.index
                for u in plan_ha.columns
            ],
        )
    return int(run_id)


def plan_runs(engine: sa.Engine) -> pd.DataFrame:
    """Saved plans, newest first, with the AHP-P session each weighted plan used."""
    return read(
        engine,
        "select r.run_id, r.created_at, r.saved_by, r.objective, r.ahp_session_id, "
        "s.decision_maker as ahp_decision_maker, r.rice_floor_t, r.expected_profit_bn, "
        "r.severe_profit_bn, r.rice_t, r.fresh_water_mm3, r.note "
        "from dss.plan_run r left join dss.ahp_session s on s.session_id = r.ahp_session_id "
        "order by r.run_id desc",
    )


def plan_allocation(engine: sa.Engine, run_id: int) -> pd.DataFrame:
    """A saved plan as hectares per zone (rows, in saved order) and land use (columns)."""
    df = read(
        engine,
        "select zone, land_use, ha from dss.plan_allocation where run_id = :r",
        {"r": run_id},
    )
    zones = [z["name"] for z in plan_run_zones(engine, run_id)]
    plan = df.pivot(index="zone", columns="land_use", values="ha")
    return plan.loc[[z for z in zones if z in plan.index]].rename_axis(index="zone", columns="use")


def plan_run_zones(engine: sa.Engine, run_id: int) -> list[dict]:
    """The zone inputs a plan was solved with (Zone fields as dicts)."""
    df = read(engine, "select zones from dss.plan_run where run_id = :r", {"r": run_id})
    return df.zones.iloc[0]
