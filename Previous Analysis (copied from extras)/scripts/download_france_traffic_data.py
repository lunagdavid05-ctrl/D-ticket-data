"""
Build weekly road-traffic counts for Paris (permanent loop sensors) to compare
with the German BASt station data in "Traffic Data/".

Source: Ville de Paris, "Comptage routier - Données trafic issues des capteurs
permanents" (hourly flow q = vehicles/hour, occupancy k = % of time the loop is
occupied). Licence ODbL.
  - History, one zip per year:
    https://opendata.paris.fr/explore/dataset/comptages-routiers-permanents-historique/
  - Current rolling 13 months (used for 2026):
    https://opendata.paris.fr/explore/dataset/comptages-routiers-permanents/

The yearly zips are ~225 MB each (~7 GB of text unzipped), so they are read
straight out of the zip and only aggregates are written to the project.

Usage:
    python download_france_traffic_data.py RAW_DIR
      RAW_DIR holds opendata_txt_<year>.zip (downloaded if missing).
"""

import io
import subprocess
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.request import urlopen, urlretrieve
from urllib.parse import urlencode

import pandas as pd

YEARS = range(2015, 2026)
OUT_DIR = Path(__file__).parent / "Traffic Data" / "France" / "Paris"
HIST = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/comptages-routiers-permanents-historique"
CURR = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/comptages-routiers-permanents"
MIN_COVERAGE = 0.5  # same rule as plot_city_traffic.py


def year_daily(zip_path: Path) -> pd.DataFrame:
    """Hourly rows -> sensor-day totals for one year archive."""
    year = int(zip_path.stem[-4:])
    parts, label_parts = [], []
    # The archives use Deflate64, which Python's zipfile cannot read; stream via `unzip -p`.
    with zipfile.ZipFile(zip_path) as zf:
        txt_files = [n for n in zf.namelist() if n.endswith(".txt")]
    for name in txt_files:
        with subprocess.Popen(["unzip", "-p", str(zip_path), name], stdout=subprocess.PIPE) as proc:
            df = pd.read_csv(
                proc.stdout, sep=";", usecols=["iu_ac", "libelle", "t_1h", "q", "k"],
                dtype={"iu_ac": "int32", "libelle": "category", "q": "float32", "k": "float32"},
            )
        df["t_1h"] = pd.to_datetime(df["t_1h"], format="%Y-%m-%d %H:%M:%S")
        label_parts.append(df[["iu_ac", "libelle"]].drop_duplicates("iu_ac").astype({"libelle": str}))
        parts.append(df.drop(columns="libelle"))
    df = pd.concat(parts, ignore_index=True)
    names = pd.concat(label_parts).drop_duplicates("iu_ac", keep="last")
    # Overlapping weekly files exist in some years: keep one row per sensor-hour,
    # preferring the copy that has a flow value.
    df = df.sort_values("q", na_position="first").drop_duplicates(["iu_ac", "t_1h"], keep="last")
    # t_1h is the END of the hour (local Paris time): 00:00 belongs to the previous day.
    df["day"] = (df["t_1h"] - pd.Timedelta(hours=1)).dt.normalize()
    df = df[df["day"].dt.year == year]
    daily = df.groupby(["iu_ac", "day"], observed=True).agg(
        q_sum=("q", "sum"), q_hours=("q", "count"), k_avg=("k", "mean"),
    ).reset_index()
    print(f"{year}: {len(df):,} sensor-hours, {daily['iu_ac'].nunique()} sensors", flush=True)
    return daily.merge(names, on="iu_ac", how="left")


def current_daily() -> pd.DataFrame:
    """2026 to date, aggregated to sensor-days on the server.

    The grouped export silently truncates around 1M rows, so fetch one month at
    a time. Days are local Paris dates of t_1h (hour-end), i.e. the 00:00 count
    lands on the following day; negligible at the weekly level.
    """
    frames = []
    for start in pd.date_range("2026-01-01", pd.Timestamp.today(), freq="MS"):
        end = start + pd.offsets.MonthBegin(1)
        q = urlencode({
            "select": "sum(q) as q_sum, count(q) as q_hours, avg(k) as k_avg",
            "where": f"t_1h >= date'{start:%Y-%m-%d}' and t_1h < date'{end:%Y-%m-%d}'",
            "group_by": "iu_ac, libelle, date_format(t_1h, 'yyyy-MM-dd') as day",
            "timezone": "Europe/Paris", "delimiter": ",",
        })
        with urlopen(f"{CURR}/exports/csv?{q}") as r:
            raw = r.read().decode("utf-8-sig")
        if "ERREUR" in raw or "error_code" in raw:
            raise RuntimeError(f"export for {start:%Y-%m} failed or was truncated")
        df = pd.read_csv(io.StringIO(raw), dtype={"iu_ac": str})
        frames.append(df[df["iu_ac"] != "*"])
        print(f"{start:%Y-%m}: {len(frames[-1]):,} sensor-days", flush=True)
    df = pd.concat(frames, ignore_index=True)
    df["iu_ac"] = df["iu_ac"].astype("int32")
    df["day"] = pd.to_datetime(df["day"])
    return df[(df["day"] >= "2026-01-01") & (df["day"] < pd.Timestamp.today().normalize())]


