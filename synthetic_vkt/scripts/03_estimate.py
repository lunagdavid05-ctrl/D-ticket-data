"""Synthetic DiD (main), synthetic control and plain DiD for Germany vs the donor countries. Quarterly.

Main specification (fixed before estimation):
  sample 2016Q1-2025Q4 (balanced; Vienna counters start 2016); pre = 2016Q1-2023Q1;
  2023Q2 dropped (ticket from 1 May = 2 of 3 months treated); post = 2023Q3-2025Q4.
  Outcome: seasonally adjusted ln(light-vehicle traffic) from 02_build_panel.py.
Inference: one treated country, so the main evidence is the placebo ranking (each donor treated in turn).
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import sdid

BASE = Path(__file__).resolve().parents[1]; RES = BASE/"results"
L = pd.read_csv(BASE/"data"/"panel_quarterly.csv"); L["quarter"] = pd.PeriodIndex(L.quarter, freq="Q")
W_SA = L.pivot(index="country", columns="quarter", values="y")
W_LN = L.pivot(index="country", columns="quarter", values="ln_level")
START, END, TREAT, PARTIAL = pd.Period("2016Q1"), pd.Period("2025Q4"), pd.Period("2023Q3"), pd.Period("2023Q2")
win = [q for q in W_SA.columns if START <= q <= END]
complete = W_SA[win].notna().all(axis=1)
if (~complete).any(): print("Dropped (incomplete 2016Q1-2025Q4):", list(complete[~complete].index))
W_SA, W_LN = W_SA[complete], W_LN[complete]
pct = lambda t: 100*(np.exp(t)-1)


def prep(W, treated="DE", donors=None, drop=(), start=START, end=END, first_post=TREAT, keep_partial=False):
    cols = [q for q in W.columns if start <= q <= end and q not in drop and (keep_partial or q != PARTIAL)]
    donors = [c for c in W.index if c != treated and c != "DE"] if donors is None else donors
    M = W.loc[donors+[treated], cols]
    M = M.loc[:, M.notna().all()]
    if M.isna().any().any(): raise ValueError("unbalanced")
    T0 = sum(q < first_post for q in M.columns)
    return M, len(donors), T0


def run(W, kind="sdid", **kw):
    M, N0, T0 = prep(W, **kw)
    r = sdid.estimate(M.to_numpy(), N0, T0, kind)
    r.update(M=M, N0=N0, T0=T0)
    return r


def placebo_rank(W, kind="sdid", donors=None, **kw):
    """Treat each country (Germany and every donor) as treated, with the other donors as controls (Germany never
    a control). Returns taus and the one-sided p = share of countries with an effect <= Germany's."""
    donors = [c for c in W.index if c != "DE"] if donors is None else donors
    taus = {"DE": run(W, kind, treated="DE", donors=donors, **kw)["tau"]}
    for c in donors:
        taus[c] = run(W, kind, treated=c, donors=[d for d in donors if d != c], **kw)["tau"]
    s = pd.Series(taus)
    return s, float((s <= s["DE"]).mean()), float((s.abs() >= abs(s["DE"])).mean())


def pre_rmspe(r):
    g = sdid.gap_path(r["M"].to_numpy(), r["N0"], r["T0"], r)
    return float(np.sqrt(np.mean(g[:r["T0"]]**2))), g


# ---------------- main estimates ----------------
rows, weights = [], []
for kind in ["sdid", "sc", "did"]:
    r = run(W_SA, kind)
    taus, p1, p2 = placebo_rank(W_SA, kind)
    se, _ = sdid.placebo_se(r["M"].to_numpy(), r["N0"], r["T0"], kind)
    rm, g = pre_rmspe(r)
    rows.append({"estimator": kind, "tau": r["tau"], "effect_pct": pct(r["tau"]), "placebo_se": se,
                 "ci95_lo_pct": pct(r["tau"]-1.96*se), "ci95_hi_pct": pct(r["tau"]+1.96*se),
                 "placebo_p_one_sided": p1, "placebo_p_two_sided": p2, "min_possible_p": 1/len(taus),
                 "rank_of_DE_lowest_first": int((taus < taus["DE"]).sum()+1), "n_countries": len(taus),
                 "pre_rmspe": rm, "post_mean_gap": float(g[r["T0"]:].mean()),
                 "n_donors": r["N0"], "pre_quarters": r["T0"], "post_quarters": r["M"].shape[1]-r["T0"]})
    for c, w in zip(r["M"].index[:r["N0"]], r["omega"]):
        weights.append({"estimator": kind, "type": "unit", "name": c, "weight": w})
    if kind == "sdid":
        for q, w in zip(r["M"].columns[:r["T0"]], r["lambda"]):
            weights.append({"estimator": kind, "type": "time", "name": str(q), "weight": w})
        main, main_taus = r, taus
