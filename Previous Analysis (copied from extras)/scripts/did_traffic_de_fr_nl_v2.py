"""
Deutschlandticket DiD for ROAD TRAFFIC, version 2: same framework as did_rail_de_fr_nl_v2.py
(extended controls, Models 1-4, before/after, event study, robustness, donor-pool permutation).
Germany treated; France + Netherlands controls. Expected sign: NEGATIVE (car -> public transport).

This script EXTENDS did_traffic_de_fr_nl.py (imported, not edited). The original specification (2)
is re-run for comparison; original outputs are untouched and everything here has a "_v2" suffix.

Two outcomes (the road analogue of rail trips vs passenger-km)
  A. Station traffic (annual, unit level) - the v1 panel: 10 German BASt counting stations vs
     5 French and 5 Dutch traffic series (ln annual traffic), 2015-2019 and 2022-2025 (COVID years
     2020-21 dropped). Unit FE + year FE; SEs clustered by unit (20 clusters) + wild-cluster
     bootstrap p-values (Webb weights). Post = 2023+.
  B. National motor-gasoline deliveries (quarterly, country level) - Eurostat nrg_cb_oilm,
     gross inland deliveries observed (GID_OBS), motor gasoline O4652, thousand tonnes, summed to
     quarters. Gasoline is mainly burnt by passenger cars, so it proxies car vehicle-km nationally.
     Same quarterly design and controls as the rail v2 model; Driscoll-Kraay SEs; donor-pool
     permutation over all European countries in nrg_cb_oilm. Road diesel (O46711; cars + trucks)
     is a robustness outcome.
     Caveats: fuel efficiency and EV uptake differ by country (NL EV share is far higher), fuel
     tourism across borders, and Germany's fuel-tax cut ("Tankrabatt", Jun-Aug 2022) coincides with
     the 9-euro ticket and shifts purchases into 2022Q2-Q3.

Controls (same definitions as rail v2; annual = mean or sum of quarters)
  employment     Eurostat lfsi_emp_q, employment rate 15-64, SA (annual mean)
  freezing_days  Open-Meteo days with daily mean < 0 °C. A: at each unit's location;
                 B: population-weighted over the 8 largest metro areas (rail v2 cache)
  ln_fuel        Eurostat HICP CP0722 fuels & lubricants (A: annual index from v1; B: quarterly)
  holidays       weekday public holidays, population-weighted national (v1 function)
  ln_gdp         Eurostat namq_10_gdp real GDP, SCA (A: log of the annual sum)
  strike_days    rail-strike days x share of service cancelled (rail_strike_events.csv);
                 expected sign POSITIVE for road traffic (people switch to cars)
  school_hol     weekday school-vacation days. A: unit-specific (German Land of each station,
                 French zone A/B/C, Dutch region noord/midden/zuid); B: national (rail v2 cache).
                 NL data start with the 2019/20 school year -> Model 3 uses NL from 2022 (A) /
                 2021Q3 (B); not imputed.

Models (as in rail v2)
  (1) Baseline   FE + DE x Post
  (2) Main       (1) + employment, freezing days, ln fuel, holidays, ln GDP
  (3) Extended   (2) + rail-strike days + school holidays       [NL post-COVID only]
  (4) Trends     (2) + country linear trends
  (2r) Model 2 on the Model-3 sample, (3a) Model 2 + strikes, v1 (2) original controls

Outputs
  regression results/did_traffic_de_fr_nl_v2_{models_stations.txt, models_gasoline.txt,
     models.csv, before_after.{csv,txt}, robustness.{csv,txt}, event_study.csv,
     pretrend_tests.txt, permutation.csv, diagnostics.txt, panel_stations.csv, panel_gasoline.csv}
  traffic plots/did_traffic_de_fr_nl_v2_{trends,event_study,permutation}.png

Usage:  python did_traffic_de_fr_nl_v2.py
"""

import argparse
import io
import json
import time
import unicodedata
import warnings
from urllib.parse import urlencode

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor

import did_rail_de_fr_nl_v2 as rv2
import did_traffic_de_fr_nl as tv1
from did_rail_de_fr_nl import COVID, FIRST, HAC_LAGS, LAST, POST_START, Q, holiday_counts, stars
from did_rail_de_fr_nl_v2 import (CONTAMINATED, CTRL, DE_POP, STRICT_EXTRA, design, eurostat,
                                  event_study, expand_events, fit, get, macro_quarterly, summary)

warnings.filterwarnings("ignore")

ROOT = rv2.ROOT
RES = ROOT / "regression results"
FIGS = ROOT / "traffic plots"
TAG = "did_traffic_de_fr_nl_v2"
YEARS = tv1.YEARS                       # 2015-2019, 2022-2025
POLICY_YEAR = 2023
B_MODELS, B_ROBUST = 9999, 1999
RNG = np.random.default_rng(4555)

C2 = ["employment", "freezing_days", "ln_fuel", "holidays", "ln_gdp"]
C3 = C2 + ["strike_days", "school_hol"]
V1 = list(tv1.CONTROLS)                 # ln_fuel, unemp, temp, precip
LABELS = {"did": "Germany x Post", "employment": "Employment rate 15-64 (%)",
          "freezing_days": "Freezing days (mean < 0 °C)", "ln_fuel": "ln fuel price (HICP)",
          "holidays": "Weekday public holidays", "ln_gdp": "ln real GDP",
          "strike_days": "Rail-strike days (weighted)", "school_hol": "School-holiday weekdays",
          "unemp": "Unemployment rate (v1)", "temp": "Mean temperature °C (v1)",
          "precip": "Precipitation 100 mm (v1)", "de2022": "DE x 2022 (9-euro + Tankrabatt)",
          "nine_euro": "DE 9-euro/Tankrabatt months"}
NAMES = {"DE": "Germany", "FR": "France", "NL": "Netherlands"}
DE_STATE = {"Echterdingen 2": "BW", "Eichkamp": "BE", "Eichstätt": "BY", "Engelsdorf": "SN",
            "Gescher": "NW", "Kopernitz": "BB", "Malchow": "BE", "München-Riem (W)": "BY",
            "Neukölln": "BE", "Werbig": "BB"}
FR_ZONE = {"Paris": "c", "Bordeaux": "a", "Rennes": "b", "Haute-Garonne rural": "c",
           "Lyon national roads": "a"}
NL_REGION = {"Amsterdam": "NL-NO", "Rotterdam": "NL-MI", "Den Haag": "NL-MI", "Utrecht": "NL-MI",
             "Eindhoven": "NL-ZU"}
FUEL_NON_DONOR = {"EU27_2020", "UK", "ME", "MD", "GE", "AL", "RS", "IS"}
WX_DAILY = ROOT / "Weather Data" / "did_units_weather_daily.csv"
SENSOTO_DIR = tv1.TD / "Germany (Sensoto API)"
DUP_KM = 1.0              # German stations closer than this to an already-kept station are duplicates
STATIONS = "original"     # "original" = the 10 web-exported stations; "all" = + Sensoto API stations
STATION_INFO = {}         # DE unit -> dict(code, folder, lat, lon, state)
DROPPED_DUPLICATES = []


# ============================================================================ German stations
def _km(a, b):
    (la1, lo1), (la2, lo2) = np.radians(a), np.radians(b)
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(h))


