"""Simple before/after table by country: light-vehicle traffic change after the Deutschlandticket. Descriptive.

Before = May 2022 - Apr 2023 (the year before the ticket).
After = (a) May 2023 - Apr 2024 (first year) and (b) May 2023 - Dec 2025 (all months after).
Each station is compared with itself in the same calendar month of the 'before' year, so seasonality and
station-mix changes do not affect the numbers. Country change = 100 x (exp(mean log change) - 1) over all
matched station-months. Same sample as the main DiD (car_group, coverage >= 70%, outliers dropped).
'Controls' = simple mean of the five control countries (each country counts equally)."""
from pathlib import Path
import numpy as np, pandas as pd

BASE = Path(__file__).resolve().parents[1]; RES = BASE/"results"
P0 = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
M = P0[(P0.measure == "car_group") & P0.in70 & ~P0.outlier].copy()
M["mp"] = pd.PeriodIndex(M.month, freq="M")
NAME = {"DE": "Germany", "AT": "Austria", "CH": "Switzerland", "FI": "Finland", "GB": "England", "NO": "Norway"}
pct = lambda x: 100*(np.exp(x)-1)
P = lambda s: pd.Period(s, "M")

before = M[(M.mp >= P("2022-05")) & (M.mp <= P("2023-04"))][["sid", "moy", "lncars"]]


def change(lo, hi):
    after = M[(M.mp >= P(lo)) & (M.mp <= P(hi))][["sid", "country", "moy", "lncars"]]
    pairs = after.merge(before, on=["sid", "moy"], suffixes=("_after", "_before"))
    pairs["dlog"] = pairs.lncars_after - pairs.lncars_before
    return pairs.groupby("country").agg(stations=("sid", "nunique"), dlog=("dlog", "mean"))


first = change("2023-05", "2024-04")
allp = change("2023-05", "2025-12")
T = pd.DataFrame({"stations": allp.stations,
                  "first_year_pct": pct(first.dlog), "all_post_pct": pct(allp.dlog)})
raw = pd.read_csv(RES/"raw_change_2019_2024.csv").set_index("country")
T["vs_2019_pct"] = raw.mean_pct_change_2019_2024
ctrl = T.drop("DE")[["first_year_pct", "all_post_pct", "vs_2019_pct"]].mean()
T = T.loc[["AT", "CH", "FI", "GB", "NO", "DE"]]
T.insert(0, "country_name", T.index.map(NAME))
T.round(2).to_csv(RES/"country_change_table.csv")

f = lambda v: f"{v:+.1f}%"
rows = ["| Country | Stations | First year after (May 2023-Apr 2024) | All months after (May 2023-Dec 2025) | 2024 vs 2019 |",
        "|---|---|---|---|---|"]
for c, r in T.iterrows():
    nm = f"**{r.country_name}**" if c == "DE" else r.country_name
    rows.append(f"| {nm} | {int(r.stations)} | {f(r.first_year_pct)} | {f(r.all_post_pct)} | {f(r.vs_2019_pct)} |")
    if c == "NO":
        rows.append(f"| *Control countries (average)* | {int(T.drop('DE').stations.sum())} | {f(ctrl.first_year_pct)} | {f(ctrl.all_post_pct)} | {f(ctrl.vs_2019_pct)} |")
de = T.loc["DE"]
rows.append(f"| **Germany minus controls** | | **{de.first_year_pct-ctrl.first_year_pct:+.1f} pts** | "
            f"**{de.all_post_pct-ctrl.all_post_pct:+.1f} pts** | **{de.vs_2019_pct-ctrl.vs_2019_pct:+.1f} pts** |")
md = "\n".join(rows)
(RES/"country_change_table.md").write_text(md + "\n")
print(md)
