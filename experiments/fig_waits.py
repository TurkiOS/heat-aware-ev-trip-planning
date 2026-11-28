"""
T15 Fig. 4: how often P3's best plan includes a wait, and when it waits.

    .venv/bin/python experiments/fig_waits.py       # about 1 minute

Case B (without Tesla's planned sites, the 381 km Al Quwayiyah -> Zalim
leg), summer and winter. One bar per departure hour: grey while driving and
charging, green while P3 waits. Every wait is at Al Quwayiyah, just before
the long leg. Above each panel: the temperature on that leg (km-weighted
mean of its ERA5 cells, as the planner sees it over two days), so one can
see what P3 waits for: the cool night in summer, and in winter a crossing
in the warmer late morning (cabin heating, T07's cold side).
In case A (all chargers) P3 never waits, on either day (0 of 24); the
script prints that check, and the caption says it (a panel of empty bars
would add nothing).

Reruns P3 for the 48 case-B departures (the plans in scenarios_0.1.csv do
not keep the wait's clock time) and checks the trip times against that file.
Writes figures/fig_waits.pdf/.png.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

import planner  # noqa: E402
from fig_map import stops  # noqa: E402
from figstyle import COLORS, TWO_COL, apply, load_scenarios, save  # noqa: E402
from planner import edge_T, make_h2, search  # noqa: E402
from real_trip import B0, drop_tesla_planned  # noqa: E402
from roadgraph import climate, load_graph  # noqa: E402

TRAVEL = "#c9c9c9"


def gap_leg(g, info, clim, h):
    """Road pieces of the long leg: between the two stops around it on P3's 14:00 plan."""
    p = search(g, info["origin"], info["destination"], B0, 14 * 60, clim, h)
    route, st, _, _ = stops(g, info, p["plan"], 14 * 60, clim)
    a, b = route.index(st[0]["node"]), route.index(st[1]["node"])
    legs = list(zip(route[a:b], route[a + 1:b + 1]))
    km = {uv: next(k for v, k, _ in g.edges[uv[0]] if v == uv[1]) for uv in legs}
    return legs, km


def main():
    planner.set_battery_steps(10)
    runs = load_scenarios()
    g, info = load_graph()
    drop_tesla_planned(g, info)
    h = make_h2(g, info["destination"])
    apply()
    fig, axes = plt.subplots(2, 2, figsize=(TWO_COL, 3.5), sharex=True,
                             gridspec_kw=dict(height_ratios=[1, 3.4], hspace=0.08, wspace=0.12))
    for j, day in enumerate(("summer", "winter")):
        clim = climate(info, day)
        legs, km = gap_leg(g, info, clim, h)
        total = sum(km.values())
        ts = [m / 4 for m in range(0, 48 * 4 + 1)]                  # hours, 15-min steps
        temp = [sum(edge_T(clim, *uv)(t * 60) * km[uv] for uv in legs) / total for t in ts]
        top, ax = axes[0, j], axes[1, j]
        top.plot(ts, temp, color="#7a7a7a", lw=1.0)
        top.set_ylim(min(temp) - 2, max(temp) + 4)   # room for the labels
        top.set_ylabel("°C on the\n381 km leg" if j == 0 else "")
        top.tick_params(axis="x", length=0)
        n_wait, ends = 0, set()
        for hour in range(24):
            p = search(g, info["origin"], info["destination"], B0, hour * 60, clim, h)
            _, st, t_end, _ = stops(g, info, p["plan"], hour * 60, clim)
            want = runs[("B", day, hour, "P3")]["planned_h"]
            assert abs((t_end - hour * 60) / 60 - want) < 1e-9, (day, hour)
            ax.barh(hour, t_end / 60 - hour, left=hour, height=0.72, color=TRAVEL, lw=0)
            for s in st:
                if s["wait"]:
                    assert s["node"] == legs[0][0], (day, hour, "wait not before the long leg")
                    ax.barh(hour, s["wait"] / 60, left=s["wait_from"] / 60, height=0.72,
                            color=COLORS["P3"], lw=0)
                    ends.add(s["wait_to"])
                    n_wait += 1
        ax.set_ylim(23.6, -0.6)
        ax.set_yticks([0, 6, 12, 18, 23])
        ax.set_yticklabels([f"{x:02d}:00" for x in (0, 6, 12, 18, 23)] if j == 0 else [])
        if j == 0:
            ax.set_ylabel("departure from Riyadh")
        ax.set_xlim(0, 48)
        ax.set_xticks(range(0, 49, 6))
        ax.set_xticklabels([{24: "00:00\nnext day", 48: ""}.get(t, f"{t % 24:02d}:00")
                            for t in range(0, 49, 6)], fontsize=6.5)
        ax.set_xlabel("clock time")
        for a_ in (top, ax):
            a_.axvline(24, color="#9a9a9a", lw=0.6, zorder=0)
        ax.grid(axis="y", visible=False)
        ax.set_axisbelow(True)                    # grid behind the bars
        for e in sorted(ends):
            for a_ in (top, ax):
                a_.axvline(e / 60, color=COLORS["P3"], lw=0.7, ls=(0, (2, 2)), zorder=0)
        for k, e in enumerate(sorted(ends)):
            lab = f"{e // 60 % 24:02d}:{e % 60:02d}"
            top.text(e / 60 + 0.5, top.get_ylim()[1] - 0.5, ("waits end " if k == 0 else "") + lab,
                     fontsize=6.5, color=COLORS["P3"], ha="left", va="top")
        top.set_title(f"Case B, {day}: P3 waits on {n_wait} of 24 departures")
        print(f"case B {day}: P3 waits on {n_wait}/24; all waits at the stop before the long "
              f"leg; waits end at {sorted(clock_min(x) for x in ends)}; "
              f"leg temperature {min(temp):.1f}-{max(temp):.1f} C")
    fig.legend(handles=[Patch(color=TRAVEL, label="driving and charging"),
                        Patch(color=COLORS["P3"], label="waiting at Al Quwayiyah (km 147)")],
               loc="lower center", ncol=2, bbox_to_anchor=(0.56, 0.975))
    fig.text(0.0, 1.0, "Riyadh → Jeddah", fontsize=9, fontweight="bold", ha="left",
             va="center")
    print("wrote", save(fig, "fig_waits").relative_to(HERE.parent))
    a = sum(bool(runs[("A", d, hr, "P3")]["wait_min"]) for d in ("summer", "winter")
            for hr in range(24))
    print(f"case A: P3 waits on {a} of 48 departures")


def clock_min(m):
    d, m = divmod(int(m), 1440)
    return f"{m // 60:02d}:{m % 60:02d}" + (f" +{d}d" if d else "")


if __name__ == "__main__":
    main()