def german_station_folders():
    """Station folders from Traffic Data/Germany (+ the Sensoto API folder when STATIONS == 'all').
    Duplicates are dropped: the same BASt station code, or a station within DUP_KM of one already
    kept (same road section counted twice). The original 10 stations are read first, so they win."""
    dirs = [tv1.TD / "Germany"] + ([SENSOTO_DIR] if STATIONS == "all" else [])
    kept, out = {}, []
    for d in dirs:
        for f in sorted(p for p in d.iterdir() if p.is_dir()):
            if not (f / "measurements.csv").exists() or "do not use" in f.name.lower():
                continue
            dev = next(iter(json.loads((f / "devices.json").read_text()).values()))
            code, (lon, lat) = str(dev["code"]), dev["geometry"]["coordinates"]
            name = unicodedata.normalize("NFC", f.name)
            near = [k for k, v in kept.items() if _km((lat, lon), v["pos"]) < DUP_KM]
            if code in kept or near:
                DROPPED_DUPLICATES.append({"folder": str(f.relative_to(ROOT)), "code": code,
                                           "reason": "same station code" if code in kept else
                                           f"within {DUP_KM} km of {kept[near[0]]['name']} ({near[0]})"})
                continue
            kept[code] = {"pos": (lat, lon), "name": name}
            out.append({"unit": f"DE {name}", "code": code, "folder": f, "lat": lat, "lon": lon})
    return out


STATE_GEOJSON = ("https://raw.githubusercontent.com/isellsoap/deutschlandGeoJSON/main/"
                 "2_bundeslaender/3_mittel.geo.json")


def _state_lookup():
    """Point-in-polygon on German state boundaries (deutschlandGeoJSON, medium resolution)."""
    from matplotlib.path import Path as MPath
    js = json.loads(get(STATE_GEOJSON))
    shapes = []
    for ft in js["features"]:
        g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            shapes.append((ft["properties"]["id"][3:], MPath(np.asarray(poly[0]))))

    def state(lat, lon):
        hits = [st for st, path in shapes if path.contains_point((lon, lat))]
        if hits:
            return hits[0]
        # just outside a simplified border: take the state with the nearest boundary vertex
        return min(shapes, key=lambda sp: np.min(np.hypot(sp[1].vertices[:, 0] - lon,
                                                         sp[1].vertices[:, 1] - lat)))[0]
    return state


def station_states(stations):
    """Federal state of each station (for school holidays), from its coordinates. The lookup is
    checked against the hand-coded states of the original 10 stations."""
    path = CTRL / "bast_station_states.csv"
    cache = pd.read_csv(path, dtype={"code": str}).set_index("code").state.to_dict() if path.exists() else {}
    lookup = None
    for s in stations:
        if s["code"] not in cache:
            lookup = lookup or _state_lookup()
            cache[s["code"]] = lookup(s["lat"], s["lon"])
        s["state"] = cache[s["code"]]
        known = DE_STATE.get(s["unit"][3:])
        if known and known != s["state"]:
            print(f"  state lookup mismatch for {s['unit']}: polygon {s['state']} vs known {known}; using known")
            s["state"] = cache[s["code"]] = known
    pd.DataFrame({"code": list(cache), "state": list(cache.values())}).to_csv(path, index=False)
    return stations


def germany_units_all():
    """Drop-in replacement for did_traffic_de_fr_nl.germany_units() using german_station_folders():
    same weekly loader, same outage rule and same >= 40 valid weeks per year."""
    from plot_germany_stations_compare import OUTAGE_THRESHOLD, load_station
    stations = station_states(german_station_folders())
    weekly = pd.concat([load_station(s["folder"]).rename(s["unit"]) for s in stations], axis=1).sort_index()
    # Some counters report zeros instead of gaps for long outages (e.g. Hoiersdorf 2022-24); a zero
    # weekly total for a road station is an outage, not traffic.
    weekly = weekly.where(weekly > 0)
    local_median = weekly.rolling(13, center=True, min_periods=5).median()
    weekly = weekly.mask(weekly < OUTAGE_THRESHOLD * local_median)
    g = weekly.groupby(weekly.index.year)
    annual = g.mean().where(g.count() >= tv1.MIN_WEEKS)
    STATION_INFO.clear()
    STATION_INFO.update({s["unit"]: s for s in stations})
    return annual, {s["unit"]: (s["lat"], s["lon"]) for s in stations}


# ============================================================================ A. station panel
def unit_coords():
    out = {u: (s["lat"], s["lon"]) for u, s in STATION_INFO.items()}
    out.update({f"FR {k}": v for k, v in tv1.FR_UNITS.items()})
    out.update({f"NL {k}": v for k, v in tv1.NL_UNITS.items()})
    return out


def unit_freezing_days(coords):
    have = set(pd.read_csv(WX_DAILY, usecols=["unit"]).unit.map(
        lambda s: unicodedata.normalize("NFC", s))) if WX_DAILY.exists() else set()
    units = [u for u in coords if u not in have]
    if units:                                              # fetch only locations not cached yet
        q = urlencode({"latitude": ",".join(str(coords[u][0]) for u in units),
                       "longitude": ",".join(str(coords[u][1]) for u in units),
                       "start_date": "2015-01-01", "end_date": "2025-12-31",
                       "daily": "temperature_2m_mean", "timezone": "Europe/Berlin"})
        js = json.loads(get(f"https://archive-api.open-meteo.com/v1/archive?{q}"))
        js = js if isinstance(js, list) else [js]
        pd.concat([pd.DataFrame({"unit": u, "day": p["daily"]["time"],
                                 "temp_mean": p["daily"]["temperature_2m_mean"]})
                   for u, p in zip(units, js)]).to_csv(WX_DAILY, mode="a" if have else "w",
                                                      header=not have, index=False)
    w = pd.read_csv(WX_DAILY, parse_dates=["day"])
    w["unit"] = w.unit.map(lambda s: unicodedata.normalize("NFC", s))
    return (w.temp_mean < 0).groupby([w.unit, w.day.dt.year]).sum().rename("freezing_days")


def regional_school_days():
    """Daily school-holiday flags per region: DE Länder, FR zones a/b/c, NL noord/midden/zuid."""
    path = CTRL / "school_holiday_weekdays_annual_by_region.csv"
    if path.exists():
        return pd.read_csv(path).set_index(["region", "year"]).school_hol
    days = {}
    for y in range(2015, 2026):
        for h in rv2._openholidays("DE", y):
            regs = set(DE_POP) if h.get("nationwide") else {s["code"][3:5] for s in h.get("subdivisions", [])}
            for r in regs & set(DE_POP):
                days.setdefault(f"DE-{r}", set()).update(pd.date_range(h["startDate"], h["endDate"]))
        for h in rv2._openholidays("NL", y):
            regs = {"NL-NO", "NL-MI", "NL-ZU"} if h.get("nationwide") else {g["code"] for g in h.get("groups", [])}
            for r in regs:
                days.setdefault(r, set()).update(pd.date_range(h["startDate"], h["endDate"]))
    fr = pd.read_csv(io.BytesIO(get("https://raw.githubusercontent.com/AntoineAugusti/"
                                    "vacances-scolaires/master/data.csv")), parse_dates=["date"])
    for z in "abc":
        days[f"FR-{z}"] = set(fr.date[fr[f"vacances_zone_{z}"]])
    rng = pd.date_range("2015-01-01", "2025-12-31")
    rows = []
    for r, ds in days.items():
        s = pd.Series(rng.isin(list(ds)) & (rng.weekday < 5), index=rng)
        for y, v in s.groupby(rng.year).sum().items():
            rows.append({"region": r, "year": y,
                         "school_hol": np.nan if r.startswith("NL") and y < 2020 else float(v)})
    out = pd.DataFrame(rows)
    out.to_csv(path, index=False)
    return out.set_index(["region", "year"]).school_hol


def unit_region(u):
    c, name = u[:2], u[3:]
    return {"DE": lambda: f"DE-{STATION_INFO[u]['state']}", "FR": lambda: f"FR-{FR_ZONE[name]}",
            "NL": lambda: NL_REGION[name]}[c]()


def annual_macro():
    m = macro_all().reset_index()
    m["year"] = m.quarter.dt.year
    g = m.groupby(["country", "year"])
    a = pd.DataFrame({"employment": g.employment.mean(), "gdp": g.gdp.sum().where(g.gdp.count() == 4)})
    a["ln_gdp"] = np.log(a.gdp)
    a["gdp_growth"] = 100 * a.ln_gdp.groupby(level=0).diff()
    return a


