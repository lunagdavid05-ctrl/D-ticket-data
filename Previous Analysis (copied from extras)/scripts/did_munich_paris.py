"""
Sample difference-in-differences: did road traffic at München-Riem (Germany)
change after the Deutschlandticket (1 May 2023) relative to Paris (France,
no comparable fare policy)?

Lyon has no downloadable traffic history (see Traffic Data/France/README.md), so
Paris is the French comparison unit.

NOTE ON DESIGN. This is a two-unit, cross-country DiD: "treated" = the German
location, not "high pre-policy transit accessibility" as in Models 2-4 of the
project plan. It estimates the change at one German site relative to one French
city, so it is a worked example of the pipeline, not the project's main estimate.
With two units, standard errors cannot be clustered by location; Newey-West (HAC,
12 lags) errors on the monthly series are used instead.

Data (monthly, Jan 2016 - Oct 2026):
  Traffic  München-Riem: BASt station 9985, weekly vehicles both directions
           (Traffic Data/Germany/München-Riem (W)/measurements.csv); outage weeks
           (< 40% of the 13-week rolling median) dropped, as in
           plot_germany_stations_compare.py.
           Paris: permanent loop arcs reporting (>= 50% of hours) in >= 90% of
           months; log weekly vehicles with arc fixed effects removed, so the
           series is not driven by arcs entering or leaving.
           Each week is assigned to the month containing its Thursday; the monthly
           value is the mean over valid weeks (vehicles per week).
  Weather  Open-Meteo daily, Paris (Weather Data/Paris/) and München-Riem
           (downloaded here to Weather Data/Munich/): monthly precipitation (mm)
           and mean temperature (°C).
  Unemployment  Eurostat une_rt_m, monthly, seasonally adjusted, % of labour
           force, Germany and France (national; no monthly regional series).

Models (i = DE, FR; t = month). COVID months Mar 2020 - Jun 2021 are excluded.
  (1) Basic DiD   ln T_it = a_i + l_t + b1 (Post_t x DE_i) + e
  (2) Controlled  (1) + rain + temp + unemployment + unit x calendar-month FE
                  + 9-euro ticket dummy (DE x Jun-Aug 2022)
  (3) (2) + unit-specific linear trends
  (4) (2) on the post-COVID window only (Jul 2021 - Oct 2026)
  Event study: (2) with DE x quarter-relative-to-2023Q2 dummies, 2022Q1 - 2026Q3
  (the k = -1 quarter, 2023Q1, omitted), earlier months binned into one pre-period.

With two units and month FE, the TWFE model is identical to a regression of the
DE - FR log difference on Post and the DE - FR differences in controls; that is
how it is estimated (coefficients and HAC errors are the same).

Outputs: "regression results/did_munich_paris_*.csv|txt" and
"traffic plots/did_munich_paris_*.png|pdf".

Usage:
    python did_munich_paris.py
"""

import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).parent
MUC_DIR = ROOT / "Traffic Data" / "Germany" / "München-Riem (W)"
PARIS_WEEKLY = ROOT / "Traffic Data" / "France" / "Paris" / "paris_sensor_weekly.csv"
PARIS_WEATHER = ROOT / "Weather Data" / "Paris" / "paris_weather_daily.csv"
MUNICH_WEATHER = ROOT / "Weather Data" / "Munich" / "munich_weather_daily.csv"
RES_DIR, FIG_DIR = ROOT / "regression results", ROOT / "traffic plots"

START, END = pd.Period("2016-01", "M"), pd.Period("2026-10", "M")
POLICY = pd.Period("2023-05", "M")
COVID = (pd.Period("2020-03", "M"), pd.Period("2021-06", "M"))
NINE_EURO = [pd.Period(m, "M") for m in ("2022-06", "2022-07", "2022-08")]
RIEM = (48.1300, 11.6900)
HAC_LAGS = 12

DE_C, FR_C = "#2a78d6", "#eb6834"
INK, MUTED, GRID, SURFACE = "#0B0B0B", "#898781", "#E1E0D9", "#FCFCFB"


# ---------------------------------------------------------------- traffic
def thursday_month(week_start: pd.Series) -> pd.Series:
    return (week_start + pd.Timedelta(days=3)).dt.to_period("M")


