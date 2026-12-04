READ ME FIRST: GUIDE TO THE "CITY TRAFFIC DiD" FOLDER
Project: Did the Deutschlandticket reduce car traffic? (ECON 4555, Transport Economics)
Author: David Luna

This folder holds the main analysis of my final project. It is a station-level difference-in-differences
(DiD) comparing traffic counts in 16 German cities with 14 cities in five control countries (Austria,
Switzerland, Finland, Norway, Great Britain), before and after the Deutschlandticket launched in May 2023.
It also holds three extensions: a country-level car-km regression, a Berlin vs Paris comparison, and a
German city-by-city breakdown.

Nothing in the results was typed by hand. Every number comes from a script, and the summary files are
written from the saved tables.


======================================================================
1. IF YOU ONLY HAVE 15 MINUTES: SUGGESTED READING ORDER
======================================================================
  1. results/interpretations.md       The findings in plain language: short answer, main results,
                                      robustness, limitations and conclusion. Start here.
  2. results/model_walkthrough.txt    Step-by-step explanation of the regression: which cities, what is
                                      measured, the treatment, each control variable, how it is estimated,
                                      and how the standard errors and p-values work.
  3. graphs/fig2_indexed.png          The raw picture: traffic in each country vs the same month of 2019.
  4. graphs/fig3_event_study.png      Event study: Germany vs the controls, month by month.
  5. results/results_summary.txt      Every number behind the interpretation, in one file (sections 1-11).
  6. ANALYSIS_PLAN.md                 The design, data rules, and a dated list of every change made to
                                      the plan, including changes made after the results were seen.

Headline result (Model A, specification 2):
  beta = -0.0163, i.e. about -1.6% light-vehicle traffic in Germany relative to the controls.
  Metro-clustered 95% CI: -3.8% to +0.6% (two-sided p = 0.154). Country placebo p = 0.67.
  Conclusion: no credible evidence of a reduction, but the design cannot rule out a small effect
  (a reduction would need to be roughly 15% to be detected reliably by the placebo test).
  results/why_results_insignificant.txt explains why.


======================================================================
2. THE MODEL IN ONE PARAGRAPH
======================================================================
  ln(Traffic_sict) = a_s + l_t + beta*(Germany_c x Post_t)
                     + g1*ln(FuelPrice_ct) + g2*Temperature_it + g3*Precipitation_it
                     + g4*PublicHolidays_it + g5*(Germany_c x NineEuro_t) + m_(country x calendar month) + e

  s = station, i = city, c = country, t = month. Outcome = average daily light vehicles (cars and light
  vans) at each counting station. Post = May 2023 onward. NineEuro = June-August 2022 (Germany's
  9-euro ticket and fuel-tax cut ran in those months, inside the pre-period). Station and month-year
  fixed effects. Standard errors clustered by metro area (30 clusters).

  Models: A = 2015-2025 (headline), B = A without 2020-2022, C = 2022-2025.
  Specifications: 1 = fixed effects only, 2 = + controls (preferred), 3 = + unemployment and
  freezing days.

  How to read a coefficient: effect in % = 100 x (exp(beta) - 1). For small values this is about
  100 x beta, so beta = -0.0163 means about -1.6%.


======================================================================
3. FOLDER LAYOUT
======================================================================
  ANALYSIS_PLAN.md     Design, data rules, inference plan, known confounding policies, and amendments.
  requirements.txt     Python packages needed to rerun the code.
  scripts/             The code, numbered in the order it runs (see section 4).
  data/                Raw downloads and the cleaned panel (see section 5).
  results/             Tables (.csv) and written explanations (.txt / .md) (see section 6).
  graphs/              Figures (see section 7).