def build_stations():
    tv1.germany_units = germany_units_all                # German units from german_station_folders()
    p = tv1.build()                                      # v1 annual panel incl. v1 controls
    p["unit"] = p.unit.map(lambda s: unicodedata.normalize("NFC", s))
    p = p.rename(columns={"country": "c"})
    p = p.join(annual_macro()[["employment", "ln_gdp", "gdp_growth"]], on=["c", "year"])
    p = p.join(unit_freezing_days(unit_coords()), on=["unit", "year"])
    hol = {c: holiday_counts(c) for c in ("DE", "FR", "NL")}
    p["holidays"] = [hol[c][hol[c].index.year == y].sum() for c, y in zip(p.c, p.year)]
    strikes = expand_events(CTRL / "rail_strike_events.csv", "share_disrupted").reset_index()
    strikes["year"] = strikes.quarter.dt.year
    sy = strikes.groupby(["country", "year"]).w.sum()
    p["strike_days"] = [sy.get((c, y), 0.0) for c, y in zip(p.c, p.year)]
    sh = regional_school_days()
    p["region"] = p.unit.map(unit_region)
    p["school_hol"] = [sh.get((r, y), np.nan) for r, y in zip(p.region, p.year)]
    p["de"] = p.treated.astype(float)
    p["did"] = p.de * (p.year >= POLICY_YEAR)
    p["de2022"] = p.de * (p.year == 2022)
    p["quarter"] = p.year                  # period label used by the shared rail-v2 summary()
    return p.sort_values(["unit", "year"]).reset_index(drop=True)


# --- estimation for the annual unit panel
def design_a(d, regs, trends=False):
    X = d[regs].astype(float).copy()
    X = X.join(pd.get_dummies(d.unit, prefix="u", dtype=float))
    X = X.join(pd.get_dummies(d.year, prefix="y", drop_first=True, dtype=float))
    if trends:
        for c in sorted(set(d.c) - {sorted(set(d.c) - {"DE"})[0]}):
            X[f"trend_{c}"] = (d.c == c) * (d.year - 2019)
    return X.loc[:, X.abs().sum() > 0]


def wcb_p(y, X, cl, var, B):
    """Wild-cluster bootstrap-t, null imposed, Webb 6-point weights (vectorised)."""
    Xv, G = X.values, cl.max() + 1
    j = list(X.columns).index(var)
    XtXi = np.linalg.pinv(Xv.T @ Xv)
    def tstat(yy):
        beta = XtXi @ (Xv.T @ yy)
        e = yy - Xv @ beta
        S = np.zeros((G, Xv.shape[1]))
        np.add.at(S, cl, Xv * e[:, None])
        a = S @ XtXi[:, j]
        return beta[j] / np.sqrt((a ** 2).sum() * G / (G - 1))
    t0 = tstat(y)
    r = sm.OLS(y, X.drop(columns=var)).fit()
    fr, ur = r.fittedvalues.values, r.resid.values
    webb = np.array([-np.sqrt(1.5), -1, -np.sqrt(0.5), np.sqrt(0.5), 1, np.sqrt(1.5)])
    W = RNG.choice(webb, (B, G))
    ts = np.array([tstat(fr + ur * W[b][cl]) for b in range(B)])
    return float(np.mean(np.abs(ts) >= abs(t0)))


def fit_a(d, regs, trends=False, B=B_ROBUST, var="did"):
    d = d.dropna(subset=["ln_traffic"] + regs)
    X = design_a(d, regs, trends)
    cl = pd.factorize(d.unit)[0]
    r = sm.OLS(d.ln_traffic, X).fit(cov_type="cluster", cov_kwds={"groups": cl})
    r.wcb = wcb_p(d.ln_traffic.values, X, cl, var, B) if B else np.nan
    return r, d


def summ_a(r, d):
    s = summary(r, d)
    s.update(wcb_p=r.wcb, units="/".join(str(d.loc[d.c == c, "unit"].nunique()) for c in ("DE", "FR", "NL")),
             quarters=f"{d.year.min()}-{d.year.max()}")
    return s


# ============================================================================ B. gasoline panel
FUEL_GEOS = set()


def macro_all():
    """Quarterly macro controls for DE/FR/NL, the rail donor pool and the fuel donor pool. The cache is
    re-downloaded only if a country is missing; requesting the union keeps the rail countries in it."""
    cache = CTRL / "macro_quarterly.csv"
    have = set(pd.read_csv(cache).country) if cache.exists() else set()
    return macro_quarterly(sorted(have | FUEL_GEOS | {"DE", "FR", "NL"}))


def fuel_deliveries():
    path = CTRL / "road_fuel_deliveries_monthly.csv"
    if not path.exists():
        rows = []
        for siec, name in (("O4652", "gasoline"), ("O46711", "road_diesel")):
            q = urlencode([("nrg_bal", "GID_OBS"), ("siec", siec), ("unit", "THS_T"),
                           ("format", "JSON"), ("sinceTimePeriod", "2014-01")])
            js = json.loads(get(f"{rv2.EUROSTAT}/nrg_cb_oilm?{q}"))
            geo = js["dimension"]["geo"]["category"]["index"]
            tim = js["dimension"]["time"]["category"]["index"]
            for g, gi in geo.items():
                for t, ti in tim.items():
                    v = js["value"].get(str(gi * len(tim) + ti))
                    rows.append({"country": g, "month": t, "fuel": name, "thousand_tonnes": v})
        pd.DataFrame(rows).to_csv(path, index=False)
    m = pd.read_csv(path)
    m["quarter"] = pd.PeriodIndex(m.month, freq="M").asfreq("Q")
    g = m.groupby(["fuel", "country", "quarter"]).thousand_tonnes
    q = g.sum().where(g.count() == 3).unstack(0)
    return q


def build_gasoline():
    q = fuel_deliveries()
    full = q.dropna().reset_index()
    full = full[(full.quarter >= FIRST) & (full.quarter <= LAST)]
    n = full.groupby("country").size()
    FUEL_GEOS.update(c for c in n[n == n.max()].index if c not in FUEL_NON_DONOR)
    rp = pd.read_csv(RES / "did_rail_de_fr_nl_v2_panel.csv")      # rail v2 country controls
    rp["quarter"] = pd.PeriodIndex(rp.quarter, freq="Q")
    keep = ["c", "quarter", "employment", "freezing_days", "ln_fuel", "holidays", "ln_gdp", "gdp_growth",
            "strike_days", "school_hol", "unemp", "nine_euro", "de", "did"]
    p = rp[keep].join(q, on=["c", "quarter"])
    p["road_fuel"] = p.gasoline + p.road_diesel
    p["ln_road"], p["ln_gas"], p["ln_diesel"] = np.log(p.road_fuel), np.log(p.gasoline), np.log(p.road_diesel)
    return p.sort_values(["c", "quarter"]).reset_index(drop=True)


def donor_fuel_panel():
    q = fuel_deliveries().reset_index().rename(columns={"country": "c"})
    q = q[q.c.isin(FUEL_GEOS) & (q.quarter >= FIRST) & (q.quarter <= LAST) & ~q.quarter.isin(COVID)].copy()
    m = macro_all()
    q = q.join(m, on=["c", "quarter"])
    q["ln_gdp"], q["ln_fuel"] = np.log(q.gdp), np.log(q.fuel_index)
    q["ln_road"] = np.log(q.gasoline + q.road_diesel)
    q["ln_gas"], q["ln_diesel"] = np.log(q.gasoline), np.log(q.road_diesel)
    return q


