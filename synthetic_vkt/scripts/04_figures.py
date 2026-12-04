"""Figures for the synthetic DiD analysis. Run after 03_estimate.py (reads its results)."""
from pathlib import Path
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent)); import sdid

BASE = Path(__file__).resolve().parents[1]; RES, GR = BASE/"results", BASE/"graphs"
BLUE, ORANGE, INK, MUTED, GRID, GREY = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4", "#b5b5b5"
plt.rcParams.update({"font.size": 10.5, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": MUTED})
NAMES = {"DE": "Germany", "AT": "Austria (Vienna)", "CH": "Switzerland (Basel)", "FI": "Finland", "GB": "Great Britain",
         "NO": "Norway", "IE": "Ireland"}
L = pd.read_csv(BASE/"data"/"panel_quarterly.csv"); L["quarter"] = pd.PeriodIndex(L.quarter, freq="Q")
W = L.pivot(index="country", columns="quarter", values="y")
win = [q for q in W.columns if pd.Period("2016Q1") <= q <= pd.Period("2025Q4")]
W = W.loc[W[win].notna().all(axis=1), win]
gap = pd.read_csv(RES/"sdid_gap_path.csv"); gap["quarter"] = pd.PeriodIndex(gap.quarter, freq="Q")
wts = pd.read_csv(RES/"weights.csv"); main = pd.read_csv(RES/"main_results.csv").set_index("estimator")
rob = pd.read_csv(RES/"robustness.csv")
x = lambda idx: pd.PeriodIndex(idx).to_timestamp(how="start") + pd.Timedelta(days=45)


def decorate(ax, ylabel, top=True):
    ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2021-06-01"), color="#f1f1f1", lw=0, zorder=0)
    ax.axvspan(pd.Timestamp("2022-06-01"), pd.Timestamp("2022-09-01"), color="#e6e6e6", lw=0, zorder=0)
    ax.axvline(pd.Timestamp("2023-05-01"), color=INK, lw=1, ls="--", zorder=1)
    if top:
        for a, b, t in [("2020-03-01", "2021-06-01", "COVID-19"), ("2022-06-01", "2022-09-01", "9-euro ticket\n+ Tankrabatt")]:
            ax.text(pd.Timestamp(a)+(pd.Timestamp(b)-pd.Timestamp(a))/2, 1.01, t, transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=8.5, color=MUTED)
        ax.text(pd.Timestamp("2023-05-20"), 1.01, "Deutschlandticket\n(May 2023)", transform=ax.get_xaxis_transform(),
                ha="left", va="bottom", fontsize=8.5, color=INK)
    ax.axhline(0, color=MUTED, lw=1, zorder=1)
    ax.set_ylabel(ylabel); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)


def save(f, name, note):
    f.text(0.01, 0.005, note, fontsize=8, color=MUTED, ha="left", va="bottom")
    f.tight_layout(rect=(0, 0.05, 1, 1)); f.savefig(GR/name, dpi=200); plt.close(f)

# ---- Fig 1: descriptive, every country ----
f, ax = plt.subplots(figsize=(12, 6))
for c in W.index:
    if c == "DE": continue
    ax.plot(x(W.columns), 100*W.loc[c], color=GREY, lw=1.3, zorder=2)
    ax.annotate(c, (x(W.columns)[-1], 100*W.loc[c].iloc[-1]), xytext=(5, 0), textcoords="offset points",
                va="center", fontsize=8.5, color=MUTED)
ax.plot(x(W.columns), 100*W.loc["DE"], color=BLUE, lw=2.5, zorder=3, label="Germany")
ax.plot([], [], color=GREY, lw=1.3, label="Donor countries")
decorate(ax, "Light-vehicle traffic, % vs own 2015-19 seasonal average"); ax.set_ylim(-45, 15)
ax.legend(loc="lower left", frameon=False)
ax.set_title("Light-vehicle traffic by country, quarterly (descriptive)", loc="left", fontweight="bold", fontsize=13, pad=30)
save(f, "fig1_countries.png", "Each country's own national source; seasonally adjusted with that country's 2015-2019 quarter means. "
     "AT and CH are city counters (Vienna, Basel). GB = DfT vehicle-km.")

# ---- Fig 2: Germany vs synthetic Germany (SDID) ----
om = wts[(wts.estimator == "sdid") & (wts.type == "unit")].set_index("name").weight
lam = wts[(wts.estimator == "sdid") & (wts.type == "time")]
G = W.drop(columns=[pd.Period("2023Q2")])
synth = om @ G.loc[om.index]
pre = [q for q in G.columns if q < pd.Period("2023Q2")]
shift = (pd.Series(lam.weight.values, index=pd.PeriodIndex(lam.name, freq="Q")) * (G.loc["DE", pre]-synth[pre])).sum()
f, ax = plt.subplots(figsize=(12, 6))
ax.plot(x(G.columns), 100*G.loc["DE"], color=BLUE, lw=2.5, marker="o", ms=4, mec="white", label="Germany", zorder=3)
ax.plot(x(G.columns), 100*(synth+shift), color=ORANGE, lw=2, ls="--", marker="s", ms=4, mec="white",
        label="Synthetic Germany (weighted donors + fixed level gap)", zorder=3)
decorate(ax, "Light-vehicle traffic, % vs 2015-19 seasonal average"); ax.set_ylim(-45, 15)
ax.legend(loc="lower left", frameon=False)
e = main.loc["sdid"]
ax.set_title(f"Germany vs synthetic Germany: SDID effect {e.effect_pct:+.1f}% (placebo p = {e.placebo_p_one_sided:.2f})",
             loc="left", fontweight="bold", fontsize=13, pad=30)
save(f, "fig2_germany_vs_synthetic.png", "Synthetic DiD (Arkhangelsky et al. 2021). 2023 Q2 (partly treated) left out. "
     "Donor weights: " + ", ".join(f"{k} {v:.2f}" for k, v in om.sort_values(ascending=False).items()))

# ---- Fig 3: gap path, Germany vs placebo countries ----
f, ax = plt.subplots(figsize=(12, 6))
for c in [d for d in W.index if d != "DE"]:
    donors = [d for d in W.index if d not in ("DE", c)]
    M = G.loc[donors+[c]]; T0 = len(pre)
    r = sdid.estimate(M.to_numpy(), len(donors), T0, "sdid")
    ax.plot(x(G.columns), 100*sdid.gap_path(M.to_numpy(), len(donors), T0, r), color=GREY, lw=1.2, zorder=2)
ax.plot([], [], color=GREY, lw=1.2, label="Each donor treated as a placebo")
ax.plot(x(gap.quarter), 100*gap.gap, color=BLUE, lw=2.5, marker="o", ms=4, mec="white", label="Germany", zorder=3)
decorate(ax, "Gap vs synthetic (log points x 100)")
ax.legend(loc="lower left", frameon=False)
ax.set_title("Gap between each country and its synthetic version", loc="left", fontweight="bold", fontsize=13, pad=30)
save(f, "fig3_gaps_placebos.png", "A real effect would show Germany's line falling below the grey placebo lines after May 2023.")

# ---- Fig 4: weights ----
f, axs = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.6]})
u = wts[wts.type == "unit"].pivot(index="name", columns="estimator", values="weight")[["sdid", "sc"]]
u = u.sort_values("sdid"); yy = np.arange(len(u))
axs[0].barh(yy+0.2, u.sdid, height=0.38, color=BLUE, label="Synthetic DiD")
axs[0].barh(yy-0.2, u.sc, height=0.38, color=ORANGE, label="Synthetic control")
axs[0].set_yticks(yy); axs[0].set_yticklabels([NAMES.get(c, c) for c in u.index]); axs[0].set_xlabel("Donor weight")
axs[0].legend(frameon=False, loc="lower right"); axs[0].set_title("Donor-country weights", loc="left", fontweight="bold")
axs[1].bar(x(pd.PeriodIndex(lam.name, freq="Q")), lam.weight, width=70, color=BLUE)
axs[1].set_ylabel("Time weight"); axs[1].set_title("SDID pre-period time weights", loc="left", fontweight="bold")
for a in axs:
    a.grid(axis="x" if a is axs[0] else "y", color=GRID, lw=0.8); a.set_axisbelow(True)
    for s in ("top", "right"): a.spines[s].set_visible(False)
