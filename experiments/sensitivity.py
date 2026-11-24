"""
T16 sensitivity test: rerun the Fig. 2 experiment (which planners fail, for
each departure hour, summer and winter) with the heat effect at 50 %, 100 %
and 150 % of T07's numbers.

    .venv/bin/python experiments/sensitivity.py              # every trip, about 3 x scenarios.py
    .venv/bin/python experiments/sensitivity.py --plot-only  # redraw from sensitivity.csv

"Heat effect" is both ways heat enters the model (T07), scaled together:
  - the driving-energy penalty, phi(44 C) - 1 = 0.085 -> 0.0425 / 0.1275
    (the whole hot side of phi is scaled with it);
  - the charger derating depth, 1 - DERATE_MIN = 0.49 -> 0.25 / 0.74
    (power at 50 C: 51 % of full -> 75 % / 26 %).
The cold side of phi (cabin heating) is not heat and stays as it is.
Everything else is T11's setup (scenarios.py): every trip of data/trips.csv
(T17), both charger cases, 24 departure hours, P1 / P2 / P3, every plan
replayed under the real (scaled) model.

A departure hour FAILS for a planner if it has no plan, or its plan replays
below the 10 % reserve (unsafe) or strands the car. This is the failure
rate T15 plots in Fig. 2. The figure counts only the trips that are possible
at all: a trip with a charger gap longer than the car's range fails for every
planner at every heat setting, so it would only add a constant.

Writes experiments/results/sensitivity.csv and figures/fig_sensitivity.pdf.
"""
import csv
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import planner  # noqa: E402
import scenarios  # noqa: E402

SCALES = [0.5, 1.0, 1.5]
BASE_PENALTY = planner.HOT_PENALTY_44
BASE_DEPTH = 1.0 - planner.DERATE_MIN
OUT = HERE / "results" / "sensitivity.csv"
PLANNERS = ("P1", "P2", "P3")


def failed(row):
    return row["verdict"] != "safe"


def run_all():
    rows = []
    for scale in SCALES:
        planner.set_heat_model(hot_penalty_44=BASE_PENALTY * scale,
                               derate_min=1.0 - BASE_DEPTH * scale)
        assert planner.PHI_MIN == 1.0          # h2 stays a lower bound
        s = time.time()
        print(f"heat effect {scale:.0%}: phi(44 C) = {planner.phi(44):.3f}, "
              f"charger power at 50 C = {planner.charger_derate(50):.2f} of full")
        for r in scenarios.run(0.1, jobs=2):
            rows.append({"heat_scale": scale, **r})
        print(f"  {time.time() - s:.0f} s")
    planner.set_heat_model(hot_penalty_44=BASE_PENALTY, derate_min=1.0 - BASE_DEPTH)
    return rows


def possible_trips(rows):
    """Trips where some planner has a plan (at some scale and hour)."""
    return list(dict.fromkeys(r["trip"] for r in rows if r.get("planned_h") not in (None, "")))


def table(rows, trips):
    """Failed departure hours per scale, case, day and planner, summed over
    `trips` (out of 24 x len(trips)); and P3's departures with a wait."""
    out, waits = {}, {}
    for r in rows:
        if r["trip"] not in trips:
            continue
        k = (r["heat_scale"], r["case"], r["day"], r["planner"])
        out[k] = out.get(k, 0) + failed(r)
        if r["planner"] == "P3" and r.get("waits"):
            k = (r["heat_scale"], r["case"], r["day"])
            waits[k] = waits.get(k, 0) + 1
    return out, waits


