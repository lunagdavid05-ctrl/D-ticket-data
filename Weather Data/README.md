# Weather Data

Daily weather used as controls in the **earlier** analyses (Munich vs Paris, Germany vs France and the
Netherlands, the metro DiDs).

**Not used by the final analysis.** The city DiD downloads its own weather for each of its 30 cities
(`City Traffic DiD/scripts/02_download_controls.py` writes `City Traffic DiD/data/control_weather.csv`).

## Source

Open-Meteo Historical Weather API (licence CC BY 4.0). These are reanalysis values for a grid cell (ERA5 /
ERA5-Land), not readings from a single weather station, so extremes are smoothed.

## Files

| File | Contents | Used by (earlier analyses) |
|---|---|---|
| `Paris/` | Hourly, daily and weekly Paris weather, 2015 - Nov 2026. See `Paris/README.md` | Paris traffic data, Munich vs Paris DiD |
| `Munich/munich_weather_daily.csv` | Daily mean temperature and precipitation, 2016 - Oct 2026 | Munich vs Paris DiD |
| `did_units_weather_daily.csv` | Daily mean temperature at each traffic unit: 25 German BASt stations, 5 French and 5 Dutch series, 2015-2025 | Germany vs France and Netherlands road DiD |
| `did_units_weather_annual.csv` | The same units, yearly mean temperature and total precipitation | same |
| `National/de_cities_daily_temp.csv`, `fr_`, `nl_`, `uk_` | Daily mean temperature for the 8 largest cities in each country, 2015 - Mar 2026. Used to build population-weighted national freezing days | Rail and metro DiDs |
| `city_metro_daily_temp.csv` | Daily mean temperature for the 10 cities in the city metro DiD (Berlin, Cologne, Frankfurt, Hamburg, Munich vs Lille, Lyon, Rotterdam, Toulouse, Vienna), 2015-2025 | City metro DiD |

The download scripts are in `Previous Analysis (copied from extras)/scripts/` (`download_weather_data.py`
for Paris); the other files were fetched and cached by the earlier DiD scripts themselves.

This folder is excluded from the git repository and kept locally only.
