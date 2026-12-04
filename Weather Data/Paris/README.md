# Paris weather, 2015-01-01 to 2026-11-08

Weather controls for the Paris traffic sensor data in `Traffic Data/France/Paris/`. The two cover the same dates.
Built by `../../download_weather_data.py`. That script reads the date range from `paris_citywide_daily.csv`, or you can pass `START END`.

**Source:** Open-Meteo Historical Weather API, licence CC BY 4.0. It is reanalysis data (ERA5 / ERA5-Land, plus ECMWF IFS from 2017).
The point is central Paris (48.8566 N, 2.3522 E). Times are Paris local time.

## Files

| File | Rows | Contents |
|---|---|---|
| `paris_weather_hourly.csv` | 103,920 | `hour`, temperature (°C), relative humidity (%), precipitation / rain (mm), snowfall (cm), cloud cover (%), wind speed and gusts at 10 m (km/h), WMO `weather_code` |
| `paris_weather_daily.csv` | 4,330 | Mean/max/min temperature, precipitation / rain / snowfall sums, precipitation hours, max wind and gusts, sunshine and daylight hours, `weather_code`. Flags: `rain_day` (≥ 1 mm), `snow_day` (> 0 cm), `freezing_day` (min < 0 °C) |
| `paris_weather_weekly.csv` | 619 | Monday-start weeks labelled by the Monday, the same convention as `paris_citywide_weekly.csv`. Mean/max/min temperature, total precipitation and snowfall, counts of rain/snow/freezing days, max wind, sunshine hours. `n_days` < 7 only for the partial first week |

## Notes
- These are modelled values for a grid cell, not a single weather station. Extremes are smoothed: the 25 Jul 2019 maximum is 40.7 °C here against 42.6 °C at Paris-Montsouris.
  Precipitation totals run high compared with Montsouris. Use rain days or relative variation rather than absolute millimetres.
- Join to traffic on `day` (daily) or `week` (weekly). The traffic file's `t_1h` is the *end* of the hour, while weather `hour` is the *start*. Shift one of them by one hour before an hourly join.
