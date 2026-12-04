"""
Download additional German BASt traffic-counting stations from the Sensoto open data API
(https://api.sensoto.io, network open/bast-traffic; data licence: BASt, CC BY 2.0 DE).

No account is needed: the BASt network is public and only GET requests are used.

Steps
  1. List all devices in open/bast-traffic (about 2,500 BASt counting stations).
  2. Screen: the station has hourly total-vehicle sensors for both directions (KFZ_R1, KFZ_R2)
     whose data start on/before 2015-01-01 and run past 2025-12-31.
  3. Coverage: annual sums with Sensoto's coverage share "c" (share of hours reported); keep
     stations with c >= MIN_COVERAGE in BOTH directions in every analysis year
     (2015-2019, 2022-2025; COVID years 2020-21 are not used in the DiD).
  4. Choose N_NEW stations at random (fixed seed, so the choice is reproducible and not
     cherry-picked) from the eligible stations, excluding the 10 already in Traffic Data/Germany.
  5. Download weekly sums (Monday weeks, same boundaries as the existing Sensoto web exports,
     which used 00:00 at UTC-7 = 07:00 UTC) from 2014-12-29 onward and save each station in the
     same file format as the existing exports (devices.json, sensors.json, networks.json,
     measurements.csv), so plot_germany_stations_compare.load_station() reads them unchanged.

Outputs
  Traffic Data/Germany (Sensoto API)/<station name>/...       new stations (kept separate so the
                                                              original 10-station results stay
                                                              reproducible)
  Traffic Data/Germany (Sensoto API)/eligible_stations.csv    every station passing the screen,
                                                              with coordinates, coverage and
                                                              whether it was selected
  Traffic Data/Germany (Sensoto API)/README.md

Usage:  python download_sensoto_bast_stations.py [--n 15] [--seed 4555]
"""

import argparse
import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
OLD = ROOT / "Traffic Data" / "Germany"
OUT = ROOT / "Traffic Data" / "Germany (Sensoto API)"
API = "https://api.sensoto.io/v1/organizations/open/networks/bast-traffic"
SENSORS = ("KFZ_R2", "KFZ_R1")                  # same column order as the web exports
YEARS = [2015, 2016, 2017, 2018, 2019, 2022, 2023, 2024, 2025]
MIN_COVERAGE = 0.90
WEEK0 = "2014-12-29T07:00:00Z"                  # Monday 00:00 at UTC-7, as in the existing exports
WORKERS = 6


def get_json(url, tries=5):
    for k in range(tries):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
                return json.load(r)
        except HTTPError as e:
            if e.code == 404:
                return None
            if k == tries - 1:
                raise
        except (URLError, TimeoutError):
            if k == tries - 1:
                raise
        time.sleep(2 * (k + 1))


def devices():
    js = get_json(f"{API}/devices?num=5000&expand=true")
    rows = []
    for it in js["items"]:
        c = it["contents"]
        lon, lat = c["geometry"]["coordinates"]
        rows.append({"code": c["code"], "name": c["name"], "lat": lat, "lon": lon, "device": c})
    return pd.DataFrame(rows)


def sensor_span(code):
    out = {"code": code}
    for s in SENSORS:
        js = get_json(f"{API}/devices/{code}/sensors/{s}")
        st = (js or {}).get("sensor_stats") or {}
        out[f"{s}_min"], out[f"{s}_max"] = st.get("min_time"), st.get("max_time")
    return out


def annual_coverage(code):
    out = {"code": code}
    for s in SENSORS:
        js = get_json(f"{API}/devices/{code}/sensors/{s}/measurements"
                      f"?interval=R11/2015-01-01T00:00:00Z/P1Y&agg=SUM") or []
        for row in js:
            out[f"{s}_c{row['begin'][:4]}"] = float(row.get("c") or 0)
    return out


def weekly(code, n_weeks):
    cols = {}
    for s in SENSORS:
        js = get_json(f"{API}/devices/{code}/sensors/{s}/measurements"
                      f"?interval=R{n_weeks}/{WEEK0}/P7D&agg=SUM") or []
        d = pd.DataFrame(js)
        d["begin"] = pd.to_datetime(d["begin"], utc=True)
        cols[s] = d.set_index("begin")[["v", "lo", "hi", "c"]]
    return cols


