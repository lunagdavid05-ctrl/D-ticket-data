"""Pre-treatment (2019) comparability data from Eurostat, used for documentation only. No city is excluded by a cut-off."""
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import pandas as pd, requests
RES = Path(__file__).resolve().parents[1]/"results"
CC = ["DE","UK","NO","FI","AT","CH","FR"]
def get(ds, q):
    j = requests.get(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{ds}?format=JSON&lang=EN&{q}", timeout=120).json()
    if "dimension" not in j: print(ds, str(j)[:200]); return pd.DataFrame(columns=["geo","label","time","value"])
    dims, size = j["id"], j["size"]; rows = []
    idx = {d: {v:k for k, v in j["dimension"][d]["category"]["index"].items()} for d in dims}; lab = j["dimension"][dims[dims.index("geo") if "geo" in dims else dims.index("metroreg")]]["category"]["label"]
    for k, v in j["value"].items():
        k = int(k); pos = []
        for s in reversed(size): pos.append(k % s); k //= s
        pos = dict(zip(dims, reversed(pos))); g = idx["geo" if "geo" in dims else "metroreg"][pos["geo" if "geo" in dims else "metroreg"]]
        rows.append((g, lab[g], idx["time"][pos["time"]], v))
    return pd.DataFrame(rows, columns=["geo","label","time","value"])
geo = "&".join("geo="+c for c in CC); out = {}
for nm, ds, q in (("employment_rate_20_64_2019","lfsi_emp_a",f"indic_em=EMP_LFS&sex=T&age=Y20-64&unit=PC_POP&time=2019&{geo}"),
                  ("cars_per_1000_2019","road_eqs_carhab",f"time=2019&{geo}")):
    d = get(ds, q); out[nm] = d.set_index("geo").value if len(d) else pd.Series(dtype=float); print(nm, out[nm].to_dict())
pd.DataFrame(out).reindex(CC).rename(index={"UK":"GB"}).to_csv(RES/"comparability_countries_2019.csv")
names = ["Berlin","Hamburg","München","Köln","Frankfurt","Stuttgart","Düsseldorf","Ruhrgebiet","Leipzig","Bremen","Dresden","Hannover","Nürnberg","Mannheim","Karlsruhe","London","Birmingham","Manchester","Leeds","Liverpool","Newcastle","Sheffield","Bristol","Nottingham","Leicester","Southampton","Oslo","Helsinki","Wien","Basel","Zürich","Paris"]
rows = []
for y in (2019, 2018):
    for nm, ds, q in (("population","met_pjanaggr3","sex=T&age=TOTAL"),("density_per_km2","met_d3dens","freq=A")):
        d = get(ds, f"{q}&time={y}"); print(ds, y, len(d))
        rows.append(d.assign(var=nm, year=y))
a = pd.concat(rows); a = a[a.label.str.contains("|".join(names), regex=True) & (a.geo.str.len() > 2)]
w = a.sort_values("year", ascending=False).drop_duplicates(["label","var"]).pivot_table(index=["geo","label"], columns="var", values="value")
w.to_csv(RES/"comparability_metros_2019.csv"); print(w.round(0).to_string())
