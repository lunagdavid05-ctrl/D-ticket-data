"""Berlin vs Paris: the original DiD regression (04_estimate.py) on two cities only.

Treated = Berlin-area BASt stations; control = Paris city loops. Post = May 2023 onward.
Spec 1: station FE + month-year FE. Spec 2: + ln fuel price, temperature, precipitation, public holidays,
Berlin x 9-euro/Tankrabatt months, and city x calendar-month FE (as in the original, with city = country).
Models: A = 2015-2025, B = without 2020-2022, C = 2022-2025.

MAIN OUTCOME = ALL motor vehicles, because Paris loops cannot separate cars from trucks.
Berlin's light-vehicle measure is a robustness check.

Caveats (stated in the output):
- Two cities = one treated and one control unit. City-clustered SEs are impossible (2 clusters); station-clustered
  SEs treat stations as independent and are far too small. Main inference = placebo start dates.
- The stations differ: Berlin = motorways and federal roads 7-24 km from the centre; Paris = inner-city loops.
- Paris had its own policies reducing car traffic (city-wide 30 km/h from Aug 2021, low-emission zone steps,
  2024 Olympics, Peripherique 50 km/h from Oct 2024, higher SUV parking fees from Oct 2024).
"""
import warnings; warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent)); import fe

BASE = Path(__file__).resolve().parents[1]
RES = BASE/"results"/"berlin_paris"; FIG = BASE/"graphs"/"berlin_paris"
RES.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
pct = lambda b: 100*(np.exp(b)-1)
P0 = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
B = P0[(P0.metro == "Berlin") & (P0.measure == "car_group") & P0.in70 & ~P0.outlier].copy()
F = P0[(P0.metro == "Paris") & (P0.measure == "total") & P0.in70 & ~P0.outlier].copy()
B["y_all"] = np.log(B.kfz.where(B.kfz > 0)); B["y_light"] = B.lncars
F["y_all"] = F.lncars; F["y_light"] = np.nan
D0 = pd.concat([B, F]); D0["city"] = np.where(D0.metro == "Berlin", "Berlin", "Paris")
D0["t"] = (D0.year-2015)*12+D0.moy-1; T0 = (2023-2015)*12+4                     # May 2023
D0["cm"] = D0.city+"_"+D0.moy.astype(str)
D0["olymp"] = ((D0.city == "Paris") & (D0.year == 2024) & D0.moy.isin([7, 8, 9])).astype(float)
D0["trendB"] = (D0.city == "Berlin")*D0.t/12.0
CTRL = ["ln_fuel", "temp", "precip", "pubhol"]


def sample(d, m):
    return {"A": d, "B": d[~d.year.isin([2020, 2021, 2022])], "C": d[d.year >= 2022]}[m]


def run(d, spec, y="y_all", T=T0, extra=()):
    d = d.copy(); tr = (d.city == "Berlin").astype(float); d["D"] = tr*(d.t >= T)
    xs, fes = ["D"], ["sid", "month"]
    if spec >= 2:
        d["nineX"] = tr*d.nine; xs += CTRL+["nineX"]; fes += ["cm"]
    return fe.fit(d, y, xs+list(extra), fes)


def placebo_dates(d, spec, y="y_all", actual=None):
    """Fake start dates, May 2016 - May 2019, using only 2015-2019 data (before COVID).
    p = share of fake estimates at least as large (in absolute value / as negative) as the actual one."""
    pre = d[d.year <= 2019]; fakes = []
    for T in range(16, 53):                                                    # May 2016 .. May 2019
        r = run(pre, spec, y=y, T=T)
        if "D" in r.names: fakes.append(r.b["D"])
    f = np.array(fakes)
    return dict(n_fake=len(f), fake_sd=f.std(ddof=1), p_two_fake=float((np.abs(f) >= abs(actual)).mean()),
                p_one_fake=float((f <= actual).mean()), fake_min_pct=pct(f.min()), fake_max_pct=pct(f.max())), f


