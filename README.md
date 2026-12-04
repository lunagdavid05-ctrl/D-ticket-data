# Deutschlandticket and Car Traffic: ECON 4555 Final Project

**Question:** Did the Deutschlandticket (EUR 49/month nationwide transit pass, launched 1 May 2023) reduce
car traffic in German cities?

**Answer:** No detectable reduction. My final design, a city-level difference-in-differences (DiD) of 16
German metro areas against 14 control cities in 5 countries, gives **−1.6%** (95% CI −3.8% to +0.6%,
metro-clustered p = 0.154; country placebo p = 0.667). Germany does not stand out from countries that never
had the ticket. Rail ridership clearly rose; car traffic did not clearly fall.

This README follows the order I worked in: what I tried first, what went wrong with each design, how that
led to the city DiD, and what the city DiD found.

Last updated: 2026-12-03.

---

## Part 1: How I got to the city DiD

### Step 1. Did people actually ride more transit? (rail and metro DiDs, 20-29 Nov)

The ticket can only reduce driving if people switch to transit, so I checked ridership first.

- **Rail ridership DiD**, Germany vs France and the Netherlands, quarterly (Eurostat). Trips: no credible
  increase (−4.0% to +1.8% across specifications). Passenger-km: up to +8.8%, but it depended on the macro
  controls. In a permutation test over 23 European countries, Germany ranked in the middle (p = 0.78 for
  passengers, 0.61 for passenger-km).
- **Metro/tram DiD**, German tram and U-Bahn vs French and UK metros, annual. The baseline +7.5% failed the
  pre-trend test and was driven by London's slow post-COVID recovery. Without London: +1.0%.
- **City metro DiD**, 5 German cities vs 5 matched European cities: −1%, randomization p = 0.87.

**What I learned:** national rail data show more passenger-km but no clean ticket effect, and with only 2-3
control countries every result swung with the choice of controls.

### Step 2. A two-city pilot for road traffic: Munich vs Paris (16 Nov)

My first road-traffic test compared one BASt counting station (München-Riem) with Paris's loop sensors,
weekly.

| | (1) Basic DiD | (2) + controls | (3) + unit trends | (4) post-COVID only |
|---|---|---|---|---|
| Post × Germany | **+12.5%\*\*\*** | +6.8%\*\* | **−4.9%\*\*** | +6.7%\*\*\* |

**What I learned:** the sign flipped depending on whether I allowed separate trends. With two units, the
"effect" is just whatever separates Munich from Paris. Paris in particular was cutting car traffic on its own
(30 km/h limits, Olympics, Périphérique changes), so it is a bad control.

### Step 3. Germany vs France and the Netherlands, more stations (24-27 Nov)

Next I scaled up: 10, then 25 randomly chosen German BASt stations against French and Dutch series, annual data,
COVID dropped.

| | (1) Baseline | (2) Main controls | (3) Extended | (4) Country trends |
|---|---|---|---|---|
| 10 stations | −1.2% | +8.6% | −2.3% | +1.0% |
| 25 stations | +2.1% | **+9.5%** (p = 0.02) | −5.8% | +1.7% |

The only significant estimate was **positive**, the wrong direction for a car-to-rail shift, and it came from
the employment and GDP controls. France alone as the control gave −11%, the Netherlands alone +2%.

**What I learned from Steps 1-3**, which became the design rules for the next attempt:

| Problem | Fix in the city DiD |
|---|---|
| Random German stations were often rural, but the ticket should matter most in cities | Use only stations within 25 km of metro areas with 500,000+ residents |
| Annual data leave ~9 observations per country | Use monthly data (132 months) |
| All-vehicle counts include trucks, which the ticket can't affect | Use light vehicles only (cars + light vans) |
| Only 2-3 control countries, each giving a different answer | Add every country I could find with comparable monthly car counts |
| France and Paris had their own car-reduction policies | Drop France from the main sample (Paris is a robustness check only) |
| Unit-clustered p-values made weak results look strong | Make the country placebo test the main inference |
| I kept changing specifications after seeing results | Write the analysis plan **before** estimating (`City Traffic DiD/ANALYSIS_PLAN.md`) |

### Step 4. The city DiD (30 Nov onward)

I wrote the plan on 30 Nov after checking which data sources existed, then built the panel and estimated it.
Every later change is logged at the end of `ANALYSIS_PLAN.md`. Part 2 below covers the design and results.

After seeing the results I ran a few other methods to check whether the null result was just this design
(Part 3). They all agree.

---

## Part 2: The city DiD (`City Traffic DiD/`)

### Data

