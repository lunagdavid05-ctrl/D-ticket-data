# Deutschlandticket road-traffic DiD, version 2: interpretation

Script: `did_traffic_de_fr_nl_v2.py`. It extends `did_traffic_de_fr_nl.py` without modifying it, and the original outputs are untouched.
- Treated: Germany. Controls: France and the Netherlands.
- Same framework as the rail v2 analysis.
- If the ticket moved people from cars to public transport, the DiD coefficient should be **negative**.

## Outcomes

| | A. Station traffic (the v1 panel) | B. National road-fuel deliveries (new) |
|---|---|---|
| Frequency / units | Annual. 10 German BASt counting stations vs 5 French and 5 Dutch traffic series | Quarterly, country level. Eurostat `nrg_cb_oilm`, motor gasoline + road diesel, gross inland deliveries |
| Years | 2015–19 and 2022–25 | 2015–25, excluding 2020Q1–2021Q2 |
| Fixed effects | Unit FE + year FE | Country FE + quarter FE |
| Inference | SEs clustered by unit + wild-cluster bootstrap | Driscoll–Kraay SEs + permutation over 28 European countries |

**Why fuel, and why both fuels together.** Fuel deliveries give a national measure of road use available for every European country, which allows the donor-pool test. Gasoline alone is misleading: France's car fleet shifted from diesel to petrol, so French gasoline rose 31% between 2019 and 2024 while French diesel fell. A gasoline-only DiD (−18% to −30%) therefore mostly measures fleet composition, not driving. The single-fuel results are reported only as supplementary tables.

**Limitation of fuel.** Road diesel includes trucks, so freight activity (weak German industry in 2023–25) also moves this measure.

## 1. Before and after (descriptive, not causal)

| | Germany | France | Netherlands |
|---|---|---|---|
| Station traffic index, pre (2015–19, 2022) → post (2023–25) | −4.5% | −10.0% | +4.0% |
| Station traffic, 2022 → 2024 | +3.6% | −2.4% | +4.5% |
| Road fuel, quarterly mean, pre → post (2023Q2+) | −7.2% | +2.9% | −9.5% |
| Road fuel, 2022 → 2024 (annual totals) | −4.4% | −3.3% | +1.3% |
| Road fuel, 2019 → 2024 | −12.5% | +4.8% | −13.1% |

- **Station traffic** fell less in Germany than in France, which is the wrong direction for a car-to-rail shift.
- **Road fuel** fell more in Germany than the average of the controls (raw log-difference about −4%). Most of that gap already existed by 2022, before the ticket. From 2022 to 2024 Germany (−4.4%) is close to France (−3.3%).
- Dropping 2023Q2 / 2023 changes nothing.

## 2. Models 1–4

| | (1) Baseline | (2) Main controls | (3) Extended | (4) Country trends |
|---|---|---|---|---|
| **Station traffic** | −1.2% (p = 0.80; WCB 0.80) | +8.6% (p = 0.08; WCB 0.10) | −2.3% (p = 0.59) | +1.0% (p = 0.71) |
| **Road fuel** | −3.9% (p = 0.009) | −13.2% (p = 0.001) | −8.9% (p = 0.011) | −4.6% (p = 0.004) |

Model (3) uses the Netherlands only in the post-COVID years, because Dutch school-holiday data start in 2020. Model 2 re-run on that same sample gives −1.2% (stations) and −8.3% (road fuel). The original v1 spec (2) gives +3.4% (stations) and −14.4% (road fuel).

Full tables: `did_traffic_de_fr_nl_v2_models_stations.txt` and `did_traffic_de_fr_nl_v2_models_road_fuel.txt`. The road-fuel file also contains the single-fuel results.

**Station traffic.** No specification shows a significant decline. The only borderline-significant estimate (Model 2, +8.6%) has the wrong sign. Like the rail model, it depends on employment and GDP: dropping them gives +0.7%. The pre-period event-study leads are jointly zero without controls (p = 0.13) but not with the Model 2 controls (p = 0.04).

**Road fuel.** Every model is negative and nominally significant, but the size swings from −4% to −15% depending on the controls. Three problems:

1. **The macro controls do the work.** Dropping employment and GDP gives −3.1% (p = 0.11). The employment and GDP coefficients pick up Germany's 2023–25 stagnation, as in the rail model, but here in the opposite direction.
2. **Pre-trends.**
   - With the Model 2 controls the 2015–18 leads are rejected (Driscoll–Kraay p = 0.001; HC1 p = 0.09).
   - The Germany gap was already −4.3% in 2021Q3–2023Q1, before the ticket (p = 0.09).
   - Without controls, the gap moves only from −4.5% before to −6.1% after.