def munich_monthly() -> pd.Series:
    df = pd.read_csv(MUC_DIR / "measurements.csv", na_values=["null"])
    vcols = [c for c in df.columns if c.endswith("_v")]
    s = pd.Series(df[vcols].sum(axis=1, min_count=len(vcols)).values,
                  index=pd.to_datetime(df["begin"].str[:10])).dropna()
    s = s[s >= 0.4 * s.rolling(13, center=True, min_periods=5).median()]
    m = s.groupby(thursday_month(s.index.to_series()).values).agg(["mean", "size"])
    return np.log(m.loc[m["size"] >= 2, "mean"]).rename("DE")


def paris_monthly() -> pd.Series:
    w = pd.read_csv(PARIS_WEEKLY, usecols=["iu_ac", "week", "q_sum", "coverage"], parse_dates=["week"])
    w = w[w["coverage"] >= 0.5].copy()
    w["month"] = thursday_month(w["week"])
    w = w[(w["month"] >= START) & (w["month"] <= END)]
    w["q"] = w["q_sum"] / w["coverage"]
    am = w.groupby(["iu_ac", "month"])["q"].mean().reset_index()
    am = am[am["q"] > 0]
    keep = am.groupby("iu_ac")["month"].nunique()
    am = am[am["iu_ac"].isin(keep[keep >= 0.9 * am["month"].nunique()].index)]
    am["lq"] = np.log(am["q"])
    am["dev"] = am["lq"] - am.groupby("iu_ac")["lq"].transform("mean")
    out = am.groupby("month")["dev"].mean() + am["lq"].mean()
    print(f"Paris: {am['iu_ac'].nunique()} arcs in the fixed panel")
    return out.rename("FR")


# ---------------------------------------------------------------- controls
def munich_weather() -> pd.DataFrame:
    if not MUNICH_WEATHER.exists():
        MUNICH_WEATHER.parent.mkdir(parents=True, exist_ok=True)
        parts = []
        for y in range(START.year, END.year + 1):
            q = urlencode({"latitude": RIEM[0], "longitude": RIEM[1], "start_date": f"{y}-01-01",
                           "end_date": min(f"{y}-12-31", f"{END.to_timestamp(how='end'):%Y-%m-%d}"),
                           "daily": "temperature_2m_mean,precipitation_sum", "timezone": "Europe/Berlin"})
            with urlopen(f"https://archive-api.open-meteo.com/v1/archive?{q}", timeout=120) as r:
                parts.append(pd.DataFrame(json.load(r)["daily"]))
        pd.concat(parts).rename(columns={"time": "day"}).to_csv(MUNICH_WEATHER, index=False)
    return pd.read_csv(MUNICH_WEATHER, parse_dates=["day"])


def monthly_weather(d: pd.DataFrame, tag: str) -> pd.DataFrame:
    g = d.groupby(d["day"].dt.to_period("M"))
    return pd.DataFrame({f"rain_{tag}": g["precipitation_sum"].sum(), f"temp_{tag}": g["temperature_2m_mean"].mean()})


def unemployment() -> pd.DataFrame:
    q = urlencode([("geo", "DE"), ("geo", "FR"), ("s_adj", "SA"), ("age", "TOTAL"), ("sex", "T"),
                   ("unit", "PC_ACT"), ("format", "JSON")])
    with urlopen(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/une_rt_m?{q}",
                 timeout=120) as r:
        js = json.load(r)
    geo = js["dimension"]["geo"]["category"]["index"]
    time = js["dimension"]["time"]["category"]["index"]
    nt = len(time)
    rows = {}
    for g, gi in geo.items():
        for t, ti in time.items():
            v = js["value"].get(str(gi * nt + ti))
            rows.setdefault(pd.Period(t.replace("M", "-"), "M"), {})[f"unemp_{g}"] = v
    return pd.DataFrame.from_dict(rows, orient="index").sort_index()


# ---------------------------------------------------------------- data
def build() -> pd.DataFrame:
    df = pd.concat([munich_monthly(), paris_monthly()], axis=1)
    df = df.join(monthly_weather(munich_weather(), "DE"))
    df = df.join(monthly_weather(pd.read_csv(PARIS_WEATHER, parse_dates=["day"]), "FR"))
    un = unemployment()
    df = df.join(un).sort_index()
    # Eurostat lags 1-2 months: carry the last value forward for the final months
    df[["unemp_DE", "unemp_FR"]] = df[["unemp_DE", "unemp_FR"]].ffill()
    df = df[(df.index >= START) & (df.index <= END)]
    df["covid"] = (df.index >= COVID[0]) & (df.index <= COVID[1])
    df["post"] = (df.index >= POLICY).astype(int)
    df["nine_euro"] = df.index.isin(NINE_EURO).astype(int)
    df["d_traffic"] = df["DE"] - df["FR"]
    for v in ("rain", "temp", "unemp"):
        df[f"d_{v}"] = df[f"{v}_DE"] - df[f"{v}_FR"]
    df["trend"] = (df.index - POLICY).map(lambda x: x.n) / 12.0
    return df