- **Outcome:** ln(monthly average daily light-vehicle traffic) per counting station, January 2015 - December 2025.
- **Sample:** 669 stations in 30 metro areas; 76,654 station-months.
- **Treated:** Germany, 16 cities, 230 BASt stations (via the Sensoto API): Berlin, Bremen, Cologne, Dortmund,
  Dresden, Dusseldorf, Essen, Frankfurt, Hamburg, Hanover, Karlsruhe, Leipzig, Mannheim, Munich, Nuremberg,
  Stuttgart.
- **Controls:** 14 cities, 439 stations.
  - Austria: Vienna (city counters, from 2016)
  - Switzerland: Basel (city counters)
  - Finland: Helsinki
  - Norway: Oslo
  - Great Britain: Birmingham, Bristol, Leeds, Leicester, Liverpool, London, Manchester, Newcastle,
    Sheffield, Southampton (National Highways, from 2017)
- **Excluded:** Netherlands (only annual data, or needs an account), Belgium (live data only), Ireland (stops
  mid-2021), France and Zurich (all-vehicle counts only, so robustness check only).
- **Data check:** German totals at 192 stations match BASt's published 2022 figures (median ratio 0.9995).

![Map of treated and control cities](City%20Traffic%20DiD/graphs/fig5_map_control_cities.png)

### Model (preferred: Model A, specification 2)

```
ln(Traffic_s,i,c,t) = α_s + λ_t + β·(Germany_c × Post_t)
                     + γ1·ln(FuelPrice_ct) + γ2·Temperature_it + γ3·Precipitation_it
                     + γ4·PublicHolidays_it + γ5·(Germany_c × NineEuro_t)
                     + μ_(c × m) + ε_s,i,c,t
```
- s = station, i = city, c = country, t = month. α_s = station FE; λ_t = month-year FE;
  μ_(c × m) = country × calendar-month FE.
