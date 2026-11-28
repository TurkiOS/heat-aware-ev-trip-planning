"""
T15 Fig. 3: what each planner's trip really takes, by departure hour (summer).

    .venv/bin/python experiments/fig_trip_time.py

Trip time = departure to arrival in Jeddah, from the replay under the real
temperatures (for P2 and P3 it equals the planned time; P1's plans take up
to 30 min longer than P1 promised, because it charges in heat it ignored).
Open P1 markers: the plan goes below the 10 % reserve. Crosses on the axis:
P2 finds no plan. P3 is shown for every hour because it never fails.
Case A has its own, zoomed y scale (all plans take 9.75-10.25 h); case B
runs from 0 to 26 h because P3 waits up to 16 h.

The plan asked for "extra time of P1 and P2 compared with P3". Whenever P2
has a plan it takes exactly as long as P3 (67 of 67 departures, T17 graph),
and P1 is faster than P3 only where its plan goes below the reserve (44
departures, among them all 29 case-B departures where P3 waits). So the extra time is zero wherever the
comparison is fair; the honest picture is the trip time itself, with the
failures marked.

Reads experiments/results/scenarios_0.1.csv; writes figures/fig_trip_time.pdf/.png.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from figstyle import COLORS, LABELS, LINES, MARKERS, TWO_COL, apply, load_scenarios, save  # noqa: E402

DAY = "summer"
CASE_TITLE = {"A": "Case A: all chargers", "B": "Case B: without Tesla's planned sites"}


def main():
    runs = load_scenarios()
    apply()
    fig, axes = plt.subplots(1, 2, figsize=(TWO_COL, 2.3))
    hours = list(range(24))
    for ax, case in zip(axes, "AB"):
        r = {p: [runs[(case, DAY, h, p)] for h in hours] for p in ("P1", "P2", "P3")}
        # P3: every hour
        ax.plot(hours, [x["replayed_h"] for x in r["P3"]], color=COLORS["P3"], ls=LINES["P3"],
                lw=1.6, marker=MARKERS["P3"], ms=3.2, zorder=4)
        # P2: only where it has a plan (gaps elsewhere), crosses for no plan
        y2 = [x["replayed_h"] for x in r["P2"]]
        ax.plot(hours, [v if v is not None else float("nan") for v in y2], color=COLORS["P2"],
                ls=LINES["P2"], marker=MARKERS["P2"], ms=3.0, zorder=5)
        none = [h for h, v in zip(hours, y2) if v is None]
        ax.scatter(none, [0.7] * len(none), marker="x", s=14, color=COLORS["P2"], lw=0.9,
                   zorder=5, clip_on=False)
        # P1: filled when safe, open when it goes below the reserve
        y1 = [x["replayed_h"] for x in r["P1"]]
        ax.plot(hours, y1, color=COLORS["P1"], ls=LINES["P1"], lw=0.9, zorder=3)
        for h, x in zip(hours, r["P1"]):
            bad = x["outcome"] != "safe"
            ax.plot([h], [x["replayed_h"]], marker=MARKERS["P1"], ms=3.4, zorder=6,
                    mfc="white" if bad else COLORS["P1"], mec=COLORS["P1"], mew=0.9)
        ax.set_title(f"Summer, {CASE_TITLE[case][0].lower()}{CASE_TITLE[case][1:]}"
                     + ("  (zoomed in)" if case == "A" else ""))
        ax.set_xlim(-0.6, 23.6)
        ax.set_xticks([0, 3, 6, 9, 12, 15, 18, 21])
        ax.set_xticklabels([f"{h:02d}:00" for h in (0, 3, 6, 9, 12, 15, 18, 21)])
        ax.set_xlabel("departure time from Riyadh")
    # case A on its own scale: all plans take 9.75-10.25 h, the differences are 15 min
    a = axes[0]
    a.set_ylim(9.35, 10.45)
    a.set_yticks([9.75, 10, 10.25])
    a.set_yticklabels(["9:45", "10:00", "10:15"])
    a.set_ylabel("trip time (h:mm)")
    a.text(11.5, 9.47, "P2 and P3 (same line) are always safe. P1 is 15 min faster only at\n"
           "05:00–08:00 and 17:00, where its plan goes below the reserve",
           fontsize=6.5, ha="center", va="center")
    b = axes[1]
    b.set_ylim(0, 26.5)
    b.set_yticks([0, 5, 10, 15, 20, 25])
    b.set_ylabel("trip time (h)")
    b.annotate("P3 waits at Al Quwayiyah\nuntil 22:15, then crosses\nthe 381 km gap at night",
               xy=(9, 21), xytext=(12.2, 22.2), fontsize=6.5, ha="left", va="center",
               arrowprops=dict(arrowstyle="-", color="#555555", lw=0.6))
    b.annotate("P2: no plan", xy=(12, 0.7), xytext=(12, 4.2), fontsize=6.5, ha="center",
               color=COLORS["P2"], arrowprops=dict(arrowstyle="-", color=COLORS["P2"], lw=0.6))
    handles = [Line2D([], [], color=COLORS[p], ls=LINES[p], marker=MARKERS[p], ms=3.4,
                      label=LABELS[p]) for p in ("P1", "P2", "P3")]
    handles += [Line2D([], [], ls="", marker=MARKERS["P1"], ms=3.4, mfc="white",
                       mec=COLORS["P1"], label="P1 plan goes below the 10 % reserve"),
                Line2D([], [], ls="", marker="x", ms=3.6, color=COLORS["P2"],
                       label="P2 finds no plan")]
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.56, 0.99),
               handlelength=2.2, columnspacing=1.2)
    fig.text(0.01, 1.17, "Riyadh → Jeddah", ha="left", fontsize=9, fontweight="bold")
    fig.subplots_adjust(wspace=0.2)
    print("wrote", save(fig, "fig_trip_time").relative_to(HERE.parent))
    for case in "AB":
        p1 = [runs[(case, DAY, h, "P1")] for h in hours]
        p3 = [runs[(case, DAY, h, "P3")]["replayed_h"] for h in hours]
        print(f"case {case}: P3 {min(p3):.2f}-{max(p3):.2f} h; P1 replayed "
              f"{min(x['replayed_h'] for x in p1):.2f}-{max(x['replayed_h'] for x in p1):.2f} h "
              f"(planned {p1[0]['planned_h']:.2f}); P1 slower than P3 at "
              f"{sum(x['replayed_h'] > y for x, y in zip(p1, p3))} hours")


if __name__ == "__main__":
    main()
