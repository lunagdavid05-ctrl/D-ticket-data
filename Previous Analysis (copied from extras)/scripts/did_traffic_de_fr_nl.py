"""
Difference-in-differences: did road traffic fall more in Germany after the
Deutschlandticket (1 May 2023) than in France and the Netherlands?

Annual panel, because the Dutch data (INWEVA) is annual only.

Units (each a traffic series, outcome = ln annual traffic level/index):
  Treated  Germany: 10 BASt counting stations (Traffic Data/Germany/*), annual
           mean of valid weekly totals (>= 40 valid weeks; outage weeks dropped
           as in plot_germany_stations_compare.py).
  Control  France: Paris city loops (annual mean of the weekly arc-median index),
                   Bordeaux, Rennes, Haute-Garonne rural roads, Lyon national roads.
           Netherlands: INWEVA ring/approach roads of Amsterdam, Rotterdam,
                   Den Haag, Utrecht, Eindhoven (index_median).
Years: 2015-2025, excluding COVID years 2020-2021.
Post = 2023 onward (the ticket started 1 May 2023, so 2023 is 8/12 treated;
spec (4) drops 2023).

Controls (from public APIs, cached under Weather Data/ and Fuel Data/):
  ln fuel price   Eurostat HICP "fuels and lubricants for personal transport"
                  (prc_hicp_aind, CP0722), annual average index, per country
  unemployment    Eurostat une_rt_a, % of labour force 15-74, per country
  weather         Open-Meteo archive at each unit's location: annual mean
                  temperature (°C) and total precipitation (100 mm)

Model:  ln y_it = a_i + l_t + b (DE_i x Post_t) + X_it g + e_it
Inference: SEs clustered by unit (20 clusters) and wild-cluster-bootstrap
p-values (Webb weights, null imposed). Treatment varies only at country level
(one treated country), so these are optimistic; see the in-time placebo.

Usage:
    python did_traffic_de_fr_nl.py
"""

from __future__ import annotations

import json
import time
import unicodedata
import warnings
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from plot_country_traffic_compare import paris_weekly_index
from plot_germany_stations_compare import load_all as load_germany_weekly

ROOT = Path(__file__).parent
TD = ROOT / "Traffic Data"
RES_DIR, FIG_DIR = ROOT / "regression results", ROOT / "traffic plots"
WEATHER_CACHE = ROOT / "Weather Data" / "did_units_weather_annual.csv"
MACRO_CACHE = ROOT / "Fuel Data (High Frequency)" / "did_country_fuel_unemp_annual.csv"

YEARS = [y for y in range(2015, 2026) if y not in (2020, 2021)]
POLICY_YEAR = 2023
REF_YEAR = 2019               # event-study reference (last clean pre-COVID year)
MIN_WEEKS = 40
N_BOOT = 9999
RNG = np.random.default_rng(4555)
# numpy 2.x on macOS Accelerate emits spurious matmul RuntimeWarnings
warnings.filterwarnings("ignore", category=RuntimeWarning, message=".*encountered in matmul")

DE_C, FR_C, NL_C = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID, SURFACE = "#0B0B0B", "#898781", "#E1E0D9", "#FCFCFB"

# Representative coordinates (lat, lon) for the control units
FR_UNITS = {
    "Paris": (48.857, 2.352),
    "Bordeaux": (44.838, -0.579),
    "Rennes": (48.111, -1.680),
    "Haute-Garonne rural": (43.36, 1.17),
    "Lyon national roads": (45.764, 4.836),
}
NL_UNITS = {
    "Amsterdam": (52.3731, 4.8924),
    "Rotterdam": (51.9225, 4.4792),
    "Den Haag": (52.0705, 4.3007),
    "Utrecht": (52.0907, 5.1214),
    "Eindhoven": (51.4416, 5.4697),
}


# ------------------------------------------------------------------ traffic
def germany_units() -> tuple[pd.DataFrame, dict]:
    w = load_germany_weekly()
    g = w.groupby(w.index.year)
    annual = g.mean().where(g.count() >= MIN_WEEKS)
    coords = {}
    for name in annual.columns:
        dev = json.loads((TD / "Germany" / name / "devices.json").read_text())
        lon, lat = next(iter(dev.values()))["geometry"]["coordinates"]
        coords[f"DE {unicodedata.normalize('NFC', name)}"] = (lat, lon)
    # macOS folder names are NFD ("o" + combining umlaut); normalise so names match
    annual.columns = [f"DE {unicodedata.normalize('NFC', c)}" for c in annual.columns]
    return annual, coords


