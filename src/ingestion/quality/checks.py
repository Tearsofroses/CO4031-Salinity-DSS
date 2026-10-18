"""Data quality checks on raw Parquet before it enters the warehouse. Owner: Member 2."""

import pandas as pd


def missing_share(df: pd.DataFrame) -> pd.Series:
    """Share of missing values per column, highest first."""
    return df.isna().mean().sort_values(ascending=False)
