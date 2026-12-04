"""Alternative regression: national car-kilometres instead of traffic-station counts (country-year DiD).

Run:  python scripts/06_car_km_did.py            (uses the saved downloads in data/car_km/raw if they exist)
      python scripts/06_car_km_did.py --refresh  (downloads again; sources are revised, so results can change)
Reads nothing from, and changes nothing in, the station-count analysis (scripts 01-05). It only reuses fe.py.

PLAN. Written 2026-11-30 before any regression on these data. The raw series, their coverage and their flags
HAD been looked at, and the station-count results were known, so this is not a blind pre-registration.

Outcomes (ln; annual; national)
  pkm       MAIN. Passenger-km by car. ITF/OECD; if a country's ITF series fails the rules, its Eurostat
            road_pa_mov series. 2017-2024. Passenger-km = vehicle-km x people per car, and occupancy is often assumed.
  vkm       Car vehicle-km driven on national territory (Eurostat). Closer to traffic, but Germany ends in 2023,
            so the only post year is 2023 (8 of 12 months treated).
  vkm_res   Vehicle-km of resident-registered cars, at home or abroad (Eurostat TER_REGNAT). CHECK ONLY. Germany = KBA,
            estimated from odometer readings at inspections: it barely falls in 2020 and keeps falling to 2023, which looks
            like smoothing over time, so COVID-era falls may carry into the ticket period. KBA's revised method (2025 report)
            is not comparable with these values and is not used.
Why 2017: the German pkm series drops about 5% from 2016 to 2017 without a flag in the ITF data. Earlier years are
used only in a check that shows what happens if this is ignored.

Series rules (the same for every country; based on coverage, flags and obvious errors, never on post-ticket trends)
  1. One source and one definition per country. Sources are never joined within a country.
  2. Values before the last flagged break (B/b) in the window are dropped.
  3. A series fails if any year-to-year change is above 0.5 log points (unit or decimal errors).
  4. Needs at least 2 years in 2017-2019 and every post year (2023 and 2024; only 2023 for vkm).
  5. Main sample: European countries with every specification 2 and 3 control, so all specs use the same countries.

Treatment: D = Germany x share of the year with the ticket (2023 = 8/12, 2024 = 1). The coefficient is the effect of a
  FULL year of the ticket, assuming the effect is proportional to the months covered.
Model: ln(km) = country FE + year FE + b*D + controls. Countries are equally weighted.
  Spec 1: fixed effects only. Spec 2 (PREFERRED): + ln real motor-fuel price (HICP CP0722 / all-items HICP), ln population.
  Spec 3: + unemployment rate, ln real GDP (both could respond to shocks shared with driving, so not preferred).
Samples: B (HEADLINE) = without 2020-22, because annual data cannot separate lockdowns or the 2022 9-euro ticket and
  fuel tax cut. This also matches the project's earlier annual work. A = all years + Germany x 2022.
  HEADLINE = pkm, sample B, spec 2. Everything else is secondary. All results are saved, significant or not.
Inference: the main test is the country placebo ranking (each control treated in turn, Germany left out). Smallest
  one-sided p = 1/(controls+1), which is below 0.05 only with at least 20 controls. Country-clustered SEs are shown for
  reference only: with ONE treated country they are far too small, however many controls there are.
Pre-trends: event study (reference 2019) and a fake 2019 policy using 2017-2019. Only three clean pre-years exist, so
  these tests are weak and cannot confirm parallel trends.
Not included: weather, holidays (only small annual differences), country trends (3 pre-years cannot identify them).
"""
import sys, json, warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pandas as pd, requests
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent)); import fe
BASE = Path(__file__).resolve().parents[1]
DATA = BASE/"data"/"car_km"; RAW = DATA/"raw"; RES = BASE/"results"/"car_km"; FIG = BASE/"graphs"/"car_km"
for p in (RAW, RES, FIG): p.mkdir(parents=True, exist_ok=True)
REFRESH = "--refresh" in sys.argv
pct = lambda b: 100*(np.exp(b)-1)
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 40)

# ---------- 1. download
def cached(name, get):
    f = RAW/name
    if REFRESH or not f.exists():
        r = get(); r.raise_for_status(); f.write_bytes(r.content); print("downloaded", name)
    return f
