"""
T17 figure and table: every trip of data/trips.csv, how many of the 24
departure hours fail for each planner, in both charger cases and on both
ERA5 days.

    .venv/bin/python experiments/fig_trips.py

A departure fails for a planner if it has no plan, or its plan replays below
the 10 % reserve (unsafe) or strands the car (as in Fig. 2 and the
sensitivity test). The 'wait' column counts P3's departures whose best plan
includes a wait. Trips that are impossible for every planner (a stretch
between DC chargers longer than the car's range, even at the best
temperature with full charges) are one grey row, labelled with that stretch.

Reads experiments/results/scenarios_0.1.csv and the T09 graph; writes
figures/fig_trips.pdf/.png and figures/table_trips.tex.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
import heapq  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from figstyle import COLORS, TWO_COL, apply, load_scenarios, save  # noqa: E402
from real_trip import drop_tesla_planned  # noqa: E402
from roadgraph import load_graph, trips  # noqa: E402
from scenarios import longest_gap, reachable_at_best  # noqa: E402

PLANNERS = ["P1", "P2", "P3"]
PANELS = [(c, d) for c in "AB" for d in ("summer", "winter")]
FAIL = LinearSegmentedColormap.from_list("fail", ["#f4f4f4", "#2b2b2b"])
WAIT = LinearSegmentedColormap.from_list("wait", ["#f4f4f4", COLORS["P3"]])
SHORT = {"PlugShare DC pin, ": "", "PlugShare DC pins (2-3), ": "", "EVIQ ": ""}


def road_km(g, O, D):
    d, pq = {O: 0.0}, [(0.0, O)]
    while pq:
        x, u = heapq.heappop(pq)
        if u == D:
            return x
        if x > d[u]:
            continue
        for v, km, _ in g.edges.get(u, []):
            if x + km < d.get(v, float("inf")):
                d[v] = x + km
                heapq.heappush(pq, (x + km, v))
    return float("inf")


def place(info, n):
    if n in info["cities"]:
        return n
    name = info["chargers_at"][n][0]["name"]
    for a, b in SHORT.items():
        name = name.replace(a, b)
    return name.split(",")[0].split(" (")[0][:24]


def trip_facts():
    """Per trip: label, road km, possible (per case), longest gap (case B, the harder one)."""
    out = {}
    for trip in trips():
        g, info = load_graph(trip)
        km = road_km(g, info["origin"], info["destination"])
        ok_a = reachable_at_best(g, info["origin"], info["destination"])
        drop_tesla_planned(g, info)
        ok_b = reachable_at_best(g, info["origin"], info["destination"])
        if not info["connected"]:          # no motorway/trunk road through the corridor:
            g, info = load_graph(trip, corridor=False)     # distance and gap on the
            km = road_km(g, info["origin"], info["destination"])   # whole network
            drop_tesla_planned(g, info)
        gap, a, b = longest_gap(g, info)
        out[trip] = dict(label=f"{info['origin']} → {info['destination']}", km=km,
                         possible={"A": ok_a, "B": ok_b}, gap=gap,
                         gap_from=place(info, a), gap_to=place(info, b))
    return out


def counts(runs, trip, case, day):
    f = {p: sum(runs[(trip, case, day, h, p)]["outcome"] != "safe" for h in range(24))
         for p in PLANNERS}
    f["wait"] = sum(bool(runs[(trip, case, day, h, "P3")]["wait_min"]) for h in range(24))
    return f


def main():
    runs = load_scenarios(trip=None)
    facts = trip_facts()
    order = sorted(facts, key=lambda t: (not any(facts[t]["possible"].values()), facts[t]["km"]))
    apply()
    fig, ax = plt.subplots(figsize=(TWO_COL, 0.25 * len(order) + 0.65))
    step = 4.5                                   # x distance between the panels
    x_of = lambda k, j: step * k + j
    right = x_of(len(PANELS) - 1, 3) + 0.46
    gap = 0.4                                    # space above the impossible trips
    ys = [i + (gap if not any(facts[t]['possible'].values()) else 0)
          for i, t in enumerate(order)]
    for y, trip in zip(ys, order):
        fa = facts[trip]
        if not any(fa["possible"].values()):
            ax.add_patch(plt.Rectangle((-0.46, y - 0.42), right + 0.46, 0.84,
                                       color="#e4e4e4", lw=0))
            ax.text((right - 0.46) / 2, y, f"no plan for any planner: {fa['gap']:,.0f} km without "
                    f"a DC charger ({fa['gap_from']} → {fa['gap_to']})", ha="center",
                    va="center", fontsize=6.5, color="#333333")
            continue
        for k, (case, day) in enumerate(PANELS):
            f = counts(runs, trip, case, day)
            for j, col in enumerate(PLANNERS + ["wait"]):
                v = f[col]
                cmap = WAIT if col == "wait" else FAIL
                x = x_of(k, j)
                ax.add_patch(plt.Rectangle((x - 0.46, y - 0.42), 0.92, 0.84,
                                           color=cmap(v / 24), lw=0))
                ax.text(x, y, str(v), ha="center", va="center", fontsize=6.5,
                        color="white" if v >= 12 else ("#333333" if v else "#9a9a9a"))
    for k, (case, day) in enumerate(PANELS):     # column labels, then panel titles
        for j, name in enumerate(PLANNERS + ["wait"]):
            ax.text(x_of(k, j), -0.72, name, ha="center", va="bottom", fontsize=6.5,
                    fontweight="bold", color=COLORS.get(name, COLORS["P3"]))
        ax.text(x_of(k, 1.5), -1.3, f"Case {case}, {day}", ha="center", va="bottom", fontsize=8)
    n = len(order)
    ax.text((right - 0.46) / 2, ys[-1] + 0.7, "number of the 24 departure hours that fail (no plan, "
            "or the plan goes below the 10 % reserve);\nwait: P3 departures whose plan includes "
            "a wait.  Case B: without Tesla's planned sites.", ha="center", va="top",
            fontsize=6.5, color="#555555")
    ax.set_xlim(-0.5, right + 0.04)
    ax.set_ylim(ys[-1] + 1.5, -1.9)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{facts[t]['label']}  {facts[t]['km']:,.0f} km" for t in order])
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    print("wrote", save(fig, "fig_trips").relative_to(ROOT))
    table(runs, facts, order)


def table(runs, facts, order):
    """LaTeX table: per trip, failed departures (summer / winter) per planner and case."""
    lines = [r"\begin{tabular}{lr" + "ccc" * 2 + "}", r"\toprule",
             r" & & \multicolumn{3}{c}{Case A: all chargers} & "
             r"\multicolumn{3}{c}{Case B: without Tesla planned} \\",
             r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}",
             r"Trip & km & P1 & P2 & P3 & P1 & P2 & P3 \\", r"\midrule"]
    print(f"\n{'trip':<22} {'km':>5} | failed departures summer/winter (P3 waits)")
    for trip in order:
        fa = facts[trip]
        name = fa["label"].replace("→", "--")
        if not any(fa["possible"].values()):
            lines.append(f"{name} & {fa['km']:,.0f} & \\multicolumn{{6}}{{c}}{{no plan: "
                         f"{fa['gap']:.0f} km without a DC charger}} \\\\".replace(",", "{,}", 1))
            print(f"{fa['label']:<22} {fa['km']:5.0f} | impossible: {fa['gap']:.0f} km gap "
                  f"{fa['gap_from']} -> {fa['gap_to']}")
            continue
        cells, txt = [], []
        for case in "AB":
            s, w = counts(runs, trip, case, "summer"), counts(runs, trip, case, "winter")
            cells += [f"{s[p]}/{w[p]}" for p in PLANNERS]
            txt.append(f"{case}: " + " ".join(f"{p} {s[p]:2d}/{w[p]:2d}" for p in PLANNERS)
                       + f" (waits {s['wait']}/{w['wait']})")
        lines.append(f"{name} & {fa['km']:,.0f} & ".replace(",", "{,}") + " & ".join(cells) + r" \\")
        print(f"{fa['label']:<22} {fa['km']:5.0f} | " + "   ".join(txt))
    lines += [r"\bottomrule", r"\end{tabular}"]
    tex = ROOT / "figures" / "table_trips.tex"
    tex.write_text("% generated by experiments/fig_trips.py; failed departures of 24 "
                   "(summer/winter)\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", tex.relative_to(ROOT))


if __name__ == "__main__":
    main()