======================================================================
4. scripts/ : WHAT EACH SCRIPT DOES
======================================================================
scripts/README.md documents every script in detail (inputs, outputs, run order). Summary:

  Main analysis
  01_download_traffic.py      Downloads station traffic counts from open government APIs (Germany BASt,
                              Norway, Finland, England, Vienna, Basel, Zurich). Keeps stations within
                              25 km of each city centre.
  02_download_controls.py     Downloads the control variables: fuel prices, unemployment, public
                              holidays, weather, and BASt road classes.
  02b_comparability.py        2019 comparison of countries and cities (employment, car ownership,
                              population, density). Documentation only; nothing is excluded by it.
  03_build_panel.py           Cleans the raw data into one station-month panel: monthly averages,
                              coverage rules, outlier flags, and merges in the controls.
  04_estimate.py              THE MAIN REGRESSIONS. All models and specifications, clustered SEs,
                              country placebo test, time permutation test, event studies, pre-trend
                              tests, 33 robustness checks, and figures 1-4.
  05_write_summary.py         Writes results/results_summary.txt from the saved tables.
  fe.py                       Small helper used by the other scripts: least squares with absorbed fixed
                              effects and clustered standard errors.

  Extensions (each reads the panel from 03; none changes the main results)
  06_car_km_did.py            Alternative regression: national car-kilometres for about 18 European
                              countries, country-year DiD.
  07_plot_car_km_trends.py    Figure for the car-km analysis.
  08_plot_rail_vs_car.py      Figure: German rail ridership vs German car traffic (descriptive).
  09_berlin_paris.py          The same DiD with only two cities: Berlin vs Paris.
  10_german_cities.py         Each German city on its own vs the controls.
  11_map_cities.py            Map of the treated and control cities and stations.
  12_germany_vs_control_cities.py   Germany vs each control city separately (descriptive).
  13_city_change_table.py     Simple before/after change for each city (descriptive).
  14_full_coefficients.py     Every coefficient (treatment, controls, 9-euro term) for all models.

  To rerun: pip install -r requirements.txt, then run the scripts in number order with
  python scripts/<name>.py. Scripts 01, 02, 02b, 06 and 08 download data; the rest run offline.


======================================================================
5. data/ : WHAT EACH DATA FILE IS
======================================================================
  panel_station_month.csv.gz  THE ANALYSIS DATASET. One row per station per month, with traffic,
                              controls, treatment indicators, coverage and outlier flags.
  control_fuel.csv            Monthly fuel price by country (stored as a log).
  control_unemployment.csv    Monthly unemployment rate by country (Eurostat).
  control_holidays.csv        Weekday public holidays per city per month.
  control_weather.csv         Monthly temperature, precipitation and freezing days per city.
  raw/                        Untouched downloads, one folder per source (de, no, fi, gb, at, ch, zh),
                              station lists (stations_*.csv), BASt annual tables (Jawe*.csv), download
                              failure logs (_failures_*.csv), and map borders (map/).
  car_km/                     Data for the car-km extension (panel_car_km.csv plus raw downloads).
  rail/                       Eurostat German rail passenger data for the rail vs car figure.

  You should not need to open the raw files. The panel is the only input to the regressions.


