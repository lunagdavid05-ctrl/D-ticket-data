"""
Download road-traffic counts for large French cities other than Paris
(Paris: see download_france_traffic_data.py) into "Traffic Data/France/<City>/".

What each city actually publishes as open data (checked Nov 2026):
  Bordeaux  - daily totals per loop counter, Oct 2025 onward (time series), and
              annual reference-week averages per counter, 2009-2025.
  Rennes    - annual average daily traffic (TMJA) per counting station, 1995-2026.
  Toulouse  - one-off one-week counts at changing sites, 2017-2025 (not a panel).
  Lyon, Marseille, Lille, Nantes, Strasbourg, Nice, Montpellier: no downloadable
  count history (real-time feeds only, or modelled/annual maps).

Usage:
    python download_france_cities_traffic.py
"""

import io
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent / "Traffic Data" / "France"
BDX = "opendata.bordeaux-metropole.fr"
RNS = "data.rennesmetropole.fr"
TLS = "data.toulouse-metropole.fr"


def ods_export(domain: str, dataset: str, **params) -> pd.DataFrame:
    """Full CSV export of an Opendatasoft dataset."""
    q = urlencode({"delimiter": ",", **params})
    with urlopen(f"https://{domain}/api/explore/v2.1/catalog/datasets/{dataset}/exports/csv?{q}") as r:
        raw = r.read().decode("utf-8-sig")
    if raw.lstrip().startswith("{") and "error_code" in raw[:200]:
        raise RuntimeError(f"{domain}/{dataset}: {raw[:300]}")
    return pd.read_csv(io.StringIO(raw), low_memory=False)


def split_geo(df: pd.DataFrame, col: str = "geo_point_2d") -> pd.DataFrame:
    if col in df:
        ll = df.pop(col).astype(str).str.split(",", expand=True)
        df["lat"] = pd.to_numeric(ll[0], errors="coerce")
        df["lon"] = pd.to_numeric(ll[1], errors="coerce")
    return df


def chained_index(panel: pd.DataFrame, unit: str, period: str, value: str) -> pd.DataFrame:
    """Year-to-year chained index (first year = 100) using only units observed
    in both consecutive periods, so changes in which stations were counted
    don't drive the series. Step = mean log change across matched units."""
    p = panel[panel[value] > 0].groupby([unit, period])[value].mean().unstack(period)
    years = sorted(p.columns)
    rows, level = [{period: years[0], "index": 100.0, "n_matched": np.nan}], 100.0
    for a, b in zip(years, years[1:]):
        both = p[[a, b]].dropna()
        if len(both):
            level *= float(np.exp(np.log(both[b] / both[a]).mean()))
        rows.append({period: b, "index": level if len(both) else np.nan, "n_matched": len(both)})
    out = pd.DataFrame(rows)
    out["n_units"] = out[period].map(p.notna().sum())
    return out


