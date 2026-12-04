# Did the Deutschlandticket reduce passenger-car traffic?

All numbers come from the saved output tables. The full set is in `results_summary.txt`, and the design and
every change to it are in `../ANALYSIS_PLAN.md`.

## Short answer

**There is no credible evidence that the Deutschlandticket reduced car traffic. This does not show that it had no effect.**

- **Headline estimate** (Model A, specification 2): **−1.6%**. The metro-clustered 95% CI is −3.8% to +0.6%
  (one-sided p = 0.077, two-sided p = 0.154). **We do not reject H0 at 5%**, even with these standard errors,
  which are probably too small.
- **Country placebo test** (the main evidence): one-sided **p = 0.67**. Three of the five control countries,
  which never had the ticket, show a *larger* "reduction" than Germany.
- **The sign is not stable:** −1.6% for 2015–2025, −2.1% without 2020–22, and **+2.1%** for 2022–2025.
- **The parallel-trends assumption is doubtful:** in the main pre-trend test, Germany's gap with the controls
  had already changed before May 2023 (p = 0.001).
- **The design can't detect small effects.** Judging by the placebo countries, a reduction would need to be
  about **15%** to be detected reliably.

## Data and design

- **Main sample:** 76,654 station-months from 669 stations: Germany 230, England 168, Norway (Oslo) 132,
  Austria (Vienna) 59, Finland (Helsinki) 51 and Switzerland (Basel) 29. The German stations cover 16 metro areas.
- **Outcome:** average daily light-vehicle traffic per station-month, in logs. Trucks (HGVs) are excluded, but
  most sources can't separate cars from light vans. The German measure also includes motorcycles.
- **German data check:** total-vehicle counts at 192 stations closely match BASt's published 2022 figures
  (median ratio 0.9995; 97% of stations within 5%). This checks the totals, not the split by vehicle type.
- **Model:** station and month-year fixed effects. Specification 2 adds petrol prices, weather, public holidays,
  Germany × 9-euro ticket and country × calendar-month effects.

## Main results

| Model | Spec | Effect | 95% CI (metro) | One-sided p (metro) | Two-sided p (metro) | Country placebo p (one-sided) |
|---|---|---|---|---|---|---|
| A: 2015–2025 | 1 | −1.4% | −3.9% to +1.1% | 0.127 | 0.255 | 0.83 |
| **A (headline)** | **2** | **−1.6%** | **−3.8% to +0.6%** | **0.077** | **0.154** | **0.67** |
| A | 3 | +0.8% | −0.5% to +2.1% | 0.881 | 0.237 | 0.60* |
| B: without 2020–22 | 1 | −1.9% | −3.9% to +0.2% | 0.034 | 0.069 | 0.50 |
| B | 2 | −2.1% | −3.9% to −0.1% | 0.019 | 0.038 | 0.50 |
| B | 3 | −1.4% | −3.9% to +1.2% | 0.138 | 0.275 | 0.60* |
| C: 2022–2025 | 1 | +2.3% | +0.4% to +4.2% | 0.989 | 0.022 | 1.00 |
| C | 2 | +2.1% | +0.6% to +3.7% | 0.996 | 0.008 | 1.00 |
| C | 3 | +1.9% | +0.4% to +3.5% | 0.991 | 0.017 | 0.80* |

\* Based on five countries, including Germany, so the lowest possible p-value is 0.20. For the rest it is 1/6 = 0.167.

- **Model B is the strongest result pointing to a reduction, but it isn't enough.** With metro clustering, its
  one-sided p-value is below 0.05 in specifications 1 and 2. Its specification 2 time-permutation p-value is 0.010,
  the lowest possible with 96 months. That test assumes a stable gap between Germany and the controls, and joins
  2019 directly to 2023. The country placebo test gives p = 0.50: Austria and Switzerland show "effects" of about
  −4%, double Germany's. Choosing Model B because its p-value is lower would be selective reporting.
- **Model C points the other way (+2.1%), but doesn't show that the ticket increased traffic.** Its comparison
  period is only January 2022–April 2023. Figure 2 shows German traffic was unusually low in early 2022, so some
  of the rise may be recovery. Germany's placebo effect is the largest of the six countries (two-sided p = 0.167,
  the lowest possible), so this test can't show significance at 5%.
- **Specification 3 changes the sample.** England's unemployment data ends in September 2020, so England has no
  data after the ticket began. In Model A, specification 2 on the *same observations* gives +0.6%, close to
  specification 3's +0.8%. The sign changes mainly because **the sample changes**, not because unemployment
  is added.

**A simple check:** from 2019 to 2024, traffic at the same stations fell **3.9% in Germany** and **3.7% on average
in the five control countries**. This has no controls, but it doesn't suggest a large drop specific to Germany.

## Can any change be attributed to the ticket?

Not credibly, for four reasons.

