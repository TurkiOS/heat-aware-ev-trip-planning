# T16 — Map figure, search-speed table and sensitivity test

**Status:** done
**Last updated:** 2026-11-22

> **T17 update (2026-11-24):** the map stays Riyadh → Jeddah (regenerated; Al Quwayiyah at km 147). Search speed and the sensitivity test now run on every possible trip. A* = UCS on 96 searches, 94.8 % fewer states. Sensitivity: P3 still never fails on Riyadh → Jeddah at 50/100/150 %; at 150 % no safe plan exists at all for the summer Dammam trips (P3 is complete, so it reports none). See [T17](T17-more-trips.md).

## What it is

The supporting results: a map of our planner's plan, how much faster A* is than UCS, and whether the conclusion survives weaker or stronger heat.

**Done when:** the map, the table and the sensitivity sentence are saved.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Map: P3's summer Riyadh–Jeddah plan with each charging stop and wait labelled | Done: `figures/fig_map.pdf` (both charger cases, leaving 14:00) |
| 2 | Table: states explored and runtime, UCS vs A*, on the same trips | Done: `figures/table_search_speed.tex`, 16 trips |
| 3 | Sensitivity: rerun the Fig. 2 experiment with the heat effect at 50 % and 150 %; one sentence | Done: `figures/fig_sensitivity.pdf`, sentence below |
| 4 | Match the style of Figs. 2–4 | Done: all figures use `experiments/figstyle.py`; the map and sensitivity figures were redrawn with T15 (see T15's doc) |

## Files

| File | What it is |
| --- | --- |
| `experiments/figstyle.py` | One look for all report figures: Times-like serif at 8 pt, one-column 3.33 in / two-column 7 in, and a colour, marker and line style per planner (Okabe-Ito, colour-blind safe, readable in grey). `save()` writes PDF and PNG to `figures/`. |
| `experiments/fig_map.py` | The map (needs matplotlib: `.venv/bin/python`) |
| `experiments/search_speed.py` | The table; `experiments/results/search_speed.csv` has every trip |
| `experiments/sensitivity.py` | The sensitivity runs (about 4.5 min) and the figure; `experiments/results/sensitivity.csv` has all 864 runs. `--plot-only` redraws from the CSV. |

```bash
.venv/bin/python experiments/fig_map.py
python experiments/search_speed.py          # about 2 minutes
.venv/bin/python experiments/sensitivity.py # about 4.5 minutes
```

## 1. Map

![map](../figures/fig_map.png)

P3's plan on the summer day (2025-07-23), leaving Riyadh at 14:00 with 90 %, drawn on the T09 road graph. Numbered circles are charging stops; a green-filled one is a stop with a wait. Case B labels the 381 km leg without a charger. The itinerary is under each map.

- **Case A (all chargers):** 9.75 h, four short charges (Halaban, Al Humiyat, Zalim, As Sayl As Saghir), no waiting, arriving 23:45 with 18 %.
- **Case B (without Tesla's planned sites):** 16.00 h. It charges to 100 % at Al Quwayiyah (km 165) at 15:30, **waits 6 h there until 22:00**, crosses the 381 km leg to Zalim at night, and arrives 06:00 the next day with 18 %.
  P2 has no plan at this hour, and P1's plan drops to 6.5 % at Zalim (T11).

## 2. Search speed

P3 (waiting allowed, 0.1 % battery steps) at 02:00, 08:00, 14:00 and 20:00, on both days and in both cases. A* returns the same cost as UCS on all 16 trips. Means per case and day:

| Case | Day | UCS states | A* states | Fewer | UCS s | A* s | Trips where P3 waits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A all chargers | summer | 844,872 | 2,246 | 99.7 % | 5.54 | 0.03 | 0 of 4 |
| A all chargers | winter | 850,486 | 2,269 | 99.7 % | 5.30 | 0.03 | 0 of 4 |
| B without Tesla planned | summer | 1,464,830 | 365,239 | 75.1 % | 7.82 | 1.67 | 2 of 4 |
| B without Tesla planned | winter | 1,392,124 | 313,208 | 77.5 % | 7.64 | 1.43 | 2 of 4 |

All 16 trips: 18.2 M vs 2.7 M states (85 % fewer), 105 s vs 13 s.

When the best plan has no wait, A* explores about 400 times fewer states. When P3 must wait (6–12 h), it saves only 2–6 times.
h₂ counts driving and charging time but cannot foresee waiting, so A* first tries every shorter wait.
A heuristic that knows the gap is uncrossable before nightfall would help, but is not needed: the slowest trip still takes under 5 s.

(Run times are from one MacBook run; the state counts do not depend on the machine.)

## 3. Sensitivity of the main result to the heat numbers

"Heat effect" = both of T07's heat effects scaled together: the driving penalty φ(44 °C) − 1 (0.085 → 0.043 / 0.128, the whole hot side of φ scaled with it)
and the charger derating depth (power at 50 °C: 51 % of full → 75 % / 26 %). The cold side of φ is not heat and is unchanged.
Everything else is T11's setup. A departure hour **fails** if the planner has no plan, or its plan replays below the 10 % reserve or strands the car (the Fig. 2 metric).

![sensitivity](../figures/fig_sensitivity.png)

Failed departure hours out of 24:

| Case | Day | Heat effect | P1 | P2 | P3 | P3 waits |
| --- | --- | --- | --- | --- | --- | --- |
| A | summer | 50 % | 0 | 0 | 0 | 0 |
| A | summer | 100 % | 14 | 0 | 0 | 0 |
| A | summer | 150 % | 18 | 0 | 0 | 0 |
| A | winter | 50 / 100 / 150 % | 9 | 0 | 0 | 0 |
| B | summer | 50 % | 7 | 7 | 0 | 7 |
| B | summer | 100 % | 15 | 15 | 0 | 15 |
| B | summer | 150 % | 20 | 20 | 0 | 20 |
| B | winter | 50 / 100 / 150 % | 13 | 13 | 0 | 13 |

The 100 % rows are exactly T11's results.

**The sentence for the report:**

> With the heat effect halved or raised by half, the conclusion holds: P3 finds a safe plan at every departure hour in every case, and only how often the other planners fail changes.
> In summer, P1 fails on 0, 14 and 18 of 24 departures without the long gap (case A), and P1 and P2 fail on 7, 15 and 20 with it (case B), where P3 succeeds by waiting.
> The one result that depends on the heat numbers is that ignoring heat is unsafe without the long gap: at half the heat effect, P1 is safe at every hour in case A.

**Notes on the result:**

- **Winter does not change** with the heat effect: the winter day stays below about 28 °C on the route, so the hot side of φ hardly applies and chargers never derate.
  P1's 9 and 13 winter failures, and P3's winter waits in case B, come from the cold side of φ (cabin heating, which T07 calls conservative).
- **In the figure,** lines that lie on top of each other are shifted slightly sideways so all three stay visible; every value is drawn at its exact height.

## What is left

- T15 used `experiments/figstyle.py` and the failure definition above ("no plan, unsafe or stranded") for Fig. 2.
- The figures and table are not in `report/main.tex` yet. That is the Experiments section's task (T23).
