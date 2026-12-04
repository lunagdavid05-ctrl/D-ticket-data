# City Traffic DiD: scripts

Station-level difference-in-differences of the Deutschlandticket (May 2023) on light-vehicle traffic in German cities,
with extensions. Design and data rules: `../ANALYSIS_PLAN.md`. Headline numbers: `../results/results_summary.txt`.

All paths below are relative to `City Traffic DiD/`. Every script finds its folders from its own location, so it can be
run from any directory: `python scripts/<name>.py`.

## Setup

```bash
pip install -r requirements.txt     # pandas numpy scipy statsmodels matplotlib openpyxl requests holidays pyarrow
```

Some inputs come from the project's earlier data folders (one level up, `Final Proj_ Real/`):

| File | Used by |
|---|---|
| `Traffic Data/Germany (Sensoto API)/eligible_stations.csv` | 01 (German station list) |
| `Fuel Data (High Frequency)/raw/Weekly_Oil_Bulletin_Prices_History.xlsx` | 02 (EU petrol prices) |
| `Traffic Data/France/Paris/paris_sensor_weekly.csv` | 03 (Paris, robustness only) |

Script 11 also needs `data/raw/map/ne_50m_admin_0_countries.geojson` (Natural Earth borders). No script downloads it.

## Run order

```
01_download_traffic ─┐
02_download_controls ─┼─► 03_build_panel ─► 04_estimate ─► 05_write_summary
02b_comparability ───┘          │
                                ├─► 08, 09, 10, 11, 12, 13, 14   (each reads the panel; any order)
06_car_km_did ─► 07_plot_car_km_trends                            (separate country-level analysis)
fe.py = shared regression helper, imported by 04, 06, 07, 09, 10, 14
```

Scripts 01, 02, 02b, 06 (first run) and 08 (first run) download data from the internet. Everything else runs offline
from saved files.

## Shared definitions

These recur in most scripts:

- **Main sample:** `measure == "car_group"` (light vehicles: cars and light vans), station coverage ≥ 70% (`in70`),
  outlier months dropped (`~outlier`). 669 stations, 76,654 station-months.
- **Outcome:** `lncars` = ln(average daily light vehicles) per station-month.
- **Treatment:** `D` = Germany × (month ≥ May 2023). Effect % = 100 × (exp(β) − 1).
- **Models:** A = 2015–2025, B = A without 2020–2022, C = 2022–2025.
- **Specs:** 1 = station FE + month-year FE. 2 (preferred) = + ln fuel price, temperature, precipitation,
  public-holiday weekdays, Germany × 9-euro months (`nineX`, Jun–Aug 2022), and country × calendar-month FE.
  3 = spec 2 + national unemployment and freezing days.
- **Inference:** standard errors clustered by metro area (30 clusters, t with G − 1 df), plus a country placebo test
  (each control country treated in turn). With 1 treated country and 5 controls, the smallest possible placebo p is 1/6.

---

## 01_download_traffic.py

Downloads station-level traffic counts from open APIs. Keeps only stations within 25 km of each metro centre.

- **Run:** `python scripts/01_download_traffic.py [de no fi gb at ch zh]`. With no arguments, it downloads every source.
- **Resumable:** each station or batch is cached as one file under `data/raw/<source>/`, and existing files are
  skipped. Failures are logged to `data/raw/_failures_<source>.csv`.
- **Defines `METROS`:** the metro-centre coordinates. Scripts 02, 03 and 11 import them.

| Code | Country | Source | What is kept |
|---|---|---|---|
| `de` | Germany | BASt counters via the Sensoto API | Daily light-vehicle (PLZ), Pkw and all-vehicle (KFZ) counts, both directions |
| `no` | Norway | Statens vegvesen GraphQL API | Monthly average daily traffic for vehicles < 5.6 m, stations active before 2022 |
| `fi` | Finland | Digitraffic TMS history | Hourly class-1 (car) counts. Rate-limited to 1 request per 7 s, waits 310 s after an HTTP 429 |
| `gb` | England | National Highways WebTRIS | Daily flow and large-vehicle %, 2017+. Up to 60 random sites per metro (seed 4555), slip roads excluded |
| `at` | Austria | Vienna open data (MA46) | Permanent city counters, one CSV |
| `ch` | Switzerland | Basel open data | Hourly class counts, reduced to daily light-vehicle totals (about 100 MB per year before reduction) |
| `zh` | Switzerland | Zurich open data | Hourly all-vehicle counts, parquet (robustness only) |