rows = []
for m in "ABC":
    for sp in (1, 2):
        d = sample(D0, m); r = run(d, sp); t = fe.test(r, "D", "sid")
        pl, _ = placebo_dates(D0, sp, actual=r.b["D"])
        rows.append(dict(model=m, spec=sp, coef=r.b["D"], effect_pct=pct(r.b["D"]), se_station=t["se"],
                         p_two_station=t["p_two"], n=r.n, berlin_stations=r.d[r.d.city == "Berlin"].sid.nunique(),
                         paris_stations=r.d[r.d.city == "Paris"].sid.nunique(), **pl))
main = pd.DataFrame(rows); main.to_csv(RES/"main_results.csv", index=False)

# robustness, Model A spec 2 unless stated
Bmw = B[B.road_group == "motorway_trunk"].sid.unique(); Bfed = B[B.road_group == "other"].sid.unique()
rob_specs = {
    "Main: Model A, spec 2, all vehicles": dict(d=D0),
    "Berlin light vehicles vs Paris all vehicles": dict(d=D0, y="y_light_mix"),
    "Berlin motorways only": dict(d=D0[(D0.city == "Paris") | D0.sid.isin(Bmw)]),
    "Berlin federal roads only": dict(d=D0[(D0.city == "Paris") | D0.sid.isin(Bfed)]),
    "Paris Olympics months (Jul-Sep 2024) controlled": dict(d=D0, extra=["olymp"]),
    "Separate linear trend for Berlin": dict(d=D0, extra=["trendB"]),
    "Post period ends Dec 2024 (before EUR 58 price)": dict(d=D0[D0.year <= 2024]),
    "Model B (without 2020-2022)": dict(d=sample(D0, "B")),
    "Model C (2022-2025)": dict(d=sample(D0, "C")),
}
D0["y_light_mix"] = np.where(D0.city == "Berlin", D0.y_light, D0.y_all)
rob = []
for name, s in rob_specs.items():
    d = s["d"].copy()
    if "y_light_mix" not in d: d["y_light_mix"] = np.where(d.city == "Berlin", d.y_light, d.y_all)
    y = s.get("y", "y_all")
    r = run(d, 2, y=y, extra=s.get("extra", ())); t = fe.test(r, "D", "sid")
    pl, _ = placebo_dates(d if (d.year <= 2019).any() else D0, 2, y=y, actual=r.b["D"])   # Model C has no pre-2020 data
    rob.append(dict(spec=name, coef=r.b["D"], effect_pct=pct(r.b["D"]), se_station=t["se"], p_two_station=t["p_two"],
                    p_two_fake=pl["p_two_fake"], p_one_fake=pl["p_one_fake"], n=r.n))
rob = pd.DataFrame(rob); rob.to_csv(RES/"robustness.csv", index=False)

# event study: 12-month bins (May-April), reference May 2022 - April 2023, spec 2 without the 9-euro term
d = D0.copy(); k = np.floor((d.t-T0)/12).astype(int); bins = sorted(set(k)-{-1})
for b in bins: d[f"k{b}"] = ((d.city == "Berlin") & (k == b)).astype(float)
r = fe.fit(d, "y_all", [f"k{b}" for b in bins]+CTRL, ["sid", "month", "cm"])
V, G = fe.vcov(r, "sid")
def span(b):                                     # label with the months the bin actually contains
    ms = pd.PeriodIndex(sorted(d.loc[k == b, "month"].unique()), freq="M")
    return f"{ms.min().strftime('%b %Y')}-{ms.max().strftime('%b %Y')}"
es = pd.DataFrame([dict(k=b, period=span(b), coef=r.b[f"k{b}"], se=np.sqrt(V.loc[f"k{b}", f"k{b}"]))
                   for b in bins if f"k{b}" in r.names])
es = pd.concat([es, pd.DataFrame([dict(k=-1, period="May 2022-Apr 2023 (reference)", coef=0.0, se=0.0)])]).sort_values("k")
es["effect_pct"] = pct(es.coef); es.to_csv(RES/"event_study.csv", index=False)

