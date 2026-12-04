"""
Download the road-traffic data that exist for Lyon into "Traffic Data/France/Lyon/".

What is (and is not) available, checked Nov 2026:
  * Métropole de Lyon city sensors (Criter traffic-control system, ~2,500 car
    loops): only a SNAPSHOT is open: the weekday average of one reference week
    (usually week 40/41) of the previous year, per sensor. No time series. The
    minute-level live feed is login-only and not archived; Cerema (2022) notes
    the raw history is not publicly accessible. To get the history, write to
    the Métropole (data@grandlyon.com).
  * National road network (motorways and national roads around Lyon, managed by
    the State / concessionaires): annual average daily traffic (TMJA) per road
    section, Ministry of Ecological Transition, data.gouv.fr. Years published:
    2015-2019 and 2022-2024 (no 2020 or 2021 files).

Outputs:
  lyon_criter_sensors_snapshot.csv   Criter sensors: weekday average, max hourly
                                     flow, reference year, lat/lon
  lyon_national_roads_sections.csv   national-road sections within 30 km of Lyon,
                                     all published years (permanent counts only)
  lyon_national_roads_annual.csv     length-weighted TMJA per road x year
  lyon_national_roads_index.csv      chained index (2015 = 100) over sections
                                     present in consecutive published years

Usage:
    python download_lyon_traffic.py
"""

import io
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
from pyproj import Transformer

OUT_DIR = Path(__file__).parent / "Traffic Data" / "France" / "Lyon"
CRITER = ("https://data.grandlyon.com/geoserver/metropole-de-lyon/ows?SERVICE=WFS&VERSION=2.0.0&request=GetFeature"
          "&typename=metropole-de-lyon:pvo_patrimoine_voirie.pvocomptagecriter&outputFormat=csv&SRSNAME=EPSG:4326")
BASE = "https://static.data.gouv.fr/resources/trafic-moyen-journalier-annuel-sur-le-reseau-routier-national/"
TMJA_FILES = {
    2015: "20170807-182519/TMJA_2015.csv",
    2016: "20180801-135829/TMJA_2016.csv",
    2017: "20190206-140158/tmja-2017.csv",
    2018: "20200601-111600/tmja2018.csv",
    2019: "20211222-165040/tmja-2019.csv",
    2022: "20250818-095350/tmja-rrnc-2022.csv",
    2023: "20250818-095712/tmja-rrnc-2023.csv",
    2024: "20250818-100154/tmja-rrnc-2024.csv",
}
LYON = (45.7578, 4.8320)   # Place Bellecour
RADIUS_KM = 30


def get(url: str) -> bytes:
    with urlopen(url, timeout=300) as r:
        return r.read()


def criter() -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(get(CRITER)))
    xy = df["the_geom"].str.extract(r"POINT \(([-\d.]+) ([-\d.]+)\)").astype(float)
    df["lon"], df["lat"] = xy[0], xy[1]
    df = df.rename(columns={"moyennejoursouvrable": "weekday_avg_vehicles", "debithorairemax": "max_hourly_flow",
                            "horairedebitmax": "max_flow_hour", "anneereference": "reference_year",
                            "typepostemesure": "sensor_type", "nbvoies": "n_lanes"})
    return df[["identifiantptm", "nom", "sensor_type", "n_lanes", "weekday_avg_vehicles", "max_hourly_flow",
               "max_flow_hour", "reference_year", "lat", "lon"]]


