# T15 — Main figures: failures, trip time, waiting

**Status:** done
**Last updated:** 2026-11-24

> **Updated 2026-11-24 for T17's graph.** Figs. 2–4 show Riyadh → Jeddah, now on the T17 road graph (926 km, Al Quwayiyah at km 147). The numbers below are the new ones. For all 12 trips see the headline comparison `fig_compare` ([figures.md](figures.md)) and [T17](T17-more-trips.md).

## What it is

The main results of the project, as three figures. Fig. 2 is the headline.

**Done when:** all three figures are final and the headline number is written down.

## Headline

> In summer, a planner that ignores heat (P1) plans trips that go below the 10 % battery reserve on **14 of 24** departure hours, even with every charger available.
> Without Tesla's planned sites, the heat-aware planner that cannot wait (P2) finds **no plan** on **16 of 24** summer departure hours.
> Our planner (P3) finds a safe plan at **all 96** departures (24 hours × 2 days × 2 charger cases). It waits on 16 of the 24 summer departures without Tesla's sites, and never needs to with them.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Outcome of every T14 run: safe, below the reserve, stranded, or no plan | Done: `figstyle.outcome()`; no plan ever strands, so there are three outcomes |
| 2 | Fig. 2: failures by departure hour, P1/P2/P3, summer and winter | Done: `figures/fig_outcomes.pdf` (both charger cases) |
| 3 | Fig. 3: extra trip time of P1 and P2 compared with P3, summer | Done as trip time per hour: `figures/fig_trip_time.pdf` (why below) |
| 4 | Fig. 4: share of departures where P3's best plan includes a wait | Done: `figures/fig_waits.pdf` (when and how long it waits) |
| 5 | One script per figure in `experiments/`, saved to `figures/`; headline in Notes | Done |

Also redone in the same style (from T16): `fig_map` and `fig_sensitivity` (see "Changes to T16's figures").

## How to run

```bash
.venv/bin/python experiments/fig_outcomes.py     # Fig. 2, instant
.venv/bin/python experiments/fig_trip_time.py    # Fig. 3, instant
.venv/bin/python experiments/fig_waits.py        # Fig. 4, about 1.5 minutes (reruns P3 for case B)
```

Figs. 2 and 3 read `experiments/results/scenarios_0.1.csv`, the T11 runs that the T14 gate reproduced and replayed.
Fig. 4 reruns P3 for the 48 case-B departures, because that file does not keep the clock time of each wait; the script checks every trip time against the file and that every wait is at the stop before the long leg.

## Fig. 2 — Which plans fail (the headline)

![outcomes](../figures/fig_outcomes.png)

One cell per planner and departure hour. Grey: safe. Pink: the plan, replayed under the real temperatures, goes below the 10 % reserve. Black: no plan. A dot: P3's plan includes a wait. Right of each row: failed departures out of 24.

| Case | Day | P1 heat-blind | P2 no waiting | P3 ours |
| --- | --- | --- | --- | --- |
| A all chargers | summer | 14 | 0 | 0 |
| A all chargers | winter | 10 | 0 | 0 |
| B without Tesla's planned sites | summer | 16 | 16 | 0 |
| B without Tesla's planned sites | winter | 14 | 13 | 0 |

What it shows:

- **Knowing the heat makes plans safe.** P1 fails from 05:00 to 18:00 in summer (case A), the departures that drive through the afternoon heat. P2 and P3, which know the hourly temperature, never go below the reserve.
- **Waiting is what makes a plan possible across the long gap.** In case B, P2 has no plan at exactly the hours where P3 waits. Without waiting, the heat-aware planner can only report "no plan".
- **No plan strands the car.** P1's failures on this trip go down to 5.7 % at the lowest. They break the safety margin but do not run out. That is why the reserve is the metric: without it, P1 would look fine.
- **Winter has failures too,** from the cold side of φ (cabin heating, which T07 calls conservative). It is the only part of the result that does not come from heat.

## Fig. 3 — What the trips take (summer)

![trip time](../figures/fig_trip_time.png)

Trip time from Riyadh to Jeddah by departure hour, as replayed under the real temperatures.

