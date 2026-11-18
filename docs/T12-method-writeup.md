# T12 — Method write-up

**Status:** written; waiting for Mohammed's review
**Last updated:** 2026-11-18

## What it is

A clear write-up of our one contribution. It becomes the core of the Method section and slide 9.

**Done when:** Mohammed has reviewed it and we both agree it is clear.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | The state (place, battery, time) and the three actions: drive, charge, wait | Done: §3.1 and Figure 1 |
| 2 | How heat enters: driving energy uses φ(T) at the hours driven; charging uses p(b, T) at the hours charged | Done: §3.2, with T07's sourced numbers |
| 3 | Why waiting must be an action, with the long-gap example | Done: §3.3, using the real 385 km gap (see below) |
| 4 | A* with h₂ in plain words, the step sizes, and the safe shortcut | Done: §3.4 |
| 5 | About one page with one diagram | Done: about one page of the two-column report, one TikZ figure |
| 6 | Mohammed reviews it; we agree it is clear | To do |

## What was done

- **2026-11-18 (after T11):** the model now tracks the battery in 0.1 % steps. §3.1, §3.2 (one added sentence on why), §3.3 (battery numbers) and §3.4 (step sizes, state counts) are updated to match.

- Section 3 (Method) is in [`report/main.tex`](../report/main.tex), after Related Work; `report/main.pdf` is rebuilt (pages 2–3).
- Figure 1 (TikZ, in the `.tex`) shows the state `(v, b, t)`, its three actions and where heat enters each one. It can be reused for slide 9.
- Notation follows the problem statement in the Introduction (τ, e(u, v, θ), p(b, θ), T(v, t), B, C). The only new symbol is the reserve r = 10 %.
- Two references added to `report/main.bib`: the ABB Terra 360 data sheet (full charger power up to 40 °C, from T07) and Russell & Norvig 2020 (A*, as in T13).

## Where each number comes from

| Number in §3 | Source |
| --- | --- |
| φ = 1.0 / 1.04 / 1.065 / 1.085 at 20–25 / 35 / 40 / 44 °C; κ = 0.17 kWh/km | `src/planner.py` after T07 |
| Charger derating 1.0 to 40 °C, 0.51 at 50 °C; car curve 150 kW → 40 kW above 80 % | `src/planner.py` after T07 |
| 10 → 80 % takes 30 min at 15:00, 21 min at 05:00 (31–46 °C day) | `charge_time` on `diurnal(31, 46)` |
| 385 km gap: 95.4 / 93.9 / 91.8 % used leaving at 14:00 / 18:00 / 21:00, 90.0 % at 23:45; waits 9.75 h, arrives after 795 min | `tests/test_counterexample.py` at 0.1 % steps (and `drive_cost` at 23:45) |
| Battery in 0.1 % steps; with whole percent the 381 km real leg (14 road pieces) gains 5–9 points of rounding | T11 (decision 2026-11-18) |
| Waiting pays only for legs over about 365 km | T07: 90 % of 75 kWh at φ ≈ 1.09 |
| A* = UCS on 60 random graphs, 74 % fewer states (0.1 % steps) | `tests/test_optimality.py 0.1`, T13 |
| A* = UCS on the real graph, 48 departures, 99.7 % fewer states | `tests/test_h2_real.py`, rerun 2026-11-18 at 0.1 %: 48/48, 109,822 vs 40,558,655 states |
| Pruning never changed the answer | T13 evidence table |

**The example is 385 km, not 300 km.** The task says "the 300 km example", but since T07's highway-corrected numbers a 300–320 km leg fits at any hour.
The counterexample test now uses the real 385 km gap (Al Quwayiyah → Zalim, T10), so the write-up does too.

## Questions for Mohammed's review

- Is §3.3 (why waiting is needed) convincing to someone who has not seen FIFO before?
- §3.4 states h₂'s two properties in one sentence and leaves the argument to T13's paragraph. Where should that paragraph go: right after §3.4, or in the evaluation? (Marked `\confirm` in the `.tex`.)
- Slide 9: Figure 1 as it is, or add the 14:00 / 23:45 battery numbers?

## Notes

- On Windows, `tests/test_roadgraph.py` and `tests/test_h2_real.py` crash with a `UnicodeDecodeError`: `src/roadgraph.py` opens its CSV files without `encoding="utf-8"` (lines 33, 41, 50).
  They pass with `PYTHONUTF8=1`. This is a T09 fix, not part of this task.

## What is left

- Mohammed's review, and any changes from it.