# ---------------------------------------------------------------- models
def design(d: pd.DataFrame, controls: bool, trend: bool, event: bool = False) -> pd.DataFrame:
    X = pd.DataFrame(index=d.index)
    X["const"] = 1.0
    if event:
        q = (d.index.asfreq("Q") - POLICY.asfreq("Q")).map(lambda x: x.n)
        for k in sorted(set(q)):
            if k == -1:
                continue
            X[f"k={k}"] = (q == k).astype(float)
    else:
        X["Post x DE"] = d["post"]
    if controls:
        X["Rain (mm, DE-FR)"] = d["d_rain"] / 10.0      # per 10 mm
        X["Temperature (°C, DE-FR)"] = d["d_temp"]
        X["Unemployment (pp, DE-FR)"] = d["d_unemp"]
        X["9-euro ticket (DE, Jun-Aug 2022)"] = d["nine_euro"]
        cal = pd.get_dummies(d.index.month, prefix="cal", drop_first=True).astype(float)
        cal.index = d.index
        X = X.join(cal)
    if trend:
        X["Trend (years, DE-FR)"] = d["trend"]
    return X


def fit(d, controls, trend, event=False):
    d = d.dropna(subset=["d_traffic", "d_rain", "d_temp", "d_unemp"])
    X = design(d, controls, trend, event)
    return sm.OLS(d["d_traffic"], X).fit(cov_type="HAC", cov_kwds={"maxlags": HAC_LAGS}), d


def main() -> None:
    RES_DIR.mkdir(exist_ok=True)
    FIG_DIR.mkdir(exist_ok=True)
    df = build()
    df.to_csv(RES_DIR / "did_munich_paris_panel.csv", index_label="month")
    base = df[~df["covid"]]
    short = df[df.index > COVID[1]]

    specs = {
        "(1) Basic DiD": fit(base, controls=False, trend=False),
        "(2) + controls": fit(base, controls=True, trend=False),
        "(3) + unit trends": fit(base, controls=True, trend=True),
        "(4) post-COVID window": fit(short, controls=True, trend=False),
    }
    rows = ["Post x DE", "Rain (mm, DE-FR)", "Temperature (°C, DE-FR)", "Unemployment (pp, DE-FR)",
            "9-euro ticket (DE, Jun-Aug 2022)", "Trend (years, DE-FR)"]
    tab = {}
    for name, (r, d) in specs.items():
        col = {}
        for v in rows:
            if v in r.params:
                stars = "***" if r.pvalues[v] < 0.01 else "**" if r.pvalues[v] < 0.05 else "*" if r.pvalues[v] < 0.1 else ""
                col[v] = f"{r.params[v]:.4f}{stars} ({r.bse[v]:.4f})"
            else:
                col[v] = ""
        col["Location FE"] = col["Month-year FE"] = "Yes"
        col["Location x calendar-month FE"] = "Yes" if "cal_2" in r.params else "No"
        col["Months"] = f"{int(r.nobs)} ({d.index.min()} – {d.index.max()})"
        col["Observations (location-months)"] = int(2 * r.nobs)
        col["R² (within, on DE-FR difference)"] = f"{r.rsquared:.3f}"
        tab[name] = col
        pe = r.params["Post x DE"]
        print(f"{name}: b1 = {pe:+.4f} (SE {r.bse['Post x DE']:.4f}, p = {r.pvalues['Post x DE']:.3f}) "
              f"-> {np.expm1(pe) * 100:+.1f}% ")
    out = pd.DataFrame(tab)
    out.to_csv(RES_DIR / "did_munich_paris_table.csv")
    with open(RES_DIR / "did_munich_paris_table.txt", "w") as f:
        f.write("Dependent variable: ln(traffic). München-Riem (DE, treated) vs Paris (FR, control).\n"
                "Post = from May 2023. Newey-West SEs (12 lags) in parentheses. *** p<.01, ** p<.05, * p<.1\n"
                "Specs (1)-(3) exclude Mar 2020 - Jun 2021 (COVID).\n\n")
        f.write(out.to_string())
        for name, (r, _) in specs.items():
            f.write(f"\n\n===== {name} =====\n{r.summary()}")
    print(out.to_string())

    # ---- event study (quarters relative to 2023Q2; 2023Q1 omitted) ----
    ev_d = df[(df.index >= pd.Period("2022-01", "M"))]
    r_ev, _ = fit(ev_d, controls=True, trend=False, event=True)
    ks = [c for c in r_ev.params.index if c.startswith("k=")]
    es = pd.DataFrame({"k": [int(c[2:]) for c in ks], "coef": r_ev.params[ks].values,
                       "se": r_ev.bse[ks].values}).sort_values("k")
    es = pd.concat([es, pd.DataFrame({"k": [-1], "coef": [0.0], "se": [0.0]})]).sort_values("k")
    es["quarter"] = [str(POLICY.asfreq("Q") + int(k)) for k in es["k"]]
    es.to_csv(RES_DIR / "did_munich_paris_event_study.csv", index=False)
    plot(df, es)


