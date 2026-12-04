"""Figure: German rail ridership vs German car traffic, 2015 onward. Descriptive only; makes no treatment estimates.

Rail: Eurostat rail_pa_quartal (passengers and passenger-km, Germany, quarterly). "Detailed reporting" covers the
large rail operators (long-distance and regional rail), not S-Bahn-only operators, U-Bahn, tram or bus.
Car traffic: the project's station panel, Germany only, same sample rules as 04_estimate.py
(measure car_group, coverage >= 70%, outliers dropped). Monthly level = month effect from a station + month
fixed-effect model on ln(light vehicles per day), so changes in which stations report do not move the series.

Both series are shown as % of the SAME quarter of 2019, which removes seasonality and puts them on one axis.
"""
from pathlib import Path
import numpy as np, pandas as pd, requests
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[1]
RAW = BASE/"data"/"rail"; RAW.mkdir(parents=True, exist_ok=True)
OUT = BASE/"graphs"/"rail"; OUT.mkdir(parents=True, exist_ok=True)
RAIL_CSV = RAW/"eurostat_rail_pa_quartal_DE.csv"

# ---------- rail (download once, then cached) ----------
if not RAIL_CSV.exists():
    url = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/rail_pa_quartal"
    j = requests.get(url, params={"geo": "DE", "format": "JSON", "lang": "EN"}, timeout=60).json()
    t = j["dimension"]["time"]["category"]["index"]; u = j["dimension"]["unit"]["category"]["index"]; nt = len(t)
    rows = [{"quarter": tt, "unit": uu, "value": j["value"].get(str(ui*nt+ti))} for uu, ui in u.items() for tt, ti in t.items()]
    pd.DataFrame(rows).dropna().to_csv(RAIL_CSV, index=False)
rail = pd.read_csv(RAIL_CSV).pivot(index="quarter", columns="unit", values="value")
rail.index = pd.PeriodIndex(rail.index.str.replace("-", ""), freq="Q")
rail = rail[rail.index.year >= 2015]

# ---------- car traffic (Germany, station + month FE) ----------
P = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
D = P[(P.country == "DE") & (P.measure == "car_group") & P.in70 & ~P.outlier].dropna(subset=["lncars"]).copy()
y = D.lncars.to_numpy(); s = pd.factorize(D.sid)[0]; m, months = pd.factorize(D.month, sort=True)
a = np.zeros(s.max()+1); g = np.zeros(m.max()+1)
for _ in range(500):                                   # alternating projections for y = a_station + g_month
    g_new = np.bincount(m, y-a[s])/np.bincount(m); a = np.bincount(s, y-g_new[m])/np.bincount(s)
    if np.abs(g_new-g).max() < 1e-10: g = g_new; break
    g = g_new
car_m = pd.Series(np.exp(g), index=pd.PeriodIndex(months, freq="M"))
n_st = D.groupby("month").sid.nunique()
car_q = car_m.groupby(car_m.index.asfreq("Q")).mean()
full = car_m.groupby(car_m.index.asfreq("Q")).size() == 3
car_q = car_q[full]                                    # complete quarters only

# ---------- index: % of same quarter in 2019 ----------
def vs2019(x):
    base = {q.quarter: x[q] for q in x.index if q.year == 2019}
    return pd.Series({q: 100*x[q]/base[q.quarter] for q in x.index})
S = pd.DataFrame({"rail_pas": vs2019(rail["THS_PAS"]), "rail_pkm": vs2019(rail["MIO_PKM"]), "car": vs2019(car_q)})
S.index.name = "quarter"
S = S[S.index.year <= 2025]                          # figure ends in 2025 Q4
S.round(2).to_csv(BASE/"results"/"rail_vs_car_index.csv")

# ---------- plot ----------
BLUE, RED, INK, MUTED, GRID = "#257de0", "#ec4647", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 10.5, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": MUTED})
f, ax = plt.subplots(figsize=(12, 6.2))
x = lambda idx: idx.to_timestamp(how="start") + pd.Timedelta(days=45)   # plot at mid-quarter

def shade(a, b, label, color):
    ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=color, lw=0, zorder=0)
    ax.text(pd.Timestamp(a) + (pd.Timestamp(b)-pd.Timestamp(a))/2, 1.01, label, transform=ax.get_xaxis_transform(),
            ha="center", va="bottom", fontsize=9, color=MUTED)
shade("2020-03-01", "2021-06-01", "COVID-19", "#f1f1f1")
shade("2022-06-01", "2022-09-01", "9-euro\nticket", "#e8e8e8")
ax.axvline(pd.Timestamp("2023-05-01"), color=INK, lw=1, ls="--", zorder=1)
ax.text(pd.Timestamp("2023-05-20"), 1.01, "Deutschlandticket\n(May 2023)", transform=ax.get_xaxis_transform(),
        ha="left", va="bottom", fontsize=9, color=INK)
ax.axhline(100, color=MUTED, lw=1, zorder=1)

series = [("car", "Car traffic (light vehicles at German counters)", RED, "o", "-"),
          ("rail_pkm", "Rail passenger-km", BLUE, "D", "-"),
          ("rail_pas", "Rail passengers (trips)", BLUE, "s", "--")]
for col, lab, c, mk, ls in series:
    z = S[col].dropna()
    ax.plot(x(z.index), z.values, color=c, lw=2, ls=ls, marker=mk, ms=5, mec="white", mew=1, label=lab, zorder=3)
    q = z.index[-1]
    ax.annotate(f"{z.iloc[-1]:.0f}", (x(pd.PeriodIndex([q]))[0], z.iloc[-1]), xytext=(8, {"car": -7, "rail_pas": 7}.get(col, 0)),
                textcoords="offset points", va="center", fontsize=9, color=INK)

ax.set_ylabel("% of the same quarter in 2019 (2019 = 100)")
ax.set_ylim(30, 130)
ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(loc="lower left", frameon=False, fontsize=9.5)
f.suptitle("Germany: rail ridership vs car traffic, 2015-2025", x=0.06, ha="left", fontsize=14, fontweight="bold", y=0.985)
f.text(0.06, 0.005, "Rail: Eurostat rail_pa_quartal (large operators; excludes U-Bahn, tram, bus). Car traffic: BASt counters near large metros,\n"
       f"station + month fixed effects ({D.sid.nunique()} stations). Each quarter is compared with the same quarter of 2019.", fontsize=8, color=MUTED, ha="left", va="bottom")
f.tight_layout(rect=(0, 0.05, 1, 0.97))
f.savefig(OUT/"fig1_rail_vs_car.png", dpi=200)
print(S.round(1).to_string())
