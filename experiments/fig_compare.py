"""
Headline figure: how often each planner gives a safe plan, on every trip
where a plan can exist.

    .venv/bin/python experiments/fig_compare.py

One panel per planner (P1 assumes 25 C, as heat-blind planners do; P2 knows
the hourly heat but cannot wait, as time-dependent planners do; P3 is ours).
One bar per possible trip, plus all six together. Each bar is that trip's 96
departures (24 hours x 2 ERA5 days x 2 charger cases), split into
  safe      the plan, replayed under the real temperatures, keeps the 10 % reserve
  unsafe    it goes below the reserve (no plan ever strands the car)
  no plan   the planner finds none.
The six impossible trips (no planner has a plan, T17) are left out.

Reads experiments/results/scenarios_0.1.csv; writes figures/fig_compare.pdf/.png.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from figstyle import OUTCOME, TWO_COL, apply, load_scenarios, save  # noqa: E402

PLANNERS = ["P1", "P2", "P3"]
TITLE = {"P1": "P1: ignores the heat", "P2": "P2: heat, but no waiting",
         "P3": "P3: heat + waiting (ours)"}
# easiest first (by P2's safe share), all six on top
TRIPS = [("riyadh-madinah", "Riyadh → Madinah"), ("makkah-buraydah", "Makkah → Buraydah"),
         ("riyadh-jeddah", "Riyadh → Jeddah"), ("dammam-buraydah", "Dammam → Buraydah"),
         ("madinah-dammam", "Madinah → Dammam"), ("jeddah-dammam", "Jeddah → Dammam")]
KINDS = ["safe", "unsafe", "no plan"]
# one colour per outcome, the same in every panel
COLOR = {"safe": "#009E73", "unsafe": OUTCOME["unsafe"], "no plan": OUTCOME["no plan"]}


def shares(runs, trips, planner):
    rows = [r for k, r in runs.items() if k[0] in trips and k[4] == planner]
    return {kind: sum(r["outcome"] == kind for r in rows) for kind in KINDS}, len(rows)


def main():
    runs = load_scenarios(trip=None)
    apply()
    labels = ["All 6 trips"] + [name for _, name in TRIPS]
    groups = [[t for t, _ in TRIPS]] + [[t] for t, _ in TRIPS]
    ys = [0] + [k + 1.45 for k in range(len(TRIPS))]          # gap under "All 6 trips"
    fig, axes = plt.subplots(1, 3, figsize=(TWO_COL, 2.55), sharey=True)
    for ax, p in zip(axes, PLANNERS):
        for y, trips in zip(ys, groups):
            c, n = shares(runs, trips, p)
            left = 0.0
            for kind in KINDS:
                w = 100 * c[kind] / n
                color = COLOR[kind]
                ax.barh(y, w, left=left, height=0.72 if y else 0.86, color=color, lw=0)
                left += w
            pct = 100 * c["safe"] / n
            txt = f"{pct:.1f} %" if 99 < pct < 100 else f"{pct:.0f} %"
            bold = dict(fontweight="bold") if y == 0 else {}
            if pct >= 22:                                      # inside the safe part
                ax.text(pct - 2, y, txt, ha="right", va="center", fontsize=7, color="white",
                        **bold)
            else:                                              # too short: just right of it
                ax.text(pct + 2, y, txt, ha="left", va="center", fontsize=7,
                        color="white" if c["safe"] < n else "black", **bold)
        total, n = shares(runs, groups[0], p)
        ax.set_title(TITLE[p], fontweight="bold", fontsize=8)
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xticklabels(["0", "", "50", "", "100"])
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
    axes[1].set_xlabel("share of the departures, % (each trip: 24 hours × 2 days × 2 charger cases)")
    handles = [Patch(color=COLOR["safe"], label="safe plan"),
               Patch(color=COLOR["unsafe"], label="plan goes below the 10 % reserve"),
               Patch(color=COLOR["no plan"], label="no plan found")]
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.55, 0.985),
               handlelength=1.2, columnspacing=1.6)
    fig.subplots_adjust(wspace=0.12)
    print("wrote", save(fig, "fig_compare").relative_to(HERE.parent))


if __name__ == "__main__":
    main()
