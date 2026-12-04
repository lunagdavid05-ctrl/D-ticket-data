"""Build the cleaned station-month panel and sample documentation. Rules: see ANALYSIS_PLAN.md.
Missing is never zero. Flagged outliers stay in the saved panel (column `outlier`)."""
import importlib.util, re, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
BASE = Path(__file__).resolve().parents[1]; RAW = BASE/"data"/"raw"; OUT = BASE/"data"; RES = BASE/"results"; REAL = BASE.parent
sp = importlib.util.spec_from_file_location("dl", Path(__file__).with_name("01_download_traffic.py"))
dl = importlib.util.module_from_spec(sp); sp.loader.exec_module(dl)
SEED = 4555; MIN_DAYS = 15; N_PROXY = 150
MONTHS = pd.period_range("2015-01", "2025-12", freq="M").astype(str)
CAL = pd.DataFrame({"d": pd.date_range("2015-01-01", "2025-12-31")})
CAL["month"] = CAL.d.dt.strftime("%Y-%m"); CAL["dow"] = CAL.d.dt.weekday
W = CAL.groupby(["month","dow"]).size().rename("w").reset_index()

def monthly(d, cols=("cars",)):
    """d: station, date and values for VALID days only -> day-of-week-balanced monthly averages."""
    d = d.copy(); d["date"] = pd.to_datetime(d.date); d["month"] = d.date.dt.strftime("%Y-%m"); d["dow"] = d.date.dt.weekday
    n = d.groupby(["station","month"]).size().rename("n_days")
    g = d.groupby(["station","month","dow"])[list(cols)].mean().reset_index().merge(W, on=["month","dow"])
    out = {}
    for c in cols:
        k = g[c].notna(); out[c] = (g[c]*g.w).where(k).groupby([g.station,g.month]).sum(min_count=1) / g.w.where(k).groupby([g.station,g.month]).sum()
    r = pd.DataFrame(out).join(n).reset_index()
    return r[r.n_days >= MIN_DAYS]

panels, metas = [], []
def add(cc, p, meta, measure, avail):
    if p.empty: print("EMPTY", cc); return
    p = p.copy(); p["country"] = cc; p["station"] = p.station.astype(str)
    meta = meta.copy(); meta["station"] = meta.station.astype(str); meta["country"] = cc
    meta["measure"] = measure; meta["source_months"] = avail
    for d in (p, meta): d["sid"] = cc + "_" + (("Z" if measure == "total" and cc == "CH" else "")) + d.station
    panels.append(p); metas.append(meta); print(f"{cc}/{measure}: {p.sid.nunique()} stations, {len(p)} station-months", flush=True)

# ---- Germany
m = pd.read_csv(RAW/"stations_de.csv", dtype={"code":str})
j = pd.read_csv(RAW/"Jawe2022.csv", sep=";", encoding="latin1", dtype=str); j["code"] = j.DZ_Nr.str.strip().str.zfill(4)
j = j.drop_duplicates("code").set_index("code"); parts = []
for code in m.code:
    f = RAW/"de"/f"{code}.csv.gz"
    if not f.exists(): continue
    d = pd.read_csv(f)
    if not {"PLZ_R1_v","PLZ_R2_v"} <= set(d.columns): continue
    ok = (d.PLZ_R1_c >= .95) & (d.PLZ_R2_c >= .95) & (d.PLZ_R1_v > 0) & (d.PLZ_R2_v > 0)
    r = pd.DataFrame({"station":code, "date":d.date, "cars":d.PLZ_R1_v+d.PLZ_R2_v})
    for k, s in (("pkw","Pkw"),("kfz","KFZ")):
        if {f"{s}_R1_v",f"{s}_R2_v"} <= set(d.columns):
            v = d[f"{s}_R1_v"]+d[f"{s}_R2_v"]; good = (d[f"{s}_R1_c"] >= .95)&(d[f"{s}_R2_c"] >= .95)&(d[f"{s}_R1_v"] > 0)&(d[f"{s}_R2_v"] > 0)
            r[k] = v.where(good)
        else: r[k] = np.nan
    parts.append(r[ok])
