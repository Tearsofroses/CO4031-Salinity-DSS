from pathlib import Path

from ingestion.load_raw import table_name


def test_table_name_joins_source_and_file():
    raw = Path("/x/raw")
    assert table_name(raw / "nso" / "E06 Area-2025.parquet", raw) == "nso__e06_area_2025"
    assert table_name(raw / "prices" / "wfp.parquet", raw) == "prices__wfp"