def permutation_fuel(dp):
    macro = ["employment", "ln_gdp", "ln_fuel"]
    have = dp.dropna(subset=macro + ["ln_road"]).groupby("c").size()
    pool_all = sorted(have[have == have.max()].index)
    out = []
    for pool_name, excl in (("main", set(CONTAMINATED)), ("strict", set(CONTAMINATED) | set(STRICT_EXTRA))):
        pool = [c for c in pool_all if c not in excl]
        for y in ("ln_road", "ln_gas", "ln_diesel"):
            for spec, regs in (("baseline", []), ("macro controls", macro)):
                for j in pool:
                    d = dp[dp.c.isin(pool) & ((dp.c == j) | (dp.c != "DE"))].dropna(subset=[y] + regs).copy()
                    d["did"] = (d.c == j) * (d.quarter >= POST_START)
                    X = design(d, ["did"] + regs, seasonal=True, treated=j)
                    r = sm.OLS(d[y], X).fit(cov_type="hac-groupsum",
                                            cov_kwds={"time": pd.factorize(d.quarter)[0], "maxlags": HAC_LAGS})
                    out.append({"pool": pool_name, "outcome": y, "spec": spec, "treated": j,
                                "coef": r.params["did"], "z": r.params["did"] / r.bse["did"]})
    return pd.DataFrame(out), pool_all


def perm_summary(P):
    rows = []
    for (pool, y, spec), g in P.groupby(["pool", "outcome", "spec"], sort=False):
        de = g[g.treated == "DE"].iloc[0]
        n = len(g)
        rows.append({"pool": pool, "outcome": y, "spec": spec, "countries": n, "DE_coef": de.coef,
                     "DE_pct": 100 * np.expm1(de.coef), "DE_rank_low_to_high": f"{int((g.coef < de.coef).sum()) + 1}/{n}",
                     "perm_p_two_sided_coef": (np.abs(g.coef) >= abs(de.coef)).mean(),
                     "perm_p_two_sided_z": (np.abs(g.z) >= abs(de.z)).mean(),
                     "perm_p_one_sided_negative": (g.coef <= de.coef).mean(), "min_attainable_p": 1 / n})
    return pd.DataFrame(rows)


# ============================================================================ tables
def table(res, title, extra_rows, notes):
    w = 22
    names = list(res)
    out = title + [""] + [f"{'':32s}" + "".join(f"{n:>{w}s}" for n in names)]
    for v, lab in LABELS.items():
        if not any(v in r.params for r, _ in res.values()):
            continue
        out.append(f"{lab:32s}" + "".join((f"{r.params[v]:.4f}{stars(r.pvalues[v]):3s}".rjust(w)
                                           if v in r.params else " " * w) for r, _ in res.values()))
        out.append(f"{'':32s}" + "".join((f"({r.bse[v]:.4f})   ".rjust(w) if v in r.params else " " * w)
                                         for r, _ in res.values()))
    out.append("")
    for lab, f in extra_rows:
        out.append(f"{lab:32s}" + "".join(f"{f(*res[n]):>{w}s}" for n in names))
    return "\n".join(out + [""] + notes)


def common_rows(se_name):
    S = lambda r, d: summary(r, d)
    return [("DiD: z statistic", lambda r, d: f"{S(r, d)['z']:.2f}"),
            (f"DiD: p-value ({se_name})", lambda r, d: f"{S(r, d)['p']:.3f}"),
            ("DiD: 95% CI", lambda r, d: f"[{S(r, d)['ci_lo']:.3f}, {S(r, d)['ci_hi']:.3f}]"),
            ("% effect 100(e^b - 1)", lambda r, d: f"{S(r, d)['pct']:+.1f}%"),
            ("  95% CI (%)", lambda r, d: f"[{S(r, d)['pct_lo']:+.1f}, {S(r, d)['pct_hi']:+.1f}]"),
            ("Significance", lambda r, d: S(r, d)["sig"])]


def models_stations(p):
    m3 = p[~((p.c == "NL") & (p.year < 2022))]
    specs = {"(1) Baseline": (p, ["did"], False), "(2) Main controls": (p, ["did"] + C2, False),
             "(3) Extended": (m3, ["did"] + C3, False), "(4) Country trends": (p, ["did"] + C2, True),
             "(2r) M2 on M3 sample": (m3, ["did"] + C2, False),
             "(3a) M2 + strikes": (p, ["did"] + C2 + ["strike_days"], False),
             "v1 (2) original": (p, ["did"] + V1, False)}
    res = {n: fit_a(d, regs, tr, B=B_MODELS) for n, (d, regs, tr) in specs.items()}
    rows = common_rows("clustered by unit") + [
        ("Wild-cluster bootstrap p", lambda r, d: f"{r.wcb:.3f}"),
        ("Country trends", lambda r, d: "Yes" if any(c.startswith("trend") for c in r.params.index) else "No"),
        ("Units DE/FR/NL", lambda r, d: "/".join(str(d.loc[d.c == c, "unit"].nunique()) for c in ("DE", "FR", "NL"))),
        ("Observations", lambda r, d: str(int(r.nobs))), ("R²", lambda r, d: f"{r.rsquared:.3f}")]
    txt = table(res, ["Dependent variable: ln(annual road traffic) at counting stations / city series.",
                      f"Treated: {p.loc[p.c == 'DE', 'unit'].nunique()} German BASt stations. Controls: 5 French + 5 Dutch series. Years 2015-2019, "
                      "2022-2025 (COVID years dropped). Post = 2023+.",
                      f"Unit FE + year FE. SEs clustered by unit ({p.unit.nunique()} clusters) in parentheses; *** p<.01 ** p<.05 "
                      f"* p<.1. Wild-cluster bootstrap: {B_MODELS} draws, Webb weights, null imposed."],
                rows, ["Notes: (3) uses NL from 2022 (Dutch school-holiday data start 2020). (2r) = Model 2 on "
                       "that sample. v1 (2) = original spec: ln fuel, unemployment, temperature, precipitation.",
                       f"Clustering by unit treats {p.unit.nunique()} series as independent, but the policy varies only between 3 "
                       "countries: these p-values are optimistic (see the gasoline donor-pool permutation)."])
    S = pd.DataFrame([{**summ_a(r, d), "model": n, "outcome": "ln station traffic"} for n, (r, d) in res.items()])
    return txt, S


def models_gasoline(g, y="ln_road", yname="ln(road-fuel deliveries: gasoline + road diesel)"):
    m3 = g[~((g.c == "NL") & (g.quarter < Q("2021Q3")))]
    specs = {"(1) Baseline": (g, ["did"], False), "(2) Main controls": (g, ["did"] + C2, False),
             "(3) Extended": (m3, ["did"] + C3, False), "(4) Country trends": (g, ["did"] + C2, True),
             "(2r) M2 on M3 sample": (m3, ["did"] + C2, False),
             "(3a) M2 + strikes": (g, ["did"] + C2 + ["strike_days"], False),
             "(2t) M2 + Tankrabatt/9-euro": (g, ["did"] + C2 + ["nine_euro"], False)}
    res = {n: fit(d, regs, y, trends=tr) for n, (d, regs, tr) in specs.items()}
    rows = common_rows("Driscoll-Kraay") + [
        ("Country trends", lambda r, d: "Yes" if any(c.startswith("trend") for c in r.params.index) else "No"),
        ("Countries", lambda r, d: "/".join(sorted(d.c.unique()))),
        ("Observations", lambda r, d: str(int(r.nobs))), ("R²", lambda r, d: f"{r.rsquared:.3f}")]
    txt = table(res, [f"Dependent variable: {yname}, quarterly. Treated: Germany. Controls: France + Netherlands.",
                      f"{FIRST}-{LAST}, excluding 2020Q1-2021Q2. Post = 2023Q2+. Country FE + quarter FE. "
                      f"Driscoll-Kraay SEs ({HAC_LAGS} lags). *** p<.01 ** p<.05 * p<.1"],
                rows, ["Notes: (3) uses NL from 2021Q3 (school-holiday data). (2t) adds the Jun-Aug 2022 German "
                       "fuel-tax cut / 9-euro months, which sit in the pre-period."])
    S = pd.DataFrame([{**summary(r, d), "model": n, "outcome": yname} for n, (r, d) in res.items()])
    return txt, S


