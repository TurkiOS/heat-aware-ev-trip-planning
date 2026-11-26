"""
Trip time of every planner on all six possible trips, by departure hour
(summer day, case A: all chargers).

    .venv/bin/python experiments/fig_trip_time_all.py

Trip time = departure to arrival, from the replay under the real
temperatures (P1 often arrives later than it planned; P2 and P3 arrive
exactly when they planned). Same marks as Fig. 3:
  P1 open square   its plan goes below the 10 % reserve
  P2 cross on the axis   P2 finds no plan
P3 is shown at every hour (it has a safe plan at every one of them here).
All panels share one scale (0-35 h) so the trips can be compared.

Over all 6 trips, 2 days and 2 charger cases (575 departures where P3 has a
plan, printed by the script): wherever P2 has a plan P3 arrives at exactly
the same time; P1 arrives earlier than P3 only where its plan goes below the
reserve.

Reads experiments/results/scenarios_0.1.csv; writes figures/fig_trip_time_all.pdf/.png.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from figstyle import COLORS, LABELS, LINES, MARKERS, TWO_COL, apply, load_scenarios, save  # noqa: E402

CASE, DAY = "A", "summer"
TRIPS = [("riyadh-madinah", "Riyadh → Madinah"), ("makkah-buraydah", "Makkah → Buraydah"),
         ("riyadh-jeddah", "Riyadh → Jeddah"), ("dammam-buraydah", "Dammam → Buraydah"),
         ("madinah-dammam", "Madinah → Dammam"), ("jeddah-dammam", "Jeddah → Dammam")]
HOURS = list(range(24))


def panel(ax, runs, trip):
    r = {p: [runs[(trip, CASE, DAY, h, p)] for h in HOURS] for p in ("P1", "P2", "P3")}
    ax.plot(HOURS, [x["replayed_h"] for x in r["P3"]], color=COLORS["P3"], ls=LINES["P3"],
            lw=1.5, marker=MARKERS["P3"], ms=2.4, zorder=4)
    y2 = [x["replayed_h"] for x in r["P2"]]
    ax.plot(HOURS, [v if v is not None else float("nan") for v in y2], color=COLORS["P2"],
            ls=LINES["P2"], marker=MARKERS["P2"], ms=2.4, zorder=5)
    none = [h for h, v in zip(HOURS, y2) if v is None]
    ax.scatter(none, [0.9] * len(none), marker="x", s=9, color=COLORS["P2"], lw=0.8, zorder=5,
               clip_on=False)
    ax.plot(HOURS, [x["replayed_h"] for x in r["P1"]], color=COLORS["P1"], ls=LINES["P1"],
            lw=0.8, zorder=3)
    for h, x in zip(HOURS, r["P1"]):
        bad = x["outcome"] != "safe"
        ax.plot([h], [x["replayed_h"]], marker=MARKERS["P1"], ms=2.6, zorder=6,
                mfc="white" if bad else COLORS["P1"], mec=COLORS["P1"], mew=0.7)


def check(runs):
    """The two claims of the caption, over every departure where P3 has a plan."""
    keys = [k[:4] for k, r in runs.items() if k[4] == "P3" and r["outcome"] == "safe"]
    t = lambda k, p: runs[k + (p,)]["replayed_h"]
    p2 = [k for k in keys if t(k, "P2") is not None]
    assert all(abs(t(k, "P2") - t(k, "P3")) < 1e-9 for k in p2)
    faster = [k for k in keys if t(k, "P1") < t(k, "P3") - 1e-9]
    assert all(runs[k + ("P1",)]["outcome"] != "safe" for k in faster)
    late = [k for k in keys if t(k, "P1") > runs[k + ("P1",)]["planned_h"] + 1e-9]
    worst = max((t(k, "P1") - runs[k + ("P1",)]["planned_h"]) * 60 for k in keys)
    print(f"{len(keys)} departures where P3 has a plan: P2 = P3 on all {len(p2)} where P2 has "
          f"one; P1 earlier than P3 on {len(faster)}, all below the reserve; P1 later than "
          f"it planned on {len(late)} (up to {worst:.0f} min)")


def main():
    runs = load_scenarios(trip=None)
    check(runs)
    apply()
    fig, axes = plt.subplots(2, 3, figsize=(TWO_COL, 3.6), sharex=True, sharey=True)
    for ax, (trip, name) in zip(axes.flat, TRIPS):
        panel(ax, runs, trip)
        ax.set_title(name)
        ax.set_xlim(-0.6, 23.6)
        ax.set_xticks([0, 6, 12, 18])
        ax.set_xticklabels(["00:00", "06:00", "12:00", "18:00"])
    axes[0, 0].set_ylim(0, 35)
    axes[0, 0].set_yticks([0, 10, 20, 30])
    for ax in axes[:, 0]:
        ax.set_ylabel("trip time (h)")
    for ax in axes[1, :]:
        ax.set_xlabel("departure time")
    handles = [Line2D([], [], color=COLORS[p], ls=LINES[p], marker=MARKERS[p], ms=3.2,
                      label=LABELS[p]) for p in ("P1", "P2", "P3")]
    handles += [Line2D([], [], ls="", marker=MARKERS["P1"], ms=3.2, mfc="white",
                       mec=COLORS["P1"], label="P1 plan goes below the 10 % reserve"),
                Line2D([], [], ls="", marker="x", ms=3.4, color=COLORS["P2"],
                       label="P2 finds no plan")]
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.96),
               handlelength=2.2, columnspacing=1.2)
    fig.text(0.5, 1.075, "Summer day, all chargers (case A)", ha="center", fontsize=8.5,
             fontweight="bold")
    axes[0, 0].text(11.5, 22, "P2 and P3 arrive together;\nP1 within 30 min, often\n"
                    "below the reserve", fontsize=6.5, ha="center", va="center")
    axes[1, 1].text(12.5, 30, "P3 waits for the cool\nnight; P1 drives on,\n"
                    "below the reserve", fontsize=6.5, ha="center", va="center")
    fig.subplots_adjust(wspace=0.08, hspace=0.32, top=0.875)
    print("wrote", save(fig, "fig_trip_time_all").relative_to(HERE.parent))


if __name__ == "__main__":
    main()