**Outputs:** `data/raw/stations_{de,no,fi,gb}.csv`, plus raw files in `data/raw/{de,no,fi,gb,at,ch,zh}/`.

## 02_download_controls.py

Downloads the monthly control variables, 2015–2025. Each part runs on its own, so one failure does not stop the others.

| Function | Output | Source | Level |
|---|---|---|---|
| `fuel()` | `data/control_fuel.csv` | EU Weekly Oil Bulletin (DE, AT, FI, FR), UK DESNZ weekly pump prices, Statistics Norway table 09654, Eurostat HICP petrol index (CH) | Country |
| `unemp()` | `data/control_unemployment.csv` | Eurostat `une_rt_m`, seasonally adjusted | Country |
| `hol()` | `data/control_holidays.csv` | Python `holidays` package, weekday public holidays for each city's state or region | City |
| `weather()` | `data/control_weather.csv` | Open-Meteo archive at city-centre coordinates: mean temperature, total precipitation, days with min < 0 °C | City |
| `bast()` | `data/raw/Jawe2021-2023.csv` | BASt annual station tables (road class, published annual traffic) | Station |

Fuel is stored as `ln_fuel`. Units differ by country (EUR, GBP, NOK, index), but the country × calendar-month and
station fixed effects absorb the level differences.

## 02b_comparability.py

Documents how comparable the countries and metros were before the ticket (2019). Nothing is excluded based on it.

- **Countries:** employment rate (ages 20–64) and cars per 1,000 people → `results/comparability_countries_2019.csv`
- **Metros:** population and density from Eurostat metro-region tables → `results/comparability_metros_2019.csv`

## 03_build_panel.py

Builds the cleaned station-month panel from the raw downloads.

- **Monthly averages:** each month is weighted by day of week, so a month with missing weekends is not biased.
  A month needs at least 15 valid days. Missing values are never treated as zero.
- **Country-specific cleaning:**
  - **Germany:** a day counts only if both directions have ≥ 95% data completeness. The script also builds strict
    Pkw and all-vehicle (KFZ) series and checks its 2022 values against BASt's published figures
    (`results/validation_bast_2022.csv`).
  - **Norway:** ramps excluded, months with coverage < 50% dropped.
  - **Finland:** days with more than 2 empty daytime hours dropped.
  - **England:** light vehicles = flow × (1 − large-vehicle share). Nottingham excluded (under 500,000 residents).
    At most 20 stations per metro.
  - **Vienna:** all vehicles minus trucks.
  - **Basel:** only days on which every usual lane reports for a full 23+ hours. Ramps excluded.
  - **Paris and Zurich:** all-vehicle series, 150 randomly drawn stations each (seed 4555). Robustness only
    (`measure == "total"`).
- **Outliers:** a station-month more than 60% away from that station's median for the same calendar month is flagged
  `outlier`. 2020–21 are exempt. Flagged months stay in the saved panel.
- **Coverage flags:** `in50`, `in70`, `in90` require that share of available months, with data both before and after
  May 2023.
- **Merges** the controls from script 02 and adds `germany`, `post` (May 2023 onward) and `nine` (Jun–Aug 2022).

**Outputs:** `data/panel_station_month.csv.gz` (main panel), `results/stations.csv`, `results/cities.csv`,
`results/missing_and_exclusions.csv`, `results/validation_bast_2022.csv`.

## 04_estimate.py

The main analysis. Produces every estimate, test and figure for the headline DiD.

1. **Descriptives:** before/after means by country, and the raw 2019 → 2024 change at the same stations.
   → `descriptives.csv`, `raw_change_2019_2024.csv`
2. **Main table:** Models A/B/C × specs 1/2/3, plus spec 2 on spec 3's sample. Each row has station-, metro- and
   country-clustered SEs, one- and two-sided p-values, 95% CIs, the minimum detectable effect and the country placebo
   test. → `main_results.csv`, `preferred_coefficients.csv` (every coefficient in Model A spec 2),
   `country_placebos.csv`
