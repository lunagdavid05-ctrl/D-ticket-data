# Analysis plan: Deutschlandticket and passenger-car traffic (city-level DiD)

Written 2026-11-30, after checking which data sources exist but **before any treatment effect was
estimated** on the new panel. (Earlier project results, based on annual all-vehicle data, were known.)
Later changes are listed at the end, under "Deviations and amendments", and never edited in silently.

## Outcome
ln(average daily light-vehicle traffic) per station-month. HGVs are excluded.

| Country | Source | Measure | Role |
|---|---|---|---|
| Germany | BASt via the Sensoto API | `PLZ` (cars + light vans + motorcycles); strict `Pkw` as a check | treated |
| England | National Highways WebTRIS | daily flow x (1 - large-vehicle share) | control |
| Norway | Statens vegvesen | vehicles < 5.6 m | control |
| Finland | Fintraffic | class 1, car or van | control |
| Austria | City of Vienna permanent counters | Kfz minus Lkw-Ae | control, from 2016 |
| Switzerland | Basel-Stadt permanent counters | car + light-van classes | control |
| France | Paris loops (existing project data) | ALL vehicles | robustness only |
| Switzerland | Zurich | ALL vehicles | robustness only |

`PLZ` is the main German measure because most control sources cannot separate cars from light vans.
The measures are similar, not identical. Station fixed effects absorb constant differences in
definition, but not changes over time (e.g. growth in van traffic).

Excluded: Netherlands (INWEVA is annual; NDW history needs an account), Belgium (Brussels API is live
only), Ireland (files checked stop in mid-2021), ASFINAG Austria (site returned HTTP 403).

## Sample
- Metro areas of about 500,000+ residents. A station belongs to the nearest metro centre within
  **25 km** (15 km as a check). This replaces the earlier random German sample, which included rural sites.
- No employment or car-ownership cut-offs (per the brief). Metros are not picked on post-period outcomes.
- Where there are many candidate stations (England), they are drawn in seeded random order (seed 4555)
  and screened on data availability only, never on traffic trends.

## Cleaning (same rules for every country where daily data exist)
- Missing is never zero. Zero-traffic days count as missing.
- A day is valid if it is reported (Germany: at least 95% of hours).
- A station-month needs at least 15 valid days. Its value averages day-of-week means, weighted by the
  calendar, so missing weekends do not bias it. Norway and Vienna publish monthly averages directly;
  Norway needs at least 50% coverage.
- A station-month more than 60% away from the station's own median for that calendar month is flagged
  as an outage or break and dropped. 2020-21 is exempt, because lockdown falls are real. Because this
  rule uses the outcome, results without it are also reported.
- Main sample: at least 70% of the months available for that source, with data both before and after
  May 2023. Checks: 50% and 90%.

## Models
Station and month-year fixed effects; beta1 on Germany x Post (Post = 1 from May 2023).
1. Baseline: fixed effects only.
2. **Preferred**: + ln petrol price (nominal, local currency or index), temperature, precipitation,
   public-holiday weekdays, Germany x 9-euro ticket, and country x calendar-month effects.
3. Extended: + national unemployment rate (where available) and freezing days.

Samples: A = 2015-2025; B = A without 2020-22; C = 2022-2025. **Model A, specification 2 is the
headline estimate.** B and C are robustness checks. The 9-euro term drops out of B.

- *School holidays:* no source covers all countries for 2015-25. Country x calendar-month effects absorb
  recurring school-holiday seasons, but not year-to-year date shifts.
- *Petrol price:* with station fixed effects, ln(price) and ln(index) differ only by a constant, so
  currencies and indices can be combined.
- *Road closures:* no consistent cross-country record exists, so they are not included.
- *Unemployment:* monthly city-level data are not available, so national rates are used. They end in
  2020 for the UK, so specification 3 drops later UK months. It is also compared with specification 2
  on the same observations.

## Inference
Treatment varies only by country: one treated, five main controls.
1. **Main evidence: country placebo test.** Each control country is "treated" in turn against the other
   controls (Germany left out). With 6 countries, the smallest possible one-sided p-value is
   **1/6 = 0.167**, so this test **cannot** reject at 5% whatever the data show.
