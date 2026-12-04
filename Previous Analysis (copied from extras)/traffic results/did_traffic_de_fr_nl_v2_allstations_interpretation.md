# Station-traffic DiD with 25 German stations (original 10 + 15 from the Sensoto API)

Run with `python did_traffic_de_fr_nl_v2.py --stations all`. All outputs have the suffix `_allstations`, so the 10-station v2 results remain unchanged.

## Data and deduplication
- **Stations:** the 10 original web-exported BASt stations (`Traffic Data/Germany`) plus 15 stations downloaded with `download_sensoto_bast_stations.py` (`Traffic Data/Germany (Sensoto API)`).
- **How the 15 were chosen:** at random (seed 4555) from the 1,131 BASt stations with both directions present in 2015–2025 and at least 90% hourly coverage in every analysis year.
- **Duplicate rule:** a station is dropped if it has the same BASt station code as one already kept, or lies within 1 km of one (the same road section counted twice). The original stations are read first, so they win.
  - Result: no duplicates. The new stations' codes differ from the original 10, and none lies within 1 km of another.
  - The two Neuss stations are about 3 km apart, on different roads, so both are kept.
  - Lists: `did_traffic_de_fr_nl_v2_allstations_german_stations.csv` and `_dropped_duplicates.csv`.
- **Zero-count weeks are now treated as outages.** Hoiersdorf reported zeros instead of gaps for 2022–24, so those years drop out under the existing rule of at least 40 valid weeks per year. This rule does not change the original 10 stations: their few zero weeks were already removed by the outage filter.
- **School holidays** for the new stations use the federal state found from each station's coordinates. That lookup reproduces the hand-coded states of the original 10.

## Results (ln annual station traffic; negative = less car traffic in Germany)

| | (1) Baseline | (2) Main controls | (3) Extended | (4) Country trends |
|---|---|---|---|---|
| 10 stations (earlier run) | −1.2% (p = 0.80) | +8.6% (p = 0.08) | −2.3% (p = 0.59) | +1.0% (p = 0.71) |
| **25 stations** | +2.1% (p = 0.62) | +9.5% (p = 0.02; WCB 0.03) | −5.8% (p = 0.13) | +1.7% (p = 0.35) |

- With 25 stations the panel has 35 units (25 German, 5 French, 5 Dutch) and 302 observations.
- p-values are clustered by unit; WCB is the wild-cluster bootstrap p-value.

Station-set checks (Model 2):

| Station set | Estimate |
|---|---|
| Original 10 only | +8.7% |
| New 15 only | +12.0% |
| New 15 only, no controls | +4.5% (p = 0.37) |
| Without Schneizlreuth (traffic +60% after 2019, likely a counter change or detour) | +8.6% |

**Comparison group (Model 2):**
- Netherlands only as control: +2.1%.
- France only as control: −11.3% (p = 0.06).
- France only, new stations only: −14.8%.

The France-only estimates are not reliable. With two countries, five country-level controls are fitted to only nine years of Germany–France differences, which nearly saturates the model. Raw, German stations fell about 8% *less* than the French series after 2023, and with country trends the France-only estimate is −1.8%.

**Pre-trends and placebos.**
- Without controls, the 2015–18 leads are jointly significant (p = 0.007). With the Model 2 controls they are not (p = 0.15).
- Placebo policy dates 2017 and 2018: −0.4% and −1.4% (n.s.).

## Conclusion

Adding 15 randomly chosen stations, 2.5 times the German sample, does not change the conclusion. No specification shows a credible decline in German road traffic after the Deutschlandticket:
- The pooled estimates range from −6% to +10%.
- The only conventionally significant ones are **positive**, so they cannot be a car-to-rail shift. They depend on the employment and GDP controls: dropping those gives +4.1% (p = 0.31).
- The new and original stations agree.

The extra stations make the station result more precise and more representative: they add 5 federal states, for 11 in total. But the identification problems are unchanged: only 3 countries, and few, heterogeneous French and Dutch series. Unit-clustered p-values still overstate precision.
