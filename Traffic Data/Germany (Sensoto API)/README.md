# Additional BASt counting stations (Sensoto API)

Downloaded with `download_sensoto_bast_stations.py` on 2026-11-27 from the Sensoto open data API (network `open/bast-traffic`; data: Bundesanstalt für Straßenwesen, CC BY 2.0 DE).

- Weekly sums of hourly total-vehicle counts per direction (KFZ_R1, KFZ_R2), Monday weeks with the same boundaries as the manual Sensoto web exports in `Traffic Data/Germany` (00:00 UTC-7).
- Selection: both directions have data from 2015 through 2025 and at least 90% of hours reported in every year [2015, 2016, 2017, 2018, 2019, 2022, 2023, 2024, 2025]; 15 stations drawn at random (seed 4555) from the 1122 eligible stations not already in the project. All eligible stations are listed in `eligible_stations.csv`.
- The `_c` columns give the share of hours reported in each week; `lo`/`hi` are as in the web exports.