def eurostat(name, ds, q):
    url = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{ds}?format=JSON&sinceTimePeriod=2012&{q}"
    j = json.loads(cached(name+".json", lambda: requests.get(url, timeout=120)).read_text())
    cats = [list(j["dimension"][d]["category"]["index"]) for d in j["id"]]; st = j.get("status", {}); rows = []
    for k, v in j["value"].items():
        ix = np.unravel_index(int(k), j["size"]); rows.append([c[i] for c, i in zip(cats, ix)]+[v, st.get(k, "")])
    d = pd.DataFrame(rows, columns=j["id"]+["value", "flag"]).rename(columns={"geo": "country", "time": "year"})
    d["year"] = d.year.astype(int); d["country"] = d.country.replace({"UK": "GB", "EL": "GR"})
    return d[["country", "year", "value", "flag"]]
ISO = dict(AUT="AT", BEL="BE", CHE="CH", CZE="CZ", DEU="DE", DNK="DK", ESP="ES", FIN="FI", FRA="FR", GBR="GB", HRV="HR", HUN="HU",
           ISL="IS", ITA="IT", LTU="LT", LVA="LV", MKD="MK", MLT="MT", NLD="NL", NOR="NO", POL="PL", SVK="SK", SVN="SI", SWE="SE",
           AUS="AU", JPN="JP", NZL="NZ", KOR="KR", USA="US")
def itf():
    url = "https://sdmx.oecd.org/public/rest/data/OECD.ITF,DSD_TRENDS@DF_TRENDSPASS,/all?startPeriod=2010&dimensionAtObservation=AllDimensions"
    d = pd.read_csv(cached("itf_passenger.csv", lambda: requests.get(url, timeout=180, headers={"Accept": "application/vnd.sdmx.data+csv; charset=utf-8"})))
    d = d[(d.VEHICLE_TYPE == "CARS") & (d.UNIT_MEASURE == "PASKM") & d.REF_AREA.isin(list(ISO)) & d.OBS_VALUE.notna()]
    return pd.DataFrame(dict(country=d.REF_AREA.map(ISO), year=d.TIME_PERIOD.astype(int), value=d.OBS_VALUE,
                             flag=d.OBS_STATUS.fillna("").replace("A", "").str.lower()))
TN, TA, TR_ = "TERNAT_REGNAT", "TERNAT_REG", "TER_REGNAT"
SRC = {"itf_pkm": itf(), "eurostat_pkm": eurostat("road_pa_mov_car", "road_pa_mov", "vehicle=CAR&unit=MIO_PKM")}
for r in (TN, TA): SRC[f"vehmov_{r}"] = eurostat(f"vehmov_{r}", "road_tf_vehmov", f"vehicle=CAR&regisveh={r}")
for r in (TN, TA, TR_): SRC[f"veh_{r}"] = eurostat(f"veh_{r}", "road_tf_veh", f"vehicle=CAR&mot_nrg=TOTAL&regisveh={r}")
# First source in the list that passes the rules is used (Germany's definition first for vkm).
OUTCOMES = {"pkm": (["itf_pkm", "eurostat_pkm"], [2023, 2024]),
            "vkm": ([f"vehmov_{TN}", f"veh_{TN}", f"vehmov_{TA}", f"veh_{TA}"], [2023]),
            "vkm_res": ([f"veh_{TR_}"], [2023, 2024])}
def ctl():
    g = lambda n, ds, q: eurostat(n, ds, q).set_index(["country", "year"]).value
    c = pd.DataFrame({"fuel": g("hicp_fuel", "prc_hicp_aind", "unit=INX_A_AVG&coicop=CP0722"),
                      "cpi": g("hicp_all", "prc_hicp_aind", "unit=INX_A_AVG&coicop=CP00"),
                      "unemp": g("unemp", "une_rt_a", "age=Y15-74&sex=T&unit=PC_ACT"),
                      "gdp": g("gdp", "nama_10_gdp", "unit=CLV15_MEUR&na_item=B1GQ"),
                      "pop": g("pop", "demo_gind", "indic_de=AVG")})
    c["ln_rfuel"] = np.log(c.fuel/c.cpi); c["ln_pop"] = np.log(c["pop"]); c["ln_gdp"] = np.log(c.gdp)
    return c[["ln_rfuel", "ln_pop", "unemp", "ln_gdp"]].reset_index()