main_tab = pd.DataFrame(rows); main_tab.to_csv(RES/"main_results.csv", index=False)
pd.DataFrame(weights).to_csv(RES/"weights.csv", index=False)
main_taus.rename("tau").to_frame().assign(effect_pct=lambda d: pct(d.tau)).to_csv(RES/"placebo_countries.csv")

# effect by year, from the main SDID gap path
g = sdid.gap_path(main["M"].to_numpy(), main["N0"], main["T0"], main)
gp = pd.Series(g, index=main["M"].columns)
gp.rename("gap").to_frame().assign(gap_pct=lambda d: pct(d.gap)).to_csv(RES/"sdid_gap_path.csv")
by_year = gp[gp.index >= TREAT].groupby(gp[gp.index >= TREAT].index.year).mean()
by_year = pd.DataFrame({"tau": by_year, "effect_pct": pct(by_year)}); by_year.index.name = "year"
by_year.to_csv(RES/"effects_by_year.csv")

# ---------------- robustness (SDID unless stated) ----------------
covid = [q for q in W_SA.columns if pd.Period("2020Q1") <= q <= pd.Period("2022Q4")]
nine = [pd.Period("2022Q2"), pd.Period("2022Q3")]
specs = {
    "Main (SDID)": dict(),
    "Synthetic control": dict(kind="sc"),
    "Plain DiD": dict(kind="did"),
    "2023Q2 counted as treated": dict(keep_partial=True, first_post=PARTIAL),
    "Drop 2020-2022 (COVID, 9-euro, Tankrabatt)": dict(drop=covid),
    "Drop 2022Q2-Q3 only (9-euro, Tankrabatt)": dict(drop=nine),
    "Pre-period 2016-2019 only": dict(drop=covid+[pd.Period("2023Q1")]),
    "Not seasonally adjusted (ln level)": dict(W=W_LN),
    "Without city-only donors (AT, CH)": dict(donors=["FI", "GB", "NO", "IE"]),
    "Post = 2024-2025 only": dict(drop=[pd.Period("2023Q3"), pd.Period("2023Q4")]),
}
for c in [d for d in W_SA.index if d != "DE"]:
    specs[f"Leave out {c}"] = dict(donors=[d for d in W_SA.index if d not in ("DE", c)])
rob = []
for name, s in specs.items():
    s = dict(s); kind = s.pop("kind", "sdid"); W = s.pop("W", W_SA)
    if "donors" in s: s["donors"] = [d for d in s["donors"] if d in W.index]
    try:
        r = run(W, kind, **s)
        taus, p1, p2 = placebo_rank(W, kind, **s)
        rob.append({"spec": name, "estimator": kind, "tau": r["tau"], "effect_pct": pct(r["tau"]),
                    "placebo_p_one_sided": p1, "placebo_p_two_sided": p2, "min_possible_p": 1/len(taus),
                    "n_donors": r["N0"], "pre_quarters": r["T0"], "post_quarters": r["M"].shape[1]-r["T0"]})
    except Exception as e:
        rob.append({"spec": name, "estimator": kind, "error": str(e)})
rob = pd.DataFrame(rob); rob.to_csv(RES/"robustness.csv", index=False)

# ---------------- in-time placebos (fake start dates, pre-COVID data only) ----------------
tp = []
for fake in ["2018Q1", "2018Q3", "2019Q1"]:
    r = run(W_SA, "sdid", end=pd.Period("2019Q4"), first_post=pd.Period(fake), keep_partial=True)
    taus, p1, p2 = placebo_rank(W_SA, "sdid", end=pd.Period("2019Q4"), first_post=pd.Period(fake), keep_partial=True)
    tp.append({"fake_start": fake, "tau": r["tau"], "effect_pct": pct(r["tau"]), "placebo_p_one_sided": p1,
               "pre_quarters": r["T0"], "post_quarters": r["M"].shape[1]-r["T0"]})
tp = pd.DataFrame(tp); tp.to_csv(RES/"placebo_dates.csv", index=False)

pd.set_option("display.width", 200)
print(main_tab.round(4).to_string(index=False))
print("\nWeights:\n", pd.DataFrame(weights).query("type=='unit'").pivot(index="name", columns="estimator", values="weight").round(3))
print("\nPlacebo countries (SDID, %):\n", pct(main_taus).round(2).sort_values().to_string())
print("\nBy year:\n", by_year.round(4))
print("\nRobustness:\n", rob.round(4).to_string(index=False))
print("\nFake start dates:\n", tp.round(4).to_string(index=False))
