"""
T15 Fig. 2 (the headline): the outcome of every planned trip, by departure hour.

    .venv/bin/python experiments/fig_outcomes.py

One cell per planner and departure hour (Riyadh -> Jeddah, leaving with
90 %), for both ERA5 days and both charger cases (T11). Every plan was
replayed under the real temperatures (T14 checked all 288 runs):
  safe          the plan arrives without going below the 10 % reserve
  below reserve the plan dips below the reserve (none of them strands)
  no plan       the planner finds no plan that keeps the reserve
P3 cells with a dot are plans that include a wait.
The number right of each row is how many of the 24 departures fail.

Reads experiments/results/scenarios_0.1.csv; writes figures/fig_outcomes.pdf/.png.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from figstyle import (COLORS, OUTCOME, OUTCOME_LABEL, SHORT, TWO_COL, apply,  # noqa: E402
                      load_scenarios, save)

PLANNERS = ["P1", "P2", "P3"]
KINDS = ["safe", "unsafe", "no plan"]
CASE_TITLE = {"A": "Case A: all chargers", "B": "Case B: without Tesla's planned sites"}


def grid(runs, case, day):
    return [[KINDS.index(runs[(case, day, h, p)]["outcome"]) for h in range(24)]
            for p in PLANNERS]


def main():
    runs = load_scenarios()
    apply()
    fig, axes = plt.subplots(2, 2, figsize=(TWO_COL, 2.45), sharex=True, sharey=True)
    cmap = ListedColormap([OUTCOME[k] for k in KINDS])
    for i, day in enumerate(("summer", "winter")):
        for j, case in enumerate("AB"):
            ax = axes[i, j]
            ax.imshow(grid(runs, case, day), cmap=cmap, vmin=-0.5, vmax=2.5, aspect="auto",
                      extent=(-0.5, 23.5, 2.5, -0.5), interpolation="nearest")
            for x in range(25):                       # white lines between the cells
                ax.axvline(x - 0.5, color="white", lw=0.8)
            for y in range(4):
                ax.axhline(y - 0.5, color="white", lw=2.0)
            ax.grid(False)
            for s in ax.spines.values():
                s.set_visible(False)
            ax.tick_params(length=0)
            waits = [h for h in range(24) if runs[(case, day, h, "P3")]["wait_min"]]
            ax.scatter(waits, [2] * len(waits), s=5, color="black", zorder=3, lw=0)
            for k, p in enumerate(PLANNERS):          # failures per row
                n = sum(runs[(case, day, h, p)]["outcome"] != "safe" for h in range(24))
                ax.text(23.9, k, f"{n:2d}", ha="left", va="center", fontsize=7,
                        fontweight="bold" if n else "normal",
                        color="black" if n else "#8a8a8a")
            if i == 0:
                ax.set_title(CASE_TITLE[case], pad=10)
                ax.text(24.6, -0.95, "failed", ha="center", va="bottom", fontsize=6,
                        color="#555555")
            if j == 0:
                ax.set_yticks(range(3))
                ax.set_yticklabels([SHORT[p] for p in PLANNERS])
                for lab, p in zip(ax.get_yticklabels(), PLANNERS):
                    lab.set_color(COLORS[p])
                    lab.set_fontweight("bold")
                ax.annotate(day, (0, 0.5), xycoords="axes fraction", xytext=(-80, 0),
                            textcoords="offset points", rotation=90, ha="center",
                            va="center", fontsize=8)
            ax.set_xticks([0, 6, 12, 18, 23])
            ax.set_xticklabels(["00", "06", "12", "18", "23"])
            if i == 1:
                ax.set_xlabel("departure hour from Riyadh")
            ax.set_xlim(-0.5, 23.5)
    handles = [Patch(color=OUTCOME[k], label=OUTCOME_LABEL[k]) for k in KINDS]
    handles.append(Line2D([], [], marker="o", ls="", ms=2.5, color="black",
                          label="P3 plan includes a wait"))
    fig.legend(handles=handles, loc="lower center", ncol=4, bbox_to_anchor=(0.56, 0.985),
               handlelength=1.1, columnspacing=1.4)
    fig.text(0.0, 1.035, "Riyadh → Jeddah", fontsize=9, fontweight="bold", ha="left",
             va="center")
    fig.subplots_adjust(wspace=0.16, hspace=0.32)
    print("wrote", save(fig, "fig_outcomes").relative_to(HERE.parent))
    for case in "AB":
        for day in ("summer", "winter"):
            f = {p: sum(runs[(case, day, h, p)]["outcome"] != "safe" for h in range(24))
                 for p in PLANNERS}
            print(f"case {case} {day}: failed departures of 24: {f}")


if __name__ == "__main__":
    main()