CTL = ctl(); X2 = ["ln_rfuel", "ln_pop"]; X3 = X2+["unemp", "ln_gdp"]

# ---------- 2. build the panels
def check(s, posts, start=2017):
    """Returns (usable series, reason it failed or '')."""
    s = s[s.year.between(start, max(posts))].sort_values("year")
    b = s[s.flag.str.contains("b")].year
    if len(b): s = s[s.year >= b.max()]
    if s.year.between(2017, 2019).sum() < 2: return s, "fewer than 2 years in 2017-2019"+(f" after the {b.max()} break" if len(b) else "")
    if not set(posts) <= set(s.year): return s, "missing a post-ticket year"
    if (s.value <= 0).any() or np.log(s.value).diff().abs().max() > .5: return s, "jump above 0.5 log points (likely data error)"
    return s, ""
def build(outcome, start=2017):
    srcs, posts = OUTCOMES[outcome]; keep, log = [], []
    for c in sorted(set().union(*[set(SRC[s].country) for s in srcs])):
        used = None
        for s in srcs:
            raw = SRC[s][SRC[s].country == c]
            if raw.empty: continue
            x, why = check(raw, posts, start)
            if not why:
                used = s; keep.append(x.assign(source=s)); break
            log.append(dict(outcome=outcome, country=c, source=s, status="failed: "+why))
        if used: log.append(dict(outcome=outcome, country=c, source=used, status="used", years=f"{x.year.min()}-{x.year.max()}",
                                 n_years=len(x), flagged_est_or_prov=int(x.flag.str.contains("e|p").sum())))
    d = pd.concat(keep).merge(CTL, on=["country", "year"], how="left"); d["lny"] = np.log(d.value)
    d["share"] = d.year.map({2023: 8/12, 2024: 1.}).fillna(0.)
    ok = d.groupby("country")[X3].apply(lambda z: z.notna().all().all()); d["main"] = d.country.map(ok)
    return d.assign(outcome=outcome), pd.DataFrame(log)
PAN, LOG = {}, []
for o in OUTCOMES: PAN[o], l = build(o); LOG.append(l)
pd.concat(PAN.values()).to_csv(DATA/"panel_car_km.csv", index=False)
LOG = pd.concat(LOG); LOG.to_csv(RES/"series_selection.csv", index=False)
for o, d in PAN.items():
    m = sorted(set(d[d.main].country)); print(f"\n{o}: {len(m)} countries in the main sample: {' '.join(m)}")
    print("   usable, but missing controls (check only):", sorted(set(d[~d.main].country)))
    if "DE" not in m: raise SystemExit(f"Germany is not in the {o} sample; stopping")

# ---------- 3. model and inference
def samp(d, s): return d[~d.year.isin([2020, 2021, 2022])] if s == "B" else d
def run(d, spec, s, treated="DE", y="lny", dose="share"):
    d = d.copy(); tr = (d.country == treated).astype(float); d["D"] = tr*d[dose]
    xs = ["D"]+{1: [], 2: X2, 3: X3}[spec]
    if s == "A": d["nineX"] = tr*(d.year == 2022); xs.append("nineX")
    if y == "lnpc": xs = [x for x in xs if x != "ln_pop"]
    return fe.fit(d, y, xs, ["country", "year"])
def est(label, d, spec, s="B", **k):
    d = samp(d, s); r = run(d, spec, s, **k); t = fe.test(r, "D", "country"); out = {"DE": t["coef"]}
    for c in sorted(set(d.country)-{"DE"}): out[c] = run(d[d.country != "DE"], spec, s, treated=c, **k).b.get("D", np.nan)
    x = pd.Series(out); bad = list(x.index[x.isna()]); x = x.dropna(); pl = x.drop("DE"); J = len(pl); sd = pl.std(ddof=1)
    # 1e-12 so that ties are counted against Germany; interval and MDE treat the placebo spread as Germany's error (approximate)
    return dict(label=label, sample=s, spec=spec, coef=t["coef"], pct=pct(t["coef"]), n=r.n, countries=r.d.country.nunique(), controls=J,
                se_country=t["se"], p_one_country_UNRELIABLE=t["p_one"], rank_from_lowest=int((x < x["DE"]-1e-12).sum()+1),
                placebo_p_one=(x <= x["DE"]+1e-12).mean(), placebo_p_two=(x.abs() >= abs(x["DE"])-1e-12).mean(), min_p=1/len(x),
                placebo_sd=sd, lo_pct=pct(t["coef"]-stats.t.ppf(.975, J-1)*sd), hi_pct=pct(t["coef"]+stats.t.ppf(.975, J-1)*sd),
                mde_pct=pct(-(stats.t.ppf(.95, J-1)+stats.t.ppf(.8, J-1))*sd), placebo_failed=",".join(bad), dropped=",".join(r.dropped)), x
