"""
T16 sensitivity test: rerun the Fig. 2 experiment (which planners fail, for
each departure hour, summer and winter) with the heat effect at 50 %, 100 %
and 150 % of T07's numbers.

    .venv/bin/python experiments/sensitivity.py     # about 4.5 minutes

"Heat effect" is both ways heat enters the model (T07), scaled together:
  - the driving-energy penalty, phi(44 C) - 1 = 0.085 -> 0.0425 / 0.1275
    (the whole hot side of phi is scaled with it);
  - the charger derating depth, 1 - DERATE_MIN = 0.49 -> 0.25 / 0.74
    (power at 50 C: 51 % of full -> 75 % / 26 %).
The cold side of phi (cabin heating) is not heat and stays as it is.
Everything else is T11's setup (scenarios.py): both charger cases, 24
departure hours, P1 / P2 / P3, every plan replayed under the real (scaled)
model.

A departure hour FAILS for a planner if it has no plan, or its plan replays
below the 10 % reserve (unsafe) or strands the car. This is the failure
rate T15 plots in Fig. 2.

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
        for r in scenarios.run(0.1):
            rows.append({"heat_scale": scale, **r})
        print(f"  {time.time() - s:.0f} s")
    planner.set_heat_model(hot_penalty_44=BASE_PENALTY, derate_min=1.0 - BASE_DEPTH)
    return rows


def table(rows):
    """Failed departure hours (out of 24) per scale, case, day and planner."""
    out = {}
    for r in rows:
        k = (r["heat_scale"], r["case"], r["day"], r["planner"])
        out[k] = out.get(k, 0) + failed(r)
    waits = {}
    for r in rows:
        if r["planner"] == "P3" and r.get("waits"):
            k = (r["heat_scale"], r["case"], r["day"])
            waits[k] = waits.get(k, 0) + 1
    return out, waits


def plot(fails):
    import matplotlib.pyplot as plt
    from figstyle import COLORS, LABELS, LINES, MARKERS, TWO_COL, apply, save
    apply()
    fig, axes = plt.subplots(1, 4, figsize=(TWO_COL, 1.95), sharey=True)
    panels = [(c, d) for c in ("A", "B") for d in ("summer", "winter")]
    for ax, (case, day) in zip(axes, panels):
        for i, p in enumerate(PLANNERS):
            y = [fails.get((s, case, day, p), 0) for s in SCALES]
            x = [k + (i - 1) * 0.09 for k in range(len(SCALES))]   # shifted sideways, values exact
            ax.plot(x, y, color=COLORS[p], ls=LINES[p], marker=MARKERS[p], label=LABELS[p],
                    clip_on=False, zorder=3 + i)
        ax.set_title(f"Case {case}, {day}")
        ax.set_xticks(range(len(SCALES)))
        ax.set_xticklabels([f"{s:.0%}".replace("%", " %") for s in SCALES])
        ax.set_xlim(-0.35, len(SCALES) - 0.65)
        ax.axvline(1, color="#bbbbbb", lw=0.6, zorder=0)
    axes[0].set_ylabel("failed departures (of 24)")
    axes[0].set_ylim(0, 24)
    axes[0].set_yticks([0, 6, 12, 18, 24])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3,
               bbox_to_anchor=(0.5, 0.98))
    fig.supxlabel("heat effect on driving energy and charger power (100 % = our model)",
                  fontsize=8, y=-0.1)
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
    else:
        rows = run_all()
        with OUT.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["heat_scale"] + scenarios.COLS)
            w.writeheader()
            w.writerows(rows)
    fails, waits = table(rows)
    print(f"\nFailed departure hours out of 24 (no plan, unsafe or stranded); "
          f"P3 waits in brackets")
    print(f"{'case':<5}{'day':<8}{'heat':>6} | {'P1':>3} {'P2':>3} {'P3':>3} | P3 waits")
    for case in ("A", "B"):
        for day in ("summer", "winter"):
            for s in SCALES:
                f = [fails.get((s, case, day, p), 0) for p in PLANNERS]
                print(f"{case:<5}{day:<8}{s:>6.0%} | {f[0]:3d} {f[1]:3d} {f[2]:3d} | "
                      f"{waits.get((s, case, day), 0):3d}")
    print("wrote", plot(fails).relative_to(HERE.parent), f"({time.time() - t:.0f} s)")


if __name__ == "__main__":
    main()
