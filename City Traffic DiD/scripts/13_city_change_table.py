"""Simple before/after table: light-vehicle traffic change in each city around the Deutschlandticket. Descriptive.

Before = May 2022 - Apr 2023, after = May 2023 - Apr 2024 (12 months each).
Each station is compared with itself in the same calendar month a year earlier (e.g. Oct 2023 vs Oct 2022), so
seasonality and station-mix changes do not affect the numbers. City change = 100 x (exp(mean log change) - 1)
over all matched station-months in that city.
Column 2 drops June-August in both years, because Germany's 9-euro ticket and fuel tax cut (Jun-Aug 2022)
lowered German traffic in the 'before' year.
Same sample as the main DiD (car_group, coverage >= 70%, outliers dropped)."""
from pathlib import Path
import numpy as np, pandas as pd

BASE = Path(__file__).resolve().parents[1]; RES = BASE/"results"
P0 = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", low_memory=False)
M = P0[(P0.measure == "car_group") & P0.in70 & ~P0.outlier].copy()
M["mp"] = pd.PeriodIndex(M.month, freq="M")
NAME = {"DE": "Germany", "AT": "Austria", "CH": "Switzerland", "FI": "Finland", "GB": "England", "NO": "Norway"}

before = M[(M.mp >= pd.Period("2022-05", "M")) & (M.mp <= pd.Period("2023-04", "M"))]
after = M[(M.mp >= pd.Period("2023-05", "M")) & (M.mp <= pd.Period("2024-04", "M"))]
pairs = after[["sid", "country", "metro", "moy", "lncars"]].merge(
    before[["sid", "moy", "lncars"]], on=["sid", "moy"], suffixes=("_after", "_before"))
pairs["dlog"] = pairs.lncars_after - pairs.lncars_before
pct = lambda x: 100*(np.exp(x)-1)


def summarise(g):
    no_summer = g[~g.moy.isin([6, 7, 8])]
    return pd.Series({"stations": g.sid.nunique(), "change_pct": pct(g.dlog.mean()),
                      "change_excl_jun_aug_pct": pct(no_summer.dlog.mean())})


city = pairs.groupby(["country", "metro"]).apply(summarise).reset_index()
city["group"] = np.where(city.country == "DE", "German city", "Control city")
city["country"] = city.country.map(NAME)
city = city.sort_values(["group", "change_pct"], ascending=[False, True])

# group averages: each city counts equally (so Oslo's 132 stations do not dominate)
grp = city.groupby("group")[["change_pct", "change_excl_jun_aug_pct"]].mean()
did = grp.loc["German city"] - grp.loc["Control city"]
city.round(1).to_csv(RES/"city_change_table.csv", index=False)

lines = ["LIGHT-VEHICLE TRAFFIC CHANGE AROUND THE DEUTSCHLANDTICKET, BY CITY",
         "After (May 2023-Apr 2024) vs before (May 2022-Apr 2023); each station vs itself, same calendar month.",
         "Descriptive, no controls. Script: scripts/13_city_change_table.py", "",
         f"{'City':<14}{'Country':<13}{'Stations':>9}{'Change':>10}{'Excl. Jun-Aug':>15}", "-"*61]
for gname in ["German city", "Control city"]:
    lines.append(gname.upper().replace("CITY", "CITIES"))
    for r in city[city.group == gname].itertuples():
        lines.append(f"{r.metro:<14}{r.country:<13}{int(r.stations):>9}{r.change_pct:>+9.1f}%{r.change_excl_jun_aug_pct:>+14.1f}%")
    g = grp.loc[gname]
    lines.append(f"{'  Average (each city equal)':<36}{g.change_pct:>+9.1f}%{g.change_excl_jun_aug_pct:>+14.1f}%")
    lines.append("")
lines += ["-"*61,
          f"{'Germany minus controls':<36}{did.change_pct:>+9.1f}{did.change_excl_jun_aug_pct:>+15.1f}   (percentage points)", "",
          "Notes:",
          "- 'Excl. Jun-Aug' drops June-August in both years. In 2022 those were the 9-euro ticket and fuel tax",
          "  cut months in Germany, which make German traffic in the 'before' year unusually low.",
          "- Vienna and Basel are city-street counters; the other cities are mostly motorways and main roads.",
          "- The regression estimate (with controls and all years) is -1.6%, p = 0.154."]
(RES/"city_change_table.txt").write_text("\n".join(lines))
print("\n".join(lines))
