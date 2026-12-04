"""Germany (all 16 cities grouped) vs each of the 14 control cities separately. Descriptive only.

Each series = month effect from y = station FE + month FE within that group (so changes in which stations report
do not move it), shown as % vs the same calendar month of 2019. Same sample as the main DiD (car_group,
coverage >= 70%, outliers dropped). Lines are 3-month centred averages.
Also reports, per control city, the change in the Germany-minus-city gap: mean May 2023-Dec 2025 minus mean 2016-2019
(a simple descriptive DiD, no controls)."""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[1]
RES = BASE/"results"/"german_cities"; FIG = BASE/"graphs"/"german_cities"
RES.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
P0 = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
M = P0[(P0.measure == "car_group") & P0.in70 & ~P0.outlier].copy()
NAME = {"AT": "Austria", "CH": "Switzerland", "FI": "Finland", "GB": "England", "NO": "Norway"}


def index(d):
    s = pd.factorize(d.sid)[0]; m, months = pd.factorize(d.month, sort=True); v = d.lncars.to_numpy()
    a = np.zeros(s.max()+1); g = np.zeros(m.max()+1)
    for _ in range(3000):
        gn = np.bincount(m, v-a[s])/np.bincount(m); a = np.bincount(s, v-gn[m])/np.bincount(s)
        if np.abs(gn-g).max() < 1e-10: g = gn; break
        g = gn
    x = pd.Series(g, index=pd.PeriodIndex(months, freq="M"))
    base = x[x.index.year == 2019]; base.index = base.index.month
    return 100*(np.exp(x-base.loc[x.index.month].values)-1)


de = index(M[M.country == "DE"])
C = M[M.country != "DE"]
cities = C.groupby(["country", "metro"]).sid.nunique().reset_index().sort_values(["country", "metro"])
idx = {r.metro: index(C[C.metro == r.metro]) for r in cities.itertuples()}

post = lambda s: s[s.index >= pd.Period("2023-05", "M")].mean()
pre = lambda s: s[(s.index.year >= 2016) & (s.index.year <= 2019)].mean()
rows = []
for r in cities.itertuples():
    gap = (de - idx[r.metro]).dropna()
    rows.append(dict(city=r.metro, country=r.country, stations=r.sid, germany_post=post(de), city_post=post(idx[r.metro]),
                     gap_pre_2016_19=pre(gap), gap_post=post(gap), change_in_gap=post(gap)-pre(gap)))
tab = pd.DataFrame(rows); tab.round(2).to_csv(RES/"germany_vs_control_cities.csv", index=False)
pd.concat([de.rename("Germany (16 cities)")]+[s.rename(c) for c, s in idx.items()], axis=1).round(2)\
  .rename_axis("month").to_csv(RES/"germany_vs_control_cities_index.csv")

BLUE, RED, INK, MUTED, GRID = "#257de0", "#ec4647", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": MUTED})
sm = lambda s: s.rolling(3, center=True, min_periods=2).mean()
xt = lambda s: s.index.to_timestamp()
f, axs = plt.subplots(4, 4, figsize=(15, 12), sharex=True, sharey=True)
for a, r in zip(axs.flat, tab.itertuples()):
    a.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2021-06-01"), color="#f3f3f3", lw=0)
    a.axhline(0, color=MUTED, lw=0.8); a.axvline(pd.Timestamp("2023-05-01"), color=INK, ls="--", lw=0.9)
    a.plot(xt(de), sm(de), color=BLUE, lw=1.8, label="Germany (16 cities grouped)")
    s = idx[r.city]; a.plot(xt(s), sm(s), color=RED, lw=1.8, label="Control city")
    a.set_title(f"{r.city}, {NAME[r.country]} ({r.stations} st.)\nGap change after ticket: {r.change_in_gap:+.1f} pts",
                loc="left", fontsize=9.5, fontweight="bold")
    a.set_ylim(-40, 20); a.grid(axis="y", color=GRID, lw=0.7); a.set_axisbelow(True)
    for s_ in ("top", "right"): a.spines[s_].set_visible(False)
for a in axs.flat[len(tab):]: a.set_visible(False)
for a in axs[:, 0]: a.set_ylabel("% vs same month 2019")
for a in axs.flat[len(tab)-4:len(tab)]: a.tick_params(labelbottom=True)
h, l = axs.flat[0].get_legend_handles_labels()
f.legend(h, l, loc="lower right", bbox_to_anchor=(0.97, 0.12), frameon=False, fontsize=11)
f.suptitle("Germany (all 16 cities grouped) vs each control city: light-vehicle traffic", x=0.01, ha="left",
           fontsize=14, fontweight="bold")