# ============================================================================ before / after
def before_after(p, g):
    rows = []
    d = p.copy()
    d["idx"] = 100 * d.traffic / d.groupby("unit").traffic.transform(lambda s: s[d.loc[s.index, "year"] == 2019].mean())
    cy = d.groupby(["c", "year"]).idx.mean()
    for c in ("DE", "FR", "NL"):
        s = cy[c]
        for lab, pre, post in (("Stations: pre 2015-19 & 2022 vs post 2023-25", [2015, 2016, 2017, 2018, 2019, 2022], [2023, 2024, 2025]),
                               ("Stations: same, post excl. 2023 (2024-25)", [2015, 2016, 2017, 2018, 2019, 2022], [2024, 2025]),
                               ("Stations: 2022 vs 2024", [2022], [2024]), ("Stations: 2019 vs 2024", [2019], [2024])):
            a, b = s.reindex(pre).mean(), s.reindex(post).mean()
            rows.append({"definition": lab, "country": NAMES[c], "measure": "traffic index (2019 = 100, mean of units)",
                         "pre_mean": a, "post_mean": b, "abs_change": b - a, "pct_change": 100 * (b / a - 1)})
    pre = g[(g.quarter < POST_START) & ~g.quarter.isin(COVID)]
    for ps, lab in ((POST_START, "Fuel: quarterly mean, post = 2023Q2-2025Q4"),
                    (Q("2023Q3"), "Fuel: quarterly mean, post = 2023Q3-2025Q4")):
        post = g[g.quarter >= ps]
        for c in ("DE", "FR", "NL"):
            for v, unit in (("road_fuel", "road fuel (gasoline + diesel), kt"), ("gasoline", "motor gasoline, kt"),
                            ("road_diesel", "road diesel, kt")):
                a, b = pre.loc[pre.c == c, v].mean(), post.loc[post.c == c, v].mean()
                rows.append({"definition": lab, "country": NAMES[c], "measure": unit, "pre_mean": a,
                             "post_mean": b, "abs_change": b - a, "pct_change": 100 * (b / a - 1)})
    for c in ("DE", "FR", "NL"):
        s = g[g.c == c].set_index("quarter").road_fuel
        for y0 in (2019, 2022):
            a, b = s[s.index.year == y0].sum(), s[s.index.year == 2024].sum()
            rows.append({"definition": f"Road fuel: {y0} vs 2024 (annual totals)", "country": NAMES[c],
                         "measure": "road fuel (gasoline + diesel), kt per year", "pre_mean": a, "post_mean": b,
                         "abs_change": b - a, "pct_change": 100 * (b / a - 1)})
    t = pd.DataFrame(rows)
    lines = ["Road traffic before and after the Deutschlandticket (descriptive, no controls; NOT causal).",
             "Station rows: each unit indexed to its own 2019 level, then averaged by country (COVID years excluded).",
             "Gasoline rows: national motor-gasoline gross inland deliveries (Eurostat nrg_cb_oilm), thousand tonnes.", ""]
    for (dfn, meas), h in t.groupby(["definition", "measure"], sort=False):
        lines.append(f"{dfn} — {meas}")
        lines.append(h[["country", "pre_mean", "post_mean", "abs_change", "pct_change"]]
                     .to_string(index=False, float_format=lambda x: f"{x:,.1f}"))
        h = h.set_index("country")
        lg = np.log(h.post_mean / h.pre_mean)
        lines.append(f"  Raw log-difference DE minus mean(FR, NL): "
                     f"{100 * np.expm1(lg['Germany'] - lg[['France', 'Netherlands']].mean()):+.1f}%   "
                     f"DE minus FR: {100 * np.expm1(lg['Germany'] - lg['France']):+.1f}%\n")
    return t, "\n".join(lines)


# ============================================================================ event studies
def event_study_a(p, regs, sample=None):
    d = (sample if sample is not None else p).dropna(subset=["ln_traffic"] + regs).copy()
    ev = []
    for y in YEARS:
        if y != 2019:
            d[f"ev_{y}"] = d.de * (d.year == y)
            ev.append(f"ev_{y}")
    X = design_a(d, ev + regs)
    cl = pd.factorize(d.unit)[0]
    r = sm.OLS(d.ln_traffic, X).fit(cov_type="cluster", cov_kwds={"groups": cl})
    cols = list(X.columns)
    sel = lambda vs: np.eye(len(cols))[[cols.index(v) for v in vs]]
    lead = [f"ev_{y}" for y in (2015, 2016, 2017, 2018)]
    post = [f"ev_{y}" for y in (2023, 2024, 2025)]
    t = r.wald_test(sel(lead), use_f=False, scalar=True)
    avg = r.t_test(sel(post).mean(axis=0))
    rel = r.t_test(sel(post).mean(axis=0) - sel(["ev_2022"])[0])
    es = pd.DataFrame({"period": [v[3:] for v in ev], "coef": r.params[ev].values, "se": r.bse[ev].values,
                       "p": r.pvalues[ev].values})
    return es, {"lead_chi2": float(t.statistic), "lead_df": 4, "lead_p": float(t.pvalue),
                "gap_2022": r.params["ev_2022"], "gap_2022_p": r.pvalues["ev_2022"],
                "avg_post": avg.effect.item(), "avg_post_p": avg.pvalue.item(),
                "post_minus_2022": rel.effect.item(), "post_minus_2022_p": rel.pvalue.item(), "N": int(r.nobs)}