def read_tmja(year: int) -> pd.DataFrame:
    raw = get(BASE + TMJA_FILES[year]).decode("latin-1")
    sep = "\t" if raw.split("\n", 1)[0].count("\t") > raw.split("\n", 1)[0].count(";") else ";"
    df = pd.read_csv(io.StringIO(raw), sep=sep, dtype=str)
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={"RatioPL": "ratio_PL", "ratioPL": "ratio_PL"})
    num = lambda s: pd.to_numeric(s.str.replace(",", ".").str.strip(), errors="coerce")  # noqa: E731
    out = pd.DataFrame({
        "year": year, "route": df["route"].str.strip(), "dep": df["depPrD"].str.strip().str.zfill(2),
        "prD": num(df["prD"]), "absD": num(df["absD"]), "length_m": num(df["longueur"]),
        "xD": num(df["xD"]), "yD": num(df["yD"]), "xF": num(df["xF"]), "yF": num(df["yF"]),
        "count_type": df.get("typeComptageTrafic_lib", df["typeComptageTrafic"]).str.strip(),
        "tmja": num(df["TMJA"]), "ratio_pl": num(df["ratio_PL"]) if "ratio_PL" in df else np.nan,
    })
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    c = criter()
    c.to_csv(OUT_DIR / "lyon_criter_sensors_snapshot.csv", index=False)
    print(f"Criter: {len(c):,} sensors; reference years {c['reference_year'].value_counts().to_dict()}")

    to_ll = Transformer.from_crs("EPSG:2154", "EPSG:4326", always_xy=True)
    parts = []
    for y in TMJA_FILES:
        t = read_tmja(y)
        lon, lat = to_ll.transform(((t["xD"] + t["xF"]) / 2).values, ((t["yD"] + t["yF"]) / 2).values)
        t["lat"], t["lon"] = lat, lon
        t["km_from_lyon"] = np.hypot((t["lat"] - LYON[0]) * 111.0,
                                     (t["lon"] - LYON[1]) * 111.0 * np.cos(np.radians(LYON[0])))
        # Count type is text in most years and a code in some (1 = "Permanent horaire")
        permanent = t["count_type"].str.contains("ermanent", na=False) | (t["count_type"] == "1")
        t = t[(t["km_from_lyon"] <= RADIUS_KM) & permanent]
        parts.append(t)
        print(f"  {y}: {len(t)} permanent-count sections within {RADIUS_KM} km")
    sec = pd.concat(parts, ignore_index=True)
    sec["section"] = (sec["route"] + "|" + sec["dep"] + "|" + sec["prD"].round().astype("Int64").astype(str)
                      + "+" + sec["absD"].round().astype("Int64").astype(str))
    # Data checks: TMJA = 0 is a missing value; a section-year more than 40% above or below the
    # median of the section's other years is flagged (e.g. several 2022 motorway sections near
    # Lyon, A46/A89/A7N, are ~1.6-2x their 2019 and 2023 values). Flagged rows are kept but
    # excluded from the per-road averages and the index.
    sec.loc[sec["tmja"] <= 0, "tmja"] = np.nan
    sec = sec.drop_duplicates(["section", "year"])
    def other_median(g):
        return g.apply(lambda r: g.loc[g.index != r.name, "tmja"].median(), axis=1)
    sec["other_years_median"] = sec.groupby("section", group_keys=False).apply(other_median)
    ratio = sec["tmja"] / sec["other_years_median"]
    sec["suspect"] = sec["tmja"].isna() | (ratio > 1.4) | (ratio < 0.6)
    sec.to_csv(OUT_DIR / "lyon_national_roads_sections.csv", index=False)
    print(f"flagged section-years: {sec['suspect'].sum()} ({sec.groupby('year')['suspect'].sum().to_dict()})")
    sec = sec[~sec["suspect"]].copy()

    # Length-weighted TMJA per road and year (vehicles/day)
    sec["w"] = sec["length_m"].fillna(0)
    annual = (sec.groupby(["route", "year"])
              .apply(lambda g: pd.Series({"tmja_lenweighted": np.average(g["tmja"], weights=g["w"])
                                          if g["w"].sum() > 0 else g["tmja"].mean(),
                                          "km_counted": g["w"].sum() / 1000, "n_sections": len(g)}))
              .reset_index())
    annual.to_csv(OUT_DIR / "lyon_national_roads_annual.csv", index=False)

    # Chained index over sections observed in consecutive published years
    p = sec.pivot(index="year", columns="section", values="tmja")
    years = list(p.index)
    idx, rows = 100.0, [{"year": years[0], "index_2015_100": 100.0, "n_sections": int(p.loc[years[0]].notna().sum())}]
    for a, b in zip(years[:-1], years[1:]):
        both = p.loc[[a, b]].dropna(axis=1)
        idx *= both.loc[b].sum() / both.loc[a].sum()
        rows.append({"year": b, "index_2015_100": round(idx, 1), "n_sections": both.shape[1]})
    ix = pd.DataFrame(rows)
    ix.to_csv(OUT_DIR / "lyon_national_roads_index.csv", index=False)
    print(ix.to_string(index=False))
    print(annual.pivot(index="route", columns="year", values="tmja_lenweighted").round(0).to_string())


if __name__ == "__main__":
    main()