def france_units() -> pd.DataFrame:
    p = paris_weekly_index()
    g = p.groupby(p.index.year)
    paris = g.mean().where(g.count() >= MIN_WEEKS)
    rd = lambda f, col, idx="year": pd.read_csv(TD / "France" / f, index_col=idx)[col]
    return pd.DataFrame({
        "FR Paris": paris,
        "FR Bordeaux": rd("Bordeaux/bordeaux_annual_index.csv", "index"),
        "FR Rennes": rd("Rennes/rennes_annual_index.csv", "index", "annee"),
        "FR Haute-Garonne rural": rd("Haute-Garonne (rural)/rural_annual_index.csv", "index_2015_100"),
        "FR Lyon national roads": rd("Lyon/lyon_national_roads_index.csv", "index_2015_100"),
    })


def netherlands_units() -> pd.DataFrame:
    d = TD / "Netherlands" / "INWEVA"
    return pd.DataFrame({
        f"NL {c}": pd.read_csv(d / f"inweva_index_{c.lower().replace(' ', '_')}.csv",
                               index_col="year")["index_median"]
        for c in NL_UNITS
    })


# ------------------------------------------------------------------ controls
def eurostat(dataset: str, params: list) -> pd.DataFrame:
    q = urlencode(params + [("format", "JSON"), ("sinceTimePeriod", "2014")])
    with urlopen(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?{q}",
                 timeout=120) as r:
        js = json.load(r)
    geo = js["dimension"]["geo"]["category"]["index"]
    time = js["dimension"]["time"]["category"]["index"]
    out = {}
    for g, gi in geo.items():
        for t, ti in time.items():
            v = js["value"].get(str(gi * len(time) + ti))
            out[(g, int(t))] = v
    return pd.Series(out).unstack(0)


def macro_controls() -> pd.DataFrame:
    if not MACRO_CACHE.exists():
        geos = [("geo", g) for g in ("DE", "FR", "NL")]
        fuel = eurostat("prc_hicp_aind", geos + [("coicop", "CP0722"), ("unit", "INX_A_AVG")])
        unemp = eurostat("une_rt_a", geos + [("age", "Y15-74"), ("unit", "PC_ACT"), ("sex", "T")])
        df = pd.concat({"fuel_index": fuel.stack(), "unemp": unemp.stack()}, axis=1)
        df.index.names = ["year", "country"]
        df.reset_index().to_csv(MACRO_CACHE, index=False)
    return pd.read_csv(MACRO_CACHE).set_index(["country", "year"])


def weather_controls(coords: dict) -> pd.DataFrame:
    cached = pd.read_csv(WEATHER_CACHE) if WEATHER_CACHE.exists() else pd.DataFrame(columns=["unit"])
    rows = [cached]
    for unit, (lat, lon) in coords.items():
        if unit in set(cached["unit"]):
            continue
        q = urlencode({"latitude": lat, "longitude": lon, "start_date": "2015-01-01",
                       "end_date": "2025-12-31", "timezone": "Europe/Berlin",
                       "daily": "temperature_2m_mean,precipitation_sum"})
        for attempt in range(6):
            try:
                with urlopen(f"https://archive-api.open-meteo.com/v1/archive?{q}", timeout=120) as r:
                    d = pd.DataFrame(json.load(r)["daily"])
                break
            except HTTPError as e:
                if e.code != 429 or attempt == 5:
                    raise
                time.sleep(65)    # Open-Meteo rate limit (per minute)
        d["year"] = pd.to_datetime(d["time"]).dt.year
        a = d.groupby("year").agg(temp=("temperature_2m_mean", "mean"),
                                  precip=("precipitation_sum", "sum")).reset_index()
        a["unit"] = unit
        rows.append(a)
        pd.concat(rows, ignore_index=True).to_csv(WEATHER_CACHE, index=False)   # save as we go
        print(f"  weather downloaded: {unit}")
    out = pd.concat(rows, ignore_index=True)
    return out.set_index(["unit", "year"])


