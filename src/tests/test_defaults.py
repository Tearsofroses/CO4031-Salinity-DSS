import numpy as np
import pandas as pd
import pytest

from models.defaults import Defaults, from_marts, rice_price_stats, rice_yields, severe_frequency
from models.zone_plan import CASE_YIELDS, DEFAULT_ZONES, SEASONS, expected_profit, rice_t_ha


def season_rows():
    rows = []
    for year in range(2018, 2026):
        for season, area, prod in (("winter_spring", 10.0, 70.0), ("summer_autumn", 10.0, 55.0)):
            rows.append(("Sóc Trăng", year, season, area, prod, year == 2025))
    rows.append(("Sóc Trăng", 1996, "autumn_winter", 1.0, 3.0, False))  # crop no longer grown
    rows.append(("Sóc Trăng", 2025, "winter_spring", 10.0, 999.0, True))  # preliminary
    return pd.DataFrame(
        rows,
        columns=[
            "former_province",
            "year",
            "season",
            "planted_area_kha",
            "production_kt",
            "is_preliminary",
        ],
    )


def test_yields_use_the_last_five_final_years():
    y = rice_yields(season_rows()).set_index("season")
    assert y.loc["winter_spring", "yield_t_ha"] == pytest.approx(7.0)
    assert y.loc["summer_autumn", "yield_t_ha"] == pytest.approx(5.5)
    assert (y.first_year.min(), y.last_year.max()) == (2020, 2024)
    assert "autumn_winter" not in y.index  # last grown in 1996: outside the window


def test_zone_falls_back_to_case_yield_for_a_missing_crop():
    d = Defaults(yields=rice_yields(season_rows()))
    yields, missing = d.zone_yields("Sóc Trăng")
    assert yields == (pytest.approx(7.0), pytest.approx(5.5), CASE_YIELDS[2])
    assert missing == ["autumn_winter"]
    assert d.zone_yields("Hậu Giang") == (CASE_YIELDS, list(SEASONS))  # no rows at all


def test_warehouse_yields_change_rice_and_profit_of_rice_uses_only():
    d = Defaults(yields=rice_yields(season_rows()))
    case, new = DEFAULT_ZONES[2], d.apply(DEFAULT_ZONES)[2]
    assert rice_t_ha("B", new) == pytest.approx(12.5)  # 7 + 5.5
    assert rice_t_ha("B", case) == pytest.approx(11.0)
    assert expected_profit(new)["B"] > expected_profit(case)["B"]
    assert expected_profit(new)["D"] == expected_profit(case)["D"]


def test_price_volatility_is_sd_of_yearly_log_changes():
    rows = [
        ("M", year, m, price)
        for year, price in ((2010, 100), (2011, 110), (2012, 99))
        for m in range(1, 13)
    ]
    rows += [("M", 2013, 1, 500.0)]  # incomplete year: ignored
    stats = rice_price_stats(
        pd.DataFrame(rows, columns=["market", "year", "month", "price_vnd_per_kg"])
    )
    expected = np.std([np.log(1.1), np.log(0.9)], ddof=1)
    assert stats["sd"] == pytest.approx(expected)
    assert (stats["n_changes"], stats["last_year"]) == (2, 2012)


def test_severe_seasons_are_as_dry_as_2016_on_rain_or_dry_days():
    seasons = {2015: (300, 100), 2016: (40, 140), 2017: (30, 120), 2018: (200, 145)}
    rows = []
    for year, (rain, dry) in seasons.items():
        for month in (12, 1, 2, 3, 4):
            rows.append(("p1", "Sóc Trăng", year, month, rain / 5, dry / 5))
    weather = pd.DataFrame(
        rows,
        columns=["point_id", "former_province", "dry_season_year", "month", "rain_mm", "dry_days"],
    )
    s = severe_frequency(weather)
    assert s["severe_years"] == [2016, 2017, 2018]
    assert s["probability"] == pytest.approx(3 / 4)


def test_missing_warehouse_means_case_values_and_says_so():
    d = from_marts()
    assert d.apply(DEFAULT_ZONES) == DEFAULT_ZONES
    assert all(v.startswith("assumption") for v in d.sources().values())