def bordeaux() -> None:
    out = ROOT / "Bordeaux"
    out.mkdir(parents=True, exist_ok=True)

    sensors = split_geo(ods_export(BDX, "pc_capte_p", select="gid, ident, type, zone, code_commune, commune, cdate, geo_point_2d"))
    sensors.to_csv(out / "bordeaux_sensors.csv", index=False)

    # Daily totals per loop counter (the field is named comptage_5m but holds the day's total)
    daily = ods_export(BDX, "pc_capte_p_histo_jour", select="time, ident, zone, type, comptage_5m")
    daily = daily.rename(columns={"time": "day", "comptage_5m": "vehicles"})
    daily["day"] = pd.to_datetime(daily["day"].astype(str).str[:10])
    daily = daily[daily["day"] < pd.Timestamp.today().normalize()].sort_values(["ident", "day"])
    daily.to_csv(out / "bordeaux_sensor_daily.csv", index=False)

    # Weekly per counter (Monday-start weeks like BASt); keep weeks with >= 4 valid days
    valid = daily[daily["vehicles"] > 0].copy()
    valid["week"] = valid["day"] - pd.to_timedelta(valid["day"].dt.weekday, unit="D")
    wk = valid.groupby(["ident", "week"]).agg(vehicles=("vehicles", "sum"), days=("vehicles", "count")).reset_index()
    wk["coverage"] = (wk["days"] / 7).round(3)
    wk.to_csv(out / "bordeaux_sensor_weekly.csv", index=False)
    good = wk[wk["days"] >= 4].assign(scaled=lambda d: d["vehicles"] * 7 / d["days"])
    good.groupby("week").agg(
        n_sensors=("ident", "nunique"), q_mean_per_sensor=("scaled", "mean"), q_median_per_sensor=("scaled", "median"),
    ).reset_index().to_csv(out / "bordeaux_citywide_weekly.csv", index=False, float_format="%.1f")
    valid.groupby("day").agg(
        n_sensors=("ident", "nunique"), q_mean_per_sensor=("vehicles", "mean"), q_median_per_sensor=("vehicles", "median"),
    ).reset_index().to_csv(out / "bordeaux_citywide_daily.csv", index=False, float_format="%.1f")

    # Annual reference-week averages, one dataset per year
    ids = {y: f"comptage_trafic_{y}" for y in range(2010, 2023)}
    ids.update({y: f"comptage-du-trafic-{y}-bordeaux-metropole" for y in (2023, 2024, 2025)})
    frames = []
    for y, ds in ids.items():
        df = ods_export(BDX, ds)
        if "mjo_val" not in df:
            # 2010-2011 layout: capteur/compteur + debit_<x>_<year> for the year and the one before
            df = df.rename(columns={"capteur": "ident", "compteur": "ident"})
            for yy in (y - 1, y) if y == 2010 else (y,):
                sub = df.rename(columns={f"debit_mjo_{yy}": "mjo_val", f"debit_hpm_{yy}": "hpm_val",
                                         f"debit_hps_{yy}": "hps_val", f"pl_{yy}": "pl_val"})
                frames.append(sub[["ident", "mjo_val", "hpm_val", "hps_val", "pl_val"]].assign(year=yy))
        else:
            keep = [c for c in ("ident", "nom_voie", "sens_cir", "mjo_val", "hpm_val", "hps_val", "pl_val") if c in df]
            frames.append(df[keep].assign(year=y))
        print(f"Bordeaux {y}: {len(df)} counters", flush=True)
    annual = pd.concat(frames, ignore_index=True)
    annual["ident"] = annual["ident"].astype(str).str.strip().str.upper()
    for c in ("mjo_val", "hpm_val", "hps_val", "pl_val"):
        annual[c] = pd.to_numeric(annual[c], errors="coerce")
    annual = annual.rename(columns={"mjo_val": "tmjo_weekday_avg", "hpm_val": "am_peak_hour", "hps_val": "pm_peak_hour", "pl_val": "hgv"})
    annual.to_csv(out / "bordeaux_counter_annual_2009_2025.csv", index=False)
    chained_index(annual, "ident", "year", "tmjo_weekday_avg").to_csv(
        out / "bordeaux_annual_index.csv", index=False, float_format="%.2f")
    print(f"Bordeaux daily: {daily['day'].min().date()} to {daily['day'].max().date()}, {daily['ident'].nunique()} counters")


def rennes() -> None:
    out = ROOT / "Rennes"
    out.mkdir(parents=True, exist_ok=True)
    cols = ("code_rm, annee, sens, nb_semaines, tmja_tv, tmja_pl, v_moyenne_tv, v85_tv, "
            "debit_hpm_tv, debit_hps_tv, v_moyenne_pl, v85_pl, geo_point_2d")
    df = split_geo(ods_export(RNS, "comptages-routiers-station", select=cols)).sort_values(["code_rm", "annee", "sens"])
    df.to_csv(out / "rennes_station_annual.csv", index=False)
    split_geo(ods_export(RNS, "stations_comptages_routiers")).drop(columns=["geo_shape"], errors="ignore").to_csv(
        out / "rennes_stations.csv", index=False)
    both_dirs = df[df["sens"] == "Sens cumulés"]
    chained_index(both_dirs, "code_rm", "annee", "tmja_tv").to_csv(
        out / "rennes_annual_index.csv", index=False, float_format="%.2f")
    print(f"Rennes: {df['annee'].min()}-{df['annee'].max()}, {df['code_rm'].nunique()} stations")


def toulouse() -> None:
    out = ROOT / "Toulouse"
    out.mkdir(parents=True, exist_ok=True)
    arch = ods_export(TLS, "comptages-en-section-tous-vehicules")
    arch = split_geo(arch).drop(columns=["geo_shape"], errors="ignore")
    arch.to_csv(out / "toulouse_spot_counts_2017_2023.csv", index=False)
    cur = split_geo(ods_export(TLS, "comptages_tout_mode")).drop(columns=["geo_shape"], errors="ignore")
    cur.to_csv(out / "toulouse_spot_counts_recent.csv", index=False)
    print(f"Toulouse: {len(arch)} archive counts, {len(cur)} recent counts")


if __name__ == "__main__":
    bordeaux()
    rennes()
    toulouse()
