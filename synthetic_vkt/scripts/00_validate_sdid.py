"""Check sdid.py against the published California Proposition 99 results (Arkhangelsky et al. 2021, Table 1;
also the synthdid R package README): SDID -15.6, SC -19.6, DiD -27.3 packs per capita."""
from pathlib import Path
import sys
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import sdid

BASE = Path(__file__).resolve().parents[1]
d = pd.read_csv(BASE/"data"/"raw"/"validation"/"california_prop99.csv", sep=";")
W = d.pivot(index="State", columns="Year", values="PacksPerCapita")
treated = d[d.treated == 1].State.unique()
W = pd.concat([W.drop(index=treated), W.loc[treated]])
N0, T0 = W.shape[0] - len(treated), int((d[d.State.isin(treated)].groupby("Year").treated.max() == 0).sum())
Y = W.to_numpy()
published = {"sdid": -15.6, "sc": -19.6, "did": -27.3}
rows = []
for k, pub in published.items():
    r = sdid.estimate(Y, N0, T0, k)
    rows.append({"estimator": k, "ours": round(r["tau"], 2), "published": pub, "match": abs(r["tau"] - pub) < 0.1})
out = pd.DataFrame(rows); print(out.to_string(index=False))
r = sdid.estimate(Y, N0, T0, "sdid")
print("Top SDID unit weights:", pd.Series(r["omega"], index=W.index[:N0]).sort_values(ascending=False).head(5).round(3).to_dict())
out.to_csv(BASE/"results"/"validation_california.csv", index=False)
if not out.match.all():
    raise SystemExit("VALIDATION FAILED: sdid.py does not reproduce the published estimates")
print("Validation passed.")