de = monthly(pd.concat(parts), ("cars","pkw","kfz"))
m["station"] = m.code; m["road"] = m.code.map(j.Str_Kl.str.strip()+j.Str_Nr.str.strip()); m["road_group"] = np.where(m.code.map(j.Str_Kl).isna(), "unknown", np.where(m.code.map(j.Str_Kl).str.strip()=="A","motorway_trunk","other"))
add("DE", de, m[["station","name","lat","lon","metro","km","road","road_group"]], "car_group", 132)
v = de[de.month.str[:4]=="2022"].groupby("station").kfz.agg(["mean","count"]); v = v[v["count"]==12]
b = pd.to_numeric(j.DTV_Kfz_MobisSo_Q.str.replace(".","",regex=False).str.replace(",",".",regex=False), errors="coerce")
v["bast"] = b.reindex(v.index); v = v[v.bast > 0]; v["ratio"] = v["mean"]/v.bast
print("VALIDATION, DE total vehicles vs BASt Jawe 2022: n", len(v), "median ratio", round(v.ratio.median(),4), "share within 5%", round((v.ratio.sub(1).abs()<.05).mean(),3), "corr", round(v["mean"].corr(v.bast),4))
v.to_csv(RES/"validation_bast_2022.csv")

# ---- Norway (published monthly averages)
s = pd.read_csv(RAW/"stations_no.csv"); parts = []
for c in s.code:
    f = RAW/"no"/f"{c}.csv"
    if f.exists():
        d = pd.read_csv(f)
        if len(d): parts.append(d.assign(station=c))
d = pd.concat(parts); print("NO share of rows with missing coverage, by year:", d.assign(x=d.coverage.isna()).groupby("year").x.mean().round(2).to_dict())
d["month"] = d.year.astype(str)+"-"+d.month.astype(int).astype(str).str.zfill(2); d["cars"] = pd.to_numeric(d.adt, errors="coerce")
d["cov_missing"] = d.coverage.isna(); d = d[(d.cars > 0) & (d.coverage.isna() | (d.coverage >= 50))]
s["ramp"] = s.road.fillna("").str.contains(r"KD\d") | s.name.str.lower().str.contains("rampe|avkj|påkj")
s["station"] = s.code; s["road_group"] = np.where(s.road.fillna("").str.startswith("E"), "motorway_trunk", "other")
keep = set(s[~s.ramp].station); print("NO ramps excluded:", int(s.ramp.sum()))
add("NO", d[d.station.isin(keep)][["station","month","cars","cov_missing"]], s[~s.ramp][["station","name","lat","lon","metro","km","road","road_group"]], "car_group", 132)

# ---- Finland
s = pd.read_csv(RAW/"stations_fi.csv"); parts = []
for f in sorted((RAW/"fi").glob("*.csv")):
    d = pd.read_csv(f, sep=";", encoding="utf-8-sig", dtype=str)
    if d.empty or "yhteensa" not in d: continue
    h = d[[f"{a:02d}_{a+1:02d}" for a in range(6,22)]].apply(pd.to_numeric, errors="coerce").fillna(0)
    tot = pd.to_numeric(d.yhteensa, errors="coerce"); ok = (tot > 0) & ((h == 0).sum(axis=1) <= 2)
    parts.append(pd.DataFrame({"station":d.pistetunnus,"date":pd.to_datetime(d.pvm,format="%Y%m%d"),"cars":tot})[ok])
d = pd.concat(parts); print("FI duplicate station-days:", int(d.duplicated(["station","date"]).sum()))
s["station"] = s.code.astype(str); s["road"] = s.name.str.split("_").str[0]
s["road_group"] = np.where(s.road.str.startswith("vt"), "motorway_trunk", "other")
add("FI", monthly(d.drop_duplicates(["station","date"])), s[["station","name","lat","lon","metro","km","road","road_group"]], "car_group", 132)