save(f, "fig4_weights.png", "Time weights show which pre-treatment quarters SDID uses as the 'before' period.")

# ---- Fig 5: robustness ----
r = rob.dropna(subset=["effect_pct"]).iloc[::-1]
f, ax = plt.subplots(figsize=(10, 0.42*len(r)+1.5))
yy = np.arange(len(r))
ax.axvline(0, color=MUTED, lw=1)
ax.scatter(r.effect_pct, yy, color=[BLUE if s == "Main (SDID)" else INK for s in r.spec], s=45, zorder=3)
for yv, (e, p) in enumerate(zip(r.effect_pct, r.placebo_p_one_sided)):
    ax.annotate(f"{e:+.1f}%  (p={p:.2f})", (e, yv), xytext=(8, 0), textcoords="offset points", va="center", fontsize=8.5)
ax.set_yticks(yy); ax.set_yticklabels(r.spec); ax.set_xlabel("Estimated effect on light-vehicle traffic (%)")
ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
lim = max(5, np.ceil(r.effect_pct.abs().max()+3)); ax.set_xlim(-lim, lim)
ax.set_title("Robustness: every specification", loc="left", fontweight="bold", fontsize=13)
save(f, "fig5_robustness.png", "p = one-sided country-placebo p-value (share of countries with an effect at least as negative as Germany's).")
print("figures written")
