# City Traffic DiD (main analysis)

Station-level difference-in-differences comparing light-vehicle traffic in **16 German cities** (230 BASt
counting stations) with **14 cities in Austria, Switzerland, Finland, Norway and Great Britain** (439
stations), monthly, January 2015 - December 2025.

**Result:** −1.6% (95% CI −3.8% to +0.6%, metro-clustered p = 0.154; country placebo p = 0.667). No credible
evidence that the Deutschlandticket reduced car traffic; the design can't rule out a small effect.

A longer guide to this folder, including a suggested reading order, is in `READ_ME_FIRST.txt`. The script
order and outputs are in `scripts/README.md`.

## Where to start

1. `results/interpretations.md`: plain-language findings, robustness, limitations, conclusion.
2. `graphs/fig2_indexed.png` and `graphs/fig3_event_study.png`: the raw picture and the event study.
3. `results/results_summary.txt`: every number in one file.
4. `ANALYSIS_PLAN.md`: the design written before estimation, with every later change logged.

## Folders

| Folder | Contents |
|---|---|
| `scripts/` | `01`-`05`: download, build panel, estimate, summary. `06`-`17`: extensions (car-km, rail vs car, Berlin vs Paris, each German city, map, change tables). `fe.py`: fixed-effects estimator |
| `data/` | `panel_station_month.csv.gz` (the estimation panel), control variables (`control_*.csv`), raw station downloads by country (`raw/`), car-km and rail data |
| `results/` | Regression tables (`main_results.csv`, `robustness.csv`, `country_placebos.csv`, `event_study_*.csv`, ...), write-ups, and subfolders for each extension (`car_km/`, `berlin_paris/`, `german_cities/`) |
| `graphs/` | `fig1`-`fig5` for the main DiD, `country_change_table.png`, and subfolders for the extensions |

## Write-ups

| File | Contents |
|---|---|
| `results/interpretations.md` | Full interpretation of the main DiD |
| `results/why_results_insignificant.txt` | Why the estimate isn't significant |
| `results/results_summary.txt` | All main numbers (sections 1-11) |
| `results/city_change_table.txt` | Before/after change by city, no controls |
| `results/country_change_table.md` | Before/after change by country, no controls |
| `results/car_km/interpretation_car_km.md` | Country-level car-km regression |
| `results/berlin_paris/interpretation.txt` | Berlin vs Paris |
| `results/presentation_plan.txt` | Talk outline and likely questions |

## How to re-run

Install the packages (`pip install -r requirements.txt odfpy`), then from this folder:

```
python scripts/03_build_panel.py
python scripts/04_estimate.py
python scripts/05_write_summary.py
```

The raw downloads are already in `data/raw/`, so `01_download_traffic.py` and `02_download_controls.py` are
only needed to refresh them.
