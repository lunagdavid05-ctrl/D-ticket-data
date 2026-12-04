# Deutschlandticket and Car Traffic: ECON 4555 Final Project

**Question:** Did the Deutschlandticket (EUR 49/month nationwide transit pass, launched 1 May 2023) reduce
car traffic in German cities?

**Answer so far:** No detectable reduction. Every method gives estimates close to zero (about -2% to +1%),
and none is statistically distinguishable from zero. Rail ridership clearly rose; car traffic did not
clearly fall. The designs can rule out large drops (above about 4-5%) but cannot detect small ones.

Last updated: 2026-12-02.

---

## Folder overview

| Folder | What it holds | Status |
|---|---|---|
| `City Traffic DiD/` | Main analysis: station-level difference-in-differences, plus the extensions below | Done |
| `synthetic_vkt/` | Synthetic DiD and synthetic control at country level | Done |
| `Traffic Data/Germany (Sensoto API)/eligible_stations.csv` | German station list, read by `City Traffic DiD/scripts/01_download_traffic.py` | Input |
| `Fuel Data (High Frequency)/raw/Weekly_Oil_Bulletin_Prices_History.xlsx` | EU weekly petrol prices, read by `City Traffic DiD/scripts/02_download_controls.py` | Input |
| `Effects of the Deutschlandticket (uniform, slide 8 edited).pptx` | Presentation slides | Final |

This repository holds only the analyses above and the files they read. Earlier raw data, an unrun
triple-difference plan, earlier analyses and literature PDFs were kept locally and are not included.
One input is also not included because of its size (94 MB): `Traffic Data/France/Paris/paris_sensor_weekly.csv`,
used only for the Paris robustness check in `City Traffic DiD/scripts/03_build_panel.py`. All saved results
already include that check, so nothing needs to be rerun to read them.

---

## 1. Main DiD (`City Traffic DiD/`)

Design written before estimation in `ANALYSIS_PLAN.md`.

**Data**
- Monthly average daily light-vehicle traffic (cars + light vans; trucks excluded) at permanent counting
  stations within 25 km of metro areas with 500,000+ residents, January 2015 - December 2025.
- 669 stations in 30 metro areas; 76,654 station-months.
- **Treated:** Germany, 16 cities, 230 BASt stations (via the Sensoto API): Berlin, Bremen, Cologne,
  Dortmund, Dresden, Dusseldorf, Essen, Frankfurt, Hamburg, Hanover, Karlsruhe, Leipzig, Mannheim,
  Munich, Nuremberg, Stuttgart.
- **Controls:** 14 cities, 439 stations.
  - Austria: Vienna (city counters, from 2016)
  - Switzerland: Basel (city counters)
  - Finland: Helsinki
  - Norway: Oslo
  - Great Britain: Birmingham, Bristol, Leeds, Leicester, Liverpool, London, Manchester, Newcastle,
    Sheffield and Southampton (National Highways, from 2017)

**Model (preferred: Model A, specification 2)**
```
ln(Traffic_s,i,c,t) = α_s + λ_t + β·(Germany_c × Post_t)
                     + γ1·ln(FuelPrice_ct) + γ2·Temperature_it + γ3·Precipitation_it
                     + γ4·PublicHolidays_it + γ5·(Germany_c × NineEuro_t)
                     + μ_(c × m) + ε_s,i,c,t
```
- s = station, i = city, c = country, t = month.
- Controls: petrol price and unemployment are national (Eurostat / EU Weekly Oil Bulletin / UK government);
  temperature, precipitation and freezing days are for each city (Open-Meteo, city-centre coordinates);
  public-holiday weekdays are for each city's state or region (Python `holidays` package).
- α_s = station fixed effects; λ_t = month-year fixed effects; μ_(c × m) = country × calendar-month
  fixed effects.
- Post = May 2023 onward. NineEuro = June-August 2022 (the 9-euro ticket and the Tankrabatt fuel tax cut,
  which ran in the same months).
- Effect % = 100 × (exp(β) − 1).
- Models: A = 2015-2025, B = without 2020-2022, C = 2022-2025.
- Specifications: 1 = fixed effects only, 2 = + controls, 3 = + unemployment and freezing days.

**Headline result:** β = −0.0163, **−1.61%**. Metro-clustered p = 0.154 (95% CI −3.8% to +0.6%).
Country placebo p = 0.667.

**Why it is insignificant** (full explanation in `results/why_results_insignificant.txt`)
1. The effect is small. From 2019 to 2024, traffic at the same stations fell 3.9% in Germany and 3.7% in
   the controls.
2. Treatment varies only by country: 1 treated vs 5 controls. The smallest possible placebo p-value is
   1/6 = 0.17, and the minimum detectable effect is about 15%.
3. Estimates flip sign across models (Model C: +2.1%).
4. Germany was already drifting down relative to the controls before 2023.

### Extensions in the same folder

