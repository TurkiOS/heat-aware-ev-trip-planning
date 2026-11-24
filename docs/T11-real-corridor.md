# T11 — Planners on the real corridor

**Status:** done
**Last updated:** 2026-11-18

> **T17 update (2026-11-24):** rerun on the T17 graph with the other 11 trips: Riyadh → Jeddah gives the same picture (case B summer: P2 plans 8/24, P3 waits on 16/24, at 14:00 P3 takes 16.00 h and waits 6 h at Al Quwayiyah). The case-B gap is 381 km. See [T17](T17-more-trips.md).

## What it is

Moving the three planners from the made-up corridor to the real one.

**Done when:** all three planners produce and replay a real summer Riyadh–Jeddah trip.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Load the real graph (T09), chargers (T10) and temperatures (T08) into the planner | Done: `roadgraph.climate()` gives each road piece and each charger its own ERA5 cell |
| 2 | Keep the tested design: 15-min slots, 1 % battery, targets 50–100 %, waits 15/60/120, waiting only at chargers and the start | Done, with one change: the battery step is now **0.1 %** (decision below) |
| 3 | P1 = 25 °C, no waiting, earliest arrival only; P2 = real heat, no waiting, earliest arrival only; P3 = ours | Done: `experiments/real_trip.py` |
| 4 | Plan one summer trip with each and replay it in the simulator | Done: both charger cases, both days, every departure hour |
| 5 | Coarsen the steps if a trip takes more than a few minutes | Not needed: at most 15 s per plan |

## Decision: battery in 0.1 % steps (2026-11-18)

**What we found with 1 % steps.** `drive_cost` rounds each road piece's energy *up* to a whole battery step, to keep plans safe.
T09 cuts the roads into pieces of at most 15 minutes, so a long leg pays many roundings. The 381 km leg Al Quwayiyah → Zalim has 14 pieces:

| Leave Al Quwayiyah at | Exact energy | Counted with 1 % steps | Counted with 0.1 % steps |
| --- | --- | --- | --- |
| 02:00 | 88.4 % (fits in 90 %) | 94 % | 89.0 % (fits) |
| 04:00 | 87.8 % (fits) | 93 % | 88.5 % (fits) |
| 14:00 | 93.4 % (does not fit) | 102 % | 93.9 % (does not fit) |

With 1 % steps the rounding (5–9 points) hid the paper's effect: the leg looked too long at every hour, so no planner found a plan,
and in the other case all three planners were always safe (table at the end).

**Decision (Turki, 2026-11-18): 0.1 % battery steps are the default** (`planner.BATTERY_STEPS = 10`). The rounding then adds at most 1.4 points over 14 pieces.
Plans, charge targets, the reserve and results stay in percent. `set_battery_steps(1)` gives the old model.

## What changed in the code

