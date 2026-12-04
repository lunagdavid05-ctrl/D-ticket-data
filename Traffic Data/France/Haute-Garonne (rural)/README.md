# Rural road traffic: Haute-Garonne permanent counting stations, 2015–2025

Built by `../../../download_france_rural_traffic.py`. Plots: `../../../plot_france_rural_traffic.py` → `traffic plots/france_rural_*.png`.

**Source:** Conseil départemental de la Haute-Garonne, *Comptage routier sur la voirie départementale*
(https://data.haute-garonne.fr/explore/dataset/comptage-routier-sur-la-voirie-departementale/), Licence Ouverte.
Commune names and populations come from geo.api.gouv.fr (INSEE).

**Frequency is annual only.** The value is TMJA, the annual average daily traffic in vehicles/day, all vehicles.
No French département publishes daily or weekly rural counts as open data (checked Nov 2026).
The only higher-frequency French data are city loop sensors (Paris, Bordeaux). Haute-Garonne was chosen because its
permanent stations, which count all year, form an unbroken 2015–2025 panel that includes 2020. Loire-Atlantique, the main alternative,
has no permanent-station values for 2020, 2023 or 2024, and its quarterly columns are empty.

## Files

| File | Contents |
|---|---|
| `rural_towns_annual.csv` | **The 10 selected rural towns**, one station each, 2015–2025. Fields: `tmja_all_vehicles`, `pct_hgv`, `suspect`, commune, route, area, population, lat/lon |
| `rural_towns_wide.csv` | Same data, one column per town |
| `rural_annual_index.csv` | Chained index (2015 = 100) over all 33 rural permanent stations, built from stations seen in both consecutive years. Flagged values are excluded |
| `hg_permanent_stations.csv` | All 89 permanent stations: `station_id`, route, lat/lon, commune, INSEE code, population, EPCI, km from Toulouse, `n_years`, `rural` flag, `selected_town` |
| `hg_permanent_station_annual.csv` | Every station × year, 2015–2025 |

## Selected towns

| Town | Road | Area | Pop. | Vehicles/day 2019 → 2020 → 2025 |
|---|---|---|---|---|
| His | D117 | Salat valley | 235 | 7,480 → 6,171 → 7,410 |
| Avignonet-Lauragais | D813 | Lauragais, Canal du Midi | 1,573 | 6,139 → 5,123 → 6,233 |
| Miramont-de-Comminges | D905 | Comminges | 736 | 6,009 → 5,085 → 6,238 |
| Cier-de-Rivière | D8 | Comminges foothills | 266 | 6,066 → 4,939 → 5,951 |
| Montesquieu-Volvestre | D627 | Volvestre | 3,050 | 4,725 → 3,928 → 4,728 |
| Saint-Martory | D817 | Garonne plain | 1,027 | 3,232 → 2,442 → 2,389 |
| Saint-Julia | D1 | Lauragais hills | 418 | 2,037 → 1,779 → 2,092 |
| Saint-Béat-Lez | D44 | Garonne valley, Pyrenees | 385 | 2,351 → 1,936 → 1,924 |
| Juzes | D622 | Lauragais hills | 73 | 1,219 → 1,056 → 1,180 |
| Saint-Mamet | D618A | Luchon valley, Pyrenees | 548 | 726 → 483 → 694 |

## Method notes
- **Rural** means the commune has under 5,000 residents, is more than 30 km from central Toulouse, and is not in an agglomeration community (CA). This is a simple rule, not the INSEE density grid.
- **Linking stations across years.** Records carry no station id that is stable from year to year. Records within 500 m of each other are treated as one station. 50 of the 89 stations have all 11 years.
- **Flagged values (`suspect`).** A station-year is flagged when it is below half the station's median, with 2020 excluded from that median. This catches likely counter outages or road closures, e.g. Saint-Mamet 2021 = 116/day against a usual ~700. Values are kept exactly as published.
