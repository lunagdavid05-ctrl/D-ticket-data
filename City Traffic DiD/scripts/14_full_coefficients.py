"""All coefficients (treatment and controls) for specs 2 and 3, Models A/B/C, metro-clustered.
Same setup as 04_estimate.py. Output: results/full_coefficients.csv"""
import warnings; warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, str(Path(__file__).parent)); import fe
BASE = Path(__file__).resolve().parents[1]; RES = BASE/"results"
P0 = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
P0["cm"] = P0.country+"_"+P0.moy.astype(str); P0["t"] = (P0.year-2015)*12+P0.moy-1; T0 = (2023-2015)*12+4
P0["cluster_metro"] = P0.country+"_"+P0.metro
CTRL = ["ln_fuel","temp","precip","pubhol"]
MAIN = P0[(P0.measure == "car_group") & P0.in70 & ~P0.outlier].copy()
sample = lambda d, s: {"A": d, "B": d[~d.year.isin([2020,2021,2022])], "C": d[d.year >= 2022]}[s]

def run(d, spec):
    d = d.copy(); tr = (d.country == "DE").astype(float); d["D"] = tr*(d.t >= T0); d["nineX"] = tr*d.nine
    xs = ["D"]+CTRL+["nineX"]+(["unemp","frost"] if spec == 3 else [])
    return fe.fit(d, "lncars", xs, ["sid","month","cm"])

rows = []
for m in "ABC":
    for sp in (2, 3):
        r = run(sample(MAIN, m), sp); V, G = fe.vcov(r, "cluster_metro"); se = np.sqrt(np.diag(V))
        for x, b, s in zip(r.names, r.b, se):
            t = b/s; c = stats.t.ppf(.975, G-1)
            rows.append(dict(model=m, spec=sp, var=x, coef=b, se_metro=s, t=t, p_two_metro=2*stats.t.sf(abs(t), G-1),
                             lo=b-c*s, hi=b+c*s, G=G, n=r.n, countries=",".join(sorted(r.d.country.unique()))))
        for x in r.dropped: rows.append(dict(model=m, spec=sp, var=x, note="dropped (collinear with FE)", n=r.n))
out = pd.DataFrame(rows); out.to_csv(RES/"full_coefficients.csv", index=False)
print(out[[c for c in ("model","spec","var","coef","se_metro","p_two_metro","G","n","countries","note") if c in out]].round(4).to_string(index=False))