3. **The control group is not clean.** France had its own fuel rebate (*remise carburant*, Apr–Dec 2022), and France's road fuel rose relative to both neighbours during 2021–22. Cross-border fuel purchases also shift with price gaps between countries.

**Rail strikes and school holidays.** These change little. Strike days are not a significant predictor of road traffic here, and adding them leaves the road-fuel DiD unchanged (−13.2%).

## 3. Robustness (Model 2 variants, road fuel)

Full table: `did_traffic_de_fr_nl_v2_robustness.txt`.

| Check | Road fuel |
|---|---|
| France only as control | −8.0% (p = 0.32) |
| Netherlands only as control | −2.9% (p = 0.15) |
| Drop employment and GDP | −3.1% (p = 0.11) |
| Country linear trends | −4.6% |
| Include COVID quarters | −7.9% (p = 0.17) |
| Placebo date 2017Q2 / 2018Q2 | −1.2% / −0.1% (n.s.) |
| Germany vs 27-country donor pool, no controls | −11.5% |
| Germany vs 27-country donor pool, macro controls | −5.3% |

**Permutation (placebo-in-space) inference.** Each of 28 countries was in turn labelled "treated" from 2023Q2. Spain and Luxembourg were excluded: Spain for its free rail passes; Luxembourg for fare-free transit and fuel tourism.

| Outcome | Germany's estimate | Rank (most negative = 1) | Two-sided permutation p | One-sided p (as negative as Germany) |
|---|---|---|---|---|
| Road fuel | −11.5% | 6th of 28 | 0.46 | 0.21 |

- With macro controls, Germany ranks 10th (p = 0.68).
- The strict pool (also dropping Austria, Portugal, Ireland and Czechia) gives the same picture.
- Road fuel fell in many European countries after 2022. Germany's decline is in the normal range.

**Station traffic robustness.**
- No variant gives a significant negative effect.
- France alone as control gives −5.8% (wild-cluster p = 0.41). The Netherlands alone gives +1.2%.
- Dropping the 3 Berlin stations, or using only them as treated, does not change this.
- Placebo dates 2017 and 2018: −1.8% and −2.8%, both n.s.

## 4. Conclusion

There is **no credible evidence that the Deutschlandticket reduced road traffic** in Germany relative to France and the Netherlands.

- **Counting stations.** These are the direct measure of traffic, and they show nothing: the estimates range from −2% to +9%, and the significant one has the wrong sign.
- **National fuel deliveries.** They do fall more in Germany. But the decline began before May 2023 and depends heavily on the macro controls. It can also be explained by German industrial weakness (diesel includes trucks) and France's 2022 fuel rebate. And it is unremarkable compared with other European countries (permutation p = 0.46).

**Combined with the rail results,** this is a consistent picture. The national data show neither a clear rail ridership gain nor a clear road traffic loss. Any modal shift caused by the ticket is too small for this cross-country design to detect. That is plausible if much of the ticket's take-up came from existing public-transport users switching to a cheaper fare. German survey evidence (VDV/DLR) suggests only a small share of trips moved from car to public transport.

## 5. Limitations

1. **One treated country.** Unit-clustered and wild-bootstrap p-values treat 20 road series as independent, even though the policy varies at the level of only 3 countries, so they are optimistic.
2. **Few, unrepresentative stations.** 10 German stations, mostly motorways and Berlin urban roads, are not representative of national car use. The French and Dutch series are city or regional indices with different counting methods.
3. **Fuel deliveries are an imperfect proxy.** They measure sales, not kilometres driven, and are affected by fuel efficiency, EV uptake, freight, cross-border tank tourism and stockpiling around tax changes (Germany's *Tankrabatt*, Jun–Aug 2022).
4. **Data gaps.** School-holiday data for the Netherlands start in 2020. The strike calendar is compiled from press reports.
5. **Problematic macro controls.** Employment and GDP absorb country-specific trends and have implausible coefficients. Results with and without them differ substantially, so neither should be read as "the" estimate.
6. **France-only event study with controls is not identified.** With only two countries in the annual station panel, the country-level controls are perfectly collinear with the Germany × year dummies, so the France-only event study is reported without controls.
