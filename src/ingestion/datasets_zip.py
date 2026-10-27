"""Unpack the group's dataset bundle (co4031-datasets.zip, 19 Oct 2026) into data/raw/ as Parquet.

The bundle holds the real downloads (NSO crop tables, NASA POWER daily weather, WFP rice prices)
and is shared in the group's project files, so the warehouse can be built without calling any API.
Run: python -m ingestion.datasets_zip path/to/co4031-datasets.zip, then python -m ingestion.load_raw
"""

import sys
import zipfile
from pathlib import Path

import pandas as pd

from ingestion import RAW_DIR

ROOT = "co4031-datasets/"
# zip member -> data/raw/<source>/<name>.parquet (load_raw turns it into raw.<source>__<name>)
FILES = {
    "tidy/nso_province_year_long.csv": "nso/province_year_long",
    "tidy/weather_daily_nasa_power.csv": "nasa_power/weather_daily",
    "raw/weather_points.csv": "nasa_power/weather_points",
    "raw/wfp/wfp_food_prices_vnm.csv": "wfp/food_prices",
    "compiled/salinity_events.csv": "compiled/salinity_events",
}


def unpack(zip_path: Path, raw_dir: Path = RAW_DIR) -> dict[str, int]:
    """Write one Parquet file per bundled table; return row counts by output name."""
    counts = {}
    with zipfile.ZipFile(zip_path) as zf:
        for member, name in FILES.items():
            with zf.open(ROOT + member) as f:
                # Text columns stay text: NSO values are numbers or empty, never codes.
                df = pd.read_csv(f, dtype={"area": str, "point_id": str})
            out = raw_dir / f"{name}.parquet"
            out.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(out, index=False)
            counts[name] = len(df)
    return counts


if __name__ == "__main__":
    for name, rows in unpack(Path(sys.argv[1])).items():
        print(f"data/raw/{name}.parquet: {rows} rows")
