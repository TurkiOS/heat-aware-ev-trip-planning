"""
Fig. 1 (network map): everything the experiment runs on, on one map.

    .venv/bin/python experiments/fig_network.py

- background: ERA5 2 m temperature on the summer day (2025-07-23) at 15:00
  Saudi time, the hottest hour (T08);
- grey: the road graph, OSM motorway and trunk roads of all 12 trips (T09, T17);
- markers: all 98 DC chargers of data/chargers/chargers.csv (T10, T17):
  open, coming soon, and Tesla's six planned sites (case A only);
- squares: the 10 cities;
- black dashes: the long stretches without a DC charger that the trips must
  cross (every leg of 370 km or more on the trip's best stop-to-stop route,
  the route whose longest leg is shortest; the car's range from 100 % to the
  reserve is 397 km at the best temperature), with their road km. Stretches
  that share much of their road (Makkah -> Abha, Jeddah -> Jazan along the
  coast) are drawn once, labelled with the range of their lengths.

Writes figures/fig_network.pdf/.png.
"""
import csv
import heapq
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Polygon, Rectangle  # noqa: E402

from figstyle import TWO_COL, apply, save  # noqa: E402
from real_trip import TESLA_PLANNED, drop_tesla_planned  # noqa: E402
from roadgraph import load_graph, trips  # noqa: E402

DATA = ROOT / "data"
LONG = 370                     # km: drawn if at least this long (best-case range: 397 km)
LABEL_AT = {1055: (0, -10, "center")}   # label offsets where the default hits a line
NO_DATA = "#e3e3e3"           # Saudi Arabia outside the ERA5 box
HOUR = 15                      # summer temperature at 15:00 local time
XLIM, YLIM = (34.3, 51.2), (16.2, 30.4)


def dijkstra(g, s):
    d, prev, pq = {s: 0.0}, {}, [(0.0, s)]
    while pq:
        x, u = heapq.heappop(pq)
        if x > d[u]:
            continue
        for v, km, _ in g.edges.get(u, []):
            if x + km < d.get(v, float("inf")):
                d[v], prev[v] = x + km, u
                heapq.heappush(pq, (x + km, v))
    return d, prev


def stop_legs(g, info):
    """All legs of the trip's best stop-to-stop route (the one whose longest
    leg is shortest, as scenarios.longest_gap), as (km, a, b, road nodes)."""
    O, D = info["origin"], info["destination"]
    stops = [O, D] + sorted(g.chargers - {O, D})
    sp = {s: dijkstra(g, s) for s in stops if s != D}
    best, prev, pq = {O: 0.0}, {}, [(0.0, O)]
    while pq:
        m, u = heapq.heappop(pq)
        if m > best[u] or u == D:
            continue
        for v in stops:
            dv = sp[u][0].get(v)
            if v != u and dv is not None and max(m, dv) < best.get(v, float("inf")):
                best[v], prev[v] = max(m, dv), u
                heapq.heappush(pq, (best[v], v))
    if D not in best:
        return []
    path = [D]
    while path[-1] != O:
        path.append(prev[path[-1]])
    path.reverse()
    legs = []
    for a, b in zip(path, path[1:]):
        road, n = [b], b
        while n != a:
            n = sp[a][1][n]
            road.append(n)
        legs.append((sp[a][0][b], a, b, road[::-1]))
    return legs


def long_stretches():
    """Long legs over all trips, in both charger cases; one entry per stretch."""
    out = {}
    for trip in trips():
        for case in "AB":
            g, info = load_graph(trip)
            if not info["connected"]:
                g, info = load_graph(trip, corridor=False)
            if case == "B":
                drop_tesla_planned(g, info)
            for km, a, b, road in stop_legs(g, info):
                if km < LONG:
                    continue
                key = frozenset((a, b))
                pts = [info["coords"][n] for n in road]
                e = out.setdefault(key, dict(km=km, pts=pts, cases=set(), trips=set()))
                e["cases"].add(case)
                e["trips"].add(trip)
    return list(out.values())


