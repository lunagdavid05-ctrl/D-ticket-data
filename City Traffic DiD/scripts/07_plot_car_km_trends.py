"""Figure: car-km trends, Germany vs control countries. Run after 06_car_km_did.py. Makes no new treatment estimates.
Top row: raw data, 2019 = 100. Bottom row: the event study from script 06 (spec 2), recomputed here to get the spread
of the country placebos. The script stops if Germany's values differ from results/car_km/event_study.csv."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent)); import fe
BASE = Path(__file__).resolve().parents[1]
P = pd.read_csv(BASE/"data"/"car_km"/"panel_car_km.csv"); P = P[P.main]
SAVED = pd.read_csv(BASE/"results"/"car_km"/"event_study.csv")
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
NAMES = {"pkm": "Car passenger-km (main outcome)", "vkm": "Car vehicle-km (data end in 2023)"}

def event(d, treated):
    d = d.copy(); ev = [y for y in sorted(d.year.unique()) if y != 2019 and ((d.country == treated) & (d.year == y)).any()]
    for y in ev: d[f"y{y}"] = ((d.country == treated) & (d.year == y)).astype(float)
    b = fe.fit(d, "lny", [f"y{y}" for y in ev]+["ln_rfuel", "ln_pop"], ["country", "year"]).b
    s = pd.Series({y: 100*(np.exp(b[f"y{y}"])-1) for y in ev}); s[2019] = 0.
    return s.sort_index()

plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": MUTED})
f, axs = plt.subplots(2, 2, figsize=(12, 8.6), sharex=True, sharey="row")
for j, o in enumerate(NAMES):
    M = P[P.outcome == o]; z = M.pivot(index="year", columns="country", values="value"); z = 100*z/z.loc[2019]; q = z.drop(columns="DE")
    g = pd.DataFrame({c: event(M if c == "DE" else M[M.country != "DE"], c) for c in z}); pl = g.drop(columns="DE")
    chk = SAVED[SAVED.outcome == o].set_index("year").germany_pct
    if not np.allclose(g.DE[chk.index], chk, atol=1e-6): raise SystemExit(f"{o}: event study does not match script 06; rerun it first")
    for i, (de, ctl) in enumerate(((z.DE, q), (g.DE, pl))):
        a = axs[i, j]; lo, hi = ctl.quantile(.25, axis=1), ctl.quantile(.75, axis=1)
        a.axvspan(2019.5, 2022.5, color="#f1f1f1", lw=0, zorder=0); a.axvline(2022.5, color=INK, lw=1, ls="--", zorder=1)
        a.fill_between(ctl.index, lo, hi, color=ORANGE, alpha=.18, lw=0, label="Middle half of control countries")
        if i == 0: a.plot(ctl.index, ctl.median(axis=1), color=ORANGE, lw=2, marker="s", ms=6, mec="white", label="Control median")
        else: a.axhline(0, color=MUTED, lw=1)
        a.plot(de.index, de, color=BLUE, lw=2.5, marker="o", ms=8, mec="white", label="Germany", zorder=4)
        y = de.index[-1]; a.annotate(f"{de[y]:.1f}" if i == 0 else f"{de[y]:+.1f}%", (y, de[y]), xytext=(9, 0), textcoords="offset points", va="center", color=INK, fontsize=9)
        if i == 0:
            m = ctl.median(axis=1)[y]; a.annotate(f"{m:.1f}", (y, m), xytext=(9, 0), textcoords="offset points", va="center", color=INK, fontsize=9)
        else:
            a.annotate(f"{de[2022]:+.1f}%", (2022, de[2022]), xytext=(0, -15), textcoords="offset points", ha="center", color=INK, fontsize=9)
        a.grid(axis="y", color=GRID, lw=.8); a.set_axisbelow(True); a.spines[["top", "right", "left"]].set_visible(False)
        a.set_xticks(range(2017, 2025)); a.set_xlim(2016.7, 2024.75); a.tick_params(labelbottom=True)
        tr = a.get_xaxis_transform()
        a.text(2021, .98, "2020-22 (left out of\nheadline model)", transform=tr, ha="center", va="top", fontsize=8, color=MUTED)
        a.text(2022.58, .98, "Ticket from\nMay 2023", transform=tr, ha="left", va="top", fontsize=8, color=INK)
    axs[0, j].set_title(f"{NAMES[o]}\nRaw trend, {q.shape[1]} control countries", loc="left", fontsize=11)
    axs[1, j].set_title("Germany's gap vs controls (fuel price and population controls)", loc="left", fontsize=11)
axs[0, 0].set_ylabel("2019 = 100"); axs[1, 0].set_ylabel("Gap compared with 2019, %")
for r in (0, 1): axs[r, 0].margins(y=.18)
h, l = axs[0, 0].get_legend_handles_labels(); k = [l.index(x) for x in ("Germany", "Control median", "Middle half of control countries")]
f.suptitle("Car travel in Germany and control countries", x=.01, ha="left", fontsize=14, fontweight="bold")
f.legend([h[x] for x in k], [l[x] for x in k], frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(.5, .055))
f.text(.01, .008, "Annual data. The dashed line separates 2022 from 2023; the ticket covers 8 of 12 months in 2023. Some controls lack some years, so the mix varies slightly.\n"
       "Bands show the middle half (25th-75th percentile) of controls: raw trends (top) and placebo gaps with Germany left out (bottom). They are not confidence\n"
       "intervals. The bottom row is not scaled to a full ticket year. Sources: ITF/OECD, Eurostat.", fontsize=8, color=MUTED, va="bottom")
f.tight_layout(rect=(0, .095, 1, .985)); out = BASE/"graphs"/"car_km"/"fig3_car_km_trends.png"; f.savefig(out, dpi=170); print("saved", out)
