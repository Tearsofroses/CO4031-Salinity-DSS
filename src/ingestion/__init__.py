"""Downloaders that write raw source data to data/raw/ as Parquet."""

from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
