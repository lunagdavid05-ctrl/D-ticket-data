"""
Download road-traffic counts for Dutch cities into "Traffic Data/Netherlands/".

What is openly downloadable (checked Nov 2026):
  INWEVA (Rijkswaterstaat) - annual average daily traffic at every measurement
      point on the national road network (motorways + some N-roads), 2012-2025,
      split by day of week, with a quality status. Points within RADIUS_KM of
      each city centre give a matched-point annual index per city (ring roads
      and approach motorways, not city streets).
  Utrecht - weekly average-workday counts per road link on city streets,
      rolling last 12 months only (utrechtmilieu.nl/verkeer/tellingen).
  Not available: Amsterdam, Rotterdam, Den Haag, Eindhoven publish no street
      count history. NDW's full historical archive (Dexter) needs an account.

Usage:
    python download_netherlands_traffic.py RAW_DIR [inweva|utrecht]
      RAW_DIR holds INWEVA_<year>.zip (downloaded if missing, ~110 MB each).
"""

import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen, urlretrieve

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent / "Traffic Data" / "Netherlands"
INWEVA_URL = "https://downloads.rijkswaterstaatdata.nl/inweva/INWEVA_{}.zip"
INWEVA_YEARS = range(2012, 2026)
UTRECHT_URL = "https://utrechtmilieu.nl/verkeer/tellingen/"
RADIUS_KM = 10
CITIES = {  # city-centre coordinates (lat, lon)
    "Amsterdam": (52.3731, 4.8924),
    "Rotterdam": (51.9225, 4.4792),
    "Den Haag": (52.0786, 4.2887),
    "Utrecht": (52.0907, 5.1214),
    "Eindhoven": (51.4416, 5.4697),
}


def chained_index(panel: pd.DataFrame, unit: str, period: str, value: str, agg: str = "mean") -> pd.DataFrame:
    """Year-to-year chained index (first year = 100) using only units observed
    in both consecutive periods. Step = mean log change across matched units.
    Same method as download_france_cities_traffic.py; agg="median" uses the
    median log change, which is robust to single loops that jump."""
    p = panel[panel[value] > 0].groupby([unit, period])[value].mean().unstack(period)
    years = sorted(p.columns)
    rows, level = [{period: years[0], "index": 100.0, "n_matched": np.nan}], 100.0
    for a, b in zip(years, years[1:]):
        both = p[[a, b]].dropna()
        if len(both):
            level *= float(np.exp(getattr(np.log(both[b] / both[a]), agg)()))
        rows.append({period: b, "index": level if len(both) else np.nan, "n_matched": len(both)})
    out = pd.DataFrame(rows)
    out["n_units"] = out[period].map(p.notna().sum())
    return out


def haversine_km(lat, lon, lat0, lon0):
    lat, lon, lat0, lon0 = map(np.radians, (lat, lon, lat0, lon0))
    a = np.sin((lat - lat0) / 2) ** 2 + np.cos(lat) * np.cos(lat0) * np.sin((lon - lon0) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


# --------------------------------------------------------------------- INWEVA
# One row per main-carriageway segment ("baanvak") in each year's segment table.
# Segment ids change between editions, so a segment is identified by road number
# + whole kilometre post (hectometre positions are stable over time); both
# directions and any sub-segments in that km are averaged. Only segments that
# contain a measurement (Afst_tot_meetw == 0) are kept, not model estimates.
def _road_num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.extract(r"(\d+)")[0], errors="coerce")


def inweva_segments(zip_path: Path, year: int, daytype: str) -> pd.DataFrame:
    """daytype: 'weekdag' (average of all 7 days) or 'werkdag' (Mon-Fri)."""
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        xlsx = [n for n in names if re.search(rf"INWEVA[_ ]{year}[_ ]{daytype}\.xlsx?$", n, re.I)]
        if xlsx:  # 2012-2023 layout
            df = pd.read_excel(io.BytesIO(zf.read(xlsx[0])), sheet_name=0)
            df.columns = [str(c).strip().lower() for c in df.columns]
            df = df[df["baantype_van"].astype(str).str.strip() == "HR"]
            out = pd.DataFrame({
                "road": pd.to_numeric(df["wegnr_van"], errors="coerce"),
                "km": pd.to_numeric(df["midden_baan_meter"], errors="coerce") / 1000,
                "dist_to_measured": pd.to_numeric(df["afst_tot_meetw"], errors="coerce"),
                "adt": pd.to_numeric(df["etmaal_al"], errors="coerce"),
                "cars": pd.to_numeric(df["etmaal_l1"], errors="coerce"),
            })
        else:  # 2024+ layout: values per VBN_ID + a separate segment table
            csv = [n for n in names if re.search(rf"inweva_{daytype}_{year}\w*\.csv$", n, re.I)][0]
            seg = [n for n in names if re.search(rf"verkeersbanen_{year}\w*\.csv$", n, re.I)][0]
            v = pd.read_csv(io.BytesIO(zf.read(csv)), sep=";", dtype=str)
            s = pd.read_csv(io.BytesIO(zf.read(seg)), sep=";", dtype=str)
            v.columns, s.columns = v.columns.str.lower(), s.columns.str.lower()
            sfx = "wk" if daytype == "weekdag" else "wr"
            s = s[s["bnsubsrt_b"].astype(str).str.strip() == "HR"]
            df = v.merge(s, on="vbn_id")
            out = pd.DataFrame({
                "road": _road_num(df["wegnrhmp_b"]),
                "km": pd.to_numeric(df["hm_midden"], errors="coerce"),
                "dist_to_measured": pd.to_numeric(df["afst_mtw"], errors="coerce"),
                "adt": pd.to_numeric(df[f"al_e_{sfx}"], errors="coerce"),
                "cars": pd.to_numeric(df[f"l1_e_{sfx}"], errors="coerce"),
            })
    out = out[(out["dist_to_measured"] == 0) & (out["adt"] > 0)].dropna(subset=["road", "km"])
    out["km_post"] = np.floor(out["km"]).astype(int)
    out["road"] = out["road"].astype(int)
    g = out.groupby(["road", "km_post"]).agg(adt=("adt", "mean"), cars=("cars", "mean"), n_segments=("adt", "size"))
    return g.reset_index().assign(year=year)