SHOW = ["label", "sample", "spec", "pct", "lo_pct", "hi_pct", "placebo_p_one", "placebo_p_two", "min_p", "rank_from_lowest", "countries", "n", "mde_pct"]

rows, PL = [], {}
for o in OUTCOMES:
    M = PAN[o][PAN[o].main]
    for s in "BA":
        for sp in (1, 2, 3):
            r, x = est(o, M, sp, s); rows.append(r); PL[f"{o}_{s}{sp}"] = x
main = pd.DataFrame(rows); main["headline"] = (main.label == "pkm") & (main["sample"] == "B") & (main.spec == 2)
main.to_csv(RES/"main_results.csv", index=False); pd.DataFrame(PL).to_csv(RES/"country_placebos.csv")
print("\nMAIN RESULTS (intervals are from the placebo spread)\n", main[SHOW].round(3).to_string(index=False))
P = PAN["pkm"][PAN["pkm"].main]; r = run(samp(P, "B"), 2, "B"); V, G = fe.vcov(r, "country")
pd.DataFrame({"coef": r.b, "se_country_UNRELIABLE_for_D": np.sqrt(np.diag(V))}).to_csv(RES/"headline_coefficients.csv")
print("\nHeadline model, all coefficients\n", pd.read_csv(RES/"headline_coefficients.csv").round(3).to_string(index=False))

# ---------- 4. event study (reference 2019) and fake 2019 policy
def event(d, treated):
    d = d.copy(); ev = [y for y in sorted(d.year.unique()) if y != 2019 and ((d.country == treated) & (d.year == y)).any()]
    for y in ev: d[f"y{y}"] = ((d.country == treated) & (d.year == y)).astype(float)
    b = fe.fit(d, "lny", [f"y{y}" for y in ev]+X2, ["country", "year"]).b
    return pd.Series({y: b.get(f"y{y}", np.nan) for y in ev})
ES, pre = [], []
for o in OUTCOMES:
    M = PAN[o][PAN[o].main]; E = pd.DataFrame({c: event(M if c == "DE" else M[M.country != "DE"], c) for c in sorted(set(M.country))})
    q = E.drop(columns="DE")
    for y in E.index: ES.append(dict(outcome=o, year=y, germany_pct=pct(E.loc[y, "DE"]), placebo_min_pct=pct(q.loc[y].min()), placebo_max_pct=pct(q.loc[y].max()),
                                     share_at_or_below_germany=(E.loc[y].dropna() <= E.loc[y, "DE"]+1e-12).mean()))
    full = E.loc[[2017, 2018]].dropna(axis=1); rms = np.sqrt((full**2).mean())
    f = M[M.year <= 2019].assign(share=lambda z: (z.year == 2019).astype(float)); t, _ = est("x", f, 2)
    pre.append(dict(outcome=o, germany_2017_pct=pct(E.loc[2017, "DE"]), germany_2018_pct=pct(E.loc[2018, "DE"]),
                    share_with_pre_gap_at_least_germany=(rms >= rms["DE"]-1e-12).mean(), fake_2019_pct=t["pct"], fake_2019_placebo_p_two=t["placebo_p_two"]))
ES = pd.DataFrame(ES); ES.to_csv(RES/"event_study.csv", index=False); pre = pd.DataFrame(pre); pre.to_csv(RES/"pretrend_tests.csv", index=False)
print("\nEVENT STUDY vs 2019, spec 2\n", ES.round(3).to_string(index=False)); print("\nPRE-TRENDS\n", pre.round(3).to_string(index=False))

