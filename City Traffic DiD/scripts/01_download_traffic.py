"""Download station-level light-vehicle counts. Open sources only, no accounts. Resumable: one cached
file per station/batch in data/raw/<source>/. Run: python 01_download_traffic.py [de no fi gb at ch zh]"""
import sys, json, math, time, random, warnings
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings("ignore")
import pandas as pd, requests
BASE = Path(__file__).resolve().parents[1]; RAW = BASE/"data"/"raw"; REAL = BASE.parent
RADIUS = 25; SEED = 4555; YEARS = range(2015, 2026)
UA = {"User-Agent": "Mozilla/5.0 (academic traffic research)"}
METROS = {
 "DE": {"Berlin":(52.52,13.405),"Hamburg":(53.551,9.993),"Munich":(48.137,11.575),"Cologne":(50.938,6.96),
   "Frankfurt":(50.11,8.682),"Stuttgart":(48.775,9.182),"Dusseldorf":(51.227,6.773),"Essen":(51.455,7.012),
   "Dortmund":(51.514,7.465),"Leipzig":(51.34,12.373),"Bremen":(53.079,8.802),"Dresden":(51.05,13.737),
   "Hanover":(52.375,9.732),"Nuremberg":(49.452,11.077),"Mannheim":(49.487,8.466),"Karlsruhe":(49.007,8.404)},
 "GB": {"London":(51.507,-.128),"Birmingham":(52.48,-1.898),"Manchester":(53.481,-2.242),"Leeds":(53.8,-1.549),
   "Liverpool":(53.408,-2.992),"Newcastle":(54.978,-1.618),"Sheffield":(53.381,-1.47),"Bristol":(51.455,-2.588),
   "Nottingham":(52.955,-1.158),"Leicester":(52.637,-1.139),"Southampton":(50.905,-1.404)},
 "NO": {"Oslo":(59.913,10.752)}, "FI": {"Helsinki":(60.17,24.94)}, "AT": {"Vienna":(48.208,16.373)},
 "CH": {"Basel":(47.558,7.588),"Zurich":(47.377,8.541)}, "FR": {"Paris":(48.857,2.352)}}

def km(a,b,c,d):
    p = math.pi/180
    return 12742*math.asin(math.sqrt(math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2))
def nearest(cc, lat, lon):
    m = min(METROS[cc], key=lambda k: km(lat,lon,*METROS[cc][k])); return m, km(lat,lon,*METROS[cc][m])
def call(method, url, tries=5, **kw):
    for k in range(tries):
        try:
            r = requests.request(method, url, headers=UA, timeout=240, **kw)
            if r.status_code in (200, 400, 404): return r
        except requests.RequestException: pass
        time.sleep(3*(k+1))
    raise RuntimeError("failed " + url)
def pool(f, items, n, label):
    done = 0; fails = []
    def g(x):
        try: f(x)
        except Exception as e: fails.append((str(x)[:60], repr(e)[:100]))
    with ThreadPoolExecutor(n) as ex:
        for _ in ex.map(g, items):
            done += 1
            if done % 50 == 0: print(label, done, "/", len(items), flush=True)
    print(label, "done", len(items), "failures", len(fails), fails[:5], flush=True)
    pd.DataFrame(fails, columns=["item","error"]).to_csv(RAW/f"_failures_{label}.csv", index=False)

def de():
    out = RAW/"de"; out.mkdir(parents=True, exist_ok=True)
    e = pd.read_csv(REAL/"Traffic Data/Germany (Sensoto API)/eligible_stations.csv", dtype={"code":str})
    e[["metro","km"]] = [nearest("DE",a,b) for a,b in zip(e.lat,e.lon)]
    e = e[e.km <= RADIUS]; e.to_csv(RAW/"stations_de.csv", index=False)
    B = "https://api.sensoto.io/v1/organizations/open/networks/bast-traffic/devices"
    def one(code):
        f = out/f"{code}.csv.gz"
        if f.exists(): return
        cols = []
        for s in ("PLZ_R1","PLZ_R2","Pkw_R1","Pkw_R2","KFZ_R1","KFZ_R2"):
            r = call("GET", f"{B}/{code}/sensors/{s}/measurements?interval=R4018/2015-01-01T00:00:00Z/P1D&agg=SUM")
            j = r.json() if r.status_code == 200 else []
            if not j: continue
            d = pd.DataFrame(j); d["date"] = d.begin.str[:10]
            cols.append(d.set_index("date")[["v","c"]].add_prefix(s+"_"))
        pd.concat(cols, axis=1).to_csv(f)
    pool(one, e.code.tolist(), 6, "de")

