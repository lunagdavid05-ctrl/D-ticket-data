# Traffic Data

Raw road-traffic data collected in the **early stages** of the project for Germany, France and the
Netherlands. A detailed guide to every folder is in `READ_ME_FIRST.txt`.

**Mostly not used by the final analysis.** The city DiD downloads its own station data into
`City Traffic DiD/data/raw/`. It reads only two files from here:
- `Germany (Sensoto API)/eligible_stations.csv`: the list of German BASt stations.
- `France/Paris/paris_sensor_weekly.csv`: Paris, robustness check only (94 MB, not in the git repository).

## Folders

| Folder | Contents | Used in |
|---|---|---|
| `Germany/` | 10 BASt counting stations, exported by hand from Sensoto, weekly all-vehicle counts 2015 - Nov 2026 | Munich vs Paris pilot; Germany vs France + Netherlands DiD |
| `Germany (Sensoto API)/` | 15 more randomly chosen BASt stations (seed 4555), plus `eligible_stations.csv` listing all 1,122 eligible stations. Has its own `README.md` | Germany vs France + Netherlands DiD (25 stations); station list for the city DiD |
| `France/` | Paris loop sensors (the only usable French series), Bordeaux, Rennes, Toulouse, Lyon, Haute-Garonne rural roads. Has its own `README.md` | Earlier DiDs; Paris robustness check |
| `Netherlands/` | Rijkswaterstaat INWEVA annual traffic near 5 cities; Utrecht link names. Has its own `README.md` | Germany vs France + Netherlands DiD |
| `Do not use this data/` | The first BASt exports. Most are motorcycle counts only | Nothing |
| `Traffic_Data_Combined.xlsx` | Built from `Do not use this data/`, so mostly motorcycles | Nothing; don't use |

## Why most of this was dropped

France and the Netherlands mostly publish annual figures, short windows or one-off counts, which can't support
a monthly before/after comparison. Paris was the only usable French series, and it had its own car-reduction
policies. The final design uses Austria, Switzerland, Finland, Norway and Great Britain instead.

All data are public and open-licence (BASt CC BY 2.0 DE; French portals ODbL / Licence Ouverte; Rijkswaterstaat
CC0). In the git repository only `Germany (Sensoto API)/eligible_stations.csv` is included; the rest is kept
locally.