3. **Time permutation:** cyclically shifts the Germany-minus-controls residual gap to test the null of no effect.
   → `time_permutation.csv`
4. **Event studies** in monthly, quarterly and 12-month bins, joint F test on the leads, and a linear pre-trend test.
   → `event_study_*.csv`, `pretrend_tests.csv`
5. **Robustness** (33 checks): leave one country out, only one control country, equal country weights, motorways vs
   other roads, later start years, 15 km radius, 50/90% coverage, no outlier rule, strict Pkw, adding Paris and
   Zurich, country linear trends, best-matched control metros, and fake start dates in 2017–2019.
   → `robustness.csv`, `metro_match.csv`. Effects for each year 2023–2025 → `effects_by_year.csv`
6. **Figures:** `graphs/fig1_levels.png`, `fig2_indexed.png`, `fig3_event_study.png`, `fig4_specifications.png`.
   Writes `results/indexed_trends.csv`.

All tables go to `results/`. This is the slowest script, because it reruns many fixed-effect regressions.

## 05_write_summary.py

Writes `results/results_summary.txt` straight from the CSVs saved by 03, 04 and 02b, so no number is typed by hand.
Rerun it after 04.

## 06_car_km_did.py

A separate country-year DiD on national car-kilometre totals instead of station counts. The analysis plan is written
in the script's docstring.

- **Run:** `python scripts/06_car_km_did.py`. Add `--refresh` to download the data again; sources get revised, so
  results can change.
- **Outcomes:** car passenger-km (ITF/OECD, falling back to Eurostat; the main outcome), car vehicle-km on national
  territory (Eurostat), and resident cars' vehicle-km (a check only).
- **Series rules:** applied the same way to every country. One source per country, values before the last flagged
  break dropped, series with jumps above 0.5 log points rejected, and at least 2 years in 2017–2019 plus every
  post-ticket year required.
- **Treatment:** Germany × share of the year with the ticket (2023 = 8/12, 2024 = 1).
- **Specs:** 1 = country + year FE. 2 (preferred) = + ln real fuel price and ln population. 3 = + unemployment and
  ln real GDP.
- **Samples:** B (headline) drops 2020–22. A uses all years plus a Germany × 2022 term.
- **Inference:** country placebo ranking. The country-clustered SEs are reported but unreliable with 1 treated country.
- **Outputs:** `data/car_km/panel_car_km.csv` and raw downloads in `data/car_km/raw/`. In `results/car_km/`:
  `main_results.csv`, `series_selection.csv`, `country_placebos.csv`, `headline_coefficients.csv`, `event_study.csv`,
  `pretrend_tests.csv`, `robustness.csv`. In `graphs/car_km/`: `fig1_indexed_car_km.png`, `fig2_placebo_ranking.png`.

Uses none of the station data and changes nothing from scripts 01–05.

## 07_plot_car_km_trends.py

Figure for the car-km analysis. Run it after 06.

- **Top row:** raw passenger-km and vehicle-km, 2019 = 100, Germany vs the control median and interquartile range.
- **Bottom row:** event study (reference 2019) with the spread of the country placebos.
- **Safety check:** recomputes Germany's event-study values and stops if they differ from
  `results/car_km/event_study.csv`.

**Output:** `graphs/car_km/fig3_car_km_trends.png`

## 08_plot_rail_vs_car.py

Descriptive figure: German rail ridership vs German car traffic, 2015–2025. Makes no treatment estimates.

- **Rail:** Eurostat `rail_pa_quartal` (passengers and passenger-km, large operators; excludes U-Bahn, tram and bus).
  Downloaded once to `data/rail/eurostat_rail_pa_quartal_DE.csv`.
- **Car:** German stations from the main sample. Monthly level = month effect from a station + month FE model, so
  changes in which stations report do not move the series.
- **Scaling:** both series are shown as % of the same quarter of 2019.

**Outputs:** `graphs/rail/fig1_rail_vs_car.png`, `results/rail_vs_car_index.csv`

## 09_berlin_paris.py

The DiD with only two cities: Berlin (treated) vs Paris (control).

- **Outcome:** all motor vehicles, because Paris loops cannot separate cars from trucks. Berlin light vehicles is a
  robustness check.
