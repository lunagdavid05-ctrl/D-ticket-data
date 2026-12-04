# Synthetic DiD and Synthetic Control (`synthetic_vkt/`)

A check on the main city DiD using a different method: instead of comparing Germany with a plain average of
the control countries, build a "synthetic Germany" from a weighted mix of countries whose traffic tracked
Germany's before the ticket, and compare the two after May 2023.

**Result:** no detectable effect. Synthetic DiD gives **−0.6%** (Germany ranks 3rd of 6 in the placebo test,
one-sided p = 0.50). Synthetic control gives +0.1% and plain DiD −0.4%. All 15 robustness checks fall between
−3.7% and +2.3%.

## How this folder came about

The original plan (`STEPS.txt`, written 2026-12-01) was an **annual** analysis of national car vehicle-km.
Only Great Britain publishes vehicle-km often enough, so on 2026-12-02 I switched to a **quarterly** panel
of each country's own light-vehicle traffic data. The header of `STEPS.txt` notes the change.

## Data

Quarterly, 2016 Q1 - 2025 Q4. Outcome: ln(light-vehicle traffic) minus the country's own 2015-2019 average
for the same quarter (removes seasonality using pre-ticket data only).

| Country | Source | Measure |
|---|---|---|
| Germany | BASt counters, 230 stations (from `../City Traffic DiD`) | traffic volume |
| Austria | Vienna city counters, 59 | traffic volume, city only |
| Switzerland | Basel city counters, 29 | traffic volume, city only |
| Finland | Fintraffic counters, 51 | traffic volume |
| Norway | Statens vegvesen counters, 132 | traffic volume |
| Great Britain | DfT table TRA2504b, cars + taxis + vans | vehicle-km (official) |

Except for Great Britain, this is mostly the same counter data as the city DiD, analysed with a different
method. It is not an independent data source.

Countries tried and dropped (details in `results/data_sources.csv`):
- **Ireland:** public counter files stop in early 2021 (downloaded files are in `data/raw/ie_tii/` and `ie_cso/`).
- **Portugal:** the website blocks downloads (`data/raw/pt_imt/` is empty).
- **Italy:** only PDF charts. **France:** report link is dead.
- **Spain, Denmark, Sweden, Netherlands:** no public monthly or quarterly series.

## Design

- Pre-period 2016 Q1 - 2023 Q1 (29 quarters); post-period 2023 Q3 - 2025 Q4 (10 quarters). 2023 Q2 is
  dropped because the ticket started partway through it.
- Estimator: synthetic DiD (Arkhangelsky et al. 2021). `scripts/sdid.py` is a Python port of the authors'
  R package and reproduces their California Proposition 99 results exactly.
- Inference: country placebo test (each control country treated in turn). With 6 countries the smallest
  possible one-sided p-value is 1/6 = 0.17.
- Unit weights came out nearly equal (about 0.2 for each of the 5 control countries).

## Results

| Method | Effect | Placebo p (one-sided) |
|---|---|---|
| Synthetic DiD (main) | −0.6% | 0.50 |
| Synthetic control | +0.1% | 0.50 |
| Plain DiD | −0.4% | 0.67 |

- By year: −1.0% (2023, second half), +0.2% (2024), −1.2% (2025).
- Fake start dates in 2018-2019 give effects near zero (+0.1% to +0.7%), as they should.

## Files

| Path | Contents |
|---|---|
| `STEPS.txt` | Original step-by-step plan (annual vehicle-km), with the switch to quarterly noted at the top |
| `scripts/00_validate_sdid.py` | Checks the estimator against the published California Prop 99 results |
| `scripts/01a_download_ireland_tii.sh` | Downloads Irish counter files (Ireland was later dropped) |
| `scripts/02_build_panel.py` | Builds `data/panel_quarterly.csv` |
| `scripts/03_estimate.py` | Synthetic DiD, synthetic control, plain DiD, placebos, robustness |
| `scripts/04_figures.py` | Figures 1-5 |
| `scripts/sdid.py` | The synthetic DiD estimator |
| `data/panel_quarterly.csv` | The quarterly country panel |
| `data/raw/` | Downloaded source files (GB DfT, Swiss ASTRA, Irish TII/CSO, California validation data) |
| `results/interpretation.txt` | **Full write-up. Start here.** |
| `results/main_results.csv` | Headline estimates for the three methods |
| `results/effects_by_year.csv`, `placebo_countries.csv`, `placebo_dates.csv`, `robustness.csv` | Supporting results |
| `results/weights.csv`, `sdid_gap_path.csv` | Unit and time weights; Germany-minus-synthetic gap by quarter |
| `results/validation_california.csv` | Validation of the estimator |
| `graphs/fig1_countries.png` | Each country's seasonally adjusted traffic |
| `graphs/fig2_germany_vs_synthetic.png` | Germany vs synthetic Germany |
| `graphs/fig3_gaps_placebos.png` | Germany's gap vs the placebo countries' gaps |
| `graphs/fig4_weights.png` | Unit and time weights |
| `graphs/fig5_robustness.png` | All robustness checks |

## How to re-run

Run from this folder, after `../City Traffic DiD/scripts/03_build_panel.py`:

```
python scripts/00_validate_sdid.py
python scripts/02_build_panel.py
python scripts/03_estimate.py
python scripts/04_figures.py
```
