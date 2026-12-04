"""All estimates, inference, robustness checks and figures. Design: ANALYSIS_PLAN.md."""
import warnings; warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent)); import fe
BASE = Path(__file__).resolve().parents[1]; RES = BASE/"results"; FIG = BASE/"graphs"
P0 = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
P0["cm"] = P0.country+"_"+P0.moy.astype(str); P0["t"] = (P0.year-2015)*12+P0.moy-1; T0 = (2023-2015)*12+4
P0["cluster_metro"] = P0.country+"_"+P0.metro
CTRL = ["ln_fuel","temp","precip","pubhol"]
pct = lambda b: 100*(np.exp(b)-1)
MAIN = P0[(P0.measure == "car_group") & P0.in70 & ~P0.outlier].copy()

def sample(d, s):
    return {"A": d, "B": d[~d.year.isin([2020,2021,2022])], "C": d[d.year >= 2022]}[s]
def run(d, spec, treated="DE", y="lncars", weight=None, T=T0, extra=(), nine=True):
    d = d.copy(); tr = (d.country == treated).astype(float); d["D"] = tr*(d.t >= T); xs = ["D"]; fes = ["sid","month"]
    if spec >= 2:
        d["nineX"] = tr*d.nine; xs += CTRL+(["nineX"] if nine else []); fes += ["cm"]
    if spec == 3: xs += ["unemp","frost"]
    return fe.fit(d, y, xs+list(extra), fes, weight)
def eqw(d):
    d = d.copy(); d["w"] = 1/d.groupby(["country","month"]).sid.transform("count"); d["w"] *= len(d)/d.w.sum(); return d
def placebo(d, spec, **k):
    """Country placebo test: treat each control in turn, leaving Germany out."""
    out = {"DE": run(d, spec, **k).b.get("D", np.nan)}; ctl = sorted(set(d.country)-{"DE"})
    for c in ctl:
        try: out[c] = run(d[d.country != "DE"], spec, treated=c, **k).b.get("D", np.nan)
        except Exception as e: print("  placebo failed", c, repr(e)[:80]); out[c] = np.nan
    s = pd.Series(out).dropna(); pl = s.drop("DE"); n = len(s); J = len(pl)
    sd = pl.std(ddof=1) if J > 1 else np.nan; df = J-1; tc = stats.t.ppf(.975, df) if df > 0 else np.nan
    return s, dict(perm_p_one=(s <= s["DE"]).mean(), perm_p_two=(s.abs() >= abs(s["DE"])).mean(), min_p=1/n, n_placebo=J, placebo_sd=sd,
                   pl_lo=s["DE"]-tc*sd, pl_hi=s["DE"]+tc*sd, mde_placebo_pct=pct(-(stats.t.ppf(.95, df)+stats.t.ppf(.8, df))*sd) if df > 0 else np.nan)
def summarise(label, d, spec, place=True, **k):
    r = run(d, spec, **k)
    if "D" not in r.names: return dict(label=label, spec=spec, note="treatment not identified", n=r.n)
    row = dict(label=label, spec=spec, coef=r.b["D"], pct=pct(r.b["D"]), n=r.n, stations=r.d.sid.nunique(), countries=",".join(sorted(r.d.country.unique())), dropped=",".join(r.dropped))
    for nm, c in (("station","sid"),("metro","cluster_metro"),("country","country")):
        t = fe.test(r, "D", c); row.update({f"{x}_{nm}": t[x] for x in ("se","p_one","p_two","lo","hi","G")})
    df = row["G_metro"]-1; row["mde_metro_pct"] = pct(-(stats.t.ppf(.95, df)+stats.t.ppf(.8, df))*row["se_metro"])
    if place: row.update(placebo(d, spec, **k)[1])
    return row
def save(rows, name):
    x = pd.DataFrame(rows); x.to_csv(RES/f"{name}.csv", index=False); return x