def no():
    out = RAW/"no"; out.mkdir(parents=True, exist_ok=True); U = "https://trafikkdata-api.atlas.vegvesen.no/"
    q = "{ trafficRegistrationPoints(searchQuery:{trafficType:VEHICLE, registrationFrequency:CONTINUOUS}) { id name location{coordinates{latLon{lat lon}} roadReference{shortForm}} dataTimeSpan{firstData} } }"
    rows = []
    for x in call("POST", U, json={"query":q}).json()["data"]["trafficRegistrationPoints"]:
        ll = x["location"]["coordinates"]["latLon"]; m, d = nearest("NO", ll["lat"], ll["lon"])
        rows.append(dict(code=x["id"], name=x["name"], lat=ll["lat"], lon=ll["lon"], metro=m, km=d,
             road=(x["location"]["roadReference"] or {}).get("shortForm"), first=(x["dataTimeSpan"] or {}).get("firstData")))
    s = pd.DataFrame(rows); s = s[(s.km <= RADIUS) & (s["first"].fillna("9") < "2022")]
    s.to_csv(RAW/"stations_no.csv", index=False)
    def one(code):
        f = out/f"{code}.csv"
        if f.exists(): return
        parts = " ".join(f"y{y}: byMonth(year:{y}){{ month total{{coverage{{percentage}}}} byLengthRange{{ lengthRange{{representation}} total{{volume{{average}} coverage{{percentage}}}} }} }}" for y in YEARS)
        j = call("POST", U, json={"query":'{ trafficData(trafficRegistrationPointId:"%s"){ volume{ average{ daily{ %s } } } } }' % (code, parts)}).json()
        if j.get("errors"): raise RuntimeError(str(j["errors"])[:90])
        rec = []
        for k, ms in j["data"]["trafficData"]["volume"]["average"]["daily"].items():
            for m in ms:
                for L in m["byLengthRange"]:
                    t = L["total"]
                    if L["lengthRange"]["representation"] == "[..,5.6)" and t and t.get("volume"):
                        rec.append((int(k[1:]), m["month"], t["volume"]["average"], (t.get("coverage") or {}).get("percentage")))
        pd.DataFrame(rec, columns=["year","month","adt","coverage"]).to_csv(f, index=False)
    pool(one, s.code.tolist(), 4, "no")

def fi():
    out = RAW/"fi"; out.mkdir(parents=True, exist_ok=True); A = "https://tie.digitraffic.fi/api/tms/v1"
    rows = []
    for x in call("GET", A+"/stations").json()["features"]:
        lo, la = x["geometry"]["coordinates"][:2]; m, d = nearest("FI", la, lo); p = x["properties"]
        if d <= RADIUS and p["tmsNumber"] < 1000: rows.append(dict(code=p["tmsNumber"], name=p["name"], lat=la, lon=lo, metro=m, km=d))
    s = pd.DataFrame(rows); s.to_csv(RAW/"stations_fi.csv", index=False)
    # Digitraffic allows 50 requests per 5 minutes: one worker, one request every 7 s, long wait on 429.
    # Try several years per request, and fall back to single years if a long request fails.
    H = {**UA, "Digitraffic-User": "academic-traffic-research"}
    def get(code, y0, y1):
        for k in range(4):
            time.sleep(7)
            try: r = requests.get(f"{A}/history?api=liikennemaara&tyyppi=h&pvm={y0}-01-01&loppu={y1}-12-31&lam_type=option1&piste={code}&luokka=1&sisallytakaistat=0", headers=H, timeout=240)
            except requests.RequestException: continue
            if r.status_code == 429: print("fi 429, waiting 310 s", flush=True); time.sleep(310); continue
            if r.status_code == 200 and "pistetunnus" in r.text[:40]: return r.content
            return None
        return None
    fails = []
    for n, code in enumerate(s.code, 1):
        for y0, y1 in ((2015,2017),(2018,2020),(2021,2023),(2024,2025)):
            f = out/f"{code}_{y0}-{y1}.csv"
            if f.exists() or all((out/f"{code}_{y}.csv").exists() for y in range(y0, y1+1)): continue
            b = get(code, y0, y1)
            if b is not None: f.write_bytes(b); continue
            for y in range(y0, y1+1):
                g = out/f"{code}_{y}.csv"
                if g.exists(): continue
                b = get(code, y, y)
                if b is None: fails.append((f"{code}_{y}", "no valid response"))
                else: g.write_bytes(b)
        print("fi", n, "/", len(s), "failures", len(fails), flush=True)
    pd.DataFrame(fails, columns=["item","error"]).to_csv(RAW/"_failures_fi.csv", index=False)

