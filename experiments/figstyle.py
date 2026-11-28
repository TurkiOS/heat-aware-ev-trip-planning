"""
One look for every figure in the report (T15's Figs. 2-4 and T16's).

    from figstyle import COLORS, MARKERS, LINES, apply, save, ONE_COL, TWO_COL
    apply()
    fig, ax = plt.subplots(figsize=(ONE_COL, 2.2))
    ...
    save(fig, "fig_name")        # figures/fig_name.pdf and .png

Planner colours are the Okabe-Ito colour-blind-safe palette, and every
planner also has its own marker and line style, so the figures still read
in black and white.
"""
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FIGURES = Path(__file__).resolve().parent.parent / "figures"

ONE_COL = 3.33        # inches: one column of the USENIX two-column report
TWO_COL = 7.0         # inches: full page width (figure*)

COLORS = {"P1": "#D55E00", "P2": "#0072B2", "P3": "#009E73",   # vermillion, blue, green
          "B1": "#8c8c8c", "B2": "#555555"}                 # realistic-driver baselines: greys
MARKERS = {"P1": "s", "P2": "^", "P3": "o", "B1": "D", "B2": "v"}
LINES = {"P1": "--", "P2": ":", "P3": "-", "B1": "-.", "B2": (0, (5, 1.5, 1, 1.5, 1, 1.5))}
LABELS = {"P1": "P1: assumes 25 °C", "P2": "P2: real heat, no waiting",
          "P3": "P3: real heat + waiting (ours)",
          "B1": "B1: assumes 25 °C, always fills to 100 %",
          "B2": "B2: B1 + leaves at 20:00 in summer"}
SHORT = {"P1": "P1  heat-blind", "P2": "P2  no waiting", "P3": "P3  ours"}
GREY, LIGHT = "#6b6b6b", "#d4d4d4"

# outcome of one departure (Fig. 2): light = fine, darker = worse; still
# ordered light -> dark in grey print
OUTCOME = {"safe": "#e4e4e4", "unsafe": "#CC79A7", "no plan": "#2b2b2b"}
OUTCOME_LABEL = {"safe": "safe", "unsafe": "goes below the 10 % reserve",
                 "no plan": "no plan found"}
RESULTS = Path(__file__).resolve().parent / "results"


# FIG_MONO=1: black and greys only, written to figures/mono/ (T18's first,
# black-and-white slides). Planners stay apart by marker and line style.
MONO = os.environ.get("FIG_MONO") == "1"
if MONO:
    FIGURES = FIGURES / "mono"
    COLORS = {"P1": "#6e6e6e", "P2": "#3c3c3c", "P3": "#000000", "B1": "#8c8c8c", "B2": "#555555"}
    GREY, LIGHT = "#8c8c8c", "#d9d9d9"
    OUTCOME = {"safe": "#ededed", "unsafe": "#8f8f8f", "no plan": "#1a1a1a"}

def outcome(verdict):
    """Map a scenarios.csv verdict to safe / unsafe / no plan (stranded counts as unsafe)."""
    if verdict == "safe":
        return "safe"
    if verdict == "no plan":
        return "no plan"
    return "unsafe"


def load_scenarios(name="scenarios_0.1.csv", trip="riyadh-jeddah"):
    """One trip's runs as {(case, day, hour, planner): row}, numbers converted.
    trip=None: every trip, keyed {(trip, case, day, hour, planner): row}."""
    import csv
    out = {}
    with (RESULTS / name).open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r.setdefault("trip", "riyadh-jeddah")        # files from before T17
            if trip is not None and r["trip"] != trip:
                continue
            for k in ("planned_h", "replayed_h", "lowest_pct", "wait_min"):
                r[k] = float(r[k]) if r[k] else None
            r["outcome"] = outcome(r["verdict"])
            key = (r["case"], r["day"], int(r["depart_hour"]), r["planner"])
            out[key if trip is not None else (r["trip"],) + key] = r
    return out


def hour_axis(ax, lo=0, hi=24, step=6, which="x"):
    """Clock labels (00:00, 06:00, ... 00:00 +1d) on an hours axis."""
    ticks = list(range(lo, hi + 1, step))
    lab = [f"{t % 24:02d}:00" + (" +1d" if t >= 24 else "") for t in ticks]
    if which == "x":
        ax.set_xticks(ticks)
        ax.set_xticklabels(lab)
    else:
        ax.set_yticks(ticks)
        ax.set_yticklabels(lab)


def apply():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
        "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.5,
        "lines.linewidth": 1.2, "lines.markersize": 3.5,
        "legend.frameon": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42,
    })


def save(fig, name):
    FIGURES.mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIGURES / f"{name}.{ext}", dpi=300)
    plt.close(fig)
    return FIGURES / f"{name}.pdf"