1. **Pre-trends.** In the 12-month event study, Germany's gap with the controls was 2.1–5.5% *higher* in the seven
   periods from May 2014 to April 2021 (the first has data only from January 2015) than in the reference year,
   May 2022–April 2023. It was 2.3% lower in 2021–22. The joint test rejects equal pre-trends (p = 0.001), although
   it probably rejects too often. **Most of Germany's relative decline came before the ticket**, around the pandemic
   and 2022, so a long pre-period can make it look like a ticket effect. A simple linear pre-trend is not significant
   (p = 0.11 to April 2023; p = 0.54 for 2015–2019), but it can miss a sudden shift. Germany's pre-period gaps are
   no larger than those of the placebo countries in Models A and B. That means the controls fit *each other* poorly
   too, not that parallel trends holds.
2. **No clear change after May 2023.** Compared with the year before the ticket, Germany's gap was +0.8%, +1.2% and
   0.0% in the next three periods (the last covers only May–December 2025). All three intervals include zero, so
   there is no clear immediate, delayed or lasting fall. The monthly chart has large seasonal swings, partly from
   different holiday periods, so its individual peaks and dips aren't policy effects.
3. **The result depends on the control countries.** Leaving out England changes the estimate to +0.6%, and leaving
   out Norway changes it to +1.9%. Using one control country at a time gives estimates from −2.5% (Finland) to
   +2.9% (Switzerland).
4. **Other policies could affect the comparison.** They include Austria's KlimaTicket (2021), Vienna's parking-zone
   expansion (2022), London's ULEZ expansions (2021 and 2023) and England's £2 bus fare cap. Germany also cut fuel
   tax during the 9-euro ticket months, so that coefficient (about −8.6%) **isn't the effect of the 9-euro ticket
   alone**. It also depends on the same doubtful comparison. This policy list comes from background knowledge and
   **needs citations before submission**.

## Robustness checks

Changes to Model A, specification 2. Every check is in `results_summary.txt`, section 9.

| Check | Effect | One-sided p (metro) |
|---|---|---|
| Each country weighted equally | −0.4% | 0.354 |
| Start in 2016 / 2017 / 2018 / 2019 | −1.4% / −1.1% / −0.7% / −0.3% | 0.110 / 0.169 / 0.293 / 0.416 |
| Motorways and trunk roads | −2.6% | 0.048 |
| Other roads | −2.2% | 0.039 |
| Leave out Austria / Switzerland / Finland | −2.4% / −2.0% / −1.9% | 0.006 / 0.046 / 0.060 |
| Leave out England / Norway | +0.6% / +1.9% | 0.775 / 0.993 |
| Within 15 km (stations with no distance data are kept) | −0.8% | 0.223 |
| Control metros with the best 2017–19 fit | −0.8% | 0.237 |
| At least 50% / 90% coverage | −1.3% / −1.9% | 0.089 / 0.109 |
| No outlier rule | −1.8% | 0.080 |
| German cars only (strict `Pkw`) | −2.8% | 0.009 |
| Without the 9-euro term | −1.3% | 0.105 |
| Norway: known coverage only | −1.4% | 0.105 |
| Country linear trends | +2.2% | 0.875 |
| Add Paris and Zurich (all vehicles) | +3.4% | 0.873 |
| Same, with all vehicles for Germany too | +2.6% | 0.813 |

- **Some checks have metro-clustered p-values below 0.05, but none has strong country-level support.** In every
  check where it was run, the country placebo p-value is 0.33 or higher. With this many checks, a few low p-values
  are also likely by chance.
- **Strict `Pkw` (−2.8%) doesn't compare like with like.** It removes vans from the German data but not from
  most of the controls. If van traffic grew faster than car traffic, this would look like a German decline.
  It still has a country placebo p-value of 0.67.
- **The estimate shrinks with a later start date**, from −1.6% (2015) to −0.3% (2019). This suggests that it
  depends on long-run differences between countries.
- **The road-type checks use different control countries.** The motorway check has no Austrian stations and only
  one Swiss station. Outside Germany, road types are approximate.
- **Fake policy dates** in 2017, 2018 and 2019 give +0.2%, −1.4% and −1.2%, none significant. Two are almost as large
  as the headline estimate, so differences of this size can appear without the policy.
- **By year, Model A** gives −2.1% (May–December 2023), −1.0% (2024) and −1.9% (2025), none significant at 5%
  (one-sided). Model B is also negative each year, but Model C is positive each year. There is no consistent
  pattern over time.

## Why standard p-values aren't enough

The ticket began across Germany at the same time, so there is **one treated country**, not 230 independent stations.

| Method (Model A, spec 2) | One-sided p |
|---|---|
| Clustered by station | 0.010 |
| Clustered by metro | 0.077 |
| Clustered by country (6 clusters, unreliable) | 0.137 |
| Time permutation | 0.311 |
| **Country placebo test** | **0.667** |

Clustering by station would make the result look significant at 1%, because it treats stations that share the same
national shocks as independent. **The placebo test can't reach 5% with six countries**, so failing to reject with
that test alone says little. What matters more is that Germany falls in the middle of the placebo countries in
Models A and B, with unstable signs and weak pre-trends. Countries also differ in their number of cities and
stations, and Norway, Finland, Austria and Switzerland each have only one metro area. The placebo estimates
therefore aren't equally precise, and the test is only an approximate guide.