# ============================================================================ robustness
def robustness(p, g):
    rows = []
    # ---- A. stations
    part = p.copy()
    part["did"] = part.de * np.where(part.year == 2023, 8 / 12, (part.year >= 2023).astype(float))
    m3 = p[~((p.c == "NL") & (p.year < 2022))]
    pre19 = p[p.year <= 2019]
    berlin = {"DE Eichkamp", "DE Malchow", "DE Neukölln"}
    R = [("Model 2 (reference)", "main", p, ["did"] + C2, False),
         ("Control = France only", "control group", p[p.c != "NL"], ["did"] + C2, False),
         ("Control = Netherlands only", "control group", p[p.c != "FR"], ["did"] + C2, False),
         ("Drop 2023 (partial year)", "timing", p[p.year != 2023], ["did"] + C2, False),
         ("2023 coded as 8/12 treated", "timing", part, ["did"] + C2, False),
         ("Sample ends 2024", "timing", p[p.year <= 2024], ["did"] + C2, False),
         ("+ country linear trends (Model 4)", "trends", p, ["did"] + C2, True),
         ("+ country trends, France only", "trends", p[p.c != "NL"], ["did"] + C2, True),
         ("Drop 2022 (post-COVID recovery / 9-euro year)", "COVID / 2022", p[p.year != 2022], ["did"] + C2, False),
         ("+ DE x 2022 dummy (9-euro + Tankrabatt)", "COVID / 2022", p, ["did"] + C2 + ["de2022"], False),
         ("Unemployment instead of employment", "macro controls", p,
          ["did", "unemp", "freezing_days", "ln_fuel", "holidays", "ln_gdp"], False),
         ("GDP growth instead of ln GDP", "macro controls", p,
          ["did", "employment", "freezing_days", "ln_fuel", "holidays", "gdp_growth"], False),
         ("Drop employment and GDP", "macro controls", p, ["did", "freezing_days", "ln_fuel", "holidays"], False),
         ("+ v1 weather (temperature, precipitation)", "weather", p, ["did"] + C2 + ["temp", "precip"], False),
         ("+ rail-strike days (full sample)", "disruptions", p, ["did"] + C2 + ["strike_days"], False),
         ("+ strikes + school holidays (Model 3)", "disruptions", m3, ["did"] + C3, False),
         ("Drop Berlin stations (Eichkamp, Malchow, Neukölln)", "units", p[~p.unit.isin(berlin)], ["did"] + C2, False),
         ("Berlin stations only as treated", "units", p[(p.c != "DE") | p.unit.isin(berlin)], ["did"] + C2, False),
         ("Drop DE Neukölln (v1 spec 7)", "units", p[p.unit != "DE Neukölln"], ["did"] + C2, False)]
    if STATIONS == "all":
        new = {u for u, s in STATION_INFO.items() if "Sensoto API" in str(s["folder"])}
        R += [("Original 10 German stations only", "station set", p[~p.unit.isin(new)], ["did"] + C2, False),
              (f"New {len(new)} Sensoto API stations only", "station set", p[(p.c != "DE") | p.unit.isin(new)],
               ["did"] + C2, False),
              ("Drop Schneizlreuth-Baumgarten (+60% level break)", "station set",
               p[p.unit != "DE Schneizlreuth-Baumgarten"], ["did"] + C2, False),
              ("New stations only, Model 1 (no controls)", "station set", p[(p.c != "DE") | p.unit.isin(new)],
               ["did"], False),
              ("New stations only, control = France only", "station set",
               p[((p.c != "DE") | p.unit.isin(new)) & (p.c != "NL")], ["did"] + C2, False)]
    for lab, grp, d, regs, tr in R:
        r, dd = fit_a(d, regs, tr)
        rows.append({"outcome": "station traffic", "group": grp, "check": lab, **summ_a(r, dd)})
    for fake in (2017, 2018):
        d = pre19.copy()
        d["did"] = d.de * (d.year >= fake)
        r, dd = fit_a(d, ["did"] + C2)
        rows.append({"outcome": "station traffic", "group": "placebo date",
                     "check": f"Placebo: fake policy {fake} (2015-2019 data)", **summ_a(r, dd)})
    # ---- B. gasoline / diesel
    gl = g[~((g.c == "NL") & (g.quarter < Q("2021Q3")))]
    part = g.copy()
    part["did"] = part.de * np.where(part.quarter == POST_START, 2 / 3, (part.quarter >= POST_START).astype(float))
    RB = [("Model 2 (reference)", "main", g, ["did"] + C2, {}),
          ("Control = France only", "control group", g[g.c != "NL"], ["did"] + C2, {}),
          ("Control = Netherlands only", "control group", g[g.c != "FR"], ["did"] + C2, {}),
          ("Exclude 2023Q2", "timing", g[g.quarter != Q("2023Q2")], ["did"] + C2, {}),
          ("2023Q2 coded as 2/3 treated", "timing", part, ["did"] + C2, {}),
          ("+ country trends (Model 4)", "trends", g, ["did"] + C2, {"trends": True}),
          ("+ Tankrabatt/9-euro months", "2022 policies", g, ["did"] + C2 + ["nine_euro"], {}),
          ("Drop 2022Q2-2022Q4 (Tankrabatt + refill)", "2022 policies",
           g[~g.quarter.isin(pd.period_range("2022Q2", "2022Q4", freq="Q"))], ["did"] + C2, {}),
          ("+ country x quarter-of-year FE + Tankrabatt", "seasonality", g, ["did"] + C2 + ["nine_euro"], {"seasonal": True}),
          ("Drop employment and GDP", "macro controls", g, ["did", "freezing_days", "ln_fuel", "holidays"], {}),
          ("Unemployment instead of employment", "macro controls", g,
           ["did", "unemp", "freezing_days", "ln_fuel", "holidays", "ln_gdp"], {}),
          ("+ rail-strike days", "disruptions", g, ["did"] + C2 + ["strike_days"], {}),
          ("+ strikes + school holidays (Model 3)", "disruptions", gl, ["did"] + C3, {}),
          ("Include COVID quarters", "COVID", g, ["did"] + C2, {"covid": True})]
    for y, yname in (("ln_road", "road fuel (gasoline + diesel)"), ("ln_gas", "motor gasoline"), ("ln_diesel", "road diesel")):
        for lab, grp, d, regs, kw in RB:
            r, dd = fit(d, regs, y, **kw)
            rows.append({"outcome": yname, "group": grp, "check": lab, **summary(r, dd)})
        for fake in ("2017Q2", "2018Q2"):
            d = g[g.quarter <= Q("2019Q4")].copy()
            d["did"] = d.de * (d.quarter >= Q(fake))
            r, dd = fit(d, ["did"] + C2, y)
            rows.append({"outcome": yname, "group": "placebo date",
                         "check": f"Placebo: fake policy {fake} (2015-2019)", **summary(r, dd)})
    return pd.DataFrame(rows)


# ============================================================================ plots
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e1e0d9"
COL = {"DE": "#2a78d6", "FR": "#eb6834", "NL": "#1baf7a"}


def _style(ax, annual):
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, lw=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9)
    if annual:
        ax.axvspan(2019.5, 2021.5, color=GRID, alpha=0.6, lw=0)
        ax.axvline(2023 + 4 / 12 - 0.5, color=INK, lw=1.1, ls="--")
    else:
        ax.axvspan(pd.Timestamp("2020-01-01"), pd.Timestamp("2021-06-30"), color=GRID, alpha=0.6, lw=0)
        ax.axvspan(pd.Timestamp("2022-06-01"), pd.Timestamp("2022-08-31"), color="#d9e6f5", alpha=0.9, lw=0)
        ax.axvline(pd.Timestamp("2023-05-01"), color=INK, lw=1.1, ls="--")


def _labels(ax, annual):
    top = ax.get_ylim()[1]
    if annual:
        ax.text(2020.5, top, "COVID\n(excluded)", ha="center", va="top", fontsize=8, color=INK2)
        ax.text(2023 + 4 / 12 - 0.45, top, "Deutschlandticket", ha="left", va="top", fontsize=8, color=INK)
    else:
        ax.text(pd.Timestamp("2020-10-01"), top, "COVID\n(excluded)", ha="center", va="top", fontsize=8, color=INK2)
        ax.text(pd.Timestamp("2022-05-20"), top, "9-euro +\nTankrabatt", ha="right", va="top", fontsize=8, color=INK2)
        ax.text(pd.Timestamp("2023-05-20"), top, "Deutschlandticket", ha="left", va="top", fontsize=8, color=INK)