- **Inference:** placebo start dates from May 2016 to May 2019, using 2015–2019 data only. City-clustered SEs are
  impossible with 2 cities, and the station-clustered SEs are far too small.
- **Robustness:** Berlin motorways only, federal roads only, a Paris Olympics dummy, a separate Berlin trend, ending
  in 2024, Models B and C.
- **Outputs:** in `results/berlin_paris/`: `main_results.csv`, `robustness.csv`, `event_study.csv`,
  `monthly_index.csv`. Figure: `graphs/berlin_paris/fig1_berlin_paris.png`.

Paris had its own traffic-reducing policies (30 km/h city-wide, low-emission zone, Olympics, Périphérique 50 km/h),
so it is not a valid control. The script states this in its output.

## 10_german_cities.py

Each German city on its own.

1. **City-by-city DiD:** Model A spec 2 with one German city treated and all control-country stations as controls.
   The other German cities are left out. → `results/german_cities/city_estimates.csv`
2. **Monthly indices:** % vs the same month of 2019 for each city, all of Germany and the control mean.
   → `results/german_cities/city_indices.csv`
3. **Figures:** `graphs/german_cities/fig1_cities_grid.png` (4×4 grid of cities) and `fig2_city_estimates.png`
   (forest plot).

The script also re-estimates all of Germany together as a check; it should match the headline −1.61%. With one treated
city, the metro-clustered SEs are only indicative.

## 11_map_cities.py

Map of the 14 control cities (sized by number of stations) and the 16 German cities, with each counting station
plotted. Uses the main-sample stations from `results/stations.csv`. Vienna and Basel counters have no coordinates, so
only their city marker is shown.

**Output:** `graphs/fig5_map_control_cities.png`

## 12_germany_vs_control_cities.py

Descriptive comparison: Germany (all 16 cities grouped) vs each of the 14 control cities separately. No controls.

- **Index:** each series is a station + month FE index, % vs the same month of 2019, smoothed with a 3-month average.
- **Gap change per city:** (Germany − city) averaged over May 2023–Dec 2025, minus the same gap in 2016–2019.
  Negative means Germany fell relative to that city.
- **Outputs:** in `results/german_cities/`: `germany_vs_control_cities.csv`, `germany_vs_control_cities_index.csv`.
  In `graphs/german_cities/`: `fig3_germany_vs_control_cities.png` (grid), `fig4_germany_vs_control_cities_one_chart.png`.

## 13_city_change_table.py

Simple before/after table for each city.

- **Comparison:** May 2023–Apr 2024 vs May 2022–Apr 2023. Each station is compared with itself in the same calendar
  month a year earlier, which removes seasonality and station-mix effects.
- **Second column:** drops June–August in both years, because the 9-euro ticket and fuel tax cut lowered German
  traffic in the "before" year.
- **Group averages:** each city counts equally, and the table reports Germany minus controls in percentage points.

**Outputs:** `results/city_change_table.csv`, `results/city_change_table.txt`

## 14_full_coefficients.py

Saves every coefficient (the treatment, all controls and the 9-euro term) for specs 2 and 3 in Models A, B and C, with
metro-clustered SEs, two-sided p-values and 95% CIs. Same setup as 04. It exists because 04 saves the full coefficient
table only for Model A spec 2.

- In Model B, `nineX` is dropped as collinear, because 2022 is excluded.
- Model C spec 3 loses England, which has no unemployment data after September 2020.

**Output:** `results/full_coefficients.csv`

## fe.py

Small regression helper imported by most estimation scripts. It needs no extra packages.

- `fit(d, y, xs, fes, weight=None)`: weighted least squares with any number of absorbed fixed effects (iterative
  demeaning). Drops rows with missing values and, in order, any regressor the fixed effects or earlier regressors
  already explain (listed in `r.dropped`). Returns coefficients `r.b`, residuals, `r.n` and the regressor names.
- `vcov(r, cluster)`: cluster-robust covariance with the small-sample correction G/(G−1) × (n−1)/(n−k).
- `test(r, x, cluster)`: coefficient, SE, t, one-sided p (H₁: β < 0), two-sided p and 95% CI, using a t distribution
  with G − 1 degrees of freedom.