# ------------------------------------------------------------------ panel
def build() -> pd.DataFrame:
    de, de_coords = germany_units()
    wide = pd.concat([de, france_units(), netherlands_units()], axis=1).loc[YEARS]
    coords = {**de_coords, **{f"FR {k}": v for k, v in FR_UNITS.items()},
              **{f"NL {k}": v for k, v in NL_UNITS.items()}}
    long = wide.stack().rename("traffic").reset_index()
    long.columns = ["year", "unit", "traffic"]
    long["country"] = long["unit"].str[:2]
    long["ln_traffic"] = np.log(long["traffic"])
    long["treated"] = (long["country"] == "DE").astype(int)
    long["post"] = (long["year"] >= POLICY_YEAR).astype(int)
    long["did"] = long["treated"] * long["post"]

    macro = macro_controls()
    long = long.join(macro, on=["country", "year"])
    long["ln_fuel"] = np.log(long["fuel_index"])
    w = weather_controls(coords)
    long = long.join(w, on=["unit", "year"])
    long["precip"] = long["precip"] / 100
    return long.sort_values(["unit", "year"]).reset_index(drop=True)


# ------------------------------------------------------------------ estimation
CONTROLS = {"ln_fuel": "ln fuel price (HICP)", "unemp": "Unemployment rate (pp)",
            "temp": "Mean temperature (°C)", "precip": "Precipitation (100 mm)"}


def design(d: pd.DataFrame, regressors: list, country_trends=False) -> pd.DataFrame:
    X = d[regressors].astype(float).copy()
    X = X.join(pd.get_dummies(d["unit"], prefix="u", dtype=float))
    X = X.join(pd.get_dummies(d["year"], prefix="y", drop_first=True, dtype=float))
    if country_trends:
        for c in ("DE", "NL"):    # FR trend is the baseline (absorbed by year FE)
            X[f"trend_{c}"] = (d["country"] == c) * (d["year"] - 2019)
    return X


def wild_cluster_p(d, X, var) -> float:
    """Wild cluster bootstrap-t (restricted, Webb 6-point weights)."""
    y = d["ln_traffic"].values
    cl = pd.factorize(d["unit"])[0]
    G = cl.max() + 1
    full = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": cl})
    t0 = full.tvalues[var]
    Xr = X.drop(columns=var)
    r = sm.OLS(y, Xr).fit()
    fit_r, u_r = r.fittedvalues, r.resid
    webb = np.array([-np.sqrt(1.5), -1, -np.sqrt(0.5), np.sqrt(0.5), 1, np.sqrt(1.5)])
    Xv = X.values
    XtX_inv = np.linalg.pinv(Xv.T @ Xv)
    j = list(X.columns).index(var)
    ts = np.empty(N_BOOT)
    for b in range(N_BOOT):
        wg = RNG.choice(webb, G)[cl]
        yb = fit_r + u_r * wg
        beta = XtX_inv @ (Xv.T @ yb)
        e = yb - Xv @ beta
        # cluster-robust variance for coefficient j
        meat = np.zeros((Xv.shape[1], Xv.shape[1]))
        for g in range(G):
            m = cl == g
            sg = Xv[m].T @ e[m]
            meat += np.outer(sg, sg)
        V = XtX_inv @ meat @ XtX_inv * G / (G - 1)
        ts[b] = beta[j] / np.sqrt(V[j, j])
    return float(np.mean(np.abs(ts) >= abs(t0)))


def fit(d, regressors, country_trends=False, boot=True):
    d = d.dropna(subset=["ln_traffic"] + regressors)
    X = design(d, regressors, country_trends)
    cl = pd.factorize(d["unit"])[0]
    res = sm.OLS(d["ln_traffic"], X).fit(cov_type="cluster", cov_kwds={"groups": cl})
    p_wcb = wild_cluster_p(d, X, "did") if boot else np.nan
    return res, d, p_wcb


def event_study(df: pd.DataFrame, controls: list) -> tuple[pd.DataFrame, str]:
    ev = df.dropna(subset=controls).copy()
    ev_vars = []
    for y in YEARS:
        if y != REF_YEAR:
            ev[f"DE x {y}"] = ev["treated"] * (ev["year"] == y)
            ev_vars.append(f"DE x {y}")
    X = design(ev, ev_vars + controls)
    r = sm.OLS(ev["ln_traffic"], X).fit(cov_type="cluster",
                                        cov_kwds={"groups": pd.factorize(ev["unit"])[0]})
    es = pd.DataFrame({"year": [int(v[-4:]) for v in ev_vars], "coef": r.params[ev_vars].values,
                       "se": r.bse[ev_vars].values, "p": r.pvalues[ev_vars].values})
    es = pd.concat([es, pd.DataFrame({"year": [REF_YEAR], "coef": [0.0], "se": [0.0], "p": [np.nan]})])
    pre = [f"DE x {y}" for y in YEARS if y < 2020 and y != REF_YEAR]
    R = np.zeros((len(pre), len(X.columns)))
    for i, v in enumerate(pre):
        R[i, list(X.columns).index(v)] = 1
    f = r.f_test(R)
    line = (f"Joint test, pre-COVID leads {', '.join(v[-4:] for v in pre)} = 0: "
            f"F = {float(f.fvalue):.2f}, p = {float(f.pvalue):.3f}")
    return es.sort_values("year").reset_index(drop=True), line