# ---- England
s = pd.read_csv(RAW/"stations_gb.csv", dtype={"code":str})
s = s[s.metro != "Nottingham"]   # 331,000 residents in Eurostat 2019, below the 500,000 rule
d = pd.concat([pd.read_csv(f, dtype={"code":str}) for f in sorted((RAW/"gb").glob("*.csv.gz"))])
d["flow"] = pd.to_numeric(d.flow, errors="coerce"); d["large_pct"] = pd.to_numeric(d.large_pct, errors="coerce")
d["date"] = pd.to_datetime(d.day.astype(str)+" "+d.month, format="%d %B %Y", errors="coerce")
d["cars"] = d.flow*(1-d.large_pct/100)
d = d[(d.flow > 0) & d.large_pct.between(0,100) & (d.cars > 0) & d.date.notna()].drop_duplicates(["code","date"]).rename(columns={"code":"station"})
gb = monthly(d[d.station.isin(s.code)][["station","date","cars"]]); s["station"] = s.code
s["road"] = (s.name.fillna("")+" "+s.Description.fillna("")).str.extract(r"\b(A1\(?M\)?|[MA]\d+(?:M|\(M\))?)(?=[/ ,;])", expand=False)
s["road_group"] = np.where(s.road.isna(), "unknown", np.where(s.road.fillna("").str.contains("M"), "motorway_trunk", "other"))
cov = gb.groupby("station").month.agg(n="count", lo="min", hi="max"); ok = set(cov[(cov.n >= .7*108)&(cov.lo < "2023-05")&(cov.hi >= "2023-05")].index)
s["passes"] = s.station.isin(ok); s["rank"] = s[s.passes].groupby("metro").order.rank(); sel = s[s["rank"] <= 20]
print("GB downloaded", len(s), "with data", len(cov), "pass 70%:", len(ok), "kept:", len(sel), sel.metro.value_counts().to_dict())
# every candidate stays in the panel; `gb_pick` marks the main draw so other coverage thresholds can be rerun
add("GB", gb, s[["station","name","lat","lon","metro","km","road","road_group","order"]], "car_group", 108)

# ---- Vienna
d = pd.read_csv(RAW/"at"/"dauerzaehlstellen.csv", sep=";", encoding="latin1")
mm = {k:i for i,k in enumerate(["JAN","FEB","MÄR","APR","MAI","JUN","JUL","AUG","SEP","OKT","NOV","DEZ"],1)}
d["month"] = d.JAHR.astype(str)+"-"+d.MONAT.str.upper().str[:3].map(mm).astype(int).astype(str).str.zfill(2)
d["v"] = pd.to_numeric(d.DTVMS, errors="coerce"); print("AT non-positive values treated as missing:", int((d.v <= 0).sum())); d.loc[d.v <= 0, "v"] = np.nan
p = d[d.RINAME.str.strip()=="Gesamt"].pivot_table(index=["ZNR","month"], columns="FZTYP", values="v", aggfunc="first")
p["cars"] = p["Kfz"]-p["LkwÄ"]; p = p[p.cars > 0].reset_index().rename(columns={"ZNR":"station"})
s = d.groupby("ZNR").agg(name=("ZNAME","first"), typ=("STRTYP","first"), nr=("STRNR","first")).reset_index().rename(columns={"ZNR":"station"})
s = s.assign(metro="Vienna", km=np.nan, lat=np.nan, lon=np.nan, road=s.typ+s.nr.astype(str), road_group="other")
add("AT", p[["station","month","cars"]], s[["station","name","lat","lon","metro","km","road","road_group"]], "car_group", 120)