| Analysis | Script | Output | Result |
|---|---|---|---|
| Rail ridership vs car traffic (descriptive) | `scripts/08_plot_rail_vs_car.py` | `graphs/rail/fig1_rail_vs_car.png`, `results/rail_vs_car_index.csv` | By 2025, rail passenger-km is about 10% above 2019 and car traffic about 3% below. No drop in cars at either ticket. |
| Berlin vs Paris | `scripts/09_berlin_paris.py` | `results/berlin_paris/`, `graphs/berlin_paris/fig1_berlin_paris.png` | +16% (wrong direction), driven by Paris's own traffic decline. With a Berlin trend: −0.3% (p = 0.93). Paris is not a valid control. |
| Each German city | `scripts/10_german_cities.py` | `results/german_cities/`, `graphs/german_cities/fig1_cities_grid.png`, `fig2_city_estimates.png` | Most cities between −3% and +1%. Karlsruhe (−9%, 5 noisy stations) and Dortmund (−7%, gap from 2021) are outliers, not ticket effects. |
| Germany (grouped) vs each control city | `scripts/12_germany_vs_control_cities.py` | `graphs/german_cities/fig3_germany_vs_control_cities.png`, `results/german_cities/germany_vs_control_cities.csv` | Descriptive. Gap change after the ticket ranges from −6.4 to +3.3 pts across the 14 control cities; Germany shows no clear break in May 2023. |
| Map of control and treatment cities | `scripts/11_map_cities.py` | `graphs/fig5_map_control_cities.png` | 14 control cities (439 stations, 5 countries) and 16 German cities (230 stations). |
| Country-level car-km (earlier) | `scripts/06_car_km_did.py`, `07_plot_car_km_trends.py` | `results/car_km/`, `graphs/car_km/` | Passenger-km −7.4%, placebo p = 0.39. Vehicle-km −11.7%, but most of the gap came before the ticket. |

### Write-ups and presentation material
- `results/results_summary.txt`: all main numbers
- `results/interpretations.md`: interpretation of the main DiD
- `results/why_results_insignificant.txt`: why the result is insignificant, plus the rail figure
- `results/presentation_plan.txt`: 9-slide talk outline, delivery tips and likely questions
- `results/berlin_paris/interpretation.txt`: Berlin vs Paris write-up

---

## 2. Synthetic DiD (`synthetic_vkt/`)

**Data:** quarterly, 2016 Q1 - 2025 Q4, each country's own national light-vehicle traffic data:

| Country | Source |
|---|---|
| Germany, Finland, Norway | Counters from the main DiD panel |
| Austria | Vienna city counters only |
| Switzerland | Basel city counters only |
| Great Britain | DfT quarterly car + van vehicle-km |

Countries tried and dropped:
- Ireland: the public data stop in early 2021.
- Portugal: the website blocks downloads.
- Italy: only PDF charts are published.
- France: the report link is dead.
- Spain, Denmark, Sweden, Netherlands: no public monthly series.

**Method**
- Synthetic DiD (Arkhangelsky et al. 2021), with synthetic control and plain DiD for comparison.
- `scripts/sdid.py` is a Python port of the authors' R package. It reproduces the published California
  Proposition 99 results exactly (`scripts/00_validate_sdid.py`).
- The outcome is seasonally adjusted using each country's own 2015-2019 averages.
- 2023 Q2 is dropped because it was only partly treated.

**Results**

| Method | Effect | Placebo p (one-sided) |
|---|---|---|
| Synthetic DiD (main) | −0.6% | 0.50 |
| Synthetic control | +0.1% | 0.50 |
| Plain DiD | −0.4% | 0.67 |

- By year: −1.0% in 2023 (second half), +0.2% in 2024, −1.2% in 2025.
- All 15 robustness checks fall between −3.7% and +2.3%.
- Fake start dates in 2018-2019 give effects near zero (+0.1% to +0.7%), as they should.

**Caveat:** apart from Great Britain, the outcome is traffic at counting stations, not vehicle-km. That is
mostly the same data as the main DiD, analysed with a different method.

Full write-up: `results/interpretation.txt`. Figures: `graphs/fig1-fig5`. The original annual vehicle-km
plan is in `STEPS.txt`; its header notes the switch to quarterly traffic data.

---

## 3. Triple difference (`City Traffic DDD/`): plan only

`STEPS.txt` is a 12-step plan comparing German urban roads with motorways, against the same gap in the
control countries.

Two problems found while checking the data:
- Austria and Switzerland have almost no motorway stations, so only Finland, Britain and Norway can serve
  as controls. The smallest possible placebo p-value is then 1/4.
- Most German "non-motorway" stations are federal highways (Bundesstrassen), not urban roads, so stations
  must be reclassified (for example with OpenStreetMap) before estimating anything.

---

## Results across methods

| Method | Effect on car traffic | Main p-value |
|---|---|---|
| Main DiD (Germany vs 5 countries) | −1.6% | metro 0.154; placebo 0.667 |
| Synthetic DiD | −0.6% | placebo 0.50 |
| Synthetic control | +0.1% | placebo 0.50 |
| Berlin vs Paris, with a Berlin trend | −0.3% | 0.93 |
| German cities one by one | about −3% to +1% (most cities) | indicative only |

---

## How to re-run

The scripts need Python 3 with pandas, numpy, scipy, statsmodels, matplotlib, openpyxl, odfpy and
requests. The analysis was run in a temporary virtual environment, so install these first:
`pip install -r "City Traffic DiD/requirements.txt" odfpy`.

```
# Main DiD (run from City Traffic DiD/)
python scripts/03_build_panel.py        # panel from downloaded data
python scripts/04_estimate.py           # main results and robustness
python scripts/05_write_summary.py      # results_summary.txt
python scripts/08_plot_rail_vs_car.py   # rail vs cars (downloads Eurostat rail data once)
python scripts/09_berlin_paris.py       # Berlin vs Paris
python scripts/10_german_cities.py      # per-city graphs

# Synthetic DiD (run from synthetic_vkt/)
python scripts/00_validate_sdid.py      # check the estimator first
python scripts/02_build_panel.py
python scripts/03_estimate.py
python scripts/04_figures.py
```

## Things to cite or check before submitting
- The policy dates in the write-ups come from background knowledge:
  - Paris: 30 km/h in 2021, Peripherique at 50 km/h in October 2024, Olympics in summer 2024
  - Austria: KlimaTicket, October 2021
  - Spain: free commuter rail from September 2022
  - Germany: ticket price rise to EUR 58 in January 2025
- Rail data (Eurostat `rail_pa_quartal`) cover the large rail operators only, not U-Bahn, tram or bus.