- Post = May 2023 onward. NineEuro = June-August 2022 (the 9-euro ticket and the fuel tax cut, same months).
- Controls: petrol price (national); temperature and precipitation (each city, Open-Meteo); public-holiday
  weekdays (each city's state or region).
- Effect % = 100 × (exp(β) − 1). H0: β ≥ 0; HA: β < 0.
- Models: A = 2015-2025, B = without 2020-2022, C = 2022-2025.
  Specifications: 1 = fixed effects only, 2 = + controls, 3 = + unemployment and freezing days.

### Result 1: the headline estimate is small and insignificant

| Model | Spec | Effect | 95% CI (metro) | Two-sided p (metro) | Country placebo p (one-sided) |
|---|---|---|---|---|---|
| A: 2015-2025 | 1 | −1.4% | −3.9% to +1.1% | 0.255 | 0.83 |
| **A (headline)** | **2** | **−1.6%** | **−3.8% to +0.6%** | **0.154** | **0.67** |
| A | 3 | +0.8% | −0.5% to +2.1% | 0.237 | 0.60 |
| B: without 2020-22 | 2 | −2.1% | −3.9% to −0.1% | 0.038 | 0.50 |
| C: 2022-2025 | 2 | **+2.1%** | +0.6% to +3.7% | 0.008 | 1.00 |

The sign depends on the period: negative over 2015-2025, positive over 2022-2025.

![Estimates across specifications](City%20Traffic%20DiD/graphs/fig4_specifications.png)

### Result 2: Germany looks like the countries without the ticket

The country placebo test treats each control country as if it had the ticket. Three of the five show a
*larger* "reduction" than Germany:

| "Treated" country | Effect (Model A, spec 2) |
|---|---|
| Austria | −5.0% |
| Switzerland | −4.2% |
| Finland | −3.3% |
| **Germany** | **−1.6%** |
| Norway | +1.5% |
| Great Britain | +7.5% |

How the p-value changes with the inference method (Model A, spec 2, one-sided):

| Method | p |
|---|---|
| Clustered by station | 0.010 |
| Clustered by metro | 0.077 |
| Clustered by country (6 clusters) | 0.137 |
| Time permutation | 0.311 |
| **Country placebo test** | **0.667** |

Clustering by station makes the result look significant, but it treats 230 stations that share the same
national shocks as independent. The ticket started everywhere in Germany at once, so there is really one
treated country.

### Result 3: no break in May 2023, and the gap moved before the ticket

![Traffic indexed to the same month of 2019](City%20Traffic%20DiD/graphs/fig2_indexed.png)

![Event study](City%20Traffic%20DiD/graphs/fig3_event_study.png)

- **Before:** in the 12-month event study, Germany's gap with the controls was 2-5% higher in 2015-2021 than in
  the year before the ticket. The joint pre-trend test rejects (p = 0.001). Most of Germany's relative decline
  happened around COVID and 2022, not at the ticket launch.
- **After:** relative to May 2022-April 2023, the next three years are +0.8%, +1.2% and 0.0%. All intervals
  include zero.
- **By year (Model A):** −2.1% (May-Dec 2023), −1.0% (2024), −1.9% (2025), none significant at 5%.
- **Raw check, no controls:** from 2019 to 2024, traffic at the same stations fell 3.9% in Germany and 3.7% on
  average in the control countries.

### Simple before/after by country

Change in light-vehicle traffic after the ticket, compared with the year before it (May 2022-April 2023).
Each station is compared with itself in the same calendar month, with no controls
(`results/country_change_table.md`, from `scripts/16_country_change_table.py`):

| Country | Stations | First year after (May 2023-Apr 2024) | All months after (May 2023-Dec 2025) | 2024 vs 2019 |
|---|---|---|---|---|
| Austria | 59 | +0.9% | +1.4% | −3.2% |
| Switzerland | 29 | +1.8% | +4.4% | −8.0% |
| Finland | 50 | +0.8% | +3.0% | −4.0% |
| England | 167 | +1.6% | +3.3% | −3.4% |
| Norway | 132 | +0.2% | +1.0% | +0.1% |
| *Control countries (average)* | 437 | +1.1% | +2.6% | −3.7% |
| **Germany** | 227 | +2.2% | +3.7% | −3.9% |
| **Germany minus controls** | | **+1.2 pts** | **+1.1 pts** | **−0.2 pts** |

Traffic rose after May 2023 in Germany *and* in every control country. If the ticket had cut German driving,
Germany's row should be clearly below the controls; it isn't. Germany's slightly larger rise partly reflects
a low starting point: June-August 2022 (the 9-euro ticket and fuel tax cut) is in the "before" year.
Against 2019, Germany fell about as much as the controls (−3.9% vs −3.7%). The 2019 column uses stations with
data in both years, so its station counts are slightly smaller.

### Result 4: city by city, nothing stands out

Descriptive change at each station, May 2023-April 2024 vs the year before, same calendar month
(`results/city_change_table.txt`):

| | Average change | Range |
|---|---|---|
| 16 German cities | +1.9% | Karlsruhe −3.5% to Frankfurt +7.0% |
| 14 control cities | +1.4% | Leeds −6.6% to Manchester +4.7% |
| **Germany minus controls** | **+0.5 pts** | |

With each German city estimated separately against all controls, most cities fall between −3% and +1%.
Karlsruhe (−9%, 5 noisy stations) and Dortmund (−7%, data gap from 2021) are outliers, not ticket effects.

![Each German city vs the controls](City%20Traffic%20DiD/graphs/german_cities/fig2_city_estimates.png)

### Result 5: robustness checks don't change the picture

Changes to Model A, spec 2 (all checks: `results/results_summary.txt`, section 9):

| Check | Effect |
|---|---|
| Each country weighted equally | −0.4% |
| Sample starts in 2016 / 2017 / 2018 / 2019 | −1.4% / −1.1% / −0.7% / −0.3% |
| Motorways and trunk roads / other roads | −2.6% / −2.2% |
| Leave out England / Norway | +0.6% / +1.9% |
| Leave out Austria / Switzerland / Finland | −2.4% / −2.0% / −1.9% |
| Control cities with the best 2017-19 fit | −0.8% |
| No outlier rule | −1.8% |
| German cars only (strict `Pkw`) | −2.8% |
| Country linear trends | +2.2% |
| Add Paris and Zurich (all vehicles) | +3.4% |
| Fake policy dates May 2017 / 2018 / 2019 | +0.2% / −1.4% / −1.2% |

A few checks have metro-clustered p < 0.05, but none has a country placebo p below 0.33. The fake 2018 and
2019 dates give effects about as large as the real one, so a −1.6% gap can appear without any policy.

### Why the result is insignificant

Full explanation: `results/why_results_insignificant.txt`.

1. **The effect, if any, is small.** Most estimates fall between −3% and +3%.
2. **There is one treated country.** With 6 countries the smallest possible placebo p-value is 1/6 = 0.17,
   and the smallest reduction the design could reliably detect is about 15% (2.8% with metro clustering).
3. **The sign is unstable** across periods and control countries.
4. **Germany was already drifting relative to the controls** before May 2023.
5. **Measurement:** BASt counts motorways and federal highways, so it may miss the short city trips most
   likely to switch to transit.

---

## Part 3: Checking the result with other methods

After the city DiD, I tried other designs to see whether a different method would find an effect.

| Method | Folder / script | Effect on car traffic | p-value |
|---|---|---|---|
| **City DiD (main)** | `City Traffic DiD/scripts/04_estimate.py` | **−1.6%** | metro 0.154; placebo 0.667 |
| Synthetic DiD, quarterly, 6 countries | `synthetic_vkt/` | −0.6% | placebo 0.50 |
| Synthetic control | `synthetic_vkt/` | +0.1% | placebo 0.50 |
| Country-level car passenger-km, 18 countries | `scripts/06_car_km_did.py` | −7.4% | placebo 0.39 |
| Country-level vehicle-km, 16 countries | `scripts/06_car_km_did.py` | −11.7% (gap began before the ticket) | placebo 0.0625 |
| Berlin vs Paris, with a Berlin trend | `scripts/09_berlin_paris.py` | −0.3% | 0.93 |

- **Synthetic DiD** (Arkhangelsky et al. 2021): `synthetic_vkt/scripts/sdid.py` is a Python port of the
  authors' R package and reproduces their California Proposition 99 results exactly. All 15 robustness checks
  fall between −3.7% and +2.3%. Apart from Great Britain, its outcome is mostly the same counter data as the
  city DiD, so it is a different method, not independent data. Write-up: `synthetic_vkt/results/interpretation.txt`.
- **Berlin vs Paris** returned +16% without a trend, driven by Paris's own traffic decline, which confirmed
  the Step 2 lesson that Paris is not a valid control.

**Rail vs car, descriptive:** by 2025, German rail passenger-km is about 10% above 2019 while car traffic is
about 3% below, with no visible drop in cars at either the 9-euro ticket or the Deutschlandticket.

![Rail ridership vs car traffic](City%20Traffic%20DiD/graphs/rail/fig1_rail_vs_car.png)

---

## Conclusion

The ticket raised rail use, but I find no credible evidence that it reduced car traffic in German cities.
The city DiD estimate is −1.6% and insignificant, Germany sits in the middle of the placebo countries, and
every other method gives estimates between about −2% and +1%. This is an inconclusive result, not proof of
no effect: the data can rule out large drops but not small ones. The most useful next step would be more
control countries with comparable monthly car counts, or a within-Germany design that compares places by
how much the ticket lowered their transit fares.

---

## Folder overview

| Folder / file | What it holds |
|---|---|
| `City Traffic DiD/` | Main analysis: plan, scripts, data, results and graphs |
| `City Traffic DiD/ANALYSIS_PLAN.md` | Design written before estimation, plus every later change |
| `City Traffic DiD/results/results_summary.txt` | All main numbers |
| `City Traffic DiD/results/interpretations.md` | Full interpretation of the city DiD |
| `City Traffic DiD/results/presentation_plan.txt` | Talk outline and likely questions |
| `synthetic_vkt/` | Synthetic DiD and synthetic control (Part 3) |
| `Traffic Data/Germany (Sensoto API)/eligible_stations.csv` | German station list, read by `01_download_traffic.py` |
| `Fuel Data (High Frequency)/raw/Weekly_Oil_Bulletin_Prices_History.xlsx` | EU weekly petrol prices, read by `02_download_controls.py` |
| `Effects of the Deutschlandticket (uniform, slide 8 edited).pptx` | Presentation slides |

The earlier analyses in Part 1 (rail, metro, Munich vs Paris, DE vs FR/NL) were kept locally and are not in
this repository. Their numbers above come from their saved result files. One input is also left out because
of its size (94 MB): `Traffic Data/France/Paris/paris_sensor_weekly.csv`, used only for the Paris robustness
check. All saved results already include that check.

## How to re-run

Install Python 3 with the packages first: `pip install -r "City Traffic DiD/requirements.txt" odfpy`.

```
# City DiD (run from City Traffic DiD/)
python scripts/03_build_panel.py        # panel from downloaded data
python scripts/04_estimate.py           # main results and robustness
python scripts/05_write_summary.py      # results_summary.txt
python scripts/08_plot_rail_vs_car.py   # rail vs cars (downloads Eurostat rail data once)
python scripts/09_berlin_paris.py       # Berlin vs Paris
python scripts/10_german_cities.py      # per-city estimates and graphs
python scripts/13_city_change_table.py  # city change table
python scripts/16_country_change_table.py  # country change table
python scripts/17_plot_country_change_table.py  # same table as a PNG

# Synthetic DiD (run from synthetic_vkt/)
python scripts/00_validate_sdid.py      # check the estimator first
python scripts/02_build_panel.py
python scripts/03_estimate.py
python scripts/04_figures.py
```

## Things to cite or check before submitting
- The policy dates in the write-ups come from background knowledge:
  - Paris: 30 km/h in 2021, Périphérique at 50 km/h in October 2024, Olympics in summer 2024
  - Austria: KlimaTicket, October 2021; Vienna parking-zone expansion, March 2022
  - London: ULEZ expansions, October 2021 and August 2023; England's GBP 2 bus fare cap
  - Germany: fuel tax cut June-August 2022; ticket price rise to EUR 58 in January 2025
- Rail data (Eurostat `rail_pa_quartal`) cover the large rail operators only, not U-Bahn, tram or bus.