======================================================================
6. results/ : HOW TO READ THE OUTPUT
======================================================================
Files ending in .txt or .md are written explanations. Files ending in .csv are the tables they quote.
Throughout: "coef" = beta in log points, "pct" or "effect_pct" = 100 x (exp(beta) - 1),
"metro" = clustered by metro area, "p_one" = one-sided p (H1: beta < 0), "p_two" = two-sided p,
"lo"/"hi" = 95% confidence interval.

  Written explanations
  interpretations.md          Findings in plain language. Best single file to read.
  model_walkthrough.txt       The regression explained step by step, including what each control does.
  results_summary.txt         Every result in one place. Sections: 1 headline, 2 main regressions,
                              3 other inference, 4 all coefficients, 5 descriptives, 6 pre-trend tests,
                              7 event study, 8 effects by year, 9 robustness, 10 sample and exclusions,
                              11 pre-treatment comparability.
  why_results_insignificant.txt   Why the estimate is not significant (small effect, effectively
                              6 country-level observations, unstable signs, pre-trends).
  city_change_table.txt       Simple before/after % change for each city.
  presentation_plan.txt       My own notes for the class presentation. Not part of the analysis.
  build_log.txt               Log from 03_build_panel.py (station counts, data checks).
  estimation_log.txt          Log from 04_estimate.py (raw console output of the regressions).

  Main tables (from 04_estimate.py)
  main_results.csv            Models A/B/C x specs 1/2/3: coefficient, % effect, SEs clustered three
                              ways (station, metro, country), p-values, CIs, minimum detectable effect,
                              and placebo p-values. The headline row is Model A, spec 2.
  preferred_coefficients.csv  Every coefficient in the headline model. D = treatment,
                              nineX = Germany x June-August 2022.
  full_coefficients.csv       Same, for specs 2 and 3 in all three models (from script 14).
  country_placebos.csv        The estimate when each control country is treated as if it got the
                              ticket. If Germany's estimate is not unusual among these, the effect is
                              not distinguishable from noise.
  time_permutation.csv        Placebo test that shifts the treatment date through time.
  robustness.csv              33 alternative versions of the headline model (one row each).
  effects_by_year.csv         Separate effects for 2023, 2024 and 2025.
  event_study_month_*.csv,    Event-study coefficients (Germany vs controls in each month, quarter or
  event_study_quarter_*.csv,  year relative to the launch). k = periods from May 2023; negative k =
  event_study_year_A.csv      before the ticket. Suffix A/B/C = model.
  pretrend_tests.csv          Tests of whether Germany and the controls were already diverging before
                              May 2023 (parallel-trends check).

  Descriptive and sample tables
  descriptives.csv            Mean traffic before/after by country.
  raw_change_2019_2024.csv    Raw % change 2019 to 2024 at the same stations, by country.
  indexed_trends.csv          Monthly index (2019 = 100) by country, the data behind fig2.
  city_change_table.csv       Data behind city_change_table.txt.
  stations.csv                Every station: location, city, road type, coverage, and whether it is in
                              the main sample (in70 = TRUE).
  cities.csv                  Station counts and coverage by city.
  missing_and_exclusions.csv  How many stations were dropped at each cleaning step, by country.
  metro_match.csv             How closely each control city tracked Germany in 2017-2019.
  comparability_*_2019.csv    2019 country and city characteristics (from 02b).
  validation_bast_2022.csv    Check of my German traffic figures against BASt's official 2022 numbers
                              (median ratio 0.9995).
  rail_vs_car_index.csv       Data behind the rail vs car figure.

  Extension folders (each has its own written explanation; read that first)
  car_km/                     Country-level car-km regression. Read interpretation_car_km.md.
                              Headline: -7.4% passenger-km, placebo p = 0.39 (not significant).
  berlin_paris/               Berlin vs Paris only. Read interpretation.txt. Berlin rose about 16%
                              relative to Paris, because Paris traffic kept falling under its own
                              policies; Paris is not a valid control.
  german_cities/              Each German city on its own. city_estimates.csv has one row per city;
                              city_indices.csv and germany_vs_control_cities*.csv are the data behind
                              the graphs/german_cities figures.


======================================================================
7. graphs/ : FIGURES
======================================================================
  fig1_levels.png                 Average traffic levels by country (affected by which stations report).
  fig2_indexed.png                Traffic vs the same month of 2019, by country.
  fig3_event_study.png            Event studies: Germany vs controls before and after May 2023.
  fig4_specifications.png         Estimates across models, with metro-clustered and placebo intervals.
  fig5_map_control_cities.png     Map of treated and control cities and stations.
  rail/fig1_rail_vs_car.png       German rail ridership vs car traffic, % of the same quarter of 2019.
  car_km/                         Figures for the car-km extension.
  berlin_paris/                   Figure for the Berlin vs Paris comparison.
  german_cities/                  City grid, city-by-city estimates (forest plot), and Germany vs each
                                  control city.


======================================================================
8. TWO THINGS WORTH KNOWING WHEN READING THE RESULTS
======================================================================
  - The treatment varies only by country: one treated country and five controls. Station- and
    metro-clustered standard errors are therefore probably too small, so I treat the country
    placebo test as the main evidence. With 6 countries its smallest possible p-value is 1/6.
  - The 9-euro coefficient (nineX, about -8.6%) captures both the 9-euro ticket and the fuel-tax cut,
    which ran in the same months. It is a control that keeps summer 2022 from distorting the
    pre-period, not an estimate of the 9-euro ticket alone.
