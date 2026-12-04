# Previous Analysis (copied from extras)

Scripts and results from the **earlier road-traffic analyses**, before the final city DiD. They are Steps 2-3
of the project history in the main `README.md`. Copied from the original project folder ("Final Proj/") so
the record is complete.

**These scripts won't run from here as-is.** They expect the original folder layout (for example
`Rail Ridership Data/` and `regression results/`, which are not in this project). The rail and metro DiDs
from the same period are not copied here; their results are summarised in `scripts/README.md`.

## What was tried, and why it was replaced

| Analysis | Script | Result | Problem |
|---|---|---|---|
| Munich vs Paris, monthly (16 Nov) | `did_munich_paris.py` | +12.5% basic DiD, but −4.9% with separate trends | Two units: the sign depends on the trend assumption; Paris had its own car-reduction policies |
| Germany vs France + Netherlands, v1 (24 Nov) | `did_traffic_de_fr_nl.py` | 10 German stations, annual | Few observations; all-vehicle counts |
| Germany vs France + Netherlands, v2 (27 Nov) | `did_traffic_de_fr_nl_v2.py` | 25 stations: −6% to +10% across specifications; the only significant estimate is **+9.5%** (wrong direction) | Only 3 countries; random stations were often rural; results depend on employment and GDP controls |
| National gasoline deliveries (same script) | `did_traffic_de_fr_nl_v2.py` | −4% to −15% vs controls | Gap began before the ticket; ordinary compared with other European countries (permutation p = 0.46) |

These problems led to the design of the city DiD: city stations only, monthly data, light vehicles only, more
control countries, and the country placebo test as the main evidence.

## Folders

| Folder | Contents |
|---|---|
| `scripts/` | The DiD scripts above, download scripts (French, Dutch, Lyon traffic; BASt stations via Sensoto; fuel; Paris weather) and `plot_germany_stations_compare.py` (station loader and outage rule used by the DiDs). `scripts/README.md` is the original project README, with the full history and the rail and metro results |
| `traffic results/` | Output of the three DiD scripts: regression tables (`*_table.txt`, `*_models*.txt`), panels, event studies, pre-trend tests, robustness, permutation tests, and write-ups (`did_traffic_de_fr_nl_v2_interpretation.md`, `did_traffic_de_fr_nl_v2_allstations_interpretation.md`). Files with `_allstations` use all 25 German stations; without it, the original 10 |
| `controls/` | Cached controls for the v2 models: quarterly macro series, school-holiday weekdays by region, federal state of each BASt station |

## Where to start

1. `traffic results/did_traffic_de_fr_nl_v2_allstations_interpretation.md`: the most complete write-up.
2. `traffic results/did_munich_paris_table.txt`: the two-city pilot.
3. `scripts/README.md`: the whole earlier project, including the rail and metro DiDs.

This folder is excluded from the git repository and kept locally only.
