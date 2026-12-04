"""
Download historical weather for Paris covering the same dates as the Paris
traffic data in "Traffic Data/France/Paris/" (2015-01-01 to 2026-11-08), so
weather can be used as a control in the traffic series.

Source: Open-Meteo Historical Weather API (https://open-meteo.com/en/docs/historical-weather-api),
reanalysis-based (ERA5 / ERA5-Land, with the higher-resolution ECMWF IFS model
from 2017 on), no API key. Licence CC BY 4.0. Point: central Paris (48.8566 N, 2.3522 E).
Times are Paris local time (Europe/Paris).

Writes to "Weather Data/Paris/":
  paris_weather_hourly.csv   one row per hour
  paris_weather_daily.csv    one row per day
  paris_weather_weekly.csv   Monday-start weeks, matching paris_citywide_weekly.csv

Usage:
    python download_weather_data.py [START END]   (dates as YYYY-MM-DD)
"""

import json
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).parent
OUT_DIR = ROOT / "Weather Data" / "Paris"
TRAFFIC_DAILY = ROOT / "Traffic Data" / "France" / "Paris" / "paris_citywide_daily.csv"
API = "https://archive-api.open-meteo.com/v1/archive"
LAT, LON, TZ = 48.8566, 2.3522, "Europe/Paris"

HOURLY = ["temperature_2m", "relative_humidity_2m", "precipitation", "rain", "snowfall",
          "cloud_cover", "wind_speed_10m", "wind_gusts_10m", "weather_code"]
DAILY = ["temperature_2m_mean", "temperature_2m_max", "temperature_2m_min", "precipitation_sum",
         "rain_sum", "snowfall_sum", "precipitation_hours", "wind_speed_10m_max", "wind_gusts_10m_max",
         "sunshine_duration", "daylight_duration", "weather_code"]


def date_range() -> tuple[str, str]:
    if len(sys.argv) == 3:
        return sys.argv[1], sys.argv[2]
    days = pd.read_csv(TRAFFIC_DAILY, usecols=["day"], parse_dates=["day"])["day"]
    return f"{days.min():%Y-%m-%d}", f"{days.max():%Y-%m-%d}"


def fetch(params: dict, retries: int = 4) -> dict:
    url = f"{API}?{urlencode(params)}"
    for k in range(retries):
        try:
            with urlopen(url, timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 - network errors / rate limits, retry
            print(f"  retry {k + 1}: {e}")
            time.sleep(10 * (k + 1))
    raise RuntimeError(f"failed: {url}")


def download(kind: str, variables: list[str], start: str, end: str) -> pd.DataFrame:
    """One request per calendar year to keep responses small."""
    parts = []
    for y in range(int(start[:4]), int(end[:4]) + 1):
        a, b = max(start, f"{y}-01-01"), min(end, f"{y}-12-31")
        js = fetch({"latitude": LAT, "longitude": LON, "start_date": a, "end_date": b,
                    kind: ",".join(variables), "timezone": TZ})
        parts.append(pd.DataFrame(js[kind]))
        print(f"  {kind} {y}: {len(parts[-1]):,} rows")
        time.sleep(1)
    df = pd.concat(parts, ignore_index=True).rename(columns={"time": "hour" if kind == "hourly" else "day"})
    return df


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    start, end = date_range()
    print(f"Paris weather {start} to {end}")

    hourly = download("hourly", HOURLY, start, end)
    hourly.to_csv(OUT_DIR / "paris_weather_hourly.csv", index=False)

    daily = download("daily", DAILY, start, end)
    daily["sunshine_hours"] = daily.pop("sunshine_duration") / 3600   # seconds -> hours
    daily["daylight_hours"] = daily.pop("daylight_duration") / 3600
    daily["rain_day"] = (daily["precipitation_sum"] >= 1.0).astype(int)   # >= 1 mm
    daily["snow_day"] = (daily["snowfall_sum"] > 0).astype(int)
    daily["freezing_day"] = (daily["temperature_2m_min"] < 0).astype(int)
    daily.to_csv(OUT_DIR / "paris_weather_daily.csv", index=False)

    # Monday-start weeks, labelled by the Monday (same as paris_citywide_weekly.csv)
    d = daily.assign(day=pd.to_datetime(daily["day"]))
    d["week"] = d["day"] - pd.to_timedelta(d["day"].dt.weekday, unit="D")
    weekly = d.groupby("week").agg(
        n_days=("day", "size"),
        temp_mean=("temperature_2m_mean", "mean"),
        temp_max=("temperature_2m_max", "max"),
        temp_min=("temperature_2m_min", "min"),
        precip_total_mm=("precipitation_sum", "sum"),
        snowfall_total_cm=("snowfall_sum", "sum"),
        rain_days=("rain_day", "sum"),
        snow_days=("snow_day", "sum"),
        freezing_days=("freezing_day", "sum"),
        wind_max_kmh=("wind_speed_10m_max", "max"),
        sunshine_hours=("sunshine_hours", "sum"),
    ).round(2).reset_index()
    weekly.to_csv(OUT_DIR / "paris_weather_weekly.csv", index=False)

    print(f"hourly {len(hourly):,}, daily {len(daily):,}, weekly {len(weekly):,} rows -> {OUT_DIR}")
    print(f"missing values: hourly {hourly[HOURLY].isna().sum().sum()}, daily {daily.isna().sum().sum()}")


if __name__ == "__main__":
    main()