## Statistical and economic significance

- **Statistical:** there is no reliable evidence of a reduction.
- **Economic:** a true 1.6% cut could matter across a whole road network, but we can't tell it apart from zero.
  These stations aren't a representative sample of German roads, so −1.6% shouldn't be turned into national
  vehicle-kilometres or emissions.
- **Precision:** the smallest reduction we could reliably detect (one-sided 5% test, 80% power) is about **2.8%**
  with metro clustering, and about **14.6%** based on the placebo countries. The second allows for country-level
  shocks and is more realistic, but it is imprecise because it relies on five placebos. The approximate placebo
  interval, **−14.7% to +13.5%**, includes meaningful falls *and* rises.

### Why might the result not be significant?

| Possible reason | Assessment |
|---|---|
| **The true effect is small** | Possible but unproven. Most estimates are between −3% and +3%, and the raw 2019–2024 changes are nearly equal. The wide placebo interval can't confirm it. |
| **Low precision** | **A major reason.** There is one treated country and only five main controls. More German stations can't solve this. |
| **Measurement** | A contributing factor. Vehicle definitions differ, vans are usually included, and road types vary. BASt counts federal motorways and highways (Autobahnen and Bundesstraßen), so it may miss short city trips, which might be the likeliest to move to public transport. Vienna and Basel mostly cover city streets. |
| **Research design** | **A major reason.** Pre-trends differ, the pandemic recovery varied by country, other policies changed, and the sign depends on the controls and period. |

## Limitations and changes from the original brief

1. **School holidays** aren't a separate control, because I found no source covering every country for 2015–2025.
   Country × calendar-month effects absorb regular seasons, but not year-to-year changes in holiday dates.
2. **Not all requested countries are in the main sample.** Dutch data is annual or needs an account, and
   the Brussels API only has live data, so the Netherlands and Belgium are left out. Paris counts all vehicles,
   so it is only a robustness check. Irish files stop in mid-2021. ASFINAG (Austrian motorways) isn't included
   because its site refused automated access. Its download page was found later.
3. **Start dates differ:** England's data starts in 2017 and Vienna's in 2016. England covers only National
   Highways roads, not most local streets.
4. **Selection uses the whole period:** the coverage rule includes months after the ticket began. Germany also
   starts from an earlier list that required at least 90% coverage in 2015–2019 and 2022–2025. It isn't known
   whether missing data is related to traffic changes.
5. **Outlier rule:** it uses the outcome, so it could affect the results. Without it, the estimate is similar (−1.8%).
6. **City matching:** metro populations were checked against the 500,000 minimum, and Nottingham was removed.
   Employment and car ownership were compared only nationally (with no UK figures), and cities weren't matched on
   either or on density. The pre-trend match uses 2017–2019 only. It is a robustness check, not the main sample.
7. **Other controls:** unemployment is national, not by city, and road closures aren't included. Petrol is
   measured with prices, except in Switzerland, where a price index is used.
8. **Event study:** the monthly and quarterly versions can't include Germany × calendar-month effects, so they
   aren't seasonally adjusted. The main pre-trend test therefore uses 12-month periods. Joint tests weren't run when
   there were too many leads for 30 metro clusters, including the Model A monthly version with April 2023 as reference.
9. **The plan was written before any estimates on this panel, but not without prior knowledge.** Results from the
   earlier annual analysis were already known. Data checks led to changes before estimation, and all are logged.
   After estimation, only the Figure 2 legend was moved. All 24 tables stayed identical when the models were rerun.

## Conclusion

**Research question:** *Did the Deutschlandticket cause a statistically significant reduction in passenger-car
traffic on German roads relative to comparable European cities?*

**This analysis doesn't show that it did.** The headline estimate is −1.6%, but Germany doesn't stand out from countries
without the ticket. The sign changes with the sample and the control countries, and Germany's gap with the controls
had already shifted before the launch. The observed changes can't be separated credibly from uneven
pandemic recovery, differences between countries and other transport policies. **This is an inconclusive result,
not proof that the ticket had no effect.** Modest reductions, and increases, are both consistent with the data.

This broadly matches the earlier annual analysis in this project, which also found no credible decline in road
traffic. The two aren't independent: both use BASt data, and 12 stations from the earlier project were eligible here.

**What would help most:** more control *countries* with comparable monthly car counts, not more German stations.
Another option is to compare places *within* Germany by how much they were exposed to the ticket, using pre-ticket
public transport quality or fares. That would need its own plan and identifying assumptions. ASFINAG data would add
Austrian motorways if cars are counted separately, but **not another control country**.

## Figures (`../graphs/`)

- `fig1_levels.png`: average traffic levels, affected by changes in which stations report
- `fig2_indexed.png`: traffic compared with the same month in 2019 (all 2019 values are 100 by construction)
- `fig3_event_study.png`: monthly and 12-month event studies
- `fig4_specifications.png`: estimates with metro-clustered and placebo intervals