def plot(df: pd.DataFrame, es: pd.DataFrame) -> None:
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 8.5), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    for ax in (a1, a2):
        ax.set_facecolor(SURFACE)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(MUTED)
        ax.tick_params(colors=MUTED, labelsize=9)
    # Panel 1: indexed raw series (2018 = 100)
    t = df.index.to_timestamp()
    for col, c, lab in (("DE", DE_C, "München-Riem (BASt 9985)"), ("FR", FR_C, "Paris (fixed panel of 832 loop arcs)")):
        s = np.exp(df[col] - df.loc[df.index.year == 2018, col].mean()) * 100
        a1.plot(t, s.where(~df["covid"]), color=c, lw=1.8, label=lab)
        a1.plot(t, s.where(df["covid"]), color=c, lw=1, alpha=0.35)
    a1.axvline(POLICY.to_timestamp(), color=INK, lw=1, ls="--")
    a1.axvspan(pd.Timestamp("2022-06-01"), pd.Timestamp("2022-08-31"), color=MUTED, alpha=0.15, lw=0)
    a1.text(POLICY.to_timestamp(), 1.0, " Deutschlandticket", transform=a1.get_xaxis_transform(),
            fontsize=8.5, color=INK, va="bottom")
    a1.set_ylabel("Monthly traffic, 2018 = 100", color=MUTED, fontsize=9.5)
    a1.legend(frameon=False, fontsize=9, loc="lower left")
    a1.xaxis.set_major_locator(mdates.YearLocator())
    a1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    a1.set_title("A. Monthly road traffic (COVID months faded; shaded: 9-euro ticket)", loc="left",
                 fontsize=11.5, fontweight="bold", color=INK)
    # Panel 2: event study
    x = es["k"].values
    a2.axhline(0, color=MUTED, lw=0.8)
    a2.axvline(-0.5, color=INK, lw=1, ls="--")
    a2.vlines(x, es["coef"] - 1.96 * es["se"], es["coef"] + 1.96 * es["se"], color=DE_C, lw=1.6)
    a2.plot(x, es["coef"], "o", color=DE_C, ms=6, mec=SURFACE, mew=1.5)
    a2.set_xticks(x)
    a2.set_xticklabels(es["quarter"], rotation=45, ha="right", fontsize=8)
    a2.yaxis.set_major_formatter(lambda v, _: f"{v:+.2f}")
    a2.set_ylabel("Coefficient on DE × quarter\n(log points, 95% CI)", color=MUTED, fontsize=9.5)
    a2.set_title("B. Event study, quarters relative to 2023Q2 (2023Q1 = 0), with controls", loc="left",
                 fontsize=11.5, fontweight="bold", color=INK)
    fig.text(0.01, 0.005, "Sources: BASt (München-Riem), Ville de Paris loop sensors, Open-Meteo, Eurostat une_rt_m. "
             "Newey-West (12-lag) confidence intervals.", color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.015, 1, 1))
    out = FIG_DIR / "did_munich_paris.pdf"
    fig.savefig(out)
    fig.savefig(out.with_suffix(".png"))
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