def plot_trends(p, g):
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 9.5), facecolor=SURFACE)
    _style(a, True)
    d = p.copy()
    d["idx"] = 100 * d.traffic / d.groupby("unit").traffic.transform(lambda s: s[d.loc[s.index, "year"] == 2019].mean())
    m = d.groupby(["c", "year"]).idx.mean().unstack(0).reindex(range(2015, 2026))
    lab = {"DE": f"Germany ({p.loc[p.c == 'DE', 'unit'].nunique()} BASt stations)", "FR": "France (5 series)", "NL": "Netherlands (5 city ring roads)"}
    for c in ("DE", "FR", "NL"):
        a.plot(m.index, m[c], color=COL[c], lw=2.3, marker="o", ms=5, mec=SURFACE, label=lab[c])
    a.axhline(100, color=INK2, lw=0.8)
    a.set_xticks(range(2015, 2026))
    a.set_ylabel("Traffic, 2019 = 100\n(mean of units)", color=INK2)
    a.set_title("A. Annual road traffic at counting stations", loc="left", fontsize=12, color=INK)
    a.legend(frameon=False, fontsize=9, loc="lower left")
    _labels(a, True)
    _style(b, False)
    for c in ("DE", "FR", "NL"):
        s = g[g.c == c].set_index("quarter").road_fuel
        s = s / s[s.index.year == 2019].mean() * 100
        x = s.index.to_timestamp(how="start") + pd.Timedelta(days=45)
        b.plot(x, s, color=COL[c], lw=0.9, alpha=0.35)
        ma = s.rolling(4).mean()
        ma[(ma.index >= Q("2020Q1")) & (ma.index <= Q("2021Q2"))] = np.nan
        b.plot(x, ma, color=COL[c], lw=2.4, label=f"{NAMES[c]} (4-quarter average)")
    b.axhline(100, color=INK2, lw=0.8)
    b.set_ylabel("Road-fuel deliveries\n2019 average = 100", color=INK2)
    b.set_title("B. National road-fuel deliveries (gasoline + road diesel), quarterly", loc="left", fontsize=12, color=INK)
    b.legend(frameon=False, fontsize=9, loc="lower left")
    _labels(b, False)
    fig.text(0.01, 0.005, "Sources: BASt; Paris, Bordeaux, Rennes, Haute-Garonne, DIR Centre-Est open data; Rijkswaterstaat "
             "INWEVA; Eurostat nrg_cb_oilm (gross inland deliveries). Thin lines in B: quarterly values.",
             fontsize=7.8, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(FIGS / f"{TAG}_trends.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)


def plot_event(esA, tA, esB, tB):
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 9.5), facecolor=SURFACE)
    _style(a, True)
    a.axhline(0, color=INK2, lw=1)
    for name, color, dx in (("Model 1: no controls", "#9aa5b1", -0.1), ("Model 2: main controls", COL["DE"], 0.1)):
        es = esA[name]
        x = es.period.astype(int) + dx
        a.errorbar(x, es.coef, yerr=1.96 * es.se, fmt="o", color=color, ecolor=color, ms=5, elinewidth=1.4,
                   capsize=0, label=name)
    a.plot([2019], [0], "s", color=INK, ms=5, label="2019 = reference")
    a.set_xticks(range(2015, 2026))
    t, t0 = tA["Model 2: main controls"], tA["Model 1: no controls"]
    a.text(0.01, 0.03, f"2015–18 leads jointly 0: Model 2 χ²(4) p = {t['lead_p']:.3f}; Model 1 p = {t0['lead_p']:.3f} "
           "(SEs clustered by unit)", transform=a.transAxes, fontsize=8, color=INK2)
    a.set_ylabel("Germany − controls, log points\n(95% CI)", color=INK2)
    a.set_title("A. Station traffic, annual (Germany × year)", loc="left", fontsize=12, color=INK)
    a.legend(frameon=False, fontsize=9, loc="upper left", ncol=3, bbox_to_anchor=(0, 0.9))
    _labels(a, True)
    _style(b, False)
    b.axhline(0, color=INK2, lw=1)
    for name, color, dx in (("Model 1: no controls", "#9aa5b1", -22), ("Model 2: main controls", COL["DE"], 22)):
        es = esB[name]
        x = pd.to_datetime([pd.Timestamp(f"{s}-07-01") if len(s) == 4 else
                            pd.Period(s, freq="Q").to_timestamp(how="start") + pd.Timedelta(days=45)
                            for s in es.period]) + pd.Timedelta(days=dx)
        b.errorbar(x, es.coef, yerr=1.96 * es.se, fmt="o", color=color, ecolor=color, ms=4.5, elinewidth=1.3,
                   capsize=0, label=name)
    b.plot([pd.Timestamp("2019-07-01")], [0], "s", color=INK, ms=5)
    t, t0 = tB["Model 2: main controls"], tB["Model 1: no controls"]
    b.text(0.01, 0.03, f"Model 2: 2015–18 leads p = {t['lead_p']:.3f}; average 2021Q3–23Q1 gap {t['avg_recov']:+.3f} "
           f"(p = {t['recov_p']:.3f}).  Model 1: p = {t0['lead_p']:.3f}; gap {t0['avg_recov']:+.3f} (Driscoll–Kraay)",
           transform=b.transAxes, fontsize=8, color=INK2)
    b.set_ylabel("Germany − controls, log points\n(95% CI)", color=INK2)
    b.set_title("B. Road-fuel deliveries, quarterly (annual leads 2015–18)", loc="left", fontsize=12, color=INK)
    _labels(b, False)
    fig.text(0.01, 0.005, "Germany vs France + Netherlands. A: unit and year FE. B: country and quarter FE. "
             "A negative post-2023 coefficient would mean less car traffic in Germany.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(FIGS / f"{TAG}_event_study.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)


def plot_perm(P):
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.5), facecolor=SURFACE)
    for ax, (y, title) in zip(axes, (("ln_road", "A. Road fuel (gasoline + road diesel)"), ("ln_gas", "B. Motor gasoline only"))):
        ax.set_facecolor(SURFACE)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=8.5)
        h = P[(P.pool == "main") & (P.spec == "baseline") & (P.outcome == y)].sort_values("coef")
        ax.barh(h.treated, 100 * np.expm1(h.coef), color=[COL["DE"] if c == "DE" else "#c9c7bf" for c in h.treated])
        ax.axvline(0, color=INK2, lw=0.8)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_title(title, loc="left", fontsize=12, color=INK)
        ax.set_xlabel("Placebo 'effect' of treating each country from 2023Q2 (%)", color=INK2)
    fig.text(0.01, 0.01, "Each bar: DiD estimate with that country labelled treated and all other donor countries (Germany "
             "excluded) as controls; country & quarter FE and country seasonality.\nES and LU excluded (free rail "
             "passes / fare-free transit and fuel tourism). Source: Eurostat nrg_cb_oilm.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(FIGS / f"{TAG}_permutation.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)


