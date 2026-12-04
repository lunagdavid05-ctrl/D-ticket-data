# Alternative regression: kilometres travelled by car

Script: `scripts/06_car_km_did.py`. Its opening notes give the rules, which were written before any regression on these
data. The raw series and the station-count results had already been seen, so this is not a blind pre-registration.
The station-count analysis is unchanged.

## Short answer

**Car-km data add countries, but not precision. They don't show credible evidence that the ticket reduced driving,
and they don't show that it had no effect.**

- **Headline (passenger-km, without 2020-22, spec 2): -7.4%** for a full ticket year. The approximate placebo
  interval is **-35% to +32%**. The one-sided country placebo p-value is **0.39**: Germany has the 7th-lowest
  estimate of 18 countries.
- **Vehicle-km (data to 2023): -11.7%**, the lowest of 16 countries (one-sided p = 0.0625, the lowest possible).
  This is the strongest result pointing to a reduction, but **much of Germany's gap came before the ticket** (see below).

## Data and design

| | Station counts (existing) | Car-km (this file) |
|---|---|---|
| Unit | station-month | country-year |
| Control countries | 5 | 17 (passenger-km) / 15 (vehicle-km) |
| Lowest possible placebo p (one-sided) | 0.167 | 0.056 / 0.0625 (still above 0.05) |
| Observations in the headline sample | 76,654 | 88 (passenger-km) / 64 (vehicle-km, same spec) |
| After the ticket | 32 months | 2023 (8 of 12 months) and 2024; vehicle-km has 2023 only |
| Roads | mostly where counters are | intended to be national |
| Smallest detectable reduction (placebo-based) | about 15% | about 35% / 15% |

- **Passenger-km (main):** ITF/OECD; Eurostat for Denmark, Latvia and Turkey, whose ITF series is missing or fails the
  rules. Passenger-km also depends on people per car, which is often assumed rather than measured.
- **Vehicle-km:** Eurostat, on national territory. Germany's definition (resident vehicles only) is used where a
  usable series exists; otherwise the series also includes foreign vehicles.
- **Model:** country and year fixed effects, with Germany x the share of the year with the ticket (2023 = 8/12, 2024 = 1).
  Spec 2 adds the real fuel price and population. Spec 3 also adds unemployment and real GDP. The coefficient is
  for a full year, so the vehicle-km estimate scales up a 2023 change by 1.5. That assumes the effect is proportional
  to the months covered.

## Results

| Outcome | Sample | Spec 1 | Spec 2 | Spec 3 | One-sided placebo p (specs 1 / 2 / 3) |
|---|---|---|---|---|---|
| **Passenger-km** | **B: without 2020-22** | -7.5% | **-7.4% (headline)** | -1.8% | 0.44 / **0.39** / 0.56 |
| Passenger-km | A: all years | -7.0% | -6.7% | -1.0% | 0.28 / 0.22 / 0.44 |
| Vehicle-km | B | -13.1% | -11.7% | -11.0% | 0.125 / 0.0625 / 0.0625 |
| Vehicle-km | A | -11.6% | -10.2% | -8.9% | 0.125 / 0.125 / 0.125 |
| Resident cars' vehicle-km (check only) | B | -10.9% | -12.7% | +0.2% | 0.25 / 0.17 / 0.42 |
| Resident cars' vehicle-km (check only) | A | -12.9% | -13.5% | -2.8% | 0.17 / 0.17 / 0.33 |

No test is significant at 5% on the country placebo test. Passenger-km and vehicle-km can't reach 5% with these
samples, so that alone says little; the wide placebo spread and the pre-ticket changes matter more. In the two
passenger-km samples, adding unemployment and GDP reduces the estimate to between -1% and -2%. The output files
also include country-clustered p-values, labelled UNRELIABLE: with one treated country they are far too small.

## Why the vehicle-km result isn't convincing evidence

Germany's gap with the controls, compared with 2019 (spec 2; these are not scaled to a full year):

| | 2017 | 2018 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| Vehicle-km | +3.5% | +2.0% | +1.5% | -3.5% | **-4.3%** | -6.4% | no data |
| Passenger-km | +3.1% | +1.7% | +1.2% | -1.0% | -0.9% | -4.0% | -5.5% |

- **Vehicle-km:** the gap was already -4.3% in 2022, before the ticket. The 2022-to-2023 change is only about
  2 percentage points, but sample B compares 2023 with 2017-19, so it also counts the earlier decline.
  2022 also included the 9-euro ticket and fuel tax cut, so it isn't a clean comparison year either.
