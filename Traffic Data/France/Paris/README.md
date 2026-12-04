# Paris road traffic — permanent loop sensors (France)

French counterpart to the German BASt station exports in `Traffic Data/`.
Built by `../../../download_france_traffic_data.py`.

**Source:** Ville de Paris, *Comptage routier – Données trafic issues des capteurs permanents*
(Direction de la Voirie et des Déplacements). Licence: ODbL.
- History 2010–2025 (yearly zips): https://opendata.paris.fr/explore/dataset/comptages-routiers-permanents-historique/
- Current rolling 13 months (used for 2026): https://opendata.paris.fr/explore/dataset/comptages-routiers-permanents/
- Field definitions: `NOTICE_donnees_trafic_capteurs_permanents.pdf`

Raw data are hourly, per road arc (`iu_ac`): `q` = flow (vehicles/hour), `k` = occupancy (% of the hour
a loop is occupied). Coverage here: **2015-01-01 to 2026-11-07**, about 3,300 arcs, about 1,500–1,900 reporting in a given week.

## Files

| File | Rows | Contents |
|---|---|---|
| `paris_citywide_weekly.csv` | 614 weeks | Citywide weekly series (Monday-start weeks, like BASt). Uses sensor-weeks with ≥ 50% of hours reported. `q_mean_per_sensor` / `q_median_per_sensor` = vehicles per sensor-week, with missing hours filled at that sensor's rate. `q_total` is a raw sum, so it moves with `n_sensors`; use the per-sensor columns for trends. |
| `paris_citywide_daily.csv` | ~4,330 days | Same, per day (sensor-days with ≥ 12 h reported). |
| `paris_sensor_weekly.csv` | 2.0M | Per arc × week: `q_sum` (vehicles), `q_hours` (hours with a count), `coverage` (= q_hours/168), `k_avg`. |
| `paris_sensors.csv` | 2,974 | Arc metadata: street name, upstream/downstream nodes, lat/lon (current sensor set only). |

## Processing notes
- `t_1h` is the hour **end** in Paris local time, so the 00:00 reading counts toward the previous day.
- Some yearly zips (e.g. 2023) contain overlapping weekly files; rows are de-duplicated per arc-hour.
- Hours with no flow value are treated as missing, not zero.
- The number of reporting sensors falls over 2021–2024 (about 1,950 down to 1,480). For a clean comparison, consider a
  balanced panel of arcs present in every period (filter `paris_sensor_weekly.csv` on `coverage`).
- Paris context for interpreting trends: lockdowns (17 Mar–11 May 2020, autumn 2020, spring 2021), the 30 km/h city-wide limit
  (Aug 2021), Olympic restrictions (Jul–Sep 2024), and the long-run policy of reducing car traffic.
