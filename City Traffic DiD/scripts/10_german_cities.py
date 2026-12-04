"""German cities one by one (BASt counters via the Sensoto API). Run after 03_build_panel.py.

1. Descriptive grid: each German city's light-vehicle traffic vs the control countries, % vs the same month of 2019.
   City level = month effect from a station + month fixed-effect model within the city (station mix changes do not
   move it). Control line = simple average of the five control countries' indices (each built the same way).
2. City-by-city DiD: the original Model A, specification 2 (04_estimate.py), with ONE German city as treated and all
   control-country stations as controls; other German cities are left out. SEs clustered by metro area.
   With one treated city, these SEs are only indicative; the policy itself varies by country.
"""
import warnings; warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent)); import fe

BASE = Path(__file__).resolve().parents[1]
RES = BASE/"results"/"german_cities"; FIG = BASE/"graphs"/"german_cities"
RES.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
pct = lambda b: 100*(np.exp(b)-1)
P0 = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
M = P0[(P0.measure == "car_group") & P0.in70 & ~P0.outlier].copy()          # same sample as the main DiD
M["cm"] = M.country+"_"+M.moy.astype(str); M["t"] = (M.year-2015)*12+M.moy-1; T0 = (2023-2015)*12+4
M["cluster_metro"] = M.country+"_"+M.metro
CTRL = ["ln_fuel", "temp", "precip", "pubhol"]


def index(d):
    """% vs same month of 2019 from y = station FE + month FE."""
    s = pd.factorize(d.sid)[0]; m, months = pd.factorize(d.month, sort=True); v = d.lncars.to_numpy()
    a = np.zeros(s.max()+1); g = np.zeros(m.max()+1)
    for _ in range(3000):
        gn = np.bincount(m, v-a[s])/np.bincount(m); a = np.bincount(s, v-gn[m])/np.bincount(s)
        if np.abs(gn-g).max() < 1e-10: g = gn; break
        g = gn
    x = pd.Series(g, index=pd.PeriodIndex(months, freq="M"))
    base = x[x.index.year == 2019]; base.index = base.index.month
    return 100*(np.exp(x-base.loc[x.index.month].values)-1)


DE = M[M.country == "DE"]; C = M[M.country != "DE"]
cities = DE.groupby("metro").sid.nunique().sort_values(ascending=False)
ctrl_idx = pd.DataFrame({c: index(C[C.country == c]) for c in sorted(C.country.unique())})
ctrl_mean = ctrl_idx.mean(axis=1)                                            # equal weight per control country
city_idx = pd.DataFrame({c: index(DE[DE.metro == c]) for c in cities.index})
de_idx = index(DE)

# ---------- city-by-city DiD ----------
rows = []
def did(d, treated_mask):
    d = d.copy(); tr = treated_mask.astype(float); d["D"] = tr*(d.t >= T0); d["nineX"] = tr*d.nine
    r = fe.fit(d, "lncars", ["D"]+CTRL+["nineX"], ["sid", "month", "cm"])
    return r, fe.test(r, "D", "cluster_metro")
for c in cities.index:
    d = pd.concat([DE[DE.metro == c], C])
    r, t = did(d, d.metro == c)
    pre = DE[(DE.metro == c) & (DE.year.isin([2019]))]
    rows.append(dict(city=c, stations=int(cities[c]), coef=r.b["D"], effect_pct=pct(r.b["D"]), se_metro=t["se"],
                     p_two_metro=t["p_two"], ci_lo_pct=pct(t["lo"]), ci_hi_pct=pct(t["hi"]), clusters=t["G"], n=r.n,
                     post_vs_2019_pct=float(city_idx[c][city_idx.index >= pd.Period("2023-05", "M")].mean()),
                     ctrl_post_vs_2019_pct=float(ctrl_mean[ctrl_mean.index >= pd.Period("2023-05", "M")].mean())))
r_all, t_all = did(M, M.country == "DE")
est = pd.DataFrame(rows).sort_values("effect_pct")
est.to_csv(RES/"city_estimates.csv", index=False)
pd.concat([city_idx, de_idx.rename("Germany (all cities)"), ctrl_mean.rename("Control countries (mean)")], axis=1)\
  .round(2).rename_axis("month").to_csv(RES/"city_indices.csv")

