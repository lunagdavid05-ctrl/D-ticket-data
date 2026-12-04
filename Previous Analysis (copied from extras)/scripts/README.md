# ECON 4555 Final Project: Did the Deutschlandticket move people from cars to rail?

**Question.** Germany launched the Deutschlandticket on 1 May 2023: €49 a month for unlimited local and regional public transport nationwide. Did it raise rail ridership and reduce road traffic?

**Approach.** Difference-in-differences (DiD) with Germany as the treated country and France and the Netherlands as controls. The sample runs from 2015 to 2025 with the COVID period dropped. A Germany-only time-series regression asks directly whether rail ridership affects road traffic.

**Short answer so far.** The national data show neither a clear rise in German rail ridership nor a clear fall in German road traffic caused by the ticket. Any modal shift is too small for these designs to detect. Details are in [Current results](#current-results).

---

## Folder guide

| Folder / file | Contents |
|---|---|
| `Rail Ridership Data/` | Rail ridership: Eurostat quarterly (all of Europe), Paris and Lille validations, Denmark, UK, Japan/Taiwan. See its `README.md` |
| `Rail Ridership Data/controls/` | Cached control variables used by the v2 models: macro series, strike calendar, school holidays, line closures, train-km, road-fuel deliveries, BASt station states, UK macro series from the ONS (`uk_macro_quarterly.csv`) |
| `Rail Ridership Data/mode_comparison/` | Annual ridership by mode (metro, local rail, bus) for DE/FR/NL |
| `Rail Ridership Data/Destatis 3.xlsx` | Destatis table 46181-0015, downloaded by hand from GENESIS-Online: quarterly passengers and passenger-km by type of transport and federal state, 2015Q1 onward. `Destatis 1.xlsx` and `46181-0015_en.xlsx` are earlier, incomplete exports |
| `Rail Ridership Data/city_metro/` | Annual metro/urban-rail ridership for 10 cities (5 German, 5 matched controls), compiled by hand from operator reports, Destatis, audit reports and Wikipedia. One source per value; spliced/secondary values flagged |
| `Rail Ridership Data/uk_metro/` | UK metro, light-rail and tram journeys and passenger-km by system, financial years (DfT LRT0101/LRT0103). Raw `.ods` files in `raw/` |
| `Rail Ridership Data/graphs/` | Rail plots and DiD figures (event studies, permutation, trends) |
| `Traffic Data/Germany/` | The 10 original German BASt counting stations (web exports) |
| `Traffic Data/Germany (Sensoto API)/` | 15 more BASt stations, randomly chosen, from the Sensoto API. See its `README.md` |
| `Traffic Data/France/` | Paris loop sensors, Bordeaux, Rennes, Haute-Garonne rural roads, Lyon national roads, Toulouse. See the READMEs |
| `Traffic Data/Netherlands/` | Rijkswaterstaat INWEVA (national roads near 5 cities) and Utrecht. See its `README.md` |
| `Traffic Data/Do not use this data/` | Older BASt station exports (`*_good` folders), excluded from every analysis. The reason isn't recorded. They appear to be the earliest station downloads, replaced by `Traffic Data/Germany/` |
| `Weather Data/` | Open-Meteo weather: Paris, Munich, national population-weighted (DE/FR/NL/UK), and per DiD unit |
| `Fuel Data (High Frequency)/` | Eurostat monthly fuel deliveries, EU Weekly Oil Bulletin prices, fuel/unemployment controls |
| `Deutschlandticket Data/` | Monthly and quarterly ticket holders, 2023–2025 (VDV/DB evaluation reports) |
| `French Data/` | SNCF Transilien train counts and station footfall (with English translations) |
| `Previous Literature/` + PDFs in the root | Related papers (Borenstein & Davis 2024; Dray; a Deutschlandticket sustainability study; a Hamburg-area Deutschlandticket study) |
| `Event Study H1-H3/` | Event-study DiD (k != -1 relative-time dummies) for rail, metro and road traffic with one-sided tests of H1-H3: script, `results/` (tests, coefficients, interpretation) and `graphs/` |
| `Metro DiD/` | All three metro DiD scripts (`did_metro_de_fr_nl.py`, `did_metro_de_fr_uk.py`, `did_metro_cities.py`) with their outputs in `results/` (tables, panels, interpretation write-ups) and figures in `graphs/`. Scripts read shared data from the project root |
| `regression results/` | All non-metro regression tables, panels, robustness checks and the interpretation write-ups (`*_interpretation.md`, `*_summary.md`) |
| `traffic plots/` | Road-traffic figures |

---

## Scripts

### Download data
Every source is free and open, and none needs an account. Scripts write into the data folders above.

| Script | What it downloads |
|---|---|
| `download_rail_data.py` | Paris rail validations (daily), Eurostat rail quarterly (DE/FR/DK), Denmark |
| `download_europe_uk_rail_data.py` | UK DfT/TfL/ORR and more European rail series |
| `download_japan_taiwan_rail_data.py` | Taiwan TRA/MRT/HSR, Japan rail |
| `download_fuel_data.py` | Eurostat monthly fuel deliveries; EU Weekly Oil Bulletin prices |
| `download_france_traffic_data.py` | Paris permanent loop sensors → weekly counts |
| `download_france_cities_traffic.py` | Bordeaux, Rennes, Toulouse counts |
| `download_france_rural_traffic.py` | Haute-Garonne rural permanent stations (annual daily traffic) |
| `download_lyon_traffic.py` | Lyon national-road annual traffic (city sensor history isn't public) |
| `download_netherlands_traffic.py` | INWEVA annual traffic near Dutch cities; Utrecht |
| `download_weather_data.py` | Open-Meteo weather for Paris |
| `download_lille_transit.py` | Lille metro/tram/bus validations, monthly |
| `download_mode_ridership.py` | Annual ridership by mode for DE/FR/NL (parses a UBA PDF) |
| `download_sensoto_bast_stations.py` | Random sample of 15 extra BASt stations from the Sensoto API |
| `prepare_destatis_tram.py` | Not a download: turns `Destatis 3.xlsx` into national German tram/Stadtbahn/U-Bahn passengers and passenger-km (`mode_comparison/de_destatis_tram_{quarterly,annual}.csv`) |
| `download_uk_metro_data.py` | UK metro/light-rail ridership by system (DfT LRT0101, LRT0103); UK employment, GDP and fuel CPI (ONS LF24, ABMI, D7EC); weather for 8 UK cities |

### Plots
| Script | Output |
|---|---|
| `plot_daily_traffic.py`, `plot_city_traffic.py` | Early BASt station plots (use the old export / `_good` folders) |
| `plot_germany_stations_compare.py` | Weekly traffic at all German stations. Also defines the station loader and outage rule used by the DiD scripts |
| `plot_country_traffic_compare.py`, `plot_country_traffic_dticket.py` | Road-traffic index for DE/FR/NL |
| `plot_paris_sensors.py`, `plot_paris_sensor_map.py`, `plot_france_rural_traffic.py` | French traffic |
| `plot_germany_rail.py`, `plot_germany_france_rail.py`, `plot_rail_passengers.py`, `plot_turkey_rail.py`, `plot_europe_rail_ridership.py` | Rail ridership |
| `plot_local_rail.py`, `plot_mode_comparison.py` | Local rail / metro / bus by mode |
| `plot_dticket_users.py` | Deutschlandticket holders |
| `Metro DiD/plot_city_metro_trends.py` | City metro ridership trends, 10 cities indexed 2019 = 100 (`Metro DiD/graphs/city_metro_trends.png`) |

### Models
Each newer version *imports* the older script instead of editing it, so older outputs stay reproducible.

| Script | Design | Status |
|---|---|---|
| `did_munich_paris.py` | München-Riem vs Paris, weekly traffic. Two units; a worked example of the pipeline | Early test |
| `did_rail_germany_france.py` | Rail: Germany vs France, quarterly | Superseded |
| `did_rail_de_fr_nl.py` | Rail: Germany vs France + Netherlands (v1) | Superseded by v2 |
| `did_rail_de_fr_pretrends.py` | Rail: Germany vs France only, focused on pre-trends | Supplementary |
| `Metro DiD/did_metro_de_fr_nl.py` | Metro/tram ridership vs French metros (+ NL), annual | Superseded by `Metro DiD/did_metro_de_fr_uk.py` |
| `did_traffic_de_fr_nl.py` | Road traffic: station panel (v1) | Superseded by v2 |
| **`did_rail_de_fr_nl_v2.py`** | **Rail v2: extended controls, Models 1–4, event study, robustness, permutation over European countries** | **Current** |
| **`did_traffic_de_fr_nl_v2.py`** | **Road v2: station panel + national road-fuel deliveries, same framework. `--stations all` = 25 German stations** | **Current** |
| **`did_traffic_rail_ridership.py`** | **Germany only, no DiD: does rail ridership affect road traffic?** | **Current** |
| **`Metro DiD/did_metro_de_fr_uk.py`** | **Metro DiD: German tram/U-Bahn vs French and UK metros, annual, rail v2 framework (Models 1, 2, 4; event study; robustness; permutation). `--measure pkm` = all countries in passenger-km** | **Current** |
| **`Metro DiD/did_metro_cities.py`** | **City metro DiD: Munich, Hamburg, Berlin, Cologne, Frankfurt vs Lyon, Rotterdam, Vienna, Lille, Toulouse. Pooled and matched-pair (pair x year FE) models, event study, robustness, randomization inference. Needs `holidays` (pip)** | **Current** |
| **`Metro DiD/did_metro_cities_twfe.py`** | **TWFE version of the city DiD, ln Y = city FE + year FE + β Germany×Post + γ'X, estimated under 11 control sets to show which controls move β** | **Current** |
| **`Event Study H1-H3/event_study_h1_h3.py`** | **Event-study DiD for H1 (rail), H2 (metro), H3 (road traffic): ln Y = unit FE + time FE + sum_k b_k Germany x D_k + g'X; one-sided tests on mean post b_k** | **Current** |

---

## How to run

**Requirements.** Python 3.9+ with `pandas numpy statsmodels scipy matplotlib openpyxl`. Some download scripts need extras: `pdfplumber` for `download_mode_ridership.py`, and `odfpy` for the UK ORR files and `download_uk_metro_data.py`.

```bash
pip install pandas numpy statsmodels scipy matplotlib openpyxl pdfplumber odfpy
```

**Order.** Run everything from `Final Proj/`. Data and control caches are already in the repo, so the downloads are only needed to refresh them.

```bash
python did_rail_de_fr_nl_v2.py                 # 1. writes regression results/did_rail_de_fr_nl_v2_panel.csv
python did_traffic_de_fr_nl_v2.py --stations all   # 2. reads the rail v2 panel; writes the *_allstations_* panels
python did_traffic_rail_ridership.py           # 3. reads both panels + the German station files
python "Metro DiD/did_metro_de_fr_uk.py"       # 4. reads the rail v2 panel (DE/FR controls) + UK data
python "Metro DiD/did_metro_de_fr_uk.py" --measure pkm  # 5. same, all countries in passenger-km (outputs *_pkm)
python "Metro DiD/did_metro_cities.py"         # 6. city pairs; reads controls/macro_quarterly.csv, fetches city weather once
```

Steps 4–5 need the UK data from `python download_uk_metro_data.py`. Step 5 also needs the German passenger-km from `python prepare_destatis_tram.py`. Both are already done.

Step 2 without `--stations all` reproduces the earlier 10-station results (no `_allstations` suffix). The v2 scripts fetch missing controls (Eurostat, Open-Meteo, school holidays) over the internet the first time. After that they use the caches in `Rail Ridership Data/controls/` and `Weather Data/`.

---

## Current results

The full write-ups are in `regression results/` (metro ones in `Metro DiD/results/`):
- `did_rail_de_fr_nl_v2_interpretation.md`
- `did_traffic_de_fr_nl_v2_interpretation.md`
- `did_traffic_de_fr_nl_v2_allstations_interpretation.md`
- `did_traffic_rail_ridership_summary.md`
- `Metro DiD/results/did_metro_de_fr_uk_interpretation.md`
- `Metro DiD/results/did_metro_cities_interpretation.md`
- `Metro DiD/results/did_metro_cities_twfe_interpretation.md` (TWFE with controls: which controls move β)
- `Event Study H1-H3/results/event_study_interpretation.md` (hypothesis tests H1-H3)

### 1. Rail ridership DiD (v2)
Quarterly data, Germany vs France + Netherlands. Driscoll-Kraay standard errors.

| | (1) Baseline | (2) Main controls | (3) Extended | (4) Country trends |
|---|---|---|---|---|
| ln passengers | +1.8% | −4.0%** | −1.7% | −3.7% |
| ln passenger-km | +8.8%*** | +0.7% | +8.0%* | +8.6% |

- **Permutation test.** Each of 23 European countries is labelled "treated" in turn. Germany ranks in the middle (p = 0.78 for passengers, 0.61 for passenger-km).
- **Verdict.** No credible increase in trips. Passenger-km gives at most a modest effect, and it depends on the macro controls.

### 2. Road traffic DiD (v2, 25 German stations)
- **Counting stations.** The estimates range from −6% to +10%. The only significant ones are *positive*, which is the wrong direction for a car-to-rail shift.
- **National road-fuel deliveries.** They fall 4–15% relative to the controls, but:
  - the gap began before the ticket;
  - it depends on the macro controls;
  - it is normal compared with other European countries (permutation p = 0.46).
- **Verdict.** No credible evidence that the ticket reduced road traffic.

### 3. Does rail ridership affect road traffic? (Germany only)
Quarterly data; ln road traffic regressed on ln national rail ridership plus controls.
- **Levels:** no robust relationship.
- **Year-over-year changes:** an elasticity of about −0.11 to −0.17.
  - For station traffic, it comes entirely from the 2022 9-euro summer.
  - For road fuel with passenger-km, about −0.13 survives without that summer.
- **Rail strikes as an instrument:** the estimates are negative too, but the instrument is weak (F ≈ 2–3).
- **Verdict.** At most about 1% less road traffic per 10% more rail ridership.

### 4. Metro ridership DiD (Germany vs French and UK metros)
Annual data. German tram/Stadtbahn/U-Bahn vs Paris Métro, French metros outside Paris, London Underground, DLR, and Tyne & Wear + Glasgow. UK data are financial years.

| | (1) Baseline | (2) Main controls | (4) Country trends |
|---|---|---|---|
| ln metro ridership (DE passengers) | +7.5%** | −8.1% | +1.0% |
| Permutation p | 0.50 | 0.33 | 1.00 |
| ln metro passenger-km (all countries) | +9.1%* | −9.2% | +0.9% |
| Permutation p | 0.67 | 0.50 | 1.00 |

- **Baseline estimate:** positive, but it fails the pre-trend test (p = 0.014). A fake 2017 policy also gives a significant +2.4%.
- **Driven by London:** without London's Underground and DLR, the estimate is +1.0% (+2.4% in passenger-km). London's post-COVID recovery has been unusually weak.
- **Measuring every country in passenger-km** (German data from Destatis) gives the same picture.
- **Verdict.** No robust evidence that the ticket raised German metro/tram ridership.

---

## Known issues and caveats
- **Inference.** There is one treated country and two controls, so conventional p-values overstate precision. The permutation tests are the more honest inference.
- **Macro controls.** Employment and GDP have implausible coefficients and swing several results. Germany's employment series also has a 2020–21 survey break.
- **Dutch data.**
  - Eurostat's Dutch rail data for 2015–19 is interpolated from annual figures.
  - Dutch school-holiday data start in 2020.
- **UK metro data.** DfT reports financial years (April–March). The metro DiD places them in the year they start. UK strike days and school holidays aren't included.
- **Hand-compiled controls.** The strike calendar (`Rail Ridership Data/controls/rail_strike_events.csv`) was compiled from press reports and should be checked.
- **Road-fuel measure.** Fuel deliveries mix cars and trucks and are affected by the 2022 Tankrabatt, France's 2022 fuel rebate, EV uptake and fuel tourism.
- **Syncing.** This folder syncs between machines (Syncthing). Not every machine has the Python packages installed.

---

## Project history

Reconstructed from file names, script docstrings, data READMEs and file dates.
- **Before 6 Nov 2026: approximate.** Almost every file on this machine shows 6 Nov 2026 as its date, which is when the folder was synced over, not when the work was done. The only dates for that period come from file names or notes.
- **From 6 Nov onward: reliable.** Those dates are file modification dates.
- **Not recorded:** the reasons behind design decisions, unless a script or write-up states them.

| Date | Work |
|---|---|
| ~17 Sep 2026 | First BASt traffic export (`BatchExport_2026-09-17…`; station Britz, `plot_daily_traffic.py`) |
| ~27 Sep 2026 | Rail data download: Paris validations, Eurostat quarterly, Denmark (`download_rail_data.py`) |
| ~14 Oct 2026 | UK and wider European rail data (`download_europe_uk_rail_data.py`) |
| ~19 Oct 2026 | Second BASt batch export (zip in `Rail Ridership Data/`) |
| *Before 6 Nov (undated)* | Japan/Taiwan rail and high-frequency fuel downloads; Destatis fuel and Eurostat passenger tables; first German station plots from the `_good` station folders (`plot_city_traffic.py`) |
| 6 Nov | Folder synced to this machine |
| 9–11 Nov | French traffic (Paris, Bordeaux, Rennes, Toulouse) and Dutch traffic (INWEVA, Utrecht) downloaded |
| 12–13 Nov | Paris sensor plots; new set of 6 German stations in `Traffic Data/Germany/`, with the old `_good` folders moved to "Do not use this data"; German station and cross-country traffic comparisons |
| 16 Nov | 4 more German stations (Eichstätt, Gescher, Kopernitz, Werbig), giving the 10-station set; Munich vs Paris pilot DiD; Paris and Munich weather; Haute-Garonne rural and Lyon traffic |
| 17–18 Nov | Deutschlandticket holder data and plot; previous-literature folder |
| 20 Nov | First rail DiD (Germany vs France) |
| 24 Nov | Road-traffic DiD v1 (DE vs FR + NL); country traffic and European rail plots |
| 25 Nov | Rail DiD v1 with the Netherlands; Germany–France pre-trend analysis; metro DiD; local rail and mode-comparison data (Lille, UBA/INSEE/CBS) |
| 27 Nov | **v2 models.** Rail v2 with extended controls, robustness and permutation; road v2 with road-fuel deliveries; 15 more stations from the Sensoto API; 25-station rerun; interpretation write-ups |
| 29 Nov | Rail-ridership → road-traffic analysis. First run as an added regressor in the DiD, then rewritten as a Germany-only time series (`did_traffic_rail_ridership.py`, `did_traffic_rail_ridership_summary.md`). This README. UK metro data downloaded (DfT, ONS, Open-Meteo; `download_uk_metro_data.py`); metro DiD of Germany vs French and UK metros (`did_metro_de_fr_uk.py`, `did_metro_de_fr_uk_interpretation.md`). German tram passenger-km from Destatis 46181-0015 (downloaded by hand; `prepare_destatis_tram.py`); passenger-km version of the metro DiD (`--measure pkm`). Also fixed a parsing bug that had dropped the UK passenger-km for the year ending March 2025 | City-level metro DiD of 5 German cities vs 5 matched European cities (`did_metro_cities.py`, `did_metro_cities_interpretation.md`; data in `Rail Ridership Data/city_metro/`): no effect (baseline −1%, randomization p = 0.87; pairs −1%, p = 0.94), clean pre-trends. Metro DiD scripts, results and figures moved into `Metro DiD/` |
