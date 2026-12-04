"""Build the quarterly country panel of light-vehicle traffic for synthetic DiD. Makes no treatment estimates.

Outcome: ln(light-vehicle traffic), seasonally adjusted with each country's own 2015-2019 quarter-of-year means
(pre-treatment information only). Light vehicles = cars + vans (+ motorcycles where the source includes them).

Sources (each country's own national data):
  DE, AT, CH, FI, NO  counter stations from ../City Traffic DiD (same sample rules as its regressions).
                      AT = Vienna city counters only, CH = Basel city counters only.
  GB                  DfT TRA2504b: quarterly vehicle-km, cars and taxis + light commercial vehicles (official).
  IE                  TII counters, classes car + LGV + motorcycle, days 8-21 of every month.
Country level from counters = month effect in a station + month fixed-effect model on ln(daily traffic), so
changes in which stations report do not move the series. Quarter = mean of its three months (complete quarters only).
"""
from pathlib import Path
import glob, re
import numpy as np, pandas as pd

BASE = Path(__file__).resolve().parents[1]
DID = BASE.parent/"City Traffic DiD"
RAW = BASE/"data"/"raw"
LOG = []
def log(s): print(s); LOG.append(s)


def station_index(df, sid="sid", month="month", y="lny"):
    """Month effects from y = station FE + month FE (alternating projections). Returns Series by monthly Period."""
    df = df.dropna(subset=[y])
    s = pd.factorize(df[sid])[0]; m, months = pd.factorize(df[month], sort=True); v = df[y].to_numpy()
    a = np.zeros(s.max()+1); g = np.zeros(m.max()+1)
    for _ in range(2000):
        g_new = np.bincount(m, v-a[s]) / np.bincount(m)
        a = np.bincount(s, v-g_new[m]) / np.bincount(s)
        if np.abs(g_new-g).max() < 1e-10: g = g_new; break
        g = g_new
    return pd.Series(g, index=pd.PeriodIndex(months, freq="M")), df.groupby(month)[sid].nunique()


def to_quarter(ln_month):
    lvl = np.exp(ln_month); q = lvl.index.asfreq("Q")
    out = lvl.groupby(q).mean(); n = lvl.groupby(q).size()
    return np.log(out[n == 3])


series, meta = {}, []

# ---------- counter countries from the DiD project ----------
P = pd.read_csv(DID/"data"/"panel_station_month.csv.gz", low_memory=False)
P = P[(P.measure == "car_group") & P.in70 & ~P.outlier].copy()
for c in ["DE", "AT", "CH", "FI", "NO"]:
    d = P[P.country == c].rename(columns={"lncars": "lny"})
    g, n = station_index(d)
    series[c] = to_quarter(g)
    meta.append({"country": c, "source": "counters (City Traffic DiD panel)", "stations": d.sid.nunique(),
                 "min_stations_per_month": int(n.min()), "first": str(g.index.min()), "last": str(g.index.max())})

# ---------- Great Britain: DfT quarterly vehicle-km ----------
v = pd.read_excel(RAW/"gb_dft"/"tra2504.ods", engine="odf", sheet_name="TRA2504b", header=None)
hdr = [str(x).strip() for x in v.iloc[4]]; v = v.iloc[5:].copy(); v.columns = hdr
v["q"] = pd.PeriodIndex(pd.to_datetime(v.iloc[:, 0].astype(str).str.strip(), format="%B %Y"), freq="Q")
car, lcv = [c for c in hdr if c.startswith("Cars")][0], [c for c in hdr if c.startswith("Light Commercial")][0]
gb = v.set_index("q")[[car, lcv]].astype(float).sum(axis=1)
series["GB"] = np.log(gb)
meta.append({"country": "GB", "source": "DfT TRA2504b vehicle-km, cars+taxis+LCV", "stations": np.nan,
             "min_stations_per_month": np.nan, "first": str(gb.index.min()), "last": str(gb.index.max())})

# ---------- Ireland: TII counters ----------
files = sorted(glob.glob(str(RAW/"ie_tii"/"per-site-class-aggr-*.csv")))
if files:
    parts = []
    for f in files:
        try:
            x = pd.read_csv(f, dtype={"cosit": str})
        except Exception:
            continue
        if x.empty or "class" not in x: continue
        parts.append(x)
    T = pd.concat(parts)
    T = T[T["class"].isin([1, 2, 3])]                           # motorcycle, car, light goods vehicle
    day = T.groupby(["cosit", "year", "month", "day"]).VehicleCount.sum().reset_index()
    day = day[day.VehicleCount > 0]
    mon = day.groupby(["cosit", "year", "month"]).agg(mean=("VehicleCount", "mean"), days=("day", "nunique")).reset_index()
    mon = mon[mon.days >= 12]                                   # at least 12 of the 14 sampled days
    mon["month"] = pd.PeriodIndex.from_fields(year=mon.year, month=mon.month, freq="M").astype(str)
    mon["lny"] = np.log(mon["mean"])
    # drop station-months more than 50% away from the station's own median (counter faults)
    med = mon.groupby("cosit").lny.transform("median"); mon = mon[(mon.lny-med).abs() < np.log(1.5)]
    g, n = station_index(mon, sid="cosit")
    series["IE"] = to_quarter(g)
    meta.append({"country": "IE", "source": "TII counters, car+LGV+motorcycle, days 8-21", "stations": mon.cosit.nunique(),
                 "min_stations_per_month": int(n.min()), "first": str(g.index.min()), "last": str(g.index.max())})
else:
    log("Ireland: no TII files found; IE left out")

# ---------- assemble, seasonally adjust ----------
Q = pd.DataFrame(series); Q.index.name = "quarter"
Q = Q[(Q.index >= pd.Period("2015Q1")) & (Q.index <= pd.Period("2025Q4"))]
pre = Q[(Q.index.year >= 2015) & (Q.index.year <= 2019)]
qmean = pre.groupby(pre.index.quarter).mean()
SA = Q - qmean.loc[Q.index.quarter].set_index(Q.index)
long = (SA.stack().rename("y").reset_index().rename(columns={"level_1": "country"}))
long["ln_level"] = Q.stack().values
long.to_csv(BASE/"data"/"panel_quarterly.csv", index=False)
m = pd.DataFrame(meta); m["quarters_2015_2025"] = m.country.map(Q.notna().sum())
m.to_csv(BASE/"results"/"data_sources.csv", index=False)
log(m.to_string(index=False))
log("\nMissing quarters (2015Q1-2025Q4):")
for c in Q:
    miss = Q.index[Q[c].isna()]
    log(f"  {c}: {len(miss)} {[str(x) for x in miss][:12]}")
(BASE/"results"/"build_log.txt").write_text("\n".join(LOG))
