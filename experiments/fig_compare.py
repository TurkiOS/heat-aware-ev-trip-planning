"""
Headline figure: how often each planner gives a safe plan, on every trip
where a plan can exist.

    .venv/bin/python experiments/fig_compare.py

One panel per planner, from least to most knowledge: P1 assumes 25 C, as
heat-blind planners do; B1 and B2 are realistic drivers with such a planner
(B1 always fills to 100 %, B2 also leaves at 20:00 in summer; baselines.py);
P2 knows the hourly heat but cannot wait, as time-dependent planners do; P3
is ours.
One bar per possible trip, plus all six together, out of that trip's 96
departures (24 hours x 2 ERA5 days x 2 charger cases). The filled part, in
the planner's colour, is the share of departures with a safe plan (replayed
under the real temperatures, it keeps the 10 % reserve). The empty part is
the rest; a grey line under each title says what it is for that planner:
P1's other plans go below the reserve (none strands the car), P2 finds no
plan, and P3 has no plan on a single departure, where no safe plan exists.
The six impossible trips (no planner has a plan, T17) are left out.

Reads experiments/results/scenarios_0.1.csv; writes figures/fig_compare.pdf/.png.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402

from figstyle import COLORS, TWO_COL, apply, load_scenarios, save  # noqa: E402

PLANNERS = ["P1", "B1", "B2", "P2", "P3"]      # from least to most knowledge
TITLE = {"P1": "P1\nignores the heat", "B1": "B1\nP1, but fills to 100 %",
         "B2": "B2\nB1 + leaves at night", "P2": "P2\nheat, no waiting",
         "P3": "P3 (ours)\nheat + waiting"}
# easiest first (by P2's safe share), all six on top
TRIPS = [("riyadh-madinah", "Riyadh → Madinah"), ("makkah-buraydah", "Makkah → Buraydah"),
         ("riyadh-jeddah", "Riyadh → Jeddah"), ("dammam-buraydah", "Dammam → Buraydah"),
         ("madinah-dammam", "Madinah → Dammam"), ("jeddah-dammam", "Jeddah → Dammam")]
KINDS = ["safe", "unsafe", "no plan"]
TRACK = "#eeeeee"            # the empty part of a bar
REST = {"P1": "rest: below the reserve", "B1": "rest: below the reserve",
        "B2": "rest: below the reserve", "P2": "rest: no plan found",
        "P3": "rest: no plan (1 departure)"}


def shares(runs, trips, planner):
    rows = [r for k, r in runs.items() if k[0] in trips and k[4] == planner]
    return {kind: sum(r["outcome"] == kind for r in rows) for kind in KINDS}, len(rows)


def main():
    runs = load_scenarios(trip=None)
    runs.update(load_scenarios("baselines_0.1.csv", trip=None))   # B1, B2 (baselines.py)
    apply()
    labels = ["All 6 trips"] + [name for _, name in TRIPS]
    groups = [[t for t, _ in TRIPS]] + [[t] for t, _ in TRIPS]
    ys = [0] + [k + 1.45 for k in range(len(TRIPS))]          # gap under "All 6 trips"
    fig, axes = plt.subplots(1, 5, figsize=(TWO_COL, 2.75), sharey=True)
    for ax, p in zip(axes, PLANNERS):
        for y, trips in zip(ys, groups):
            c, n = shares(runs, trips, p)
            h = 0.72 if y else 0.86
            pct = 100 * c["safe"] / n
            ax.barh(y, 100, height=h, color=TRACK, lw=0)
            ax.barh(y, pct, height=h, color=COLORS[p], lw=0)
            txt = f"{pct:.1f} %" if 99 < pct < 100 else f"{pct:.0f} %"
            bold = dict(fontweight="bold") if y == 0 else {}
            if pct >= 30:                                      # inside the safe part
                ax.text(pct - 3, y, txt, ha="right", va="center", fontsize=6.5, color="white",
                        **bold)
            else:                                              # too short: just right of it
                ax.text(pct + 3, y, txt, ha="left", va="center", fontsize=6.5, color="#333333",
                        **bold)
        total, n = shares(runs, groups[0], p)
        ax.set_title(TITLE[p], color=COLORS[p], fontweight="bold", fontsize=7.5, pad=12)
        ax.text(50, -0.75, REST[p], ha="center", va="bottom", fontsize=6, color="#6b6b6b")
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.set_xticklabels(["0" if p == PLANNERS[0] else "", "50", "100"])   # no "100 0" clash
        ax.grid(axis="y", visible=False)
        ax.set_axisbelow(True)                                 # grid behind the bars
        ax.tick_params(axis="y", length=0)
        ax.axhline(0.725, color="#9a9a9a", lw=0.5, xmin=0, xmax=1)
        for side in ("left",):
            ax.spines[side].set_visible(False)
        print(f"{p}: safe {total['safe']}/{n}, below reserve {total['unsafe']}, "
              f"no plan {total['no plan']}")
    axes[0].set_yticks(ys)
    axes[0].set_yticklabels(labels)
    axes[0].get_yticklabels()[0].set_fontweight("bold")
    axes[0].set_ylim(ys[-1] + 0.6, -0.6)
    axes[2].set_xlabel("departures with a safe plan, % (each trip: 24 hours × 2 days × 2 charger cases)")
    fig.subplots_adjust(wspace=0.14)
    print("wrote", save(fig, "fig_compare").relative_to(HERE.parent))


if __name__ == "__main__":
    main()
