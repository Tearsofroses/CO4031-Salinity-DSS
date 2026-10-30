"""Model defaults computed from the warehouse marts (no UI code; the app passes the DataFrames).

- Rice yields per crop and former province: mart_rice_season, production / planted area summed
  over the last five final (not preliminary) years that report both.
- Rice price volatility: mart_rice_price. The simulator draws one price multiplier per year, so
  the matching statistic is the sd of the year-on-year log change of each market's annual mean
  price (years with all 12 months), pooled over the markets.
- Severe dry seasons: mart_weather_month at the Sóc Trăng points. A dry season (December to
  April) counts as severe when, averaged over the points, its rainfall is at most the 2016
  season's or its dry days are at least the 2016 season's. Rainfall is only a proxy for
  salinity intrusion (which follows the Mekong's flow), so this is a suggestion shown next to
  the probability the user enters, never applied by itself.
"""

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from models.zone_plan import CASE_YIELDS, PRICE_SD, SEASONS, Zone

YIELD_YEARS = 5
REFERENCE_SEVERE_YEAR = 2016
DRY_SEASON_MONTHS = 5  # December to April


def rice_yields(season: pd.DataFrame, years: int = YIELD_YEARS) -> pd.DataFrame:
    """Yield (t/ha) per former province and season, from mart_rice_season rows.

    Uses the last `years` final (not preliminary) years in the mart. A province and season with
    no data in that window (e.g. a crop no longer grown) is left out, so the case value is used.
    Returns columns former_province, season, yield_t_ha, first_year, last_year.
    """
    d = season.dropna(subset=["planted_area_kha", "production_kt"])
    if "is_preliminary" in d:
        d = d[~d.is_preliminary.astype(bool)]
    d = d[(d.planted_area_kha > 0) & (d.year > d.year.max() - years)]
    rows = []
    for (province, s), recent in d.groupby(["former_province", "season"]):
        rows.append(
            {
                "former_province": province,
                "season": s,
                "yield_t_ha": recent.production_kt.sum() / recent.planted_area_kha.sum(),
                "first_year": int(recent.year.min()),
                "last_year": int(recent.year.max()),
            }
        )
    return pd.DataFrame(rows)


def rice_price_stats(prices: pd.DataFrame) -> dict:
    """Level and volatility of rice prices, from mart_rice_price rows (one per market and month).

    Returns mean_vnd_per_kg (over the last complete year of each market), sd (of year-on-year
    log changes of the annual mean, pooled), n_changes, first_year, last_year and markets.
    """
    d = prices.dropna(subset=["price_vnd_per_kg"])
    annual = d.groupby(["market", "year"]).agg(
        price=("price_vnd_per_kg", "mean"), months=("month", "nunique")
    )
    annual = annual[annual.months == 12].reset_index()
    changes, last = [], []
    for _, g in annual.groupby("market"):
        g = g.sort_values("year")
        consecutive = g.year.diff() == 1
        changes.extend(np.log(g.price).diff()[consecutive])
        last.append(g.price.iloc[-1])
    return {
        "sd": float(np.std(changes, ddof=1)),
        "n_changes": len(changes),
        "mean_vnd_per_kg": float(np.mean(last)),
        "first_year": int(annual.year.min()),
        "last_year": int(annual.year.max()),
        "markets": sorted(annual.market.unique()),
    }


def dry_seasons(weather: pd.DataFrame, province: str = "Sóc Trăng") -> pd.DataFrame:
    """Rainfall and dry days per complete dry season, averaged over a province's points."""
    d = weather[(weather.former_province == province) & weather.dry_season_year.notna()]
    per_point = d.groupby(["point_id", "dry_season_year"]).agg(
        rain_mm=("rain_mm", "sum"), dry_days=("dry_days", "sum"), months=("month", "nunique")
    )
    per_point = per_point[per_point.months == DRY_SEASON_MONTHS]
    seasons = per_point.groupby("dry_season_year")[["rain_mm", "dry_days"]].mean()
    seasons.index = seasons.index.astype(int)
    return seasons