# ---------- 5. robustness of the headline (pkm, sample B, spec 2 unless stated)
R = []; add = lambda lab, d, spec=2, s="B", **k: R.append(est(lab, d, spec, s, **k)[0])
add("Headline", P)
for c in sorted(set(P.country)-{"DE"}): add(f"Leave out {c}", P[P.country != c])
add("2023 counted as fully treated", P.assign(share=(P.year >= 2023)*1.)); add("Without 2023 (2024 vs 2017-19)", P[P.year != 2023])
add("Without 2017 (2018-19 as pre-period)", P[P.year != 2017])
add("Per resident (ln km per person)", P.assign(lnpc=P.lny-P.ln_pop), y="lnpc")
est_c = set(P[P.flag.str.contains("e")].country)-{"DE"}; print("\ncontrols with any value flagged 'estimated':", sorted(est_c))
add("Without controls that have estimated values", P[~P.country.isin(est_c)])
add("ITF series only", P[P.source == "itf_pkm"])
add("Add usable countries without controls (spec 1)", PAN["pkm"], 1); add("Same countries as headline (spec 1)", P, 1)
w, _ = build("pkm", 2013); w = w[w.country.isin(set(P.country))]
add("NOT CREDIBLE: start 2013, ignoring the German 2016/17 break", w)
common = sorted(set(P.country) & set(PAN["vkm"][PAN["vkm"].main].country))
for o in ("pkm", "vkm"): add(f"{o}, same countries, data to 2023", PAN[o][PAN[o].country.isin(common) & (PAN[o].year <= 2023)])
rob = pd.DataFrame(R); rob.to_csv(RES/"robustness.csv", index=False); print("\nROBUSTNESS\n", rob[SHOW].round(3).to_string(index=False))

# ---------- 6. figures
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
def style(a):
    a.grid(axis="y", color=GRID, lw=.8); a.set_axisbelow(True)
    for z in ("top", "right", "left"): a.spines[z].set_visible(False)
NAMES = {"pkm": "Car passenger-km (main)", "vkm": "Car vehicle-km on national territory", "vkm_res": "Resident cars' vehicle-km (check only)"}
f, axs = plt.subplots(1, 3, figsize=(14, 4.8))
for a, o in zip(axs, OUTCOMES):
    M = PAN[o][PAN[o].main]; z = M.pivot(index="year", columns="country", values="value"); z = 100*z/z.loc[2019]
    for i, c in enumerate([c for c in z if c != "DE"]): a.plot(z.index, z[c], color="#c4c4c4", lw=1, label="Control countries" if i == 0 else None)
    a.plot(z.index, z.drop(columns="DE").median(axis=1), color=ORANGE, lw=2, label="Control median"); a.plot(z.index, z["DE"], color=BLUE, lw=2.5, label="Germany")
    a.axvline(2023 - 1/6, color=INK, lw=1, ls="--", label="Ticket starts (May 2023)"); style(a); a.set_title(NAMES[o], loc="left", fontsize=10); a.set_xticks(sorted(z.index))
axs[0].set_ylabel("2019 = 100"); h, l = axs[0].get_legend_handles_labels(); f.legend(h, l, frameon=False, ncol=4, loc="lower center")
f.text(.01, .95, "Each point is an annual total, plotted at its year. May 2023 falls between the 2022 and 2023 points, since 2023 is two-thirds treated.", fontsize=8, color=MUTED)
f.tight_layout(rect=(0, .07, 1, .94)); f.savefig(FIG/"fig1_indexed_car_km.png", dpi=170); plt.close(f)
x = PL["pkm_B2"].sort_values(); f, a = plt.subplots(figsize=(9, 5.5))
a.barh(x.index, pct(x), color=[BLUE if c == "DE" else "#c4c4c4" for c in x.index]); a.axvline(0, color=MUTED, lw=1); style(a)
a.grid(axis="y", visible=False); a.grid(axis="x", color=GRID); a.set_xlabel("Estimated effect of a full ticket year, % (controls: placebo effect, Germany left out)")
a.set_title("Headline model: Germany (blue) vs placebo effects in control countries", loc="left"); f.tight_layout(); f.savefig(FIG/"fig2_placebo_ranking.png", dpi=170); plt.close(f)
print("\nSaved to", RES.relative_to(BASE), "and", FIG.relative_to(BASE))
