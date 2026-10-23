"""Load step of ELT: copy every raw Parquet file, unchanged, into the warehouse's raw schema.

data/raw/<source>/<name>.parquet -> table raw.<source>__<name>, replaced on each run.
Run after the downloaders and before dbt: python -m ingestion.load_raw
"""

import os
import re
from pathlib import Path

import pandas as pd
import sqlalchemy as sa

from ingestion import RAW_DIR


def warehouse_url() -> sa.URL:
    """Owner account from the AGRI_PG_* variables (defaults match .env.example)."""
    return sa.URL.create(
        "postgresql+psycopg",
        username=os.environ.get("AGRI_PG_USER", "agri"),
        password=os.environ.get("AGRI_PG_PASSWORD", "agri"),
        host=os.environ.get("AGRI_PG_HOST", "localhost"),
        port=int(os.environ.get("AGRI_PG_PORT", "5432")),
        database=os.environ.get("AGRI_PG_DB", "agri"),
    )


def table_name(path: Path, raw_dir: Path = RAW_DIR) -> str:
    """raw/nso/E06 Area.parquet -> 'nso__e06_area' (lower case, safe for unquoted SQL)."""
    parts = path.relative_to(raw_dir).with_suffix("").parts
    return "__".join(re.sub(r"[^a-z0-9]+", "_", p.lower()).strip("_") for p in parts)


def load(raw_dir: Path = RAW_DIR) -> dict[str, int]:
    """Replace one raw.* table per Parquet file; return row counts by table."""
    engine = sa.create_engine(warehouse_url())
    counts = {}
    with engine.begin() as conn:
        conn.execute(sa.text("create schema if not exists raw"))
        for path in sorted(raw_dir.rglob("*.parquet")):
            name = table_name(path, raw_dir)
            df = pd.read_parquet(path)
            df.to_sql(name, conn, schema="raw", if_exists="replace", index=False, chunksize=10_000)
            counts[name] = len(df)
    return counts


if __name__ == "__main__":
    for name, rows in load().items():
        print(f"raw.{name}: {rows} rows")