def sensor_metadata() -> pd.DataFrame:
    """One row per sensor (arc), taken from a single hour of the live dataset."""
    hour = (pd.Timestamp.today().normalize() - pd.Timedelta(days=2)).strftime("%Y-%m-%dT12:00:00")
    q = urlencode({
        "select": "iu_ac, libelle, iu_nd_amont, libelle_nd_amont, iu_nd_aval, libelle_nd_aval, "
                  "date_debut, date_fin, geo_point_2d",
        "where": f"t_1h = date'{hour}'",
        "timezone": "Europe/Paris", "delimiter": ",",
    })
    with urlopen(f"{CURR}/exports/csv?{q}") as r:
        df = pd.read_csv(io.BytesIO(r.read()), encoding="utf-8-sig")
    lat_lon = df.pop("geo_point_2d").str.split(",", expand=True).astype(float)
    df["lat"], df["lon"] = lat_lon[0], lat_lon[1]
    return df.drop_duplicates("iu_ac").sort_values("iu_ac")


def main(raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    zips = []
    for y in YEARS:
        p = raw_dir / f"opendata_txt_{y}.zip"
        if not p.exists():
            print(f"downloading {p.name}")
            urlretrieve(f"{HIST}/attachments/opendata_txt_{y}_zip", p)
        zips.append(p)

    with ProcessPoolExecutor(max_workers=4) as pool:
        daily = pd.concat(list(pool.map(year_daily, zips)) + [current_daily()], ignore_index=True)
    daily.loc[daily["q_hours"] == 0, "q_sum"] = pd.NA  # no valid hours = missing, not zero

    # Weekly per sensor, Monday-start weeks like the BASt exports
    daily["week"] = daily["day"] - pd.to_timedelta(daily["day"].dt.weekday, unit="D")
    weekly = daily.groupby(["iu_ac", "week"]).agg(
        q_sum=("q_sum", "sum"), q_hours=("q_hours", "sum"), k_avg=("k_avg", "mean"),
    ).reset_index()
    weekly["coverage"] = (weekly["q_hours"] / 168).round(3)
    weekly.loc[weekly["q_hours"] == 0, "q_sum"] = pd.NA
    weekly = weekly.merge(daily.drop_duplicates("iu_ac", keep="last")[["iu_ac", "libelle"]], on="iu_ac")
    weekly = weekly[["iu_ac", "libelle", "week", "q_sum", "q_hours", "coverage", "k_avg"]]
    weekly.to_csv(OUT_DIR / "paris_sensor_weekly.csv", index=False, float_format="%.3f")

    # Citywide weekly series from sensor-weeks with >= 50% hourly coverage
    good = weekly[weekly["coverage"] >= MIN_COVERAGE].copy()
    good["q_scaled"] = good["q_sum"] / good["coverage"]  # fill missing hours at the sensor's rate
    city = good.groupby("week").agg(
        n_sensors=("iu_ac", "nunique"), q_total=("q_sum", "sum"),
        q_mean_per_sensor=("q_scaled", "mean"), q_median_per_sensor=("q_scaled", "median"),
        k_avg=("k_avg", "mean"),
    ).reset_index()
    city.to_csv(OUT_DIR / "paris_citywide_weekly.csv", index=False, float_format="%.1f")

    # Citywide daily series (same coverage rule, per day)
    d = daily[daily["q_hours"] >= 12].copy()
    d["q_scaled"] = d["q_sum"] * 24 / d["q_hours"]
    d.groupby("day").agg(
        n_sensors=("iu_ac", "nunique"), q_mean_per_sensor=("q_scaled", "mean"),
        q_median_per_sensor=("q_scaled", "median"),
    ).reset_index().to_csv(OUT_DIR / "paris_citywide_daily.csv", index=False, float_format="%.1f")

    sensor_metadata().to_csv(OUT_DIR / "paris_sensors.csv", index=False)
    print(f"weekly sensor rows: {len(weekly):,}; city weeks: {len(city)} "
          f"({city['week'].min().date()} to {city['week'].max().date()})")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("paris_raw"))