def severe_frequency(
    weather: pd.DataFrame, province: str = "Sóc Trăng", reference: int = REFERENCE_SEVERE_YEAR
) -> dict:
    """Share of dry seasons at least as dry as the reference season (see module docstring)."""
    seasons = dry_seasons(weather, province)
    ref = seasons.loc[reference]
    severe = seasons[(seasons.rain_mm <= ref.rain_mm) | (seasons.dry_days >= ref.dry_days)]
    return {
        "probability": len(severe) / len(seasons),
        "severe_years": [int(y) for y in severe.index],
        "n_seasons": len(seasons),
        "first_year": int(seasons.index.min()),
        "last_year": int(seasons.index.max()),
        "reference_rain_mm": float(ref.rain_mm),
        "reference_dry_days": float(ref.dry_days),
    }


@dataclass
class Defaults:
    """Warehouse-derived inputs and where each model input comes from."""

    yields: pd.DataFrame | None = None  # from rice_yields()
    price: dict | None = None  # from rice_price_stats()
    severe: dict | None = None  # from severe_frequency()
    errors: list[str] = field(default_factory=list)

    def zone_yields(self, province: str) -> tuple[tuple[float, float, float], list[str]]:
        """A province's yields per crop, case values where the warehouse has none, and the
        seasons that fell back."""
        if self.yields is None:
            return CASE_YIELDS, list(SEASONS)
        rows = self.yields[self.yields.former_province == province].set_index("season")
        found = [float(rows.yield_t_ha[s]) if s in rows.index else None for s in SEASONS]
        missing = [s for s, v in zip(SEASONS, found, strict=True) if v is None]
        values = tuple(c if v is None else v for v, c in zip(found, CASE_YIELDS, strict=True))
        return values, missing

    def apply(self, zones: list[Zone]) -> list[Zone]:
        """The zones with their province's warehouse yields (case yields where missing)."""
        return [replace(z, rice_yield_t_ha=self.zone_yields(z.former_province)[0]) for z in zones]

    @property
    def rice_price_sd(self) -> float:
        return self.price["sd"] if self.price else PRICE_SD["rice"]

    def sources(self) -> dict[str, str]:
        """One line per model input: warehouse (with the mart and years) or assumption."""
        out = {}
        if self.yields is not None and len(self.yields):
            y = self.yields
            out["Rice yields"] = (
                f"warehouse: mart_rice_season, {y.first_year.min()}-{y.last_year.max()}, "
                f"production / planted area per former province and crop"
            )
        else:
            out["Rice yields"] = "assumption: case model 6 / 5 / 4.5 t/ha per crop"
        if self.price:
            p = self.price
            out["Rice price volatility"] = (
                f"warehouse: mart_rice_price, {p['first_year']}-{p['last_year']}, sd of yearly "
                f"log change = {p['sd']:.3f} ({p['n_changes']} changes, "
                f"{len(p['markets'])} markets)"
            )
        else:
            out["Rice price volatility"] = f"assumption: sd {PRICE_SD['rice']:.2f}"
        if self.severe:
            s = self.severe
            out["Severe-year frequency"] = (
                f"warehouse (suggestion): mart_weather_month, Sóc Trăng points, "
                f"{len(s['severe_years'])} of {s['n_seasons']} dry seasons "
                f"{s['first_year']}-{s['last_year']} as dry as {REFERENCE_SEVERE_YEAR}"
            )
        else:
            out["Severe-year frequency"] = "assumption: zone probabilities as entered"
        out["Paddy price, costs, shrimp, zone limits"] = "assumption: case model, editable"
        return out


def from_marts(season=None, prices=None, weather=None) -> Defaults:
    """Compute every default it can from the given mart rows; record what failed."""
    d = Defaults()
    for name, frame, fn in (
        ("yields", season, rice_yields),
        ("price", prices, rice_price_stats),
        ("severe", weather, severe_frequency),
    ):
        if frame is None:
            continue
        try:
            setattr(d, name, fn(frame))
        except (KeyError, ValueError, ZeroDivisionError) as e:
            d.errors.append(f"{name}: {e}")
    return d