def same_stretch(s, t):
    """Two stretches that run along much of the same road: a third of the
    shorter one's places lie within 5 km of the other (the two carriageways
    of a divided highway are separate OSM ways, so places are not shared)."""
    a, b = sorted((np.array(s["pts"]), np.array(t["pts"])), key=len)
    d = np.hypot(a[:, None, 0] - b[None, :, 0], (a[:, None, 1] - b[None, :, 1]) * 0.92)
    return (d.min(axis=1) < 0.045).mean() >= 1 / 3


def temperature_grid():
    lat, lon, val = [], [], []
    with (DATA / "temperature" / "era5_2025-07-23.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if r["date"] == "2025-07-23" and int(r["local_hour"]) == HOUR:
                lat.append(float(r["lat"]))
                lon.append(float(r["lon"]))
                val.append(float(r["t_c"]))
    la, lo = sorted(set(lat)), sorted(set(lon))
    grid = np.full((len(la), len(lo)), np.nan)
    ia, io = {v: i for i, v in enumerate(la)}, {v: i for i, v in enumerate(lo)}
    for a, o, v in zip(lat, lon, val):
        grid[ia[a], io[o]] = v
    return np.array(la), np.array(lo), grid


def main():
    apply()
    fig, ax = plt.subplots(figsize=(TWO_COL, 6.1))

    # temperature, then the border, then roads, gaps, chargers, cities
    la, lo, grid = temperature_grid()
    step = la[1] - la[0]
    im = ax.imshow(grid, origin="lower", cmap="YlOrRd", vmin=25, vmax=50, alpha=0.45,
                   extent=(lo[0] - step / 2, lo[-1] + step / 2, la[0] - step / 2,
                           la[-1] + step / 2), interpolation="bilinear", zorder=0)
    border = json.loads((DATA / "maps" / "saudi_arabia.geojson").read_text())
    for feat in border["features"]:
        geom = feat["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            x, y = zip(*poly[0])
            ax.plot(x, y, color="#4d4d4d", lw=0.7, zorder=1)
            # grey where the ERA5 download has no data, white under the data box
            ax.add_patch(Polygon(poly[0], closed=True, color=NO_DATA, lw=0, zorder=-2))
            box = Rectangle((lo[0] - step / 2, la[0] - step / 2), lo[-1] - lo[0] + step,
                            la[-1] - la[0] + step, color="white", lw=0, zorder=-1)
            ax.add_patch(box)
            box.set_clip_path(Polygon(poly[0], closed=True, transform=ax.transData))
            clip = Polygon(poly[0], closed=True, transform=ax.transData)
            im.set_clip_path(clip)          # temperature inside Saudi Arabia only

    coords = {}
    with (DATA / "processed" / "nodes.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            coords[r["node_id"]] = (float(r["lat"]), float(r["lon"]))
    with (DATA / "processed" / "edges.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            (a, b), (c, d) = coords[r["u"]], coords[r["v"]]
            ax.plot([b, d], [a, c], color="#3d3d3d", lw=0.8, solid_capstyle="round", zorder=2)

    stretches = sorted(long_stretches(), key=lambda s: -s["km"])
    drawn = []
    for s in stretches:
        twin = next((t for t in drawn if same_stretch(s, t)), None)
        if twin:
            twin["also"].append(s["km"])
            twin["cases"] |= s["cases"]
            continue
        s["also"] = []
        drawn.append(s)
        y, x = zip(*s["pts"])
        ax.plot(x, y, color="black", lw=2.4, ls=(0, (2.2, 1.4)), zorder=3)
        print(f"{s['km']:6.0f} km  cases {''.join(sorted(s['cases']))}  {sorted(s['trips'])}")
    label_stretches(ax, drawn)

    chargers = list(csv.DictReader((DATA / "chargers" / "chargers.csv").open(newline="")))
    kinds = {   # Tesla first: at Zalim an open charger sits on the same spot and stays visible
        "tesla": dict(marker="D", s=26, facecolor="#0072B2", edgecolor="white", lw=0.5),
        "coming soon": dict(marker="o", s=16, facecolor="white", edgecolor="#1f1f1f", lw=0.8),
        "open": dict(marker="o", s=14, facecolor="#1f1f1f", edgecolor="white", lw=0.5),
    }
    n = {}
    for kind, style in kinds.items():
        pick = [r for r in chargers
                if (r["id"] in TESLA_PLANNED if kind == "tesla"
                    else r["status"] == kind and r["id"] not in TESLA_PLANNED)]
        n[kind] = len(pick)
        ax.scatter([float(r["lon"]) for r in pick], [float(r["lat"]) for r in pick],
                   zorder=5, **style)

    cities = list(csv.DictReader((DATA / "cities.csv").open(newline="")))
    offset = {"Riyadh": (9, -2, "left"), "Jeddah": (-6, -6, "right"),
              "Makkah": (6, -9, "left"), "Madinah": (-6, 3, "right"),
              "Dammam": (-6, 7, "right"), "Buraydah": (6, 3, "left"),
              "Hail": (7, 7, "left"), "Tabuk": (0, 11, "center"),
              "Abha": (6, 2, "left"), "Jazan": (6, -3, "left")}
    for c in cities:
        x, y = float(c["lon"]), float(c["lat"])
        ax.scatter([x], [y], marker="s", s=30, color="black", zorder=6, edgecolor="white", lw=0.6)
        dx, dy, ha = offset[c["city"]]
        ax.annotate(c["city"], (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha,
                    va="center", fontsize=8, fontweight="bold", zorder=7)

    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    ax.set_aspect(1 / np.cos(np.radians(23)))
    ax.grid(False)
    ax.set_xticks(range(36, 51, 2))
    ax.set_xticklabels([f"{x}°E" for x in range(36, 51, 2)])
    ax.set_yticks(range(18, 31, 2))
    ax.set_yticklabels([f"{y}°N" for y in range(18, 31, 2)])
    for side in ("top", "right"):
        ax.spines[side].set_visible(True)

    handles = [
        Line2D([], [], color="#3d3d3d", lw=0.9, label="road graph (OSM motorway and trunk)"),
        Line2D([], [], color="black", lw=2.0, ls=(0, (2.2, 1.4)),
               label=f"{LONG} km or more without a DC charger"),
        Line2D([], [], ls="", marker="s", ms=5, color="black", label="city (trip start or end)"),
        Line2D([], [], ls="", marker="o", ms=4.5, mfc="#1f1f1f", mec="white",
               label=f"DC charger, open ({n['open']})"),
        Line2D([], [], ls="", marker="o", ms=4.5, mfc="white", mec="#1f1f1f",
               label=f"DC charger, coming soon ({n['coming soon']})"),
        Line2D([], [], ls="", marker="D", ms=4.5, mfc="#0072B2", mec="white",
               label=f"Tesla planned site, case A only ({n['tesla']})"),
        Patch(color=NO_DATA, label="outside the temperature data"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=3,
              frameon=False, handlelength=2.2, columnspacing=1.5)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.015)
    cb.set_label(f"air temperature, 23 July 2025, {HOUR}:00 (°C, ERA5)")
    cb.outline.set_visible(False)
    print("wrote", save(fig, "fig_network").relative_to(ROOT))
    print({k: v for k, v in n.items()}, "chargers;", len(cities), "cities")


def label_stretches(ax, drawn):
    for s in drawn:
        y, x = zip(*s["pts"])
        i = len(x) // 2
        case = " (case B)" if s["cases"] == {"B"} else ""
        kms = sorted(round(k) for k in [s["km"]] + s["also"])
        text = (f"{kms[0]:,}–{kms[-1]:,}" if len(kms) > 1 else f"{kms[0]:,}") + f" km{case}"
        dx, dy, ha = LABEL_AT.get(kms[-1], (7, 0, "left"))
        ax.annotate(text, (x[i], y[i]), xytext=(dx, dy),
                    textcoords="offset points", fontsize=6.5, ha=ha, va="center",
                    zorder=8, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none",
                                        alpha=0.85))


if __name__ == "__main__":
    main()
