"""Map of the control cities (and, for context, the German treatment cities) in the main DiD sample.
Borders: Natural Earth 1:50m admin-0 countries (public domain), data/raw/map/. Stations: results/stations.csv,
same sample rules as the main regression (car_group, coverage >= 70%)."""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection

BASE = Path(__file__).resolve().parents[1]; FIG = BASE/"graphs"
S = pd.read_csv(BASE/"results"/"stations.csv")
S = S[(S.measure == "car_group") & S.in70]
P = pd.read_csv(BASE/"data"/"panel_station_month.csv.gz", usecols=["sid", "outlier", "in70", "measure"], low_memory=False)
used = P[(P.measure == "car_group") & P.in70 & ~P.outlier].sid.unique()
S = S[S.sid.isin(used)]
import importlib.util                                           # city-centre coordinates from the download script
sp = importlib.util.spec_from_file_location("dl", Path(__file__).with_name("01_download_traffic.py"))
dl = importlib.util.module_from_spec(sp); sp.loader.exec_module(dl)
C = S.groupby(["country", "metro"]).agg(n=("sid", "nunique")).reset_index()
C["lat"] = [dl.METROS[c][m][0] for c, m in zip(C.country, C.metro)]
C["lon"] = [dl.METROS[c][m][1] for c, m in zip(C.country, C.metro)]
S = S.dropna(subset=["lat", "lon"])                              # Vienna/Basel counters have no coordinates

RED, BLUE, INK, MUTED = "#ec4647", "#257de0", "#191919", "#666666"
LAND, CTRL_FILL, DE_FILL, SEA = "#eeeeee", "#fbe3e3", "#e3eefb", "#ffffff"
ISO = {"AT": "AUT", "CH": "CHE", "FI": "FIN", "GB": "GBR", "NO": "NOR", "DE": "DEU"}
K = 1/np.cos(np.radians(55))                                   # simple equirectangular aspect at 55N

geo = json.load(open(BASE/"data"/"raw"/"map"/"ne_50m_admin_0_countries.geojson"))
f, ax = plt.subplots(figsize=(11, 9.6))
ax.set_facecolor(SEA)
for feat in geo["features"]:
    iso = feat["properties"].get("ADM0_A3")
    fill = DE_FILL if iso == "DEU" else CTRL_FILL if iso in ("AUT", "CHE", "FIN", "GBR", "NOR") else LAND
    g = feat["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    patches = [Polygon(np.array(p[0]), closed=True) for p in polys]
    ax.add_collection(PatchCollection(patches, facecolor=fill, edgecolor="#bdbdbd", lw=0.5, zorder=1))

ctl, de = C[C.country != "DE"], C[C.country == "DE"]
st_c, st_d = S[S.country != "DE"], S[S.country == "DE"]
ax.scatter(st_d.lon, st_d.lat, s=2, color=BLUE, alpha=0.35, zorder=2, lw=0)
ax.scatter(st_c.lon, st_c.lat, s=2.5, color=RED, alpha=0.45, zorder=2, lw=0)
size = lambda n: 25 + 4*n
ax.scatter(de.lon, de.lat, s=size(de.n)*0.5, color=BLUE, alpha=0.55, edgecolor="white", lw=0.8, zorder=3)
ax.scatter(ctl.lon, ctl.lat, s=size(ctl.n), color=RED, edgecolor="white", lw=1.2, zorder=4)

# label offsets (points) chosen to avoid overlaps in the crowded English cluster
off = {"London": (8, -10), "Southampton": (-10, -12), "Bristol": (-12, -4), "Birmingham": (-12, 2), "Leicester": (8, -4),
       "Sheffield": (8, -2), "Manchester": (-30, 14), "Liverpool": (-10, -8), "Leeds": (8, 6), "Newcastle": (8, 2),
       "Oslo": (10, 0), "Helsinki": (10, 0), "Vienna": (10, 0), "Basel": (-12, -6)}
for _, r in ctl.iterrows():
    dx, dy = off.get(r.metro, (8, 0))
    ax.annotate(f"{r.metro} ({r.n})", (r.lon, r.lat), xytext=(dx, dy), textcoords="offset points", fontsize=9,
                ha="right" if dx < 0 else "left", va="center", color=INK, fontweight="bold", zorder=5)
de_off = {"Essen": (-6, 5), "Dortmund": (6, 5), "Dusseldorf": (-6, -3), "Cologne": (6, -4)}
for _, r in de.iterrows():
    dx, dy = de_off.get(r.metro, (5, 3))
    ax.annotate(r.metro, (r.lon, r.lat), xytext=(dx, dy), textcoords="offset points", fontsize=7, color=BLUE, zorder=5,
                ha="right" if dx < 0 else "left")

ax.set_xlim(-8.5, 30); ax.set_ylim(46, 64.5); ax.set_aspect(K)
ax.set_xticks([]); ax.set_yticks([])
for s_ in ax.spines.values(): s_.set_visible(False)
h = [plt.scatter([], [], s=size(20), color=RED, edgecolor="white", label="Control city (size = stations)"),
     plt.scatter([], [], s=size(20)*0.5, color=BLUE, alpha=0.55, edgecolor="white", label="German treatment city"),
     plt.scatter([], [], s=8, color=MUTED, label="Individual counting station")]
ax.legend(handles=h, loc="lower right", frameon=True, facecolor="white", edgecolor="#dddddd", fontsize=9)
ax.set_title(f"Control cities in the DiD: {len(ctl)} cities, {ctl.n.sum()} stations in 5 countries",
             loc="left", fontweight="bold", fontsize=14)
f.text(0.02, 0.02, "Stations within 25 km of each city centre, main regression sample. Austria = Vienna and Switzerland = Basel "
       "(city counters only); Great Britain = England (National Highways).\nBorders: Natural Earth. Numbers in brackets = stations.",
       fontsize=8, color=MUTED)
f.tight_layout(rect=(0, 0.04, 1, 1)); f.savefig(FIG/"fig5_map_control_cities.png", dpi=200); plt.close(f)
print(C.to_string(index=False))
