"""Monthly controls: petrol price, weather, public holidays, unemployment; BASt road classes."""
import importlib.util, warnings, io, re, time
from pathlib import Path
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, requests, holidays
BASE = Path(__file__).resolve().parents[1]; RAW = BASE/"data"/"raw"; OUT = BASE/"data"; REAL = BASE.parent
sp = importlib.util.spec_from_file_location("dl", Path(__file__).with_name("01_download_traffic.py"))
dl = importlib.util.module_from_spec(sp); sp.loader.exec_module(dl)
M = pd.period_range("2015-01", "2025-12", freq="M").astype(str)

def eurostat(ds, q):
    j = requests.get(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{ds}?format=JSON&{q}", timeout=120).json()
    t = list(j["dimension"]["time"]["category"]["index"]); g = list(j["dimension"]["geo"]["category"]["index"]); n = len(t)
    return pd.DataFrame([(g[int(k)//n].replace("UK","GB"), t[int(k)%n], v) for k, v in j["value"].items()], columns=["country","month","value"])

def fuel():
    rows = []
    x = pd.read_excel(REAL/"Fuel Data (High Frequency)/raw/Weekly_Oil_Bulletin_Prices_History.xlsx", sheet_name="Prices with taxes", header=0)
    dt = pd.to_datetime(x.iloc[:,0], errors="coerce")
    for c in ("DE","AT","FI","FR"):
        p = pd.to_numeric(x[f"{c}_price_with_tax_euro95"], errors="coerce")
        s = p[dt.notna()].groupby(dt[dt.notna()].dt.strftime("%Y-%m")).mean()
        rows += [(c, m, v, "EU Weekly Oil Bulletin, Euro-super 95 (EUR/1000 l)") for m, v in s.items()]
    h = requests.get("https://www.gov.uk/government/statistics/weekly-road-fuel-prices", headers=dl.UA, timeout=60).text
    parts = []
    for u in sorted(set(re.findall(r'https://assets[^"]+\.csv', h))):
        d = pd.read_csv(io.BytesIO(requests.get(u, headers=dl.UA, timeout=60).content), encoding="latin1")
        dcol = next(c for c in d.columns if "date" in c.lower())
        pcol = next(c for c in d.columns if "ulsp" in c.lower() or "petrol" in c.lower())
        print("  UK fuel columns:", dcol, "|", pcol)
        parts.append(pd.DataFrame({"d": pd.to_datetime(d[dcol], dayfirst=True, errors="coerce"), "p": pd.to_numeric(d[pcol], errors="coerce")}))
    u = pd.concat(parts).dropna().drop_duplicates("d")
    rows += [("GB", m, v, "DESNZ weekly ULSP pump price (p/l)") for m, v in u.groupby(u.d.dt.strftime("%Y-%m")).p.mean().items()]
    q = {"query":[{"code":"PetroleumProd","selection":{"filter":"item","values":["031"]}}], "response":{"format":"json-stat2"}}
    j = requests.post("https://data.ssb.no/api/v0/en/table/09654", json=q, timeout=90).json()
    rows += [("NO", t.replace("M","-"), v, "SSB 09654, 95-octane petrol (NOK/l)") for t, v in zip(j["dimension"]["Tid"]["category"]["index"], j["value"])]
    c = eurostat("prc_hicp_midx", "coicop=CP07222&unit=I15&geo=CH&sinceTimePeriod=2015-01")
    rows += [("CH", m, v, "Eurostat HICP petrol index (2015=100)") for m, v in zip(c.month, c.value)]
    f = pd.DataFrame(rows, columns=["country","month","petrol","source"]); f = f[f.month.isin(M)]
    f["ln_fuel"] = np.log(f.petrol); f.to_csv(OUT/"control_fuel.csv", index=False)
    print(f.groupby("country").month.agg(["min","max","count"]))

def weather():
    rows = []
    for c, ms in dl.METROS.items():
        for m, (la, lo) in ms.items():
            for k in range(6):
                r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=120, params=dict(latitude=la, longitude=lo,
                    start_date="2015-01-01", end_date="2025-12-31", timezone="auto", daily="temperature_2m_mean,temperature_2m_min,precipitation_sum"))
                if r.status_code == 200: break
                time.sleep(20*(k+1))
            d = pd.DataFrame(r.json()["daily"]); d["month"] = d.time.str[:7]
            g = d.groupby("month").agg(temp=("temperature_2m_mean","mean"), precip=("precipitation_sum","sum"),
                                       frost=("temperature_2m_min", lambda s: int((s < 0).sum()))).reset_index()
            rows.append(g.assign(country=c, metro=m)); time.sleep(1.5)
    w = pd.concat(rows); w.to_csv(OUT/"control_weather.csv", index=False); print("weather", w.shape, "missing", int(w.isna().sum().sum()))

SUB = {"Berlin":"BE","Hamburg":"HH","Munich":"BY","Nuremberg":"BY","Cologne":"NW","Dusseldorf":"NW","Essen":"NW","Dortmund":"NW",
       "Frankfurt":"HE","Stuttgart":"BW","Mannheim":"BW","Karlsruhe":"BW","Leipzig":"SN","Dresden":"SN","Bremen":"HB","Hanover":"NI",
       "Basel":"BS","Zurich":"ZH","Vienna":"9"}
def hol():
    rows = []; days = pd.date_range("2015-01-01", "2025-12-31")
    for c, ms in dl.METROS.items():
        for m in ms:
            sub = "ENG" if c == "GB" else SUB.get(m)
            H = set(holidays.country_holidays(c, subdiv=sub, years=range(2015, 2026)))
            s = pd.Series([int(d.date() in H and d.weekday() < 5) for d in days], index=days)
            rows += [(c, m, k, v) for k, v in s.groupby(s.index.strftime("%Y-%m")).sum().items()]
    h = pd.DataFrame(rows, columns=["country","metro","month","pubhol"]); h.to_csv(OUT/"control_holidays.csv", index=False)
    print(h.assign(y=h.month.str[:4]).query("y in ('2019','2024')").groupby(["country","metro","y"]).pubhol.sum().unstack().to_string())

def unemp():
    u = eurostat("une_rt_m", "s_adj=SA&age=TOTAL&sex=T&unit=PC_ACT&geo=DE&geo=AT&geo=FI&geo=NO&geo=CH&geo=FR&geo=UK&sinceTimePeriod=2015-01")
    u = u[u.month.isin(M)].rename(columns={"value":"unemp"}); u.to_csv(OUT/"control_unemployment.csv", index=False)
    print(u.groupby("country").month.agg(["min","max","count"]))

def bast():
    out = []
    for y in (2023, 2022, 2021):
        b = requests.get(f"https://www.bast.de/DE/Themen/Digitales/HF_1/Massnahmen/verkehrszaehlung/Daten/{y}_1/Jawe{y}.csv?view=renderTcDataExportCSV&cms_strTyp=A", headers=dl.UA, timeout=120).content
        (RAW/f"Jawe{y}.csv").write_bytes(b)
        d = pd.read_csv(io.BytesIO(b), sep=";", encoding="latin1", dtype=str); d["year"] = y
        print("  Jawe", y, d.shape, d.Str_Kl.value_counts().to_dict()); out.append(d)
    print("  columns:", [c for c in out[0].columns if "DTV" in c or "Erf" in c][:14])

for f in (fuel, unemp, hol, bast, weather):
    print("==", f.__name__, flush=True)
    try: f()
    except Exception as e: print("CONTROL FAILED", f.__name__, repr(e)[:300], flush=True)
