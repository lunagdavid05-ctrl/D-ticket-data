# French road-traffic counts by city

Built by `../../download_france_traffic_data.py` (Paris) and `../../download_france_cities_traffic.py` (other cities).
All sources are city open-data portals (Opendatasoft). Licences: ODbL (Paris, Bordeaux, Toulouse) and Licence Ouverte (Rennes).

| City | Granularity | Period | Comparable to BASt weekly? |
|---|---|---|---|
| **Paris** | hourly → weekly, ~1,500–1,900 loops | 2015 – Nov 2026 | **Yes** (see `Paris/README.md`) |
| **Bordeaux** | daily per loop counter, ~430 counters | Oct 2025 – Nov 2026 | Yes, but only from Oct 2025 |
| **Bordeaux** | annual reference-week weekday average per counter | 2009 – 2025 | Annual only |
| **Rennes** | annual average daily traffic (TMJA) per station | 1995 – 2026 | Annual only; stations rotate |
| **Toulouse** | one-off one-week counts at changing sites | 2017 – 2025 | No (cross-section, not a panel) |
| **Rural Haute-Garonne** (10 towns) | annual average daily traffic (TMJA) per permanent station | 2015 – 2025 | Annual only (see `Haute-Garonne (rural)/README.md`) |

**Lyon** (`Lyon/`): there is no open time series of city traffic. Only a one-week snapshot per Criter sensor is published (mostly
2024), plus annual TMJA for national roads and motorways within 30 km for 2015–2019 and 2022–2024 (no 2020 or 2021). See `Lyon/README.md`.

**Not available as open data** (checked Nov 2026): Marseille has only a modelled 2020 road-traffic map. Lille, Nantes and Strasbourg publish only live
congestion feeds. The Bison Futé "grandes villes" feeds (13 cities) are live and not archived.

## Bordeaux (`Bordeaux/`)
Source: https://opendata.bordeaux-metropole.fr. Datasets: `pc_capte_p_histo_jour`, `pc_capte_p`, and the yearly `comptage_trafic_<year>` sets.
- `bordeaux_sensor_daily.csv`: `vehicles` = total vehicles that day at the counter. The source field is called `comptage_5m`, but it holds daily totals. It matches the annual weekday averages.
- `bordeaux_sensor_weekly.csv` / `bordeaux_citywide_weekly.csv` / `bordeaux_citywide_daily.csv`: Monday-start weeks. The citywide series uses counter-weeks with ≥ 4 valid days, scaled to 7.
- `bordeaux_counter_annual_2009_2025.csv`: `tmjo_weekday_avg` (average weekday traffic over 8 reference weeks outside school holidays), plus AM/PM peak hour and HGVs.
- `bordeaux_annual_index.csv`: chained index (2009 = 100) built only from counters observed in both consecutive years.
  Because the reference weeks avoid lockdown periods, 2020 shows a smaller dip than the true annual drop.
- `bordeaux_sensors.csv`: counter locations.

## Rennes (`Rennes/`)
Source: https://data.rennesmetropole.fr. Datasets: `comptages-routiers-station`, `stations_comptages_routiers`.
- `rennes_station_annual.csv`: one row per station × year × direction. Fields: `tmja_tv` (all vehicles/day), `tmja_pl` (HGVs), speeds, and peak-hour flows. `nb_semaines` = weeks counted (often only 1–2).
- `rennes_annual_index.csv`: chained index (1995 = 100) from stations counted in consecutive years (`sens == "Sens cumulés"`).
  Few stations match year to year (30–120), so the index is noisy.

## Toulouse (`Toulouse/`)
Source: https://data.toulouse-metropole.fr. Datasets: `comptages-en-section-tous-vehicules` (archive) and `comptages_tout_mode` (recent).
One-week counts (`tmjo_tv` = average weekday traffic) taken at a different set of sites each year. Useful for levels or cross-section, not for trends.