# ============================================================================ main
def main():
    FIGS.mkdir(exist_ok=True)
    g = build_gasoline()                         # sets FUEL_GEOS (needed by the macro cache)
    p = build_stations()
    p.to_csv(RES / f"{TAG}_panel_stations.csv", index=False)
    used = p[p.c == "DE"].groupby("unit").year.agg(["min", "max", "count"])
    st = pd.DataFrame([{k: v for k, v in s.items() if k != "folder"} | {"folder": str(s["folder"].relative_to(ROOT))}
                       for s in STATION_INFO.values()]).set_index("unit").join(used)
    st.to_csv(RES / f"{TAG}_german_stations.csv")
    pd.DataFrame(DROPPED_DUPLICATES, columns=["folder", "code", "reason"]).to_csv(
        RES / f"{TAG}_dropped_duplicates.csv", index=False)
    print(f"German stations used: {len(st)}; duplicates dropped: {len(DROPPED_DUPLICATES)}")
    print(st.to_string())
    g.assign(quarter=g.quarter.astype(str)).to_csv(RES / f"{TAG}_panel_gasoline.csv", index=False)

    # ---- diagnostics
    diag = ["DATA DIAGNOSTICS", "", "A. Station panel: missing values by country"]
    use = ["ln_traffic"] + C3 + V1
    diag += [p.groupby("c")[use].apply(lambda d: d.isna().sum()).T.to_string(),
             "Observations per country-year:", p.groupby(["c", "year"]).size().unstack(0).to_string(), ""]
    vif = lambda d, regs, fe: pd.Series({v: variance_inflation_factor(sm.add_constant(pd.DataFrame(
        {k: sm.OLS(d[k].astype(float), fe).fit().resid for k in regs})).values, i + 1) for i, v in enumerate(regs)})
    dA = p.dropna(subset=C2)
    diag += ["VIF of controls after unit and year FE (station panel):",
             vif(dA, C2 + ["strike_days"], design_a(dA, [])).round(2).to_string(), ""]
    gs = g[~g.quarter.isin(COVID)]
    diag += ["B. Gasoline panel: missing values by country (estimation quarters)",
             gs.groupby("c")[["ln_gas", "ln_diesel"] + C3].apply(lambda d: d.isna().sum()).T.to_string(), ""]
    dB = gs.dropna(subset=C2)
    diag += ["VIF of controls after country and quarter FE (gasoline panel):",
             vif(dB, C2 + ["strike_days"], design(dB, [])).round(2).to_string()]
    feB = design(dB, [])
    W = pd.DataFrame({k: sm.OLS(dB[k].astype(float), feB).fit().resid for k in C2 + ["did"]})
    diag += ["Correlation of within-variation with Germany x Post (gasoline panel):",
             W.corr()["did"].drop("did").round(2).to_string()]
    (RES / f"{TAG}_diagnostics.txt").write_text("\n".join(diag))

    # ---- models
    tA, SA = models_stations(p)
    tB, SB = models_gasoline(g)
    tG, SG = models_gasoline(g, "ln_gas", "ln(motor-gasoline deliveries) [fleet-mix caveat]")
    tD, SD = models_gasoline(g, "ln_diesel", "ln(road-diesel deliveries) [fleet-mix caveat]")
    (RES / f"{TAG}_models_stations.txt").write_text(tA)
    (RES / f"{TAG}_models_road_fuel.txt").write_text(tB + "\n\n\nSUPPLEMENTARY: single fuels. France's fleet "
        "shifted from diesel to petrol after 2015 (gasoline +31% 2019-24, diesel down), so single-fuel DiDs mostly "
        "measure fleet composition, not driving.\n\n" + tG + "\n\n\n" + tD)
    pd.concat([SA, SB, SG, SD]).to_csv(RES / f"{TAG}_models.csv", index=False)
    print(tA, "\n\n", tB, "\n\n", tG, "\n\n", tD, "\n")

    # ---- before / after
    ba, ba_txt = before_after(p, g)
    ba.to_csv(RES / f"{TAG}_before_after.csv", index=False)
    (RES / f"{TAG}_before_after.txt").write_text(ba_txt)
    print(ba_txt)

    # ---- event studies
    esA, tstA, esB, tstB, rows, pt = {}, {}, {}, {}, [], []
    specsA = {"Model 1: no controls": dict(regs=[]), "v1 controls (original spec 2)": dict(regs=V1),
              "Model 2: main controls": dict(regs=C2), "Model 2 + strike days": dict(regs=C2 + ["strike_days"]),
              "Model 2 without employment & GDP": dict(regs=["freezing_days", "ln_fuel", "holidays"]),
              "Model 1, France only": dict(regs=[], sample=p[p.c != "NL"])}
    # (Model 2 with France only is not identified: with 2 countries, country-year controls are collinear
    #  with year FE + Germany x year dummies.)
    for name, s in specsA.items():
        es, t = event_study_a(p, s["regs"], s.get("sample"))
        esA[name], tstA[name] = es, t
        rows.append(es.assign(outcome="ln station traffic", spec=name))
        pt.append({"outcome": "ln station traffic", "spec": name, **t})
    specsB = {"Model 1: no controls": dict(regs=[]), "Model 2: main controls": dict(regs=C2),
              "Model 2 + strike days": dict(regs=C2 + ["strike_days"]),
              "Model 2 + country seasonality": dict(regs=C2, seasonal=True),
              "Model 2 without employment & GDP": dict(regs=["freezing_days", "ln_fuel", "holidays"]),
              "Model 2, France only": dict(regs=C2, sample=g[g.c != "NL"])}
    for y in ("ln_road", "ln_gas", "ln_diesel"):
        for name, s in specsB.items():
            es, t = event_study(g, y, s["regs"], s.get("sample"), s.get("seasonal", False))
            if y == "ln_road":
                esB[name], tstB[name] = es, t
            rows.append(es.assign(outcome=y, spec=name))
            pt.append({"outcome": y, "spec": name, **t})
    pd.concat(rows).to_csv(RES / f"{TAG}_event_study.csv", index=False)
    PT = pd.DataFrame(pt)
    pt_txt = ["PRE-TREND TESTS (event studies; 2019 = reference)",
              "Station traffic (annual): lead_p = clustered Wald chi2(4) that DE x 2015..2018 = 0; gap_2022 = DE x 2022;",
              "  post_minus_2022 = average 2023-25 coefficient minus 2022 (effect relative to the last pre year).",
              "Road fuel / gasoline / diesel (quarterly): lead_p = Driscoll-Kraay Wald chi2(4) on annual leads (lead_p_HC1 with HC1 SEs);",
              "  avg_recov = average 2021Q3-2023Q1 gap excl. 2022Q2-Q3 (recov_p tests it = 0);",
              "  post_minus_recov = post average minus that recovery-period average.", ""]
    for o, h in PT.groupby("outcome", sort=False):
        pt_txt += [f"Outcome: {o}", h.dropna(axis=1, how="all").drop(columns="outcome").round(4).to_string(index=False), ""]
    (RES / f"{TAG}_pretrend_tests.txt").write_text("\n".join(pt_txt))
    print("\n".join(pt_txt))

    # ---- robustness + donor pool
    rb = robustness(p, g)
    dp = donor_fuel_panel()
    P, pool = permutation_fuel(dp)
    P.to_csv(RES / f"{TAG}_permutation.csv", index=False)
    PS = perm_summary(P)
    extra = []
    for pool_name, excl in (("main", set(CONTAMINATED)), ("strict", set(CONTAMINATED) | set(STRICT_EXTRA))):
        d = dp[dp.c.isin([c for c in pool if c not in excl])].copy()
        d["de"] = (d.c == "DE").astype(float)
        d["did"] = d.de * (d.quarter >= POST_START)
        for y, yname in (("ln_road", "road fuel (gasoline + diesel)"), ("ln_gas", "motor gasoline"),
                         ("ln_diesel", "road diesel")):
            for spec, regs in (("baseline", []), ("macro controls", ["employment", "ln_gdp", "ln_fuel"])):
                r, dd = fit(d, ["did"] + regs, y, seasonal=True)
                extra.append({"outcome": yname, "group": "donor pool",
                              "check": f"DE vs {pool_name} donor pool ({dd.c.nunique() - 1} countries), {spec} + seasonality",
                              **summary(r, dd)})
    rb = pd.concat([rb, pd.DataFrame(extra)])
    rb.to_csv(RES / f"{TAG}_robustness.csv", index=False)
    rb_txt = ["ROBUSTNESS CHECKS (coefficient on Germany x Post; negative = less road traffic in Germany)",
              "Station traffic: SEs clustered by unit, p = cluster-robust p, wcb_p = wild-cluster bootstrap "
              f"({B_ROBUST} draws). Gasoline/diesel: Driscoll-Kraay SEs.", ""]
    for o, h in rb.groupby("outcome", sort=False):
        cols = ["group", "check", "coef", "se", "p"] + (["wcb_p"] if o == "station traffic" else []) + \
               ["pct", "pct_lo", "pct_hi", "N", "sig"]
        rb_txt += [f"Outcome: {o}", h[cols].to_string(index=False, float_format=lambda x: f"{x:.3f}"), ""]
    rb_txt += ["PERMUTATION (placebo-in-space) INFERENCE, national fuel deliveries",
               f"Countries with complete data: {', '.join(pool)}",
               f"Excluded from 'main': {CONTAMINATED}  (LU is also the main fuel-tourism destination)",
               f"Also excluded from 'strict': {STRICT_EXTRA}",
               "Each country is labelled 'treated' from 2023Q2 in turn (Germany dropped from placebo controls).",
               "perm_p_one_sided_negative = share of countries with an estimate at least as negative as Germany's.",
               PS.round(3).to_string(index=False)]
    (RES / f"{TAG}_robustness.txt").write_text("\n".join(rb_txt))
    print("\n".join(rb_txt))
    print("\n".join(diag))

    plot_trends(p, g)
    plot_event(esA, tstA, esB, tstB)
    plot_perm(P)
    print("figures saved to", FIGS)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stations", choices=["original", "all"], default="original",
                    help="'all' adds the Sensoto API stations (Traffic Data/Germany (Sensoto API)), "
                         "drops duplicates, and writes outputs with the suffix _allstations")
    STATIONS = ap.parse_args().stations
    if STATIONS == "all":
        TAG = "did_traffic_de_fr_nl_v2_allstations"
    main()
