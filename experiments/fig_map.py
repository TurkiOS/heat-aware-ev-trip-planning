"""
T16 map figure: P3's summer Riyadh -> Jeddah plan, every charging stop and
wait labelled, for both charger cases (T11), leaving Riyadh at 14:00.

    .venv/bin/python experiments/fig_map.py [--hour 14] [--day summer]

Left: case A (all chargers), P3 does not wait. Right: case B (without
Tesla's planned sites, the 381 km gap), P3 waits at Al Quwayiyah for the
night. Grey: the T09 road graph; small dots: charger places.
Writes figures/fig_map.pdf and .png.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import math  # noqa: E402

import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import planner  # noqa: E402
from figstyle import COLORS, GREY, LIGHT, TWO_COL, apply, save  # noqa: E402
from planner import charge_time, drive_cost, edge_T, make_h2, node_T, search, up  # noqa: E402
from real_trip import B0, clock, drop_tesla_planned  # noqa: E402
from roadgraph import climate, load_graph  # noqa: E402

TOWNS = ["Tibrak", "Al Quwayiyah", "Halaban", "Al Humiyat", "Zalim", "As Sayl As Saghir",
         "Taif", "Route 15 east of Makkah", "Ash Shara'i", "Makkah", "Riyadh", "Jeddah"]
SHORT = {"Route 15 east of Makkah": "Makkah east"}


def place_name(rows):
    for town in TOWNS:
        if any(town in r["name"] for r in rows):
            return SHORT.get(town, town)
    return rows[0]["name"][:20]


def stops(g, info, plan, t0, clim):
    """Replay a plan; return the route (node list) and one entry per stop."""
    S = planner.BATTERY_STEPS
    node, b, t, km_done = info["origin"], B0 * S, t0, 0.0
    route, out = [node], []
    for kind, arg in plan:
        if kind == "drive":
            km, mins = next((k, m) for v, k, m in g.edges[node] if v == arg)
            b -= drive_cost(km, mins, t, edge_T(clim, node, arg))
            t += up(mins)
            km_done += km
            node = arg
            route.append(node)
            continue
        if not out or out[-1]["node"] != node or out[-1]["closed"]:
            out.append(dict(node=node, km=km_done, arrive=t, b_in=b / S, b_out=b / S,
                            wait=0, charge_min=0, closed=False))
        s = out[-1]
        if kind == "charge":
            dt = up(charge_time(b, arg * S, t, node_T(clim, node)))
            s["charge_min"] += dt
            t += dt
            b = arg * S
            s["b_out"] = arg
        else:
            if s["wait"] == 0:
                s["wait_from"] = t
            s["wait"] += arg
            t += arg
            s["wait_to"] = t
        s["leave"] = t
    for s in out:
        s["closed"] = True
    return route, out, t, b / S


def draw(ax, g, info, case, day, hour):
    clim = climate(info, day)
    O, D = info["origin"], info["destination"]
    h = make_h2(g, D)
    p = search(g, O, D, B0, hour * 60, clim, h)
    xy = info["coords"]
    lon = lambda n: xy[n][1]
    lat = lambda n: xy[n][0]
    for u, es in g.edges.items():                   # the road graph
        for v, _, _ in es:
            if u < v:
                ax.plot([lon(u), lon(v)], [lat(u), lat(v)], color="#bdbdbd", lw=0.6, zorder=1)
    ch = list(g.chargers)
    ax.scatter([lon(n) for n in ch], [lat(n) for n in ch], s=5, color=GREY, zorder=2,
               label="charger place")
    route, st, t_end, b_end = stops(g, info, p["plan"], hour * 60, clim)
    ax.plot([lon(n) for n in route], [lat(n) for n in route], color=COLORS["P3"], lw=2,
            zorder=3, label=f"P3 route, summer, leaving {clock(hour * 60)}")
    for i, s in enumerate(st, 1):
        n = s["node"]
        waited = s["wait"] > 0
        ax.scatter([lon(n)], [lat(n)], s=70, zorder=5, marker="o",
                   color=COLORS["P3"] if waited else "white", edgecolor="black", linewidth=0.7)
        ax.annotate(str(i), (lon(n), lat(n)), ha="center", va="center", fontsize=6,
                    fontweight="bold", color="white" if waited else "black", zorder=6)
        line = (f"{i}  {place_name(info['chargers_at'][n])} (km {s['km']:.0f}), {clock(s['arrive'])}: "
                f"charge {s['b_in']:.0f}→{s['b_out']:.0f} % in {s['charge_min']} min")
        if waited:
            line += f"; wait {s['wait'] / 60:.0f} h, leave {clock(s['wait_to'])}"
        s["text"] = line
    for n, name, off, va in [(O, "Riyadh", (0, 7), "bottom"), (D, "Jeddah", (0, -7), "top")]:
        ax.scatter([lon(n)], [lat(n)], s=30, marker="s", color="black", zorder=5)
        ax.annotate(name, (lon(n), lat(n)), xytext=off, textcoords="offset points",
                    ha="left" if name == "Jeddah" else "center", va=va, fontsize=7,
                    fontweight="bold", zorder=6,
                    path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
    # the longest leg without a charger stop, labelled where it is
    k = max(range(len(st) - 1), key=lambda i: st[i + 1]["km"] - st[i]["km"])
    a, b = st[k], st[k + 1]
    if b["km"] - a["km"] > 300:
        mid = route[(route.index(a["node"]) + route.index(b["node"])) // 2]
        ax.annotate(f"{b['km'] - a['km']:.0f} km\nwithout a charger", (lon(mid), lat(mid)),
                    xytext=(-4, 14), textcoords="offset points", ha="right", va="bottom",
                    fontsize=6.5, arrowprops=dict(arrowstyle="-", color="#555555", lw=0.6))
    # the itinerary, under the map
    rows = [f"Leave Riyadh {clock(hour * 60)} with {B0} %"] + [s["text"] for s in st] + \
           [f"Arrive Jeddah {clock(t_end)} with {b_end:.0f} %"]
    ax.text(0.0, -0.14, "\n".join(rows), transform=ax.transAxes, ha="left", va="top",
            fontsize=6.5, linespacing=1.35)
    waits = sum(s["wait"] for s in st)
    title = {"A": "Case A, all chargers", "B": "Case B, without Tesla's planned sites"}[case]
    ax.set_title(f"{title}: {hm(p['cost'])}, "
                 f"{'no waiting' if not waits else f'waits {waits / 60:.0f} h'}")
    ax.set_aspect(1 / math.cos(math.radians(23)))
    ax.set_xlim(38.5, 47.1)
    ax.set_ylim(20.9, 25.3)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}°E")
    ax.yaxis.set_major_formatter(lambda y, _: f"{y:.0f}°N")
    ax.grid(False)
    return p, st


def hm(minutes):
    h, m = divmod(round(minutes), 60)
    return f"{h} h" if not m else f"{h} h {m:02d} min"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hour", type=int, default=14)
    ap.add_argument("--day", default="summer")
    a = ap.parse_args()
    apply()
    fig, axes = plt.subplots(1, 2, figsize=(TWO_COL, 3.6), sharey=True)
    for ax, case in zip(axes, "AB"):
        g, info = load_graph()
        if case == "B":
            drop_tesla_planned(g, info)
        p, st = draw(ax, g, info, case, a.day, a.hour)
        print(f"case {case}: {p['cost'] / 60:.2f} h; " + "; ".join(
            s["text"] for s in st))
    from matplotlib.lines import Line2D
    handles, _ = axes[0].get_legend_handles_labels()
    handles += [Line2D([], [], marker="o", ls="", ms=6, mfc="white", mec="black", label="charging stop"),
                Line2D([], [], marker="o", ls="", ms=6, mfc=COLORS["P3"], mec="black",
                       label="charging stop with a wait")]
    axes[0].legend(handles=handles, loc="upper left", handlelength=1.5)
    fig.subplots_adjust(wspace=0.08, bottom=0.3)
    print("wrote", save(fig, "fig_map").relative_to(HERE.parent))


if __name__ == "__main__":
    main()