def plot(fails, n_trips):
    import matplotlib.pyplot as plt
    from figstyle import COLORS, LABELS, LINES, MARKERS, TWO_COL, apply, save
    apply()
    fig, axes = plt.subplots(1, 4, figsize=(TWO_COL, 1.95), sharey=True)
    panels = [(c, d) for c in ("A", "B") for d in ("summer", "winter")]
    for ax, (case, day) in zip(axes, panels):
        for i, p in enumerate(PLANNERS):
            y = [100 * fails.get((s, case, day, p), 0) / (24 * n_trips) for s in SCALES]
            x = [k + (i - 1) * 0.09 for k in range(len(SCALES))]   # shifted sideways, values exact
            ax.plot(x, y, color=COLORS[p], ls=LINES[p], marker=MARKERS[p], label=LABELS[p],
                    clip_on=False, zorder=3 + i)
        ax.set_title(f"Case {case}, {day}")
        ax.set_xticks(range(len(SCALES)))
        ax.set_xticklabels([f"{s:.0%}".replace("%", " %") for s in SCALES])
        ax.set_xlim(-0.35, len(SCALES) - 0.65)
        ax.axvline(1, color="#bbbbbb", lw=0.6, zorder=0)
    # P3 is complete: where it has no plan, no safe plan exists (the summer Dammam trips at 150 %)
    for ax, (case, day) in zip(axes, panels):
        y3 = 100 * fails.get((SCALES[-1], case, day, "P3"), 0) / (24 * n_trips)
        if y3 > 5:
            ax.annotate("*", (len(SCALES) - 1 + 0.09, y3), xytext=(4, -9),
                        textcoords="offset points", fontsize=10, color=COLORS["P3"],
                        fontweight="bold", ha="left", va="center")
    axes[0].set_ylabel(f"failed departures (%)\n{n_trips} trips × 24 hours")
    axes[0].set_ylim(0, 100)
    axes[0].set_yticks([0, 25, 50, 75, 100])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3,
               bbox_to_anchor=(0.5, 0.98))
    fig.supxlabel("heat effect on driving energy and charger power (100 % = our model)\n"
                  "* no safe plan exists on the summer Dammam trips at 150 % "
                  "(P3 finds a plan whenever one exists)", fontsize=8, y=-0.17)
    fig.subplots_adjust(wspace=0.1)
    return save(fig, "fig_sensitivity")


def main():
    t = time.time()
    if "--plot-only" in sys.argv and OUT.exists():
        with OUT.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            r["heat_scale"] = float(r["heat_scale"])
            r["waits"] = int(r["waits"]) if r["waits"] else None
            r.setdefault("trip", "riyadh-jeddah")          # file from before T17
    else:
        rows = run_all()
        with OUT.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["heat_scale"] + scenarios.COLS)
            w.writeheader()
            w.writerows(rows)
    trips = possible_trips(rows)
    fails, waits = table(rows, trips)
    print(f"\nFailed departure hours out of {24 * len(trips)} ({len(trips)} possible trips "
          f"x 24; no plan, unsafe or stranded) and P3 departures with a wait")
    print(f"{'case':<5}{'day':<8}{'heat':>6} | {'P1':>4} {'P2':>4} {'P3':>4} | P3 waits")
    for case in ("A", "B"):
        for day in ("summer", "winter"):
            for s in SCALES:
                f = [fails.get((s, case, day, p), 0) for p in PLANNERS]
                print(f"{case:<5}{day:<8}{s:>6.0%} | {f[0]:4d} {f[1]:4d} {f[2]:4d} | "
                      f"{waits.get((s, case, day), 0):4d}")
    print("\nPer trip at 50 / 100 / 150 %: failed departures P1/P2/P3 (of 24)")
    for trip in trips:
        f1, _ = table(rows, [trip])
        for case in ("A", "B"):
            print(f"  {trip:<16} {case}  " + "   ".join(
                f"{day[:3]} " + "  ".join("/".join(str(f1.get((s, case, day, p), 0))
                                                   for p in PLANNERS) for s in SCALES)
                for day in ("summer", "winter")))
    print("wrote", plot(fails, len(trips)).relative_to(HERE.parent), f"({time.time() - t:.0f} s)")


if __name__ == "__main__":
    main()