# ---------- figures ----------
BLUE, GREY, INK, MUTED, GRID = "#257de0", "#8c8c8c", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": MUTED})
sm = lambda s: s.rolling(3, center=True, min_periods=2).mean()
xt = lambda idx: idx.to_timestamp()
eff = est.set_index("city")

f, axs = plt.subplots(4, 4, figsize=(15, 12), sharex=True, sharey=True)
for a, c in zip(axs.flat, cities.index):
    a.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2021-06-01"), color="#f3f3f3", lw=0)
    a.axhline(0, color=MUTED, lw=0.8); a.axvline(pd.Timestamp("2023-05-01"), color=INK, ls="--", lw=0.9)
    a.plot(xt(ctrl_mean.index), sm(ctrl_mean), color=GREY, lw=1.6, label="Control countries (mean)")
    a.plot(xt(city_idx.index), sm(city_idx[c]), color=BLUE, lw=2, label="German city")
    e = eff.loc[c]
    a.set_title(f"{c}  ({int(e.stations)} stations)\nDiD {e.effect_pct:+.1f}%  [{e.ci_lo_pct:+.1f}, {e.ci_hi_pct:+.1f}]",
                loc="left", fontsize=9.5, fontweight="bold")
    a.set_ylim(-35, 20); a.grid(axis="y", color=GRID, lw=0.7); a.set_axisbelow(True)
    for s_ in ("top", "right"): a.spines[s_].set_visible(False)
for a in axs[:, 0]: a.set_ylabel("% vs same month 2019")
h, l = axs.flat[0].get_legend_handles_labels()
f.legend(h, l, loc="upper right", ncol=2, frameon=False, fontsize=10)
f.suptitle("Light-vehicle traffic in each German city vs the control countries", x=0.01, ha="left",
           fontsize=14, fontweight="bold")
f.text(0.01, 0.005, "BASt counters (via the Sensoto API) within 25 km of each city; 3-month averages; dashed line = Deutschlandticket "
       "(May 2023); shaded = COVID. DiD = original Model A, spec 2, with only that city treated; 95% metro-clustered interval "
       "(indicative only).", fontsize=8, color=MUTED)
f.tight_layout(rect=(0, 0.02, 1, 0.96)); f.savefig(FIG/"fig1_cities_grid.png", dpi=180); plt.close(f)

f, a = plt.subplots(figsize=(9, 7))
yy = np.arange(len(est))
a.axvline(0, color=MUTED, lw=1)
a.axvline(pct(r_all.b["D"]), color=BLUE, lw=1, ls=":")
a.text(pct(r_all.b["D"]), -0.9, f" all of Germany {pct(r_all.b['D']):+.1f}%", color=BLUE, fontsize=8.5, va="center")
a.hlines(yy, est.ci_lo_pct, est.ci_hi_pct, color=BLUE, lw=1.5, alpha=0.6)
a.scatter(est.effect_pct, yy, color=BLUE, s=40, zorder=3, edgecolor="white")
a.set_ylim(-1.5, len(est)-0.4); a.set_yticks(yy); a.set_yticklabels([f"{c} ({s})" for c, s in zip(est.city, est.stations)])
a.set_xlabel("Estimated effect on light-vehicle traffic (%), 95% metro-clustered interval")
a.grid(axis="x", color=GRID, lw=0.7); a.set_axisbelow(True)
for s_ in ("top", "right"): a.spines[s_].set_visible(False)
a.set_title("DiD estimate for each German city (vs all control cities)", loc="left", fontweight="bold", fontsize=12)
f.text(0.01, 0.005, "Original Model A, spec 2, one German city treated at a time. Numbers in brackets = stations. "
       "Intervals are indicative: the policy varies only by country.", fontsize=7.5, color=MUTED)
f.tight_layout(rect=(0, 0.03, 1, 1)); f.savefig(FIG/"fig2_city_estimates.png", dpi=200); plt.close(f)

pd.set_option("display.width", 200)
print(est.round(3).to_string(index=False))
print(f"\nAll German cities together: {pct(r_all.b['D']):+.2f}% (check: should match the headline -1.61%)")
