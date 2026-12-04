"""Draw the country before/after table (results/country_change_table.csv, from script 16) as a PNG.
Output: graphs/country_change_table.png"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[1]
T = pd.read_csv(BASE/"results"/"country_change_table.csv").set_index("country")
cols = ["first_year_pct", "all_post_pct", "vs_2019_pct"]
ctrl = T.drop("DE")[cols].mean()
de = T.loc["DE"]
f = lambda v: f"{v:+.1f}%".replace("-", "−")
fp = lambda v: f"{v:+.1f} pts".replace("-", "−")

header = ["Country", "Stations", "First year after\n(May 2023–Apr 2024)",
          "All months after\n(May 2023–Dec 2025)", "2024 vs 2019"]
rows = [[r.country_name, str(int(r.stations))] + [f(r[c]) for c in cols] for _, r in T.drop("DE").iterrows()]
rows.append(["Control countries (average)", str(int(T.drop("DE").stations.sum()))] + [f(ctrl[c]) for c in cols])
rows.append(["Germany", str(int(de.stations))] + [f(de[c]) for c in cols])
rows.append(["Germany minus controls", ""] + [fp(de[c] - ctrl[c]) for c in cols])
CTRL, DE, DIFF = len(rows) - 2, len(rows) - 1, len(rows)  # row indices in the table (header = 0)

fig, ax = plt.subplots(figsize=(11.5, 4.4), dpi=200)
ax.axis("off")
tb = ax.table(cellText=rows, colLabels=header, loc="center", cellLoc="center",
              colWidths=[0.31, 0.10, 0.22, 0.22, 0.14])
tb.auto_set_font_size(False)
tb.set_fontsize(11)
tb.scale(1, 1.9)
for (r, c), cell in tb.get_celld().items():
    cell.set_edgecolor("#d0d0d0")
    if c == 0:
        cell.set_text_props(ha="left")
        cell.PAD = 0.04
    if r == 0:
        cell.set_facecolor("#2b2b2b")
        cell.set_text_props(color="white", weight="bold", fontsize=10)
        cell.set_height(cell.get_height() * 1.5)
    elif r == CTRL:
        cell.set_facecolor("#ececec")
        cell.set_text_props(style="italic")
    elif r == DE:
        cell.set_facecolor("#fff1c9")
        cell.set_text_props(weight="bold")
    elif r == DIFF:
        cell.set_facecolor("#ffe08a")
        cell.set_text_props(weight="bold")
    else:
        cell.set_facecolor("white")

ax.set_title("Light-vehicle traffic change after the Deutschlandticket, vs the year before (May 2022–Apr 2023)",
             fontsize=12, weight="bold", pad=12)
fig.text(0.5, 0.03, "Each station compared with itself in the same calendar month; no controls. "
         "Control average = simple mean of 5 countries.\n2024 vs 2019 uses stations with data in both years "
         "(fewer stations). Source: scripts/16_country_change_table.py",
         ha="center", fontsize=8.5, color="#555555")
out = BASE/"graphs"/"country_change_table.png"
fig.savefig(out, bbox_inches="tight", facecolor="white")
print(out)