def gb():
    out = RAW/"gb"; out.mkdir(parents=True, exist_ok=True); W = "https://webtris.nationalhighways.co.uk/api/v1.0"
    u = pd.DataFrame(call("GET", W+"/sites").json()["sites"]); u = u[u.Status == "Active"].sort_values("Id")
    u[["metro","km"]] = [nearest("GB",a,b) for a,b in zip(u.Latitude,u.Longitude)]
    txt = (u.Name.fillna("") + " " + u.Description.fillna("")).str.lower()
    u = u[(u.km <= RADIUS) & ~txt.str.contains(r"\bexit\b|\baccess\b|slip|\bentry\b")]
    rng = random.Random(SEED); pick = []
    for m, g in u.groupby("metro"):
        ids = sorted(g.Id); rng.shuffle(ids); pick += [(i, m, k) for k, i in enumerate(ids[:60])]
    s = pd.DataFrame(pick, columns=["Id","metro","order"]).merge(u.drop(columns="metro"), on="Id")
    s.rename(columns={"Id":"code","Name":"name","Latitude":"lat","Longitude":"lon"}).to_csv(RAW/"stations_gb.csv", index=False)
    ids = s.Id.tolist(); batches = [ids[i:i+20] for i in range(0, len(ids), 20)]
    jobs = [(b,y,h) for b in range(len(batches)) for y in range(2017,2026) for h in (1,2)]
    def one(a):
        b, y, h = a; f = out/f"b{b:02d}_{y}h{h}.csv.gz"
        if f.exists(): return
        lo, hi = (f"0101{y}", f"3006{y}") if h == 1 else (f"0107{y}", f"3112{y}")
        rec = []; page = 1
        while True:
            r = call("GET", f"{W}/reports/{lo}/to/{hi}/monthly?sites={','.join(batches[b])}&page={page}&page_size=2000")
            if r.status_code != 200: raise RuntimeError(f"{r.status_code} {r.text[:60]}")
            j = r.json()
            for m in j["MonthCollection"]:
                for d in m["Days"]: rec.append((m["SiteId"], m["Month"], d["DayNumber"], d["FlowValue"], d["LargeVehiclePercentage"]))
            if not any(l.get("rel") == "nextPage" for l in j["Header"]["links"]): break
            page += 1
        pd.DataFrame(rec, columns=["code","month","day","flow","large_pct"]).to_csv(f, index=False)
    pool(one, jobs, 4, "gb")

def stream(url, f):
    if f.exists(): return
    tmp = f.with_suffix(".part")
    with requests.get(url, headers=UA, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(tmp, "wb") as h:
            for c in r.iter_content(1 << 20): h.write(c)
    tmp.rename(f); print("saved", f.name, f.stat().st_size//1_000_000, "MB", flush=True)

def at():
    (RAW/"at").mkdir(parents=True, exist_ok=True)
    stream("https://www.wien.gv.at/data/ogd/ma46/dauerzaehlstellen.csv", RAW/"at"/"dauerzaehlstellen.csv")

def ch():
    """Basel hourly class counts, about 100 MB/yr. Only a daily aggregate is kept."""
    out = RAW/"ch"; out.mkdir(parents=True, exist_ok=True)
    for y in YEARS:
        f = out/f"basel_daily_{y}.csv.gz"
        if f.exists(): continue
        t = out/f"_tmp_{y}.csv"; stream(f"https://data-bs.ch/mobilitaet/{y}_MIV_Class_10_1.csv", t)
        d = pd.read_csv(t, sep=";", low_memory=False)
        cls = ["PW","PW+","Lief","Lief+","Lief+Aufl."]
        for c in cls + ["Total"]: d[c] = pd.to_numeric(d[c], errors="coerce")
        d["light"] = d[cls].sum(axis=1, min_count=1)
        key = ["Zst_id","SiteName","DirectionName","LaneCode","Date"]
        g = d.groupby(key).agg(light=("light","sum"), total=("Total","sum"), hours=("HourFrom","nunique")).reset_index()
        g.to_csv(f, index=False); t.unlink(); print("basel", y, len(g), flush=True)

def zh():
    (RAW/"zh").mkdir(parents=True, exist_ok=True)
    stream("https://data.stadt-zuerich.ch/dataset/sid_dav_verkehrszaehlung_miv_od2031/download/sid_dav_verkehrszaehlung_miv_od2031_alle_jahre.parquet", RAW/"zh"/"zurich_hourly.parquet")

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["at","de","no","gb","ch","zh","fi"]):
        print("==", s, flush=True)
        try: {"de":de,"no":no,"fi":fi,"gb":gb,"at":at,"ch":ch,"zh":zh}[s]()
        except Exception as e: print("SOURCE FAILED", s, repr(e)[:300], flush=True)
