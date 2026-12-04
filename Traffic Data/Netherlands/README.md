# Dutch road-traffic counts by city

Built by `../../download_netherlands_traffic.py`. Checked Nov 2026.

| Source | Cities | Granularity | Period | Comparable to BASt weekly? |
|---|---|---|---|---|
| **INWEVA** (Rijkswaterstaat) | Amsterdam, Rotterdam, Den Haag, Utrecht, Eindhoven + national | annual average daily traffic per road-km, motorways/national roads within 10 km of the centre | 2012 – 2025 | Annual only (like Bordeaux/Rennes) |
| **Utrecht city counts** | Utrecht | weekly average-workday traffic per street link, ~1,400 links | last 12 months only (Nov 2025 – Nov 2026) | Yes, but short window |

**Not available as open data:** Amsterdam, Rotterdam, Den Haag and Eindhoven publish no street-level count history (Amsterdam has only travel times and one-off counts).
NDW's national loop archive (minute data since ~2011) is in the Dexter portal, which needs an account and an interactive request. Registering there is free, and it is the way to get weekly motorway series around these cities if needed.
Groningen publishes an annual average-workday CSV, but its portal blocks scripted downloads (`data.groningen.nl/.../tellingen_autoverkeer_werkdag.csv`). It can be downloaded by hand from a browser.

## INWEVA (`INWEVA/`)
Source: https://downloads.rijkswaterstaatdata.nl/inweva/INWEVA_<year>.zip (CC0). Each edition gives the annual average intensity on every segment of the national road network.
The script uses the "weekdag" table (average day over all 7 days) and the "werkdag" table (Mon–Fri).
- Only **main carriageways** (`HR`) and only segments that **contain a measurement** (`Afst_tot_meetw == 0`) are kept. Model-estimated segments are dropped.
- Segment IDs change between editions, so the unit is **road number + whole kilometre post** (`unit` = e.g. `10_23` = A10 km 23–24). Both directions and any sub-segments in that km are averaged.
- Locations come from the 2025 network shapefile (2012 fills gaps). City = road-km within 10 km of the city centre (ring roads and approach motorways, not city streets).
- `inweva_index_<city>.csv`: chained index (2012 = 100) from road-km measured in both consecutive years (same method as the French cities).
  `index` = all days (mean log change), `index_median` = all days (median log change, **preferred**), `index_workday` = Mon–Fri,
  `index_cars` = passenger cars only (L1), plus mean/median level per road-km.
- `inweva_index_national.csv`: the same index for the whole network.
- `inweva_city_roadkm_annual.csv` / `inweva_roadkm_annual_national.csv`: the underlying panel (`adt_all_days`, `adt_workday`, `cars_all_days`, lat/lon).
- Caveats: a few road-km jump by ±50–200% between years, which is a measurement artefact (a different loop or carriageway was used), not real traffic.
  These outliers move the mean-based `index` a lot in small cities: Den Haag has only ~30 matched road-km, and its mean index rises by 24% over 2014–16.
  `index_median` is robust to them. Matched units drop in 2016 for Rotterdam and Eindhoven. INWEVA values for 2012–2023 are rounded to the nearest 100 vehicles.

## Utrecht (`Utrecht/`)
Source: Gemeente Utrecht, https://utrechtmilieu.nl/verkeer/tellingen/ (the map's own data endpoint). Counts come from loops at traffic lights, cameras, tubes and video.
- `utrecht_link_weekly.csv`: one row per link × ISO week. Fields: `workday_avg` (motor vehicles on an average workday that week) and `quality` (A best … E worst, the city's reliability class).
  Links are directional (`…AB` / `…BA`).
- `utrecht_citywide_weekly.csv`: Monday-start weeks. Contains the mean and median per link, plus a balanced version that uses only links present in ≥ 90% of weeks.
- `utrecht_links.csv`: link names and midpoint coordinates.
- The site only serves the most recent 52 weeks. Re-running the script later adds nothing older, so keep old copies if you want to extend the series.
