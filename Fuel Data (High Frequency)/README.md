# Fuel Data (High Frequency)

Fuel prices and fuel deliveries used as controls or outcomes in the project's regressions.

**Used by the final analysis:** only `raw/Weekly_Oil_Bulletin_Prices_History.xlsx`. The city DiD
(`City Traffic DiD/scripts/02_download_controls.py`) reads its "Prices with taxes" sheet to build each
country's monthly petrol price. Everything else here was used by the earlier analyses
(`Previous Analysis (copied from extras)/`).

## Files

| File | Contents | Coverage |
|---|---|---|
| `raw/Weekly_Oil_Bulletin_Prices_History.xlsx` | EU Weekly Oil Bulletin, original file from the European Commission: pump prices with and without taxes, consumption, VAT and excise duties, every EU country | 2005 - Sep 2026 |
| `weekly_fuel_prices.csv` | Pump prices (EUR per litre, with taxes), long format: `week, country, fuel, eur_per_litre` | DE, DK, FR; diesel and Euro-super 95; 2005 - Sep 2026 |
| `monthly_fuel_consumption.csv` | Eurostat monthly fuel deliveries (thousand tonnes): `month, country, fuel, thousand_tonnes` | DE, DK, FR; LPG, motor gasoline, road diesel; 2015 - Jun 2026 |
| `fuel_data_high_frequency.xlsx` | The two files above in wide format (one sheet each) | as above |
| `did_country_fuel_unemp_monthly.csv` | Fuel price index (Eurostat HICP, fuels and lubricants) and unemployment rate by month | DE, FR, NL; 2014 - Oct 2026 |
| `did_country_fuel_unemp_annual.csv` | The same, averaged by year | DE, FR, NL; 2014 - 2025 |

## Sources

- **EU Weekly Oil Bulletin** (European Commission, DG Energy): weekly consumer prices of petroleum products.
- **Eurostat `nrg_cb_oilm`**: monthly oil supply, gross inland deliveries.
- **Eurostat HICP** (CP0722, fuels and lubricants for personal transport) and **Eurostat unemployment**.

`weekly_fuel_prices.csv`, `monthly_fuel_consumption.csv` and `fuel_data_high_frequency.xlsx` were made by
`download_fuel_data.py` (in `Previous Analysis (copied from extras)/scripts/`). The two `did_country_*` files
were written as a cache by the earlier road-traffic DiD (`did_traffic_de_fr_nl.py`).

## Notes

- Fuel deliveries mix cars and trucks, and are affected by Germany's fuel tax cut (June-August 2022),
  fuel tourism across borders and electric-car uptake. That is why the final analysis uses traffic counts,
  not fuel, as the outcome.
- In the git repository only `raw/Weekly_Oil_Bulletin_Prices_History.xlsx` is included; the rest is kept locally.