- **Both outcomes:** Germany's gap was falling before 2019 too. A fake policy in 2019 gives -2.5% (passenger-km) and
  -2.2% (vehicle-km). Neither is unusual among the countries (two-sided p = 0.33 and 0.44), but three pre-years
  make these tests weak, and they can't confirm parallel trends.

## Robustness (passenger-km, sample B, spec 2 unless stated)

| Check | Effect | One-sided placebo p |
|---|---|---|
| Leave out one control at a time | -4.5% (Turkey) to -8.8% (Latvia) | 0.35 to 0.53 |
| **Without controls that have "estimated" values** (10 controls left) | **+1.2%** | 0.73 |
| ITF series only | -5.4% | 0.33 |
| Per resident | -5.2% | 0.50 |
| 2023 counted as fully treated / without 2023 | -6.4% / -6.7% | 0.39 / 0.39 |
| Without 2017 | -7.7% | 0.39 |
| Add AU, JP, MD and NZ (spec 1; same-country comparison is -7.5%) | -6.3% | 0.36 (lowest possible 0.045) |
| 12 shared countries, to 2023: passenger-km / vehicle-km | -8.8% / -11.5% | 0.42 / 0.083 (lowest possible 0.083) |
| Start in 2013, **ignoring the German data break (not credible)** | -13.6% | 0.22 |

**The sign depends on data quality.** Leaving out the controls with estimated values (CZ, HR, HU, MK, MT, PL, TR)
changes the estimate from -7.4% to +1.2%. The 2013 check shows how the unflagged German break can make the
"reduction" look larger.

## Data problems

1. **German passenger-km** drops about 5% from 2016 to 2017 with no flag in the ITF data, so the main sample starts
   in 2017. The 2021-24 values are provisional.
2. **German vehicle-km on national territory** ends in 2023 on Eurostat. *Verkehr in Zahlen 2025/26* may have 2024, but
   the ministry's website (bmv.de) couldn't be reached (both connection attempts timed out), so I couldn't check.
3. **KBA (resident cars)** uses odometer readings from inspections. Its series barely falls in 2020 and keeps falling
   until 2023, which looks like smoothing over time. COVID-era declines may therefore show up in the ticket period.
   That explanation is inferred from the series' pattern. According to web search summaries of KBA and press pages
   (the original KBA reports weren't opened), KBA changed its method in the 2025 report, and the old and new values
   can't be compared. **Don't join the old 2024 value (594 bn km) to the new 2025 value (562 bn km).**
4. **Clear errors:** Eurostat `road_tf_vehmov` shows Croatia's 2023 car-km as about 0.3 bn (21.9 bn in
   `road_tf_veh`). The jump rule rejects the first series and uses the second. Dutch Eurostat passenger-km appears to
   switch to vehicle-km in 2019, but the ITF series is used instead.
5. **Suspicious values still in the sample** (kept, so the sample wasn't changed after seeing the results): Dutch ITF
   passenger-km is identical in 2018 and 2019. Romanian vehicle-km rises steadily through COVID, which suggests it is
   modelled. Malta's passenger-km and vehicle-km follow the same index, so its passenger-km may really be vehicle-km.
   North Macedonia and Turkey have very large increases, and Turkey has no data for 2017, 2021 or 2022.
   There may be other problems that the rules don't catch.
6. **Not eligible:** the UK has a flagged 2020 break in passenger-km, and its usable vehicle-km series lacks the fuel-price
   and other controls after 2020. Italy has no 2023 value on Eurostat and no 2024 value on ITF. Austria is in the
   vehicle-km sample only; France is in passenger-km but not vehicle-km. See `series_selection.csv` for every series.
7. **Not included:** weather, public holidays and country trends. Sources can be revised; the downloads used here are
   saved in `data/car_km/raw/`, and `--refresh` replaces them.

## How to use this in the paper

Use it as a **second design alongside the station counts**, not a replacement. It covers more countries and is meant to
cover all roads. The station data have monthly timing and directly counted traffic. National car-km figures are often
modelled, and annual data can't show what changed in May 2023. Neither design finds credible evidence of a reduction,
and neither rules out a modest one. They use different samples and time periods, so the two estimates shouldn't be
averaged. **Don't present the vehicle-km result alone**: that would be choosing the result with the lowest p-value.

## Files

- `main_results.csv` (all 18 models), `country_placebos.csv`, `event_study.csv`, `pretrend_tests.csv`, `robustness.csv`,
  `headline_coefficients.csv`, `series_selection.csv`
- `../../data/car_km/panel_car_km.csv` (data used, with sources and flags) and `../../data/car_km/raw/` (downloads)
- `../../graphs/car_km/`: `fig1_indexed_car_km.png` and `fig2_placebo_ranking.png`