def show(x, cols=("label","spec","pct","se_metro","p_one_metro","p_two_metro","lo_metro","hi_metro","perm_p_one","n","stations")):
    print(x[[c for c in cols if c in x]].round(4).to_string(index=False), flush=True)

# ---------- 1. descriptives
g = MAIN.assign(period=np.where(MAIN.post == 1, "post", "pre"))
s = g.groupby(["country","period"]).agg(mean=("cars","mean"), median=("cars","median"), sd=("cars","std"), station_months=("cars","size"), stations=("sid","nunique"))
s.round(1).to_csv(RES/"descriptives.csv"); print(s.round(0).to_string())
h = MAIN[MAIN.year.isin([2019,2024])].groupby(["country","sid","year"]).lncars.agg(["mean","size"]).reset_index(); h = h[h["size"] >= 10]
h = h.pivot_table(index=["country","sid"], columns="year", values="mean").dropna()
raw = pd.DataFrame({"mean_pct_change_2019_2024": pct((h[2024]-h[2019]).groupby("country").mean()), "stations": h.groupby("country").size()})
raw.round(2).to_csv(RES/"raw_change_2019_2024.csv"); print("\nRaw change 2019->2024, same stations:\n", raw.round(2).to_string())

# ---------- 2. main table; the placebo test is run for every model
rows = []
for m in "ABC":
    for sp in (1,2,3): rows.append({"model": m, **summarise(f"Model {m}", sample(MAIN, m), sp)})
    rows.append({"model": m, **summarise(f"Model {m}, spec 2 on spec 3's observations", sample(MAIN, m).dropna(subset=["unemp"]), 2)})
main = save(rows, "main_results"); print("\nMAIN"); show(main)
r2 = run(MAIN, 2); V, G = fe.vcov(r2, "cluster_metro")
pd.DataFrame({"coef": r2.b, "se_metro": np.sqrt(np.diag(V)), "p_two_metro": 2*stats.t.sf(abs(r2.b/np.sqrt(np.diag(V))), G-1)}).to_csv(RES/"preferred_coefficients.csv")
print("\nPreferred model, all coefficients:\n", pd.read_csv(RES/"preferred_coefficients.csv").round(4).to_string(index=False))
pl = {}
for m in "ABC":
    for sp in (1,2): pl[f"{m}{sp}"] = placebo(sample(MAIN, m), sp)[0]
pl = pd.DataFrame(pl); pl.to_csv(RES/"country_placebos.csv"); print("\nPLACEBO COEFFICIENTS (log points)\n", pl.round(4).to_string())

# ---------- 3. cyclic time permutation, with the null (no treatment term) imposed
def cyc(d):
    r = fe.fit(d.assign(nineX=(d.country == "DE")*d.nine), "lncars", CTRL+["nineX"], ["sid","month","cm"])
    e = r.d.assign(e=r.resid).groupby(["t","country"]).e.mean().unstack()
    gap = (e["DE"]-e.drop(columns="DE").mean(axis=1)).dropna(); post = gap.index.to_numpy() >= T0; v = gap.to_numpy()
    st = [(lambda x: x[post].mean()-x[~post].mean())(np.roll(v, k)) for k in range(len(v))]
    return dict(stat=st[0], p_one=np.mean(np.array(st) <= st[0]+1e-12), p_two=np.mean(np.abs(st) >= abs(st[0])-1e-12), n_months=len(v))
tp = save([{"model": m, **cyc(sample(MAIN, m))} for m in "ABC"], "time_permutation"); print("\nTIME PERMUTATION\n", tp.round(4).to_string(index=False))