def stars(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def main() -> None:
    RES_DIR.mkdir(exist_ok=True)
    FIG_DIR.mkdir(exist_ok=True)
    df = build()
    df.to_csv(RES_DIR / "did_traffic_de_fr_nl_panel.csv", index=False)
    ctrl = list(CONTROLS)
    no23 = df[df["year"] != 2023]
    specs = {
        "(1) Basic": (df, ["did"], False),
        "(2) + controls": (df, ["did"] + ctrl, False),
        "(3) + country trends": (df, ["did"] + ctrl, True),
        "(4) drop 2023": (no23, ["did"] + ctrl, False),
        "(5) control = France only": (df[df["country"] != "NL"], ["did"] + ctrl, False),
        "(6) control = NL only": (df[df["country"] != "FR"], ["did"] + ctrl, False),
        "(7) drop DE Neukölln": (df[df["unit"] != "DE Neukölln"], ["did"] + ctrl, False),
    }
    labels = {"did": "Germany x Post (from 2023)", **CONTROLS}
    tab, summaries = {}, []
    for name, (d, regs, tr) in specs.items():
        r, dd, p_wcb = fit(d, regs, tr)
        col = {labels[v]: f"{r.params[v]:.4f}{stars(r.pvalues[v])} ({r.bse[v]:.4f})" for v in regs}
        col["  -> % effect"] = f"{np.expm1(r.params['did']) * 100:+.1f}%"
        col["  -> wild-cluster bootstrap p"] = f"{p_wcb:.3f}"
        col["Unit FE / Year FE"] = "Yes / Yes"
        col["Country linear trends"] = "Yes" if tr else "No"
        col["Units (DE / FR / NL)"] = "/".join(str(dd.loc[dd.country == c, "unit"].nunique())
                                               for c in ("DE", "FR", "NL"))
        col["Observations"] = int(r.nobs)
        tab[name] = col
        summaries.append(f"\n\n===== {name} =====\n{r.summary()}")
        print(f"{name}: b = {r.params['did']:+.4f} (cl. SE {r.bse['did']:.4f}, p = {r.pvalues['did']:.3f}, "
              f"WCB p = {p_wcb:.3f}) -> {np.expm1(r.params['did']) * 100:+.1f}%")
    out = pd.DataFrame(tab).reindex([labels[v] for v in ["did"] + ctrl] +
                                    ["  -> % effect", "  -> wild-cluster bootstrap p", "Unit FE / Year FE",
                                     "Country linear trends", "Units (DE / FR / NL)",
                                     "Observations"]).fillna("")
    out.to_csv(RES_DIR / "did_traffic_de_fr_nl_table.csv")

    # ---- event study: DE x year, REF_YEAR omitted, without and with controls ----
    es_all, pre_lines = [], []
    for tag, controls in (("no controls", []), ("with controls", ctrl)):
        es, pre_line = event_study(df, controls)
        es["spec"] = tag
        es_all.append(es)
        pre_lines.append(f"[{tag}] {pre_line}")
        print(pre_lines[-1])
    es = pd.concat(es_all, ignore_index=True)
    es.to_csv(RES_DIR / "did_traffic_de_fr_nl_event_study.csv", index=False)
    pre_line = "\n".join(pre_lines)

    # ---- in-time placebo: pretend the policy started in 2017 (pre-COVID data only) ----
    pl = df[df["year"] <= 2019].copy()
    pl["did"] = pl["treated"] * (pl["year"] >= 2017)
    r_pl, _, p_pl = fit(pl, ["did"] + ctrl)
    placebo_line = (f"In-time placebo (fake policy 2017, 2015-2019 only): b = {r_pl.params['did']:+.4f} "
                    f"(cl. SE {r_pl.bse['did']:.4f}, WCB p = {p_pl:.3f})")
    print(placebo_line)

    with open(RES_DIR / "did_traffic_de_fr_nl_table.txt", "w") as f:
        f.write("Dependent variable: ln(annual road traffic). Treated: 10 German BASt stations. Control: 5 French\n"
                "and 5 Dutch series. Years 2015-2019, 2022-2025 (COVID years dropped). Post = 2023+.\n"
                "SEs clustered by unit in parentheses (*** p<.01, ** p<.05, * p<.1); wild-cluster bootstrap\n"
                f"p-values ({N_BOOT} draws, Webb weights) shown separately.\n\n")
        f.write(out.to_string())
        f.write(f"\n\nEvent study (DE x year, {REF_YEAR} = 0):\n")
        f.write(es.round(4).to_string(index=False))
        f.write(f"\n{pre_line}\n{placebo_line}\n")
        f.writelines(summaries)
    print(out.to_string())
    print(es.round(4).to_string(index=False))
    plot(df, es)


# ------------------------------------------------------------------ figure
def style(ax):
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)