2. A moving-block time permutation of the Germany-minus-controls gap gives finer p-values, but assumes
   the gap is stationary.
3. Standard errors clustered by station, metro and country are reported for comparison. With 6 country
   clusters, conventional p-values are unreliable and are labelled as such.
4. The minimum detectable effect is based on the spread of the country placebo effects as well as on
   clustered SEs.

A statistically significant effect is claimed only if it is negative, survives the country-level
evidence, and the pre-trend tests do not contradict it. A non-significant result is not evidence of
no effect.

## Event study and robustness
- Monthly event study (reference April 2023), plus a quarterly version (reference: February-April 2023).
  Joint pre-trend tests.
- Robustness: leave one country out; equal country weights; motorway vs other roads; pre-period start
  dates; placebo dates (May 2017, 2018 and 2019, using data before 2020 only); effects by year; 15 km
  radius; coverage thresholds; strict Pkw; no outlier rule; with and without unemployment; adding Paris
  and Zurich; with country linear trends. All results are reported, significant or not.

## Known policy confounders
Vienna/Austria: KlimaTicket (Oct 2021) and the Vienna parking-zone expansion (Mar 2022). London: ULEZ
expansions (Oct 2021, Aug 2023). England: GBP 2 bus fare cap (2023-24). Paris: long-running car
restrictions and the 2024 Olympics. Oslo: toll and parking changes. Germany: fuel tax cut (Jun-Aug 2022,
the same months as the 9-euro ticket, so that term captures both) and the ticket price rise to EUR 58 in
January 2025. These come from background knowledge and should be cited before submission.

## Deviations and amendments
All items below were added before any treatment effect was estimated.
1. England's WebTRIS API has no data before January 2017, so England enters in 2017 (Vienna in 2016).
2. Ramps and slip roads are excluded where station names or descriptions identify them, because BASt
   stations count main carriageways.
3. England: up to 60 random candidates per metro are downloaded (seed 4555), and at most 20 per metro
   that pass the coverage rule are kept, in the same random order.

4. Event studies: monthly or quarterly Germany x event-time dummies are collinear with Germany x
   calendar-month effects, so (a) the monthly version (reference April 2023) and (b) the quarterly version
   include the controls but NOT those effects and contain seasonal differences; (c) a 12-month-bin version
   (reference May 2022-April 2023) keeps them and is the main pre-trend test. A joint test of about 99
   monthly leads is not valid with roughly 30 metro clusters, so joint tests use versions (b) and (c) only
   if there are more clusters than leads. Germany's pre-period RMS is also ranked against the placebo countries.
5. Finland's API allows 50 requests per 5 minutes, so it is downloaded one request at a time.
6. Added check: control metros in the better half for pre-trend fit, chosen using 2017-2019 data only.
7. The joint event-study tests use metro-clustered SEs. These treat German metros as independent and
   so overstate precision. The country ranking is the more reliable evidence.
8. Nottingham is excluded before estimation: Eurostat's 2019 metro population is 331,000, below the
   500,000 rule. City-level employment and car ownership are not consistently available, and Eurostat
   has no UK figures for them, so national values are shown only for comparison (results/comparability_*).
9. Norway: early months often have no coverage percentage (74% of rows in 2015, 0% from 2019). Those rows
   are kept (unknown is not low coverage); a robustness check drops them. Data checks only; no estimates seen.

### Notes added AFTER the estimates were seen (2026-11-30)
10. Only the Figure 2 legend position was changed after estimation. The models were rerun and all 24 result
    tables were identical. No sample, control or specification changed.
11. The time permutation used is cyclic (all circular shifts of the Germany-minus-controls gap). In Model B
    it joins months on either side of the excluded years, so it is weaker evidence there.
12. ASFINAG: the three addresses that returned HTTP 403 were guesses. A later web search showed that one is the
    real download page (https://www.asfinag.at/verkehr-sicherheit/verkehrszaehlung/), reported to have yearly files
    for 2012-2025. Nothing was downloaded, and the vehicle classes are unconfirmed. If this data is added
    later, it will be reported separately as an addition made after the results were seen.