def inweva_locations(raw_dir: Path) -> pd.DataFrame:
    """(road, km_post) -> lat/lon from the network shapefiles (2025 first, 2012 to fill gaps)."""
    import shapefile  # pyshp
    from pyproj import Transformer
    rd2wgs = Transformer.from_crs("EPSG:28992", "EPSG:4326", always_xy=True)
    tmp = raw_dir / "_shp"
    tmp.mkdir(exist_ok=True)
    rows = []
    for year, stem, road_f, km_f in ((2025, "INWEVA_2025_netwerk/INWEVA2025", "WEGNRHMP_B", "KM_M"),
                                      (2012, "INWEVA_2012_Weekdag", "WEGNUMMER", None)):
        with zipfile.ZipFile(raw_dir / f"INWEVA_{year}.zip") as zf:
            for n in zf.namelist():
                if n.endswith(stem + ".shp") or n.endswith(stem + ".dbf") or n.endswith(stem + ".shx"):
                    (tmp / Path(n).name).write_bytes(zf.read(n))
        r = shapefile.Reader(str(tmp / Path(stem).name))
        fields = [f[0] for f in r.fields[1:]]
        for sr in r.iterShapeRecords():
            rec = dict(zip(fields, sr.record))
            if not sr.shape.points:
                continue
            km = rec[km_f] if km_f else (float(rec["BEGINKM"]) + float(rec["EINDKM"])) / 2
            x, y = sr.shape.points[len(sr.shape.points) // 2]
            rows.append((year, str(rec[road_f]), km, x, y))
    loc = pd.DataFrame(rows, columns=["src", "road", "km", "x", "y"])
    loc["road"] = _road_num(loc["road"])
    loc = loc.dropna(subset=["road", "km"])
    loc["road"] = loc["road"].astype(int)
    loc["km_post"] = np.floor(pd.to_numeric(loc["km"], errors="coerce")).astype(int)
    loc = loc.sort_values("src", ascending=False).groupby(["road", "km_post"]).agg(
        x=("x", "mean"), y=("y", "mean"), src=("src", "first")).reset_index()
    loc["lon"], loc["lat"] = rd2wgs.transform(loc["x"].values, loc["y"].values)
    return loc[["road", "km_post", "lat", "lon"]]


def inweva(raw_dir: Path) -> None:
    out = ROOT / "INWEVA"
    out.mkdir(parents=True, exist_ok=True)
    frames = []
    for y in INWEVA_YEARS:
        zp = raw_dir / f"INWEVA_{y}.zip"
        if not zp.exists():
            print(f"downloading {zp.name}", flush=True)
            urlretrieve(INWEVA_URL.format(y), zp)
        wd = inweva_segments(zp, y, "weekdag")
        wk = inweva_segments(zp, y, "werkdag")[["road", "km_post", "adt"]].rename(columns={"adt": "adt_workday"})
        frames.append(wd.merge(wk, on=["road", "km_post"], how="left"))
        print(f"INWEVA {y}: {len(wd)} measured road-km", flush=True)
    panel = pd.concat(frames, ignore_index=True).rename(columns={"adt": "adt_all_days", "cars": "cars_all_days"})
    panel["unit"] = panel["road"].astype(str) + "_" + panel["km_post"].astype(str)
    panel = panel.merge(inweva_locations(raw_dir), on=["road", "km_post"], how="left")
    print(f"located {panel['lat'].notna().mean():.0%} of road-km-years", flush=True)
    panel.to_csv(out / "inweva_roadkm_annual_national.csv", index=False, float_format="%.5g")

    city_rows = []
    for city, (la, lo) in CITIES.items():
        d = haversine_km(panel["lat"], panel["lon"], la, lo)
        sub = panel[d <= RADIUS_KM].assign(city=city, km_from_centre=d[d <= RADIUS_KM])
        city_rows.append(sub)
        idx = chained_index(sub, "unit", "year", "adt_all_days")
        for col, name, agg in (("adt_all_days", "index_median", "median"), ("adt_workday", "index_workday", "mean"),
                               ("cars_all_days", "index_cars", "mean")):
            idx = idx.merge(chained_index(sub, "unit", "year", col, agg).rename(columns={"index": name})[["year", name]], on="year")
        lvl = sub.groupby("year")["adt_all_days"].agg(mean_adt_per_roadkm="mean", median_adt_per_roadkm="median")
        idx.merge(lvl.reset_index(), on="year", how="left").to_csv(
            out / f"inweva_index_{city.replace(' ', '_').lower()}.csv", index=False, float_format="%.2f")
        print(f"{city}: {sub['unit'].nunique()} road-km within {RADIUS_KM} km", flush=True)
    pd.concat(city_rows, ignore_index=True).to_csv(out / "inweva_city_roadkm_annual.csv", index=False, float_format="%.5g")
    nat = chained_index(panel, "unit", "year", "adt_all_days")
    nat["index_median"] = chained_index(panel, "unit", "year", "adt_all_days", "median")["index"]
    nat.to_csv(
        out / "inweva_index_national.csv", index=False, float_format="%.2f")


# -------------------------------------------------------------------- Utrecht
def utrecht() -> None:
    out = ROOT / "Utrecht"
    out.mkdir(parents=True, exist_ok=True)
    with urlopen(UTRECHT_URL) as r:
        page = r.read().decode("utf-8", "replace")
    lastupdate = re.search(r"lastupdate=(\d+)", page).group(1)
    links = []
    for m in re.finditer(r'\{linknr:"([^"]+)",naam:"([^"]*)",coords:(\[\[.*?\]\]),mvt:(\d+),ng:(\d+)', page):
        coords = json.loads(m.group(3))
        mid = coords[len(coords) // 2]
        links.append({"linknr": m.group(1), "name": m.group(2), "lon": mid[0], "lat": mid[1],
                      "mvt_map": int(m.group(4)), "ng_map": int(m.group(5))})
    links = pd.DataFrame(links)
    links.to_csv(out / "utrecht_links.csv", index=False)
    todo = links[links["mvt_map"] > 0]["linknr"].tolist()
    print(f"Utrecht: {len(links)} links, {len(todo)} with motor-vehicle data", flush=True)

    rows = []
    for i, ln in enumerate(todo):
        body = urlencode({"linknr": ln, "fiets": 0, "prv": 0}).encode()
        req = Request(UTRECHT_URL + "index.php", data=body,
                      headers={"Content-Type": "application/x-www-form-urlencoded"})
        for attempt in range(3):
            try:
                with urlopen(req, timeout=30) as r:
                    js = json.loads(r.read())
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    print(f"  {ln}: failed ({e})", flush=True)
                    js = {"weken": []}
                time.sleep(2)
        for yr, wk, val, q in js.get("weken", []):
            rows.append((ln, yr, wk, val, q))
        if i % 200 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
        time.sleep(0.15)

    wk = pd.DataFrame(rows, columns=["linknr", "iso_year", "iso_week", "workday_avg", "quality_score"])
    wk["week"] = pd.to_datetime(wk["iso_year"].astype(str) + "-W" + wk["iso_week"].astype(str).str.zfill(2) + "-1",
                                format="%G-W%V-%u")
    wk["quality"] = pd.cut(wk["quality_score"], [-np.inf, 4.2, 5.8, 7.4, 9, np.inf], right=False,
                           labels=["E", "D", "C", "B", "A"])
    wk = wk[wk["workday_avg"] > 0].sort_values(["linknr", "week"])
    wk.to_csv(out / "utrecht_link_weekly.csv", index=False)
    city = wk.groupby("week").agg(n_links=("linknr", "nunique"), workday_total=("workday_avg", "sum"),
                                  mean_per_link=("workday_avg", "mean"), median_per_link=("workday_avg", "median"))
    # Balanced panel: links present in >= 90% of weeks, so composition changes don't drive the series
    nweeks = wk["week"].nunique()
    stable = wk.groupby("linknr")["week"].nunique()
    stable = stable[stable >= 0.9 * nweeks].index
    bal = wk[wk["linknr"].isin(stable)].groupby("week")["workday_avg"].agg(
        n_links_balanced="count", mean_per_link_balanced="mean")
    city.join(bal).reset_index().to_csv(out / "utrecht_citywide_weekly.csv", index=False, float_format="%.1f")
    print(f"Utrecht weekly: {wk['week'].min().date()} to {wk['week'].max().date()}, "
          f"{wk['linknr'].nunique()} links (lastupdate {lastupdate})")


if __name__ == "__main__":
    raw = Path(sys.argv[1])
    which = sys.argv[2:] or ["utrecht", "inweva"]
    if "utrecht" in which:
        utrecht()
    if "inweva" in which:
        inweva(raw)
