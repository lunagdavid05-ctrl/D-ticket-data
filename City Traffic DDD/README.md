# Triple Difference (`City Traffic DDD/`): plan only, not run

This folder holds a plan that was written but **never estimated**. The `scripts/`, `data/`, `results/` and
`graphs/` folders are empty.

## The idea

Transit is a closer substitute for city driving than for long motorway trips. If the Deutschlandticket
worked, German **urban** traffic should have fallen relative to German **motorway** traffic, by more than the
same urban-minus-motorway gap changed in the control countries. Comparing road types *within* each country
cancels out country-wide shocks (economy, fuel prices, COVID rules), which were the main problem in the city DiD.

The effect would be the % change in Germany's urban-to-motorway traffic ratio relative to the controls, not
the total drop in German car traffic.

## Why it wasn't run

Checking the existing city DiD data (2026-12-01) turned up two problems:

| Country | Motorway / trunk stations | Other-road stations |
|---|---|---|
| Germany | 164 | 66 |
| Austria | 0 | 59 |
| Switzerland | 1 | 28 |
| Finland | 19 | 32 |
| Britain | 144 | 24 |
| Norway | 37 | 95 |

1. **Too few usable controls.** A country needs both road types. Austria and Switzerland have almost no
   motorway stations, leaving only Finland, Britain and Norway. The smallest possible placebo p-value would
   then be 1/4.
2. **German "other roads" aren't urban roads.** Most are federal highways (Bundesstraßen), so every station
   would need to be reclassified (for example with OpenStreetMap) before estimating anything.

The city DiD's road-type robustness check gives a rough idea of what this would show: −2.6% on motorways and
−2.2% on other roads, so there is little sign of a bigger drop on city roads.

## Files

| File | Contents |
|---|---|
| `STEPS.txt` | The 12-step plan: road classification, data audit, panel, descriptives, baseline and preferred DDD regressions, event study, inference, robustness |

This folder is excluded from the git repository and kept locally only.
