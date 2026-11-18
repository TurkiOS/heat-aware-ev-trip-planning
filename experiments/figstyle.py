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
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FIGURES = Path(__file__).resolve().parent.parent / "figures"

ONE_COL = 3.33        # inches: one column of the USENIX two-column report
TWO_COL = 7.0         # inches: full page width (figure*)

COLORS = {"P1": "#D55E00", "P2": "#0072B2", "P3": "#009E73"}   # vermillion, blue, green
MARKERS = {"P1": "s", "P2": "^", "P3": "o"}
LINES = {"P1": "--", "P2": ":", "P3": "-"}
LABELS = {"P1": "P1: assumes 25 °C", "P2": "P2: real heat, no waiting",
          "P3": "P3: real heat + waiting (ours)"}
GREY, LIGHT = "#6b6b6b", "#d4d4d4"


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
