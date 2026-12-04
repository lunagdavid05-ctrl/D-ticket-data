"""Figure: German rail ridership vs German car traffic, 2017 Q1 - 2025 Q4. Descriptive only.

Reads results/rail_vs_car_index.csv, written by 08_plot_rail_vs_car.py (run that first):
  rail_pkm, rail_pas = Eurostat rail_pa_quartal, Germany (large rail operators; excludes U-Bahn, tram, bus)
  car                = German BASt counters in the main sample, station + month fixed-effect index
All three are % of the same quarter of 2019, so seasonality is removed and they share one axis.
Output: graphs/rail/fig2_rail_vs_car_2017.png
"""
from pathlib import Path
import pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[1]
S = pd.read_csv(BASE/"results"/"rail_vs_car_index.csv")
S["q"] = pd.PeriodIndex(S.quarter, freq="Q")
S = S[(S.q.dt.year >= 2017) & (S.q.dt.year <= 2025)].set_index("q")
x = S.index.to_timestamp(how="start") + pd.Timedelta(days=45)          # plot at mid-quarter

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
RAIL, CAR = "#257de0", "#f47230"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": MUTED})
f, ax = plt.subplots(figsize=(12, 6.4))

def shade(a, b, label, color):
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    ax.axvspan(a, b, color=color, lw=0, zorder=0)
    ax.text(a + (b - a)/2, 1.01, label, transform=ax.get_xaxis_transform(), ha="center", va="bottom",
            fontsize=9.5, color=MUTED)
shade("2020-03-01", "2021-06-01", "COVID-19", "#f1f1f1")
shade("2022-06-01", "2022-09-01", "9-euro\nticket", "#e6e6e6")
ax.axvline(pd.Timestamp("2023-05-01"), color=INK, lw=1, ls="--", zorder=1)
ax.text(pd.Timestamp("2023-05-25"), 1.01, "Deutschlandticket\n(May 2023)", transform=ax.get_xaxis_transform(),
        ha="left", va="bottom", fontsize=9.5, color=INK)
ax.plot([pd.Timestamp("2017-01-01"), pd.Timestamp("2026-01-01")], [100, 100], color=MUTED, lw=1, zorder=1)

series = [("rail_pkm", "Rail passenger-km", RAIL, "-", "o"),
          ("rail_pas", "Rail passengers (trips)", RAIL, (0, (4, 2)), "s"),
          ("car", "Car traffic (light vehicles)", CAR, "-", "o")]
for col, lab, c, ls, mk in series:
    ax.plot(x, S[col], color=c, lw=2, ls=ls, marker=mk, ms=4.5, mec="white", mew=1, label=lab, zorder=3)

# direct labels at the right end (text in ink, the line carries the colour)
last = x[-1]
for col, lab, dy in [("rail_pkm", "Rail passenger-km", 0), ("rail_pas", "Rail passengers", 7), ("car", "Car traffic", -7)]:
    v = S[col].iloc[-1]
    ax.annotate(f"{lab}  {v:.0f}", (last, v), xytext=(10, dy), textcoords="offset points", va="center",
                fontsize=10, color=INK)

ax.set_xlim(pd.Timestamp("2017-01-01"), pd.Timestamp("2027-01-01"))
ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(2017, 2026)])
ax.set_xticklabels([str(y) for y in range(2017, 2026)])
ax.set_ylim(30, 125)
ax.set_ylabel("% of the same quarter in 2019 (2019 = 100)")
ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(loc="lower left", frameon=False, fontsize=10)

f.suptitle("Germany: rail ridership vs car traffic, 2017-2025", x=0.06, ha="left", fontsize=15,
           fontweight="bold", y=0.99)
f.text(0.06, 0.005, "Rail: Eurostat rail_pa_quartal (large rail operators; excludes U-Bahn, tram and bus). "
       "Car traffic: BASt counting stations in 16 German metro areas,\nstation + month fixed-effect index. "
       "Quarterly; each quarter is compared with the same quarter of 2019.", fontsize=8.5, color=MUTED,
       ha="left", va="bottom")
f.tight_layout(rect=(0, 0.05, 1, 0.985))
out = BASE/"graphs"/"rail"/"fig2_rail_vs_car_2017.png"
f.savefig(out, dpi=200)
print(out)