# ---------- 4. event studies
def event(d, treated, kind):
    d = d.copy(); k = d.t-T0; tr = d.country == treated
    if kind == "month": b = k; ref = -1; fes = ["sid","month"]
    elif kind == "quarter": b = np.floor_divide(k, 3); ref = -1; fes = ["sid","month"]
    else: b = np.floor_divide(k, 12); ref = -1; fes = ["sid","month","cm"]
    d["nineX"] = tr*d.nine; xs = []
    for j in sorted(b[tr].unique()):
        if j != ref: d[f"e{int(j)}"] = (tr & (b == j)).astype(float); xs.append(f"e{int(j)}")
    r = fe.fit(d, "lncars", xs+CTRL+([] if kind == "month" else ["nineX"]), fes)   # nineX = 3 of the monthly dummies
    V, G = fe.vcov(r, "cluster_metro"); ev = [x for x in r.names if x[0] == "e" and x[1:].lstrip("-").isdigit()]
    o = pd.DataFrame({"k":[int(x[1:]) for x in ev], "coef":r.b[ev].values, "se":np.sqrt(np.diag(V.loc[ev, ev]))})
    c = stats.t.ppf(.975, G-1); o["lo"] = o.coef-c*o.se; o["hi"] = o.coef+c*o.se
    lead = [x for x in ev if int(x[1:]) < -1]; q = len(lead); F = p = np.nan
    if 0 < q < G-1:
        F = r.b[lead]@np.linalg.solve(V.loc[lead, lead], r.b[lead])/q; p = stats.f.sf(F, q, G-1)
    return o, dict(q=q, G=G, F=F, p=p, pre_rms=np.sqrt((o[o.k < -1].coef**2).mean()))
pt = []; ES = {}
for kind in ("month","quarter","year"):
    for m in (("A","B","C") if kind != "year" else ("A",)):
        o, t = event(sample(MAIN, m), "DE", kind); ES[kind, m] = o; o.to_csv(RES/f"event_study_{kind}_{m}.csv", index=False)
        rms = {"DE": t["pre_rms"]}
        for c in sorted(set(sample(MAIN, m).country)-{"DE"}):
            try: rms[c] = event(sample(MAIN, m)[lambda x: x.country != "DE"], c, kind)[1]["pre_rms"]
            except Exception: pass
        x = pd.Series(rms); pt.append(dict(kind=kind, model=m, **t, share_with_rms_at_least_DE=(x >= x["DE"]).mean(), rms_by_country=x.round(3).to_dict()))
d = MAIN[MAIN.t < T0].copy(); d["trend"] = (d.country == "DE")*d.t/12.; d["nineX"] = (d.country == "DE")*d.nine
for lab, dd in (("linear pre-trend, 2015-Apr 2023", d), ("linear pre-trend, 2015-2019", d[d.year <= 2019])):
    r = fe.fit(dd, "lncars", ["trend"]+CTRL+["nineX"], ["sid","month","cm"]); t = fe.test(r, "trend", "cluster_metro")
    pt.append(dict(kind=lab, model="pre", q=1, G=t["G"], coef_per_year=t["coef"], p=t["p_two"]))
pt = save(pt, "pretrend_tests"); print("\nPRE-TREND TESTS\n", pt.round(4).to_string(index=False)); print("\n12-month bins:\n", ES["year","A"].round(4).to_string(index=False))

