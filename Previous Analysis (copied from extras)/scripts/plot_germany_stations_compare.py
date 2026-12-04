"""
Compare weekly traffic across all BASt counting stations in Traffic Data/Germany
(the "Do not use this data" folder is excluded).

For each station, weekly vehicle counts for both directions (R1 + R2) are summed;
weeks where either direction is missing are dropped. Output is a two-panel figure:
  1. Weekly vehicles (4-week rolling mean), absolute levels
  2. Same series indexed to each station's 2018 average = 100
Weeks below 40% of a station's own 13-week median are treated as sensor outages.
The 9-Euro-Ticket period (Jun-Aug 2022) is shaded and the Deutschlandticket
launch (2023-05-01) is marked.

Usage:
    python plot_germany_stations_compare.py
"""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "Traffic Data" / "Germany"
OUT_DIR = ROOT / "traffic plots"

DTICKET = pd.Timestamp("2023-05-01")
NINE_EURO = (pd.Timestamp("2022-06-01"), pd.Timestamp("2022-08-31"))
ROLL_WEEKS = 4
BASE_YEAR = 2018          # every station has a full year of data in 2018
OUTAGE_THRESHOLD = 0.4    # weeks below 40% of the station's 13-week median = sensor outage

# Reference categorical palette, fixed order
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, MUTED, GRID, SURFACE = "#0B0B0B", "#898781", "#E1E0D9", "#FCFCFB"


def load_station(folder: Path) -> pd.Series:
    df = pd.read_csv(folder / "measurements.csv", na_values=["null"])
    vcols = [c for c in df.columns if c.endswith("_v")]
    total = df[vcols].sum(axis=1, min_count=len(vcols))
    # Timestamps carry a local offset; keep the calendar week start
    week = pd.to_datetime(df["begin"].str[:10])
    return pd.Series(total.values, index=week, name=folder.name).dropna()


def load_all() -> pd.DataFrame:
    folders = sorted(
        p for p in DATA_DIR.iterdir()
        if p.is_dir() and (p / "measurements.csv").exists() and "do not use" not in p.name.lower()
    )
    weekly = pd.concat([load_station(f) for f in folders], axis=1).sort_index()
    # Drop sensor outages / partial weeks (zeros, short counts) rather than real dips
    local_median = weekly.rolling(13, center=True, min_periods=5).median()
    return weekly.mask(weekly < OUTAGE_THRESHOLD * local_median)


def style(ax):
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.axvspan(*NINE_EURO, color=MUTED, alpha=0.15, lw=0)
    ax.axvline(DTICKET, color=INK, lw=1, ls="--")


def main() -> None:
    weekly = load_all()
    smooth = weekly.rolling(ROLL_WEEKS, center=True, min_periods=2).mean()
    base = weekly[weekly.index.year == BASE_YEAR].mean()
    indexed = smooth / base * 100

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 9), dpi=150, sharex=True)
    fig.patch.set_facecolor(SURFACE)

    for i, name in enumerate(weekly.columns):
        c = COLORS[i % len(COLORS)]
        ax1.plot(smooth.index, smooth[name], color=c, lw=1.5, label=name)
        ax2.plot(indexed.index, indexed[name], color=c, lw=1.5, label=name)

    for ax in (ax1, ax2):
        style(ax)

    ax1.set_title("Weekly vehicles, both directions (4-week rolling mean)",
                  loc="left", color=INK, fontsize=11, fontweight="bold")
    ax1.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:,.0f}k")
    ax1.set_ylabel("Vehicles / week", color=MUTED)

    ax2.set_title(f"Indexed: {BASE_YEAR} average = 100",
                  loc="left", color=INK, fontsize=11, fontweight="bold")
    ax2.axhline(100, color=MUTED, lw=0.8)
    ax2.set_ylabel("Index", color=MUTED)

    ymax = ax1.get_ylim()[1]
    ax1.text(NINE_EURO[0], ymax, "9-Euro-Ticket ", ha="right", va="top", fontsize=8, color=MUTED)
    ax1.text(DTICKET, ymax, " Deutschlandticket", ha="left", va="top", fontsize=8, color=INK)

    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(labels), frameon=False,
               fontsize=9, bbox_to_anchor=(0.5, 0.955))
    fig.suptitle("German BASt counting stations compared, "
                 f"{weekly.index.min():%Y} to {weekly.index.max():%Y}",
                 color=INK, fontsize=14, fontweight="bold", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.93))

    OUT_DIR.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT_DIR / f"germany_stations_compared.{ext}")
    weekly.to_csv(OUT_DIR / "germany_stations_weekly.csv", index_label="week_start")

    print("Weeks with data per station:")
    print(weekly.notna().sum().to_string())
    print(f"\nLast week with data: {weekly.dropna(how='all').index.max():%Y-%m-%d}")
    print(f"\n{BASE_YEAR} baseline (vehicles/week):")
    print(base.round(0).to_string())


if __name__ == "__main__":
    main()