- **Case A** (drawn zoomed in, 9:45–10:15): P2 and P3 have the same plan at every hour and are always safe: 9.75 h at night, 10 h by day. P1 always plans 9.75 h. At 05:00–08:00 and 17:00 it is 15 min faster than P3, and at each of those hours its plan goes below the reserve. At other hours it charges in heat it did not plan for and takes up to 30 min longer than it planned (10.25 h at 10:00).
- **Case B:** P3 takes 10 h at night and up to 26 h during the day: it waits at Al Quwayiyah until 22:15 and crosses the 381 km leg at night. P1 takes 10 h but goes below the reserve at every one of those hours. P2 has no plan.

**Why trip time instead of "extra time compared with P3":** when P2 has a plan, it is exactly as fast as P3 (all 67 such departures on this trip, and all 318 on the six possible trips). P1 is faster than P3 on 44 departures: the 29 case-B departures where P3 waits, and 15 others where P3 takes 15 min longer. Every one of those P1 plans goes below the reserve. So wherever the comparison is fair the extra time is zero, and the real story is where each planner fails and what the safe plan costs. The cost of safety is at most 15 min of driving and charging, plus the wait in case B (up to 16 h).

## Fig. 4 — When P3 waits

![waits](../figures/fig_waits.png)

Case B. One bar per departure: grey while driving and charging, green while waiting. Above: the temperature on the 381 km leg (km-weighted mean of its ERA5 cells).

| Case | Day | Departures where P3 waits | Where | Waits end |
| --- | --- | --- | --- | --- |
| A | summer | 0 of 24 | — | — |
| A | winter | 0 of 24 | — | — |
| B | summer | 16 of 24 (04:00–19:00) | Al Quwayiyah (km 147) | 22:15, every time |
| B | winter | 13 of 24 (01:00–05:00, 16:00–23:00) | Al Quwayiyah (km 147) | 07:45 the same day, or 09:45 the next day |

What it shows:

- **P3 waits for a temperature window, not for night as such.** In summer it waits until the leg cools (36.0 °C at 22:15, down from 43.6 °C at 15:00). In winter it times the crossing (about 4 h) for the warmer late morning, because a cold night costs cabin heating.
- **All waiting plans leave at the same time** (22:15 in summer), so a later departure only shortens the wait. This is the "wait as an action" idea in its simplest form: the best plan is set by the temperature, not by when you leave.
- **With every charger available (case A) P3 never waits.** Waiting matters when chargers are far apart, as on today's road before Tesla's planned sites open.

## Changes to T16's figures (same style, mistakes fixed)

- `fig_map`: the wait stop was filled with P1's colour (vermillion), which read as "P1". It is now P3's green. "Jeddah" no longer runs into the axis. Case B labels the 381 km leg without a charger. The legend says which plan is drawn (P3, summer, leaving 14:00).
- `fig_sensitivity`: lines that coincide were shifted up and down by 0.25, which drew P3 slightly above 0 and P1 slightly below 0. They are now shifted sideways, so every value is exact. The x label no longer uses the internal name "T07".
- `figstyle.py`: added the outcome colours (light grey, pink, near black: still ordered light to dark in grey print), short planner names, and `load_scenarios()` for the figure scripts.

Every figure was checked by eye after it was drawn: no overlapping text, no clipped labels, the numbers in titles and labels match the CSV.

## Text for the report (Experiments section, T23)

> Over the six trips where a plan can exist (576 departures), ignoring heat (P1) gives a safe plan on 28 %, knowing the heat without waiting (P2) on 55 %, and our planner on 99.8 % (Fig. compare); the one departure without a plan has no safe plan at all. On Riyadh → Jeddah (Fig. 2), P1 goes below the 10 % reserve on 14 of 24 summer departures even with all chargers, and on 16 without Tesla's planned sites. Without Tesla's sites, P2 finds no plan on 16 of 24 summer departures.
> Where P2 has a plan, P3's plan is exactly as fast (Fig. 3). P1 is up to 15 min faster only where its plan goes below the reserve. Where P2 has no plan, P3 waits at Al Quwayiyah until the 381 km leg cools at 22:15 (Fig. 4), and arrives at 06:00 the next morning whatever time it left.

## What is left

- The figures and the text above are not in `report/main.tex` yet (T23, Experiments section).
- Fig. 4 leaves out case A because P3 never waits there. The caption must say so.