def plot(df: pd.DataFrame, es: pd.DataFrame) -> None:
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 9), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    for ax in (a1, a2):
        style(ax)

    # Panel A: mean of unit log deviations from each unit's 2019 level, by country
    d = df.copy()
    d["dev"] = d["ln_traffic"] - d.groupby("unit")["ln_traffic"].transform(
        lambda s: s[d.loc[s.index, "year"] == REF_YEAR].mean())
    m = d.groupby(["country", "year"])["dev"].mean().unstack(0)
    m = np.exp(m) * 100
    m = m.reindex(range(2015, 2026))
    for c, col, lab in (("DE", DE_C, "Germany (10 BASt stations)"),
                        ("FR", FR_C, "France (5 series)"), ("NL", NL_C, "Netherlands (5 city ring roads)")):
        a1.plot(m.index, m[c], color=col, lw=2.2, marker="o", ms=5, mec=SURFACE, label=lab)
    a1.axhline(100, color=MUTED, lw=0.8)
    a1.axvspan(2019.5, 2021.5, color=GRID, alpha=0.8, lw=0)
    a1.text(2020.5, a1.get_ylim()[0], "COVID years\nexcluded", ha="center", va="bottom",
            fontsize=8, color=MUTED)
    a1.axvline(2023 + 4 / 12 - 0.5, color=INK, lw=1.2, ls=":")
    a1.text(2023 + 4 / 12 - 0.5, a1.get_ylim()[1], " Deutschlandticket", va="top", fontsize=8.5, color=INK)
    a1.set_xticks(range(2015, 2026))
    a1.set_ylabel(f"Traffic, {REF_YEAR} = 100 (mean of units)", color=MUTED)
    a1.set_title("A. Annual road traffic by country", loc="left", fontsize=11.5, fontweight="bold", color=INK)
    a1.legend(frameon=False, fontsize=9, loc="lower left")

    # Panel B: event study, without and with controls
    a2.axhline(0, color=MUTED, lw=0.8)
    a2.axvspan(2019.5, 2021.5, color=GRID, alpha=0.8, lw=0)
    a2.axvline(2023 + 4 / 12 - 0.5, color=INK, lw=1.2, ls=":")
    for (tag, sub), dx, col in zip(es.groupby("spec", sort=False), (-0.12, 0.12), (DE_C, INK)):
        x = sub["year"].values + dx
        a2.vlines(x, sub["coef"] - 1.96 * sub["se"], sub["coef"] + 1.96 * sub["se"], color=col, lw=1.6)
        a2.plot(x, sub["coef"], "o", color=col, ms=6, mec=SURFACE, mew=1.5, label=tag)
    a2.set_xticks(range(2015, 2026))
    a2.yaxis.set_major_formatter(lambda v, _: f"{v:+.2f}")
    a2.set_ylabel("Germany vs controls\n(log points, 95% CI)", color=MUTED)
    a2.set_title(f"B. Event study: Germany × year ({REF_YEAR} = 0)",
                 loc="left", fontsize=11.5, fontweight="bold", color=INK)
    a2.legend(frameon=False, fontsize=9, loc="lower right",
              title="Controls: fuel price, unemployment, weather", title_fontsize=8)
    fig.text(0.01, 0.005, "Sources: BASt; Paris, Bordeaux, Rennes, Haute-Garonne, DIR (Lyon) open data; "
             "Rijkswaterstaat INWEVA; Eurostat; Open-Meteo. CIs clustered by unit.", color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.015, 1, 1))
    for ext in ("png", "pdf"):
        fig.savefig(FIG_DIR / f"did_traffic_de_fr_nl.{ext}")
    plt.close(fig)


if __name__ == "__main__":
    main()