# ---- Basel: only days when all of the site's usual lanes report
parts = []; names = {}
for f in sorted((RAW/"ch").glob("basel_daily_*.csv.gz")):
    d = pd.read_csv(f); names.update(d.groupby("Zst_id").SiteName.first().to_dict())
    d["lane"] = d.DirectionName.astype(str)+"|"+d.LaneCode.astype(str); d["good"] = d.hours >= 23
    nd = d.groupby("Zst_id").Date.nunique(); ln = d.groupby(["Zst_id","lane"]).Date.nunique().reset_index(name="n")
    ln = ln[ln.n >= .5*ln.Zst_id.map(nd)]; d = d.merge(ln[["Zst_id","lane"]], on=["Zst_id","lane"])
    g = d.groupby(["Zst_id","Date"]).agg(cars=("light","sum"), good=("good","sum")).reset_index()
    g = g[(g.good == g.Zst_id.map(ln.groupby("Zst_id").size())) & (g.cars > 0)]
    parts.append(pd.DataFrame({"station":g.Zst_id.astype(int).astype(str), "date":pd.to_datetime(g.Date, format="%d.%m.%Y"), "cars":g.cars}))
if parts:
    s = pd.DataFrame({"station":[str(int(k)) for k in names], "name":list(names.values())})
    s = s[~s.name.str.contains("Ausfahrt|Einfahrt|Rampe", case=False)]; s = s.assign(metro="Basel", km=np.nan, lat=np.nan, lon=np.nan)
    s["road"] = s.name.str.extract(r"\b(A\d+)", expand=False); s["road_group"] = np.where(s.road.notna(), "motorway_trunk", "other")
    c = monthly(pd.concat(parts)); add("CH", c[c.station.isin(s.station)], s, "car_group", 132)

# ---- ALL-VEHICLE series (robustness only): random station draw, seeded
def draw(p, avail):
    n = p.groupby("station").month.agg(n="count", lo="min", hi="max")
    ids = sorted(n[(n.n >= .7*avail)&(n.lo < "2023-05")&(n.hi >= "2023-05")].index); print("   eligible:", len(ids))
    return set(np.random.default_rng(SEED).choice(ids, min(N_PROXY, len(ids)), replace=False)) if ids else set()
w = pd.read_csv(REAL/"Traffic Data/France/Paris/paris_sensor_weekly.csv", usecols=["iu_ac","libelle","week","q_sum","q_hours","coverage"])
w = w[(w.coverage >= .5) & (w.q_sum > 0)]; w["month"] = (pd.to_datetime(w.week)+pd.Timedelta(days=3)).dt.strftime("%Y-%m")
w["cars"] = w.q_sum/w.q_hours*24; p = w.groupby(["iu_ac","month"]).cars.agg(["mean","count"]).reset_index()
p = p[(p["count"] >= 3) & p.month.isin(MONTHS)].rename(columns={"iu_ac":"station","mean":"cars"}); ids = draw(p, 132)
s = w.groupby("iu_ac").libelle.first().reset_index().set_axis(["station","name"], axis=1); s = s[s.station.isin(ids)].assign(metro="Paris", km=np.nan, lat=np.nan, lon=np.nan, road="", road_group="other")
add("FR", p[p.station.isin(ids)][["station","month","cars"]], s, "total", 132)
z = RAW/"zh"/"zurich_hourly.parquet"
if z.exists():
    import pyarrow.parquet as pq
    print("   Zurich columns:", pq.read_schema(z).names)
    q = pd.read_parquet(z, columns=["MSID","MessungDatZeit","AnzFahrzeuge","AnzFahrzeugeStatus"])
    print("   Zurich status:", q.AnzFahrzeugeStatus.value_counts().to_dict())
    q = q[q.AnzFahrzeugeStatus == "Gemessen"]; q["date"] = pd.to_datetime(q.MessungDatZeit.astype(str).str[:10])   # local date; strings carry mixed UTC offsets
    g = q.groupby(["MSID","date"]).AnzFahrzeuge.agg(["sum","count"]).reset_index(); g = g[(g["count"] >= 23)&(g["sum"] > 0)&g.date.between("2015-01-01","2025-12-31")]
    p = monthly(g.rename(columns={"MSID":"station","sum":"cars"})[["station","date","cars"]]); ids = draw(p, 132)
    s = pd.DataFrame({"station":sorted(ids)}).assign(name=lambda x: x.station, metro="Zurich", km=np.nan, lat=np.nan, lon=np.nan, road="", road_group="other")
    add("CH", p[p.station.isin(ids)], s, "total", 132)

