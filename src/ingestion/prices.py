"""Crop and shrimp prices (WFP / World Bank Pink Sheet).

Writes data/raw/prices/*.parquet. Owner: Member 2.
"""

from ingestion import RAW_DIR

OUT_DIR = RAW_DIR / "prices"


def download() -> None:
    """Download the source and write Parquet files to OUT_DIR."""
    raise NotImplementedError("TODO: week 1 test download, then bulk download")


if __name__ == "__main__":
    download()
