"""
Download higher-frequency fuel data to complement the annual Destatis table
(German_Passenger_Car_Fuel_Consumption.xlsx).

Two sources, both free and without an account:

1. Eurostat nrg_cb_oilm (MONTHLY) - gross inland deliveries (fuel sold), in
   thousand tonnes, for motor gasoline, road diesel and LPG in Germany, France
   and Denmark. (The monthly "road transport consumption" balance exists but is
   almost entirely unreported, so deliveries are the usable consumption proxy.)
   https://ec.europa.eu/eurostat/databrowser/product/page/NRG_CB_OILM

2. EU Weekly Oil Bulletin (WEEKLY) - pump prices incl. taxes, EUR per litre,
   Euro-super 95 and diesel for the same countries.
   https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en

Output goes to a new folder "Fuel Data (High Frequency)" next to this script:
    monthly_fuel_consumption.csv / weekly_fuel_prices.csv  (long format)
    fuel_data_high_frequency.xlsx                         (wide sheets)
    raw/Weekly_Oil_Bulletin_Prices_History.xlsx           (original file)

Usage:
    python download_fuel_data.py
"""

from itertools import product
from pathlib import Path

import pandas as pd
import requests

OUT_DIR = Path(__file__).parent / "Fuel Data (High Frequency)"
COUNTRIES = ["DE", "FR", "DK"]
START_MONTH = "2015-01"

EUROSTAT_URL = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_cb_oilm"
)
EUROSTAT_FUELS = {
    "O4652": "Motor gasoline",
    "O46711": "Road diesel",
    "O4630": "LPG",
}
EUROSTAT_BALANCE = "GID_OBS"  # gross inland deliveries, observed

OIL_BULLETIN_URL = (
    "https://energy.ec.europa.eu/document/download/"
    "906e60ca-8b6a-44e7-8589-652854d2fd3f_en"
    "?filename=Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx"
)
OIL_BULLETIN_FUELS = {"euro95": "Euro-super 95", "diesel": "Diesel"}


def jsonstat_to_frame(data: dict) -> pd.DataFrame:
    """Flatten a Eurostat JSON-stat response into one row per observation."""
    dim_ids = data["id"]
    categories = []
    for dim in dim_ids:
        index = data["dimension"][dim]["category"]["index"]
        categories.append(sorted(index, key=index.get))

    rows = []
    for flat_idx, combo in enumerate(product(*categories)):
        value = data["value"].get(str(flat_idx))
        if value is not None:
            rows.append((*combo, value))
    return pd.DataFrame(rows, columns=[*dim_ids, "value"])


def download_monthly_consumption() -> pd.DataFrame:
    params = [("format", "JSON"), ("lang", "en"), ("sinceTimePeriod", START_MONTH)]
    params += [("geo", c) for c in COUNTRIES]
    params += [("siec", s) for s in EUROSTAT_FUELS]
    params.append(("nrg_bal", EUROSTAT_BALANCE))

    resp = requests.get(EUROSTAT_URL, params=params, timeout=120)
    resp.raise_for_status()
    df = jsonstat_to_frame(resp.json())

    df = df.rename(columns={"geo": "country", "time": "month", "value": "thousand_tonnes"})
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m")
    df["fuel"] = df["siec"].map(EUROSTAT_FUELS)
    return (
        df[["month", "country", "fuel", "thousand_tonnes"]]
        .sort_values(["fuel", "country", "month"])
        .reset_index(drop=True)
    )


def download_weekly_prices(raw_dir: Path) -> pd.DataFrame:
    raw_path = raw_dir / "Weekly_Oil_Bulletin_Prices_History.xlsx"
    resp = requests.get(OIL_BULLETIN_URL, timeout=300)
    resp.raise_for_status()
    raw_path.write_bytes(resp.content)

    # Row 1 holds machine-readable column names (e.g. DE_price_with_tax_euro95);
    # rows 2-3 are descriptions/units, and data starts on row 4.
    sheet = pd.read_excel(raw_path, sheet_name="Prices with taxes", header=0, skiprows=[1, 2])
    sheet = sheet.rename(columns={sheet.columns[0]: "week"})
    sheet["week"] = pd.to_datetime(sheet["week"], errors="coerce")
    sheet = sheet.dropna(subset=["week"])  # drops the footnote rows at the bottom

    frames = []
    for country, (code, fuel) in product(COUNTRIES, OIL_BULLETIN_FUELS.items()):
        col = f"{country}_price_with_tax_{code}"
        frames.append(pd.DataFrame({
            "week": sheet["week"],
            "country": country,
            "fuel": fuel,
            # Bulletin reports EUR per 1000 litres
            "eur_per_litre": pd.to_numeric(sheet[col], errors="coerce") / 1000,
        }))
    df = pd.concat(frames).dropna(subset=["eur_per_litre"])
    return df.sort_values(["fuel", "country", "week"]).reset_index(drop=True)


def main() -> None:
    raw_dir = OUT_DIR / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    print("Downloading monthly fuel consumption from Eurostat...")
    monthly = download_monthly_consumption()
    monthly.to_csv(OUT_DIR / "monthly_fuel_consumption.csv", index=False)

    print("Downloading weekly pump prices from the EU Weekly Oil Bulletin...")
    weekly = download_weekly_prices(raw_dir)
    weekly.to_csv(OUT_DIR / "weekly_fuel_prices.csv", index=False)

    with pd.ExcelWriter(OUT_DIR / "fuel_data_high_frequency.xlsx") as writer:
        monthly.pivot_table(index="month", columns=["fuel", "country"],
                            values="thousand_tonnes").to_excel(writer, sheet_name="Monthly deliveries (kt)")
        weekly.pivot_table(index="week", columns=["fuel", "country"],
                           values="eur_per_litre").to_excel(writer, sheet_name="Weekly prices EUR per L")

    print(f"\nSaved to {OUT_DIR}")
    print(f"  monthly: {len(monthly):,} rows, "
          f"{monthly['month'].min():%Y-%m} to {monthly['month'].max():%Y-%m}")
    print(f"  weekly:  {len(weekly):,} rows, "
          f"{weekly['week'].min():%Y-%m-%d} to {weekly['week'].max():%Y-%m-%d}")


if __name__ == "__main__":
    main()