# ---------- 5. robustness (specification 2 unless stated)
R = []; add = lambda lab, d, spec=2, **k: R.append(summarise(lab, d, spec, **k))
add("Headline (Model A, spec 2)", MAIN)
for c in sorted(set(MAIN.country)-{"DE"}): add(f"Leave out {c}", MAIN[MAIN.country != c])
for c in sorted(set(MAIN.country)-{"DE"}): add(f"Only control {c}", MAIN[MAIN.country.isin(["DE", c])], place=False)
add("Equal weight per country-month", eqw(MAIN), weight="w")
add("Motorways / trunk roads", MAIN[MAIN.road_group == "motorway_trunk"]); add("Other roads", MAIN[MAIN.road_group == "other"])
for y in (2016,2017,2018,2019): add(f"Sample starts {y}", MAIN[MAIN.year >= y])
add("Without calendar-month effects (controls only)", MAIN.assign(cm="x"))
add("Without Germany x 9-euro term", MAIN, nine=False)
add("Stations within 15 km (where distance is known)", MAIN[MAIN.km.isna() | (MAIN.km <= 15)])
car = P0[(P0.measure == "car_group") & ~P0.outlier]
add("Coverage at least 50%", car[car.in50]); add("Coverage at least 90%", car[car.in90])
add("No outlier rule", P0[(P0.measure == "car_group") & P0.in70])
x = MAIN.copy(); x.loc[x.country == "DE", "lncars"] = np.log(x.pkw.where(x.pkw > 0)); add("German outcome = strict Pkw", x)
add("Norway: only months with known coverage", MAIN[~((MAIN.country == "NO") & (MAIN.cov_missing.astype(str) == "True"))])
ext = P0[P0.in70 & ~P0.outlier]
add("Add Paris and Zurich (all vehicles)", ext)
x = ext.copy(); x.loc[x.country == "DE", "lncars"] = np.log(x.kfz.where(x.kfz > 0)); add("Paris, Zurich added; German all vehicles", x)
x = MAIN.copy(); L = []
for c in sorted(x.country.unique())[1:]: x[f"tr_{c}"] = (x.country == c)*x.t/12.; L.append(f"tr_{c}")
add("Country linear trends", x, extra=L, place=False)
# control metros matched on 2017-2019 seasonally adjusted annual changes only
q = MAIN[MAIN.year.between(2017,2019)]; q = q.assign(a=q.lncars-q.groupby(["sid","moy"]).lncars.transform("mean"))
a = q.groupby(["cluster_metro","t"]).a.mean().unstack(0); de = a[[c for c in a if c.startswith("DE_")]].mean(axis=1)
gap = a[[c for c in a if not c.startswith("DE_")]].sub(de, axis=0); rm = np.sqrt((gap**2).mean()).sort_values()
rm.rename("rmse_2017_2019").to_csv(RES/"metro_match.csv"); best = list(rm.index[:int(np.ceil(len(rm)/2))]); print("\nMetros with the best pre-trend fit:", best)
add("Control metros with best 2017-19 fit", MAIN[(MAIN.country == "DE") | MAIN.cluster_metro.isin(best)])
pre = MAIN[MAIN.year <= 2019]
for y in (2017,2018,2019): add(f"Placebo date May {y} (data to 2019)", pre, T=(y-2015)*12+4)
rob = save(R, "robustness"); print("\nROBUSTNESS"); show(rob)
Y = []
for m in "ABC":
    d = sample(MAIN, m).copy(); d["nineX"] = (d.country == "DE")*d.nine
    for y in (2023,2024,2025): d[f"D{y}"] = ((d.country == "DE") & (d.t >= T0) & (d.year == y)).astype(float)
    r = fe.fit(d, "lncars", ["D2023","D2024","D2025"]+CTRL+["nineX"], ["sid","month","cm"])
    for y in (2023,2024,2025):
        t = fe.test(r, f"D{y}", "cluster_metro"); Y.append(dict(model=m, year=y, pct=pct(t["coef"]), **t))
Y = save(Y, "effects_by_year"); print("\nBY YEAR\n", Y[["model","year","pct","se","p_one","lo","hi"]].round(4).to_string(index=False))

# ---------- 6. figures
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "figure.facecolor": "white"})
def ax_(a):
    a.grid(axis="y", color=GRID, lw=.8); a.set_axisbelow(True)
    for z in ("top","right","left"): a.spines[z].set_visible(False)
def fin(f, n): f.tight_layout(); f.savefig(FIG/f"{n}.png", dpi=170); plt.close(f)
def marks(a):
    a.axvspan(pd.Timestamp("2022-06-01"), pd.Timestamp("2022-08-31"), color=MUTED, alpha=.15, lw=0, label="9-euro ticket"); a.axvline(pd.Timestamp("2023-05-01"), color=INK, lw=1, ls="--", label="Deutschlandticket, May 2023")
