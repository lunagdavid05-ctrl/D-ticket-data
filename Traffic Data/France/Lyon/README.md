# Lyon road traffic: what exists as open data

Built by `../../../download_lyon_traffic.py`. Checked Nov 2026.

**There is no open time series of Lyon city traffic.** Métropole de Lyon runs about 2,500 car loop sensors through its Criter traffic-control system. Only a one-week snapshot per sensor is published.
The minute-level live feed requires a login and is not archived. Cerema (2022) states the raw history is not publicly accessible.
To obtain historical flows, request them from the Métropole: data@grandlyon.com, or the PC Criter / Onlymoov team.

## Files

| File | Contents | Use |
|---|---|---|
| `lyon_criter_sensors_snapshot.csv` | 2,799 Criter sensors: 2,518 car, 261 bike. `weekday_avg_vehicles` is the weekday average over one reference week (usually week 40/41) of `reference_year`, which is mostly 2024. Also `max_hourly_flow`, `max_flow_hour`, `n_lanes`, lat/lon | Cross-section and maps only. One value per sensor |
| `lyon_national_roads_sections.csv` | National-road and motorway sections within 30 km of Place Bellecour with permanent counters. Annual average daily traffic (TMJA, vehicles/day) for 2015–2019 and 2022–2024. `suspect` flags values more than 40% from the section's median in other years, or zero | Annual panel |
| `lyon_national_roads_annual.csv` | Length-weighted TMJA per road per year. Moves when the set of counted sections changes | Levels by road |
| `lyon_national_roads_index.csv` | Chained index (2015 = 100) built from sections present in consecutive published years, excluding flagged values | **Trend series** |

Index: 2015 100 · 2016 102.5 · 2017 105.2 · 2018 106.2 · 2019 105.5 · 2022 105.9 · 2023 104.4 · 2024 105.3

## Caveats
- **No 2020 or 2021.** The ministry did not publish national-road TMJA for those years, so the COVID dip is invisible. The 2022 link in the index compares 2022 directly with 2019.
- **Network changes.** Some roads leave the national network over the period: A6/A7 through central Lyon became metropolitan roads M6/M7 in 2017, and A7, A450 and N346 have no values after 2019. The index uses only sections present in both years of each link.
- **The 2022 file looks inconsistent.** Several motorway sections (A46 north, A89, A7N) are about 1.6–2× their 2019 and 2023 values. These and other outliers are flagged and excluded from the index.
- These are motorways and expressways at the edge of the city, not urban streets. They are not comparable with the Paris loop sensors.

Sources: Métropole de Lyon, *Comptage Criter* (data.grandlyon.com, Licence Ouverte). Ministère de la Transition écologique,
*Trafic moyen journalier annuel sur le réseau routier national* (data.gouv.fr, Licence Ouverte).
