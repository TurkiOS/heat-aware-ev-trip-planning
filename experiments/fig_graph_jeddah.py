"""
The search graph up close: Jeddah, in the style of fig_network but without
the temperature layer or the border.

    .venv/bin/python experiments/fig_graph_jeddah.py

- every place (node) of data/processed/nodes.csv in the box, by kind:
  road point (only DRIVE), charger place (DRIVE, CHARGE, WAIT), city;
- every road piece (edge) of data/processed/edges.csv: one DRIVE action each way;
- one edge labelled with its km and minutes; one charger place with some of
  its states (place, battery, time), as an example.

Writes figures/fig_graph_jeddah.pdf/.png.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from figstyle import TWO_COL, apply, save  # noqa: E402

DATA = ROOT / "data"
XLIM, YLIM = (39.08, 39.44), (21.40, 21.73)     # Jeddah


def main():
    apply()
    plt.rcParams.update({"font.family": "sans-serif",
                         "font.sans-serif": ["Arial", "DejaVu Sans"]})   # as the map in the slides
    fig, ax = plt.subplots(figsize=(TWO_COL, 4.55))
    nodes = {}
    with (DATA / "processed" / "nodes.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            nodes[r["node_id"]] = (float(r["lon"]), float(r["lat"]), r["kind"])

    def inside(x, y, pad=0.0):
        return XLIM[0] - pad <= x <= XLIM[1] + pad and YLIM[0] - pad <= y <= YLIM[1] + pad

    edges = []
    with (DATA / "processed" / "edges.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            (x1, y1, _), (x2, y2, _) = nodes[r["u"]], nodes[r["v"]]
            if inside(x1, y1, 0.3) or inside(x2, y2, 0.3):
                edges.append((x1, y1, x2, y2, float(r["km"]), int(r["minutes"])))
                ax.plot([x1, x2], [y1, y2], color="#3d3d3d", lw=1.0,
                        solid_capstyle="round", zorder=2)

    style = {
        "waypoint": dict(marker="o", s=13, facecolor="white", edgecolor="#3d3d3d", lw=0.7),
        "charger": dict(marker="o", s=34, facecolor="#1f1f1f", edgecolor="white", lw=0.6),
        "city": dict(marker="s", s=60, facecolor="black", edgecolor="white", lw=0.7),
    }
    count = {}
    for kind, st in style.items():
        pts = [(x, y) for x, y, k in nodes.values() if k == kind and inside(x, y)]
        count[kind] = len(pts)
        if pts:
            ax.scatter(*zip(*pts), zorder=5 if kind != "city" else 6, **st)

    # the city label and one labelled edge, as an example of a DRIVE action
    jx, jy = next((x, y) for x, y, k in nodes.values() if k == "city" and inside(x, y))
    ax.annotate("Jeddah", (jx, jy), xytext=(-8, -2), textcoords="offset points",
                ha="right", va="center", fontsize=9, fontweight="bold", zorder=7)
    cand = [e for e in edges if inside(e[0], e[1]) and inside(e[2], e[3]) and 6 <= e[4] <= 20]
    x1, y1, x2, y2, km, mins = max(cand, key=lambda e: (e[1] + e[3]))     # the northern one
    ax.plot([x1, x2], [y1, y2], color="#0072B2", lw=2.6, solid_capstyle="round", zorder=3)
    ax.annotate(f"edge = DRIVE\n{km:.1f} km, {mins} min", ((x1 + x2) / 2, (y1 + y2) / 2),
                xytext=(0.015, 0.90), textcoords="axes fraction", ha="left", va="center",
                fontsize=7.5, color="#0072B2", zorder=8,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#0072B2", lw=0.6),
                arrowprops=dict(arrowstyle="-|>", color="#0072B2", lw=0.8, shrinkA=0, shrinkB=2))

    # one charger place and some of its states (an example, not a computed plan)
    cx, cy = min(((x, y) for x, y, k in nodes.values() if k == "charger" and inside(x, y)),
                 key=lambda p: (p[0] - 39.16) ** 2 + (p[1] - 21.59) ** 2)
    ax.annotate("one place v, many states (example):\n"
                "(v, 45.0 %, 14:00)  arrive\n"
                "(v, 80.0 %, 14:30)  after CHARGE to 80 %\n"
                "(v, 80.0 %, 15:30)  after WAIT 60 min",
                (cx, cy), xytext=(0.47, 0.50), textcoords="axes fraction", ha="left", va="center",
                fontsize=7.5, zorder=9, family="sans-serif",
                bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#1f1f1f", lw=0.6),
                arrowprops=dict(arrowstyle="-|>", color="#1f1f1f", lw=0.8,
                                shrinkA=0, shrinkB=5))

    ax.text(0.015, 0.03,
            "state = (place, battery, time)\n"
            "a place is a node below; the same node\n"
            "is a new state at each battery and time",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=7.5, zorder=9,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#3d3d3d", lw=0.6))

    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    ax.set_aspect(1 / np.cos(np.radians(21.6)))
    ax.grid(False)
    xt = np.arange(39.1, 39.41, 0.1)
    yt = np.arange(21.4, 21.71, 0.1)
    ax.set_xticks(xt)
    ax.set_xticklabels([f"{x:.1f}°E" for x in xt])
    ax.set_yticks(yt)
    ax.set_yticklabels([f"{y:.1f}°N" for y in yt])
    for side in ("top", "right"):
        ax.spines[side].set_visible(True)

    handles = [
        Line2D([], [], color="#3d3d3d", lw=1.0, label="edge: road piece = DRIVE, both ways"),
        Line2D([], [], ls="", marker="o", ms=4, mfc="white", mec="#3d3d3d",
               label=f"node: road point, DRIVE only ({count['waypoint']})"),
        Line2D([], [], ls="", marker="o", ms=6, mfc="#1f1f1f", mec="white",
               label=f"node: DC charger, DRIVE / CHARGE / WAIT ({count['charger']})"),
        Line2D([], [], ls="", marker="s", ms=6.5, color="black",
               label="node: city (trip start or end; start: WAIT too)"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2,
              frameon=False, handlelength=2.2, columnspacing=1.5)
    print("wrote", save(fig, "fig_graph_jeddah").relative_to(ROOT))
    print(count, "nodes;", len(edges), "edges drawn")


if __name__ == "__main__":
    main()