G_ = MAIN.copy(); G_["date"] = pd.to_datetime(G_.month)
lev = G_.groupby(["country","date"]).cars.mean().unstack(0); f, a = plt.subplots(figsize=(10,4.8))
a.plot(lev.index, lev["DE"], color=BLUE, lw=2, label="Germany"); a.plot(lev.index, lev.drop(columns="DE").mean(axis=1), color=ORANGE, lw=2, label="Controls (equal country weights)")
ax_(a); marks(a); a.set_ylim(0); a.set_ylabel("Light vehicles per day, station mean"); a.legend(frameon=False, ncol=2, loc="lower left"); a.set_title("Average daily light-vehicle traffic (levels shift when stations or countries enter)", loc="left"); fin(f, "fig1_levels")
b = G_[G_.year == 2019].groupby(["sid","moy"]).lncars.mean().rename("base"); X = G_.join(b, on=["sid","moy"]).dropna(subset=["base"])
ix = (100*np.exp((X.lncars-X.base).groupby([X.country, X.date]).mean())).unstack(0); f, a = plt.subplots(figsize=(10,5))
for i, c in enumerate([c for c in ix if c != "DE"]): a.plot(ix.index, ix[c], color="#bdbdbd", lw=1, label="Individual control countries" if i == 0 else None)
a.plot(ix.index, ix.drop(columns="DE").mean(axis=1), color=ORANGE, lw=2, label="Controls (equal country weights)"); a.plot(ix.index, ix["DE"], color=BLUE, lw=2, label="Germany")
ax_(a); marks(a); a.set_ylabel("Same calendar month in 2019 = 100"); a.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5,-.07)); a.set_title("Light-vehicle traffic indexed to 2019, same stations", loc="left"); ix.round(2).to_csv(RES/"indexed_trends.csv"); fin(f, "fig2_indexed")
f, axs = plt.subplots(2, 1, figsize=(10,8.4))
for a, (kk, ti, xl) in zip(axs, (("month","Monthly event study (reference: April 2023); seasonal differences not removed","Months from May 2023"),("year","12-month bins, seasonally adjusted (reference: May 2022-April 2023)","12-month periods from May 2023 (0 = first year)"))):
    o = ES[kk, "A"]; a.axhline(0, color=MUTED, lw=.8); a.axvline(-.5, color=INK, lw=1, ls="--")
    a.errorbar(o.k, pct(o.coef), yerr=[pct(o.coef)-pct(o.lo), pct(o.hi)-pct(o.coef)], fmt="o", ms=3 if kk == "month" else 8, color=BLUE, elinewidth=1, ecolor="#9cc4f2")
    a.plot([-1], [0], "o", mfc="white", mec=INK, ms=6); ax_(a); a.set_title(ti, loc="left"); a.set_xlabel(xl+"; dashed line = May 2023"); a.set_ylabel("Germany vs controls, %")
f.text(.01, .005, "95% intervals use metro-clustered SEs. With one treated country, these intervals are too narrow.", color=MUTED, fontsize=8); f.tight_layout(rect=(0,.02,1,1)); f.savefig(FIG/"fig3_event_study.png", dpi=170); plt.close(f)
z = main[main.coef.notna() & ~main.label.str.contains("observations")].reset_index(drop=True); f, a = plt.subplots(figsize=(10,5.2)); yv = -np.arange(len(z))
a.hlines(yv+.12, pct(z.lo_metro), pct(z.hi_metro), color=BLUE, lw=2, label="Metro-clustered 95% interval"); a.hlines(yv-.14, pct(z.pl_lo), pct(z.pl_hi), color=ORANGE, lw=2, label="Approximate 95% interval from country placebos")
a.plot(z.pct, yv, "o", color=INK, ms=7, label="Estimate"); a.axvline(0, color=MUTED, lw=1); a.set_yticks(yv, [f"Model {m}, spec {int(s)}" for m, s in zip(z.model, z.spec)])
ax_(a); a.grid(axis="y", visible=False); a.grid(axis="x", color=GRID); a.set_xlabel("Estimated effect on light-vehicle traffic, %"); a.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5,-.12), ncol=3); a.set_title("Treatment effect by specification", loc="left"); fin(f, "fig4_specifications")
print("\nfigures and tables written")