def write_station(row, cols, network_json):
    name = unicodedata.normalize("NFC", row["name"])
    folder = OUT / re.sub(r'[\\/:*?"<>|]', "-", name)
    if folder.exists() and not (folder / "devices.json").exists():
        folder = OUT / f"{folder.name} ({row['code']})"
    folder.mkdir(parents=True, exist_ok=True)
    dev_key = f"open/bast-traffic/{row['code']}"
    (folder / "devices.json").write_text(json.dumps({dev_key: row["device"]}, ensure_ascii=False))
    sensors = {}
    for s in SENSORS:
        meta = get_json(f"{API}/devices/{row['code']}/sensors/{s}") or {}
        meta = {k: v for k, v in meta.items() if k not in ("measurements_url", "sensor_stats")}
        sensors[f"{dev_key}/{s}"] = meta
    (folder / "sensors.json").write_text(json.dumps(sensors, ensure_ascii=False))
    (folder / "networks.json").write_text(network_json)
    idx = cols[SENSORS[0]].index.union(cols[SENSORS[1]].index)
    local = idx.tz_convert("Etc/GMT+7")                       # UTC-7, as in the web exports
    fmt = lambda t: t.strftime("%Y-%m-%dT%H:%M") + "-07:00"
    m = pd.DataFrame({"begin": [fmt(t) for t in local],
                      "end": [fmt(t + pd.Timedelta(days=7)) for t in local]})
    prefix = f"open.bast-traffic.{row['code']}"
    for s in SENSORS:
        c = cols[s].reindex(idx)
        for f in ("v", "lo", "hi", "c"):
            vals = c[f].values
            m[f"{prefix}.{s}_{f}"] = [("null" if pd.isna(v) else
                                       (f"{float(v):.3f}" if f == "c" else str(int(float(v)))))
                                      for v in vals]
    m.to_csv(folder / "measurements.csv", index=False)
    return folder


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--seed", type=int, default=4555)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    dev = devices()
    print(f"{len(dev)} devices in open/bast-traffic")
    existing = {json.loads((f / "devices.json").read_text()).popitem()[1]["code"]
                for f in OLD.iterdir() if (f / "devices.json").exists()}

    screen_cache = OUT / "_screen_sensor_spans.csv"
    if screen_cache.exists():
        spans = pd.read_csv(screen_cache, dtype={"code": str})
    else:
        with ThreadPoolExecutor(WORKERS) as ex:
            spans = pd.DataFrame(list(ex.map(sensor_span, dev.code)))
        spans.to_csv(screen_cache, index=False)
    ok = pd.Series(True, index=spans.index)
    for s in SENSORS:
        ok &= (pd.to_datetime(spans[f"{s}_min"], utc=True) <= pd.Timestamp("2015-01-01", tz="UTC")) & \
              (pd.to_datetime(spans[f"{s}_max"], utc=True) >= pd.Timestamp("2026-01-01", tz="UTC"))
    cand = spans.loc[ok, "code"].tolist()
    print(f"{len(cand)} stations with both-direction data spanning 2015-2025")

    cov_cache = OUT / "_screen_coverage.csv"
    if cov_cache.exists():
        cov = pd.read_csv(cov_cache, dtype={"code": str})
    else:
        with ThreadPoolExecutor(WORKERS) as ex:
            cov = pd.DataFrame(list(ex.map(annual_coverage, cand)))
        cov.to_csv(cov_cache, index=False)
    need = [f"{s}_c{y}" for s in SENSORS for y in YEARS]
    cov["min_coverage"] = cov.reindex(columns=need).fillna(0).min(axis=1)
    elig = cov[cov.min_coverage >= MIN_COVERAGE].merge(dev.drop(columns="device"), on="code")
    print(f"{len(elig)} stations with >= {MIN_COVERAGE:.0%} hourly coverage in both directions in "
          f"every year {YEARS}")

    pool = elig[~elig.code.isin(existing)].sort_values("code")
    rng = np.random.default_rng(a.seed)
    pick = pool.iloc[rng.choice(len(pool), size=min(a.n, len(pool)), replace=False)]
    elig["already_in_project"] = elig.code.isin(existing)
    elig["selected"] = elig.code.isin(pick.code)
    elig.drop(columns=[c for c in elig.columns if re.search(r"_c\d{4}$", c)]) \
        .sort_values(["selected", "code"], ascending=[False, True]) \
        .to_csv(OUT / "eligible_stations.csv", index=False)

    network_json = (next(f for f in OLD.iterdir() if (f / "networks.json").exists()) / "networks.json").read_text()
    n_weeks = int((pd.Timestamp.now(tz="UTC") - pd.Timestamp(WEEK0)).days // 7)
    sel = dev[dev.code.isin(pick.code)]
    for _, row in sel.iterrows():
        cols = weekly(row["code"], n_weeks)
        folder = write_station(row, cols, network_json)
        v = sum(cols[s]["v"] for s in SENSORS)
        print(f"  {row['code']}  {row['name']:<35s} ({row['lat']:.3f}, {row['lon']:.3f})  "
              f"{v.notna().sum()} weeks -> {folder.relative_to(ROOT)}")

    (OUT / "README.md").write_text(
        "# Additional BASt counting stations (Sensoto API)\n\n"
        f"Downloaded with `download_sensoto_bast_stations.py` on {pd.Timestamp.now():%Y-%m-%d} from the Sensoto "
        "open data API (network `open/bast-traffic`; data: Bundesanstalt für Straßenwesen, CC BY 2.0 DE).\n\n"
        "- Weekly sums of hourly total-vehicle counts per direction (KFZ_R1, KFZ_R2), Monday weeks with the same "
        "boundaries as the manual Sensoto web exports in `Traffic Data/Germany` (00:00 UTC-7).\n"
        f"- Selection: both directions have data from 2015 through 2025 and at least {MIN_COVERAGE:.0%} of hours "
        f"reported in every year {YEARS}; {len(pick)} stations drawn at random (seed {a.seed}) from the "
        f"{len(pool)} eligible stations not already in the project. All eligible stations are listed in "
        "`eligible_stations.csv`.\n"
        "- The `_c` columns give the share of hours reported in each week; `lo`/`hi` are as in the web exports.\n")
    print(f"done: {len(pick)} stations in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