# ---- combine, outlier flag, coverage, controls
P = pd.concat(panels); S = pd.concat(metas)
P = P[P.month.isin(MONTHS)].merge(S[["sid","metro","km","road","road_group","measure","source_months","order"]], on="sid")
assert not P.duplicated(["sid","month"]).any(), "duplicate station-months"
P["moy"] = P.month.str[5:].astype(int); P["year"] = P.month.str[:4].astype(int); P["lncars"] = np.log(P.cars)
med = P.groupby(["sid","moy"]).cars.transform("median")
P["outlier"] = ((P.cars/med-1).abs() > .6) & ~P.year.isin([2020,2021])
K = P[~P.outlier]
c = K.groupby("sid").month.agg(n="count", first="min", last="max"); c["pre"] = K[K.month < "2023-05"].groupby("sid").size(); c["post"] = K[K.month >= "2023-05"].groupby("sid").size()
S = S.merge(c.reset_index(), on="sid", how="left"); S["coverage"] = S.n/S.source_months; S["n_outlier"] = S.sid.map(P.groupby("sid").outlier.sum())
S["both_sides"] = (S.pre.fillna(0) > 0)&(S.post.fillna(0) > 0)
def gbcap(t):
    e = S[S.both_sides & (S.coverage >= t)]; g = e[e.country=="GB"].copy(); g["r"] = g.groupby("metro").order.rank()
    return set(e[e.country!="GB"].sid) | set(g[g.r <= 20].sid)
for t in (50,70,90): S[f"in{t}"] = S.sid.isin(gbcap(t/100))
P = P.merge(S[["sid","coverage","in50","in70","in90"]], on="sid")
for f, k in (("fuel",["country","month"]),("unemployment",["country","month"]),("weather",["country","metro","month"]),("holidays",["country","metro","month"])):
    d = pd.read_csv(OUT/f"control_{f}.csv").drop(columns=["source","petrol"], errors="ignore"); P = P.merge(d, on=k, how="left")
P["germany"] = (P.country=="DE").astype(int); P["post"] = (P.month >= "2023-05").astype(int); P["nine"] = P.month.isin(["2022-06","2022-07","2022-08"]).astype(int)
P.drop(columns=["station"]).to_csv(OUT/"panel_station_month.csv.gz", index=False); S.to_csv(RES/"stations.csv", index=False)
main = S[S.in70]
main.groupby(["country","measure","metro"]).agg(stations=("sid","nunique"), motorway=("road_group",lambda x:(x=="motorway_trunk").sum()), first=("first","min"), last=("last","max"), mean_coverage=("coverage","mean")).round(3).to_csv(RES/"cities.csv")
t = S.groupby(["country","measure"]).agg(candidates=("sid","nunique"), no_usable_month=("n",lambda x:x.isna().sum()), not_both_sides=("both_sides",lambda x:(~x).sum()), kept_50=("in50","sum"), kept_70=("in70","sum"), kept_90=("in90","sum"), outlier_months=("n_outlier","sum")); t["station_months"] = P.groupby(["country","measure"]).size()
t.to_csv(RES/"missing_and_exclusions.csv"); print(t.to_string())
print("Missing controls in main sample:", P[P.in70][["ln_fuel","temp","precip","pubhol","unemp"]].isna().groupby(P[P.in70].country).sum().to_string())