# descriptive monthly index: station FE + month FE within each city, % vs same month of 2019
def city_index(dd, y):
    dd = dd.dropna(subset=[y]); s = pd.factorize(dd.sid)[0]; m, months = pd.factorize(dd.month, sort=True); v = dd[y].to_numpy()
    a = np.zeros(s.max()+1); g = np.zeros(m.max()+1)
    for _ in range(2000):
        gn = np.bincount(m, v-a[s])/np.bincount(m); a = np.bincount(s, v-gn[m])/np.bincount(s)
        if np.abs(gn-g).max() < 1e-10: g = gn; break
        g = gn
    x = pd.Series(g, index=pd.PeriodIndex(months, freq="M"))
    base = x[x.index.year == 2019]; base.index = base.index.month
    return 100*(np.exp(x - base.loc[x.index.month].values)-1)
idx = pd.DataFrame({"Berlin": city_index(D0[D0.city == "Berlin"], "y_all"), "Paris": city_index(D0[D0.city == "Paris"], "y_all")})
idx.index.name = "month"; idx.round(2).to_csv(RES/"monthly_index.csv")

# ---------- figure ----------
BLUE, RED, INK, MUTED, GRID = "#257de0", "#ec4647", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 10.5, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": MUTED})
f, axs = plt.subplots(2, 1, figsize=(12, 9.5), gridspec_kw={"height_ratios": [1.3, 1]})
a = axs[0]; xt = idx.index.to_timestamp()
roll = idx.rolling(3, center=True).mean()
for c, col in (("Berlin", BLUE), ("Paris", RED)):
    a.plot(xt, idx[c], color=col, lw=0.8, alpha=0.35)
    a.plot(xt, roll[c], color=col, lw=2.3, label=f"{c} (3-month average)")
a.axvline(pd.Timestamp("2023-05-01"), color=INK, ls="--", lw=1); a.axhline(0, color=MUTED, lw=1)
a.text(pd.Timestamp("2023-05-20"), 0.97, "Deutschlandticket", transform=a.get_xaxis_transform(), va="top", fontsize=9)
a.set_ylabel("All motor vehicles, % vs same month of 2019"); a.set_ylim(-60, 25)
a.legend(loc="lower left", frameon=False)
a.set_title("Berlin vs Paris: traffic relative to 2019 (descriptive)", loc="left", fontweight="bold", fontsize=13)
a = axs[1]
xs_ = np.arange(len(es)); a.axhline(0, color=MUTED, lw=1)
a.errorbar(xs_, es.effect_pct, yerr=[es.effect_pct-pct(es.coef-1.96*es.se), pct(es.coef+1.96*es.se)-es.effect_pct],
           fmt="o", color=BLUE, ms=7, mec="white", capsize=3, lw=1.5)
a.axvline(list(es.k).index(-1)+0.5, color=INK, ls="--", lw=1)
a.set_xticks(xs_); a.set_xticklabels([p.replace(" (reference)", "\n(ref.)").replace("-Apr ", "-\nApr ") for p in es.period], fontsize=8.5)
a.set_ylabel("Berlin minus Paris, % (vs reference year)")
a.set_title("Event study (spec 2): Berlin relative to Paris, by ticket year", loc="left", fontweight="bold", fontsize=13)
for ax in axs:
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
f.text(0.01, 0.005, "Berlin: 17 BASt stations (motorways, federal roads). Paris: inner-city loops. Bars = 95% station-clustered "
       "intervals, which are too narrow with only two cities.", fontsize=8, color=MUTED)
f.tight_layout(rect=(0, 0.02, 1, 1)); f.savefig(FIG/"fig1_berlin_paris.png", dpi=200); plt.close(f)

pd.set_option("display.width", 220)
print(main.round(4).to_string(index=False)); print("\nRobustness:\n", rob.round(4).to_string(index=False))
print("\nEvent study:\n", es.round(4).to_string(index=False))
print("\nAnnual means of the index:\n", idx.groupby(idx.index.year).mean().round(1).to_string())
