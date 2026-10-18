"""Open-Meteo daily weather per zone (historical archive API; ~10k calls/day cap).

Writes data/raw/open_meteo/*.parquet. Owner: Member 2.
"""

from ingestion import RAW_DIR

OUT_DIR = RAW_DIR / "open_meteo"


def download() -> None:
    """Download the source and write Parquet files to OUT_DIR."""
    raise NotImplementedError("TODO: week 1 test download, then bulk download")


if __name__ == "__main__":
    download()