- **`src/planner.py`.**
  - `Climate`: one `Tfun` per road piece (used for driving it) and one per place (used for charging there). `search`, `successors` and `simulate` take a `Climate`
    wherever they took a `Tfun`; a plain `Tfun` still means one temperature for the whole trip (P1's `FLAT_25`, the made-up graphs).
  - `BATTERY_STEPS = 10` and `set_battery_steps()`. `drive_cost` and `charge_time` work in battery units of 1 % / `BATTERY_STEPS`.
  - The safe shortcut keeps a list of (battery, time) per place instead of scanning 0–100 %. Same rule; it does not slow down with 1,000 battery levels.
    `test_h2_real` gave identical state counts before and after this change.
- **`src/roadgraph.py`.** `climate(info, "summer")`: each road piece at the ERA5 cell of its midpoint (the same cells as `temps_<season>.csv`),
  each place at the cell of its own position. The `open()` calls now say `encoding="utf-8"` (before, two tests crashed on Windows).
- **`experiments/real_trip.py`.** Plans and replays Riyadh → Jeddah with P1, P2, P3. `--hour`, `--day winter`, `--all-hours`, `--no-tesla-planned`, `--battery-step 1`.
- **`experiments/scenarios.py`.** Both charger cases × both days × every hour; writes `experiments/results/scenarios_<step>.csv`.
- **Tests.** `test_real_trip.py` (new) checks both charger cases at 14:00 in summer. `test_h2_real.py` uses the per-place climate and the 0.1 % default.
  `test_optimality.py` and `test_corridor.py` (made-up graphs) stay at whole percent for speed; `python tests/test_optimality.py 0.1` runs the 0.1 % version.

## Results: the two charger cases (0.1 % steps)

- **Case A, all chargers:** open + coming soon, with Tesla's planned sites (T10 counts them as coming soon). Longest gap 230 km.
- **Case B, without Tesla's planned sites:** the 385 km gap Al Quwayiyah → Zalim is back (381 km on the graph).

Every departure hour (out of 24), start at 90 %, ERA5 2025-07-23 (summer) and 2025-01-12 (winter); every run is in `experiments/results/scenarios_0.1.csv`:

| Case | Day | P1 safe | P1 unsafe | P2 has a plan | P3 has a plan | P3 waits | P3 faster than P2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A all chargers | summer | 10 | **14** | 24 | 24 | 0 | 0 |
| A all chargers | winter | 15 | 9 | 24 | 24 | 0 | 0 |
| B without Tesla planned | summer | 9 | **15** | **9** | **24** | **15** | 0 |
| B without Tesla planned | winter | 11 | 13 | 11 | 24 | 13 | 0 |

"Unsafe": P1's plan, replayed in the real temperatures, drops below the 10 % reserve at some point (it never strands the car).

- **Case A:** waiting never helps (P2 = P3 at every hour). Planning with the real heat matters: P1, which assumes 25 °C, is unsafe for 14 of 24 summer departures (05:00–18:00).
- **Case B:** whenever P2 has a plan, P3 has the same one; whenever P2 has none, P3 still finds a safe plan by waiting at a charger.
  - Summer: departures 05:00–19:00 wait for the night and arrive at 06:00 the next morning.
  - Winter: departures 16:00–05:00 wait for the **warmer** middle of the day, because the model's cold side makes the car use more energy at night
    (φ = 1.08 at 11 °C, cabin heating). That cold side is from a car with a resistive heater (T07 calls it conservative), so the winter effect may be overstated.
- **Waiting never makes a trip faster here; it makes trips possible** ("P3 faster than P2" is 0 everywhere), as on the made-up corridor (T06 notes).
- **Both cases depend on coming-soon chargers.** With open chargers only there is no plan at any hour (443 km gap; T09).

### The summer trip leaving Riyadh at 14:00

**Case A** (at 14:00 the road pieces range from 36.0 to 44.5 °C):

| Planner | Planned | Replayed in the real heat | Lowest battery | Charging stops |
| --- | --- | --- | --- | --- |
| P1 (25 °C) | 9.75 h | 10.00 h | **8.0 % (unsafe)** at Zalim | Halaban, Zalim, As Sayl As Saghir |
| P2 (heat, no wait) | 9.75 h | 9.75 h | 17.6 % | Halaban, Al Humiyat, Zalim, As Sayl As Saghir |
| P3 (ours) | 9.75 h | 9.75 h | 17.6 % | same as P2, no waiting |

**Case B:**

| Planner | Planned | Replayed | Lowest battery | What it does |
| --- | --- | --- | --- | --- |
| P1 (25 °C) | 10.00 h | 10.00 h | **6.5 % (unsafe)** at Zalim | crosses the 381 km leg in the afternoon heat |
| P2 (heat, no wait) | — | — | — | **no plan** |
| P3 (ours) | 16.00 h | 16.00 h | 10.0 % | charges to 100 % at Al Quwayiyah (km 165), **waits 6 h there until 22:00**, crosses at night |

### Checks

- A* = UCS on the real graph, case A, 48 departures (2 days × 24 hours), 0.1 % steps: 48/48, 0 consistency violations, 109,822 vs 40,558,655 states (`test_h2_real.py`, 17 min).
  Case B at 14:00 and 20:00: 960 and 600 min, both equal to UCS. 0 consistency violations in every run.
- Time per plan: under 0.1 s without waiting, up to 15 s (456,262 states) when P3 waits. No coarsening needed.
- `scenarios.py` takes about 3 minutes.

### For comparison: the same table with 1 % steps (`scenarios_1.csv`)

| Case | Day | P1 safe | P1 unsafe | P2 has a plan | P3 has a plan | P3 waits |
| --- | --- | --- | --- | --- | --- | --- |
| A all chargers | summer | 24 | 0 | 24 | 24 | 0 |
| A all chargers | winter | 24 | 0 | 24 | 24 | 0 |
| B without Tesla planned | summer | 0 | 0 | 0 | 0 | 0 |
| B without Tesla planned | winter | 0 | 0 | 0 | 0 | 0 |

With 1 % steps nothing separates the planners. (This run takes 14 minutes, because in case B every search exhausts the 48 h horizon before it reports "no plan".)

## Results to reproduce

```bash
python experiments/real_trip.py                                   # case A, summer, 14:00
python experiments/real_trip.py --no-tesla-planned                # case B, summer, 14:00
python experiments/real_trip.py --all-hours [--no-tesla-planned] [--day winter]
python experiments/scenarios.py                                   # the main table (about 3 min)
python experiments/scenarios.py --battery-step 1                  # the 1 % comparison (about 14 min)
python tests/test_real_trip.py
```

## What is left

- Nothing for T11. The report needs a results section with the two-case table (not part of this task).