f.text(0.01, 0.005, "3-month averages; dashed line = Deutschlandticket (May 2023); shaded = COVID. Gap change = (Germany minus city) "
       "averaged May 2023-Dec 2025, minus the same gap in 2016-2019, in percentage points.\nNegative = Germany fell relative to "
       "that city. Descriptive only, no controls. Vienna starts 2016, English cities 2017.", fontsize=8, color=MUTED)
f.tight_layout(rect=(0, 0.03, 1, 0.96)); f.savefig(FIG/"fig3_germany_vs_control_cities.png", dpi=180); plt.close(f)
print(tab.round(2).to_string(index=False))

# ---------- single chart: Germany vs every control city on one axis ----------
CCOL = {"GB": "#ec4647", "NO": "#00b894", "FI": "#6a4ce2", "AT": "#f2a600", "CH": "#ee7fac"}
f, a = plt.subplots(figsize=(13, 7.5))
a.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2021-06-01"), color="#f3f3f3", lw=0, zorder=0)
a.axvspan(pd.Timestamp("2022-06-01"), pd.Timestamp("2022-09-01"), color="#e9e9e9", lw=0, zorder=0)
a.axhline(0, color=MUTED, lw=0.8); a.axvline(pd.Timestamp("2023-05-01"), color=INK, ls="--", lw=1)
for txt, x0, ha in (("COVID-19", "2020-03-15", "left"), ("9-euro ticket", "2022-06-01", "left"), ("Deutschlandticket", "2023-05-20", "left")):
    a.text(pd.Timestamp(x0), 1.01, txt, transform=a.get_xaxis_transform(), fontsize=8.5, color=MUTED if txt != "Deutschlandticket" else INK, ha=ha, va="bottom")
ends = []
for r in tab.itertuples():
    s = sm(idx[r.city]).dropna()
    a.plot(xt(s), s, color=CCOL[r.country], lw=1.1, alpha=0.8, zorder=2)
    ends.append([r.city, s.iloc[-1], CCOL[r.country], s.index[-1]])
s = sm(de).dropna()
a.plot(xt(s), s, color=BLUE, lw=3.2, zorder=4, label="Germany (16 cities grouped)")
ends.append(["GERMANY", s.iloc[-1], BLUE, s.index[-1]])
# spread the end labels so they do not overlap (minimum gap in data units)
ends.sort(key=lambda e: e[1]); gap = 1.15; ys = [e[1] for e in ends]
for i in range(1, len(ys)): ys[i] = max(ys[i], ys[i-1]+gap)
shift = (np.mean([e[1] for e in ends]) - np.mean(ys)); ys = [y+shift for y in ys]
xend = pd.Timestamp("2026-01-15"); xlab = pd.Timestamp("2026-05-01")
for (name, y0, col, _), y in zip(ends, ys):
    a.plot([xend, xlab], [y0, y], color=col, lw=0.6, alpha=0.7)
    a.text(xlab+pd.Timedelta(days=15), y, name, color=INK if name != "GERMANY" else BLUE, fontsize=8.5 if name != "GERMANY" else 10,
           fontweight="bold" if name == "GERMANY" else "normal", va="center")
a.set_xlim(pd.Timestamp("2015-01-01"), pd.Timestamp("2027-06-01")); a.set_ylim(-45, 15)
a.set_ylabel("Light-vehicle traffic, % vs same month of 2019 (3-month average)")
a.grid(axis="y", color=GRID, lw=0.7); a.set_axisbelow(True)
for s_ in ("top", "right"): a.spines[s_].set_visible(False)
handles = [plt.Line2D([], [], color=BLUE, lw=3.2, label="Germany (16 cities grouped)")] + \
          [plt.Line2D([], [], color=CCOL[c], lw=1.5, label=f"{NAME[c]} ({', '.join(tab[tab.country == c].city) if c != 'GB' else '10 cities'})")
           for c in ["GB", "NO", "FI", "AT", "CH"]]
a.legend(handles=handles, loc="lower left", frameon=False, fontsize=9)
a.set_title("Germany vs each of the 14 control cities", loc="left", fontweight="bold", fontsize=14, pad=22)
f.text(0.01, 0.005, "Each line = month effect from a station + month fixed-effect model within that city, % vs the same month of 2019. "
       "Control cities coloured by country. Vienna starts 2016, English cities 2017. Lower COVID values cut off at -45%.",
       fontsize=8, color=MUTED)
f.tight_layout(rect=(0, 0.02, 1, 1)); f.savefig(FIG/"fig4_germany_vs_control_cities_one_chart.png", dpi=200); plt.close(f)
