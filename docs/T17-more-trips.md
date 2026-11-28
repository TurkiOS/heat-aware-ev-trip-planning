# T17 — More trips (10 cities, 12 trips)

**Status:** done (waiting for Mohammed's review)
**Last updated:** 2026-11-24

## What it is

One trip (Riyadh → Jeddah) is not enough evidence. Turki and Mohammed decided to add long trips between other Saudi cities and to rerun the whole experiment (T11, T14, T15, T16) on all of them.

**Done when:** every trip has been run with P1, P2 and P3 at every departure hour, on both ERA5 days and in both charger cases; the gate passes; the figures and the docs include the new results.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Pick the cities and trips | Done: 10 cities, 12 trips (`data/cities.csv`, `data/trips.csv`) |
| 2 | OSRM route per trip; charger candidates along every route (T10's sources) | Done: 178 candidates (45 new), 98 DC chargers (18 coming soon) |
| 3 | Road graph for all routes (T09's method) | Done: OSM download over all 12 corridors; 93 of 98 chargers attached |
| 4 | ERA5 for the whole area, 72 h tables (T08's two days) | Done |
| 5 | Plan each trip on its own corridor; faster exact pruning | Done |
| 6 | Run everything, gate, figures, sensitivity, search speed | Done |
| 7 | Docs | Done |

## The trips

| Trip | Road km (graph) | Possible? |
| --- | ---: | --- |
| Riyadh → Jeddah | 926 | yes |
| Jeddah → Dammam | 1,328 | yes |
| Madinah → Dammam | 1,232 | yes |
| Riyadh → Madinah | 836 | yes |
| Makkah → Buraydah | 934 | yes |
| Dammam → Buraydah | 736 | yes |
| Jeddah → Hail | 833 | no: 418 km without a DC charger (Madinah east → Hail) |
| Jeddah → Jazan | 694 | no: 694 km without a DC charger (the whole way) |
| Riyadh → Abha | 1,517 | no: 655 km without a DC charger (Makkah → Abha) |
| Riyadh → Jazan | 1,561 | no: 698 km without a DC charger (Jeddah → Jazan) |
| Jeddah → Tabuk | 998 | no: 946 km without a DC charger (north of Jeddah → Tabuk) |
| Riyadh → Tabuk | 1,377 | no: 1,055 km without a DC charger (Buraydah → Tabuk) |

Jeddah → Hail is only just impossible: its 418 km stretch is 21 km longer than the car's range. On the whole 12-trip network a detour via Buraydah would exist, but each trip is planned on its own corridor (below).

The car's range from 100 % down to the 10 % reserve is 397 km at the best temperature. "Impossible" means no planner has a plan at any hour, even at the best temperature with a full charge at every charger (`scenarios.reachable_at_best`). The search is skipped and the rows say "no plan".

Every charger we know of south of Makkah (Abha, Jazan) and on the roads to Tabuk is an Electromin AC point. Electromin counts as AC because all 34 Electromin sites hand-checked in T10 were AC or not listed. **PlugShare screenshots of those areas** are the only way to make these trips possible. If Turki and Mohammed decide to take screenshots, the trips can be rerun with `scenarios.py --trip`. Riyadh → Abha and Riyadh → Jazan would also need the direct road (Route 10/15 south). It is an OSM *primary* road, and the graph keeps only motorway and trunk roads, so their corridors do not connect; their distance and gap are measured on the whole network.

## What was done

### Data

- **Cities and trips:**
  - `data/cities.csv`: the 10 city centres.
  - `data/trips.csv`: the 12 trips, with their OSRM distance.
- **Chargers** (`data/chargers/chargers.py`):
  - **Routes:** OSRM routes for all trips go to `raw/routes_osrm.json`.
  - **Candidates:** they are fetched over the whole area and each is assigned to its nearest trip, giving 178 candidates (45 new).
  - **Classifying the 45 new ones:** T10's rules, with `checked_with = "source rule (T17)"`:

    | Candidates | Classified as |
    | --- | --- |
    | EVIQ sites | DC |
    | Tesla `sc9758` | open |
    | Tesla `sc11925` (Madinah) | coming soon |
    | Electromin sites | AC |
    | SASCO 160 kW (`osmn13761202142`) | DC |
    | OSM duplicates and untagged points | not counted |

  - **Result:** `chargers.csv` has 98 DC chargers, 18 of them coming soon.
  - **Checkpoints:** `chargers.py checkpoints` writes `checkpoints.csv`, 189 circles of 30 km along the routes, each marked done, probably done (PlugShare screenshot) or to check. This is for a later PlugShare pass.
- **Roads** (`data/roads/build_graph.py`):
  - **Download:** motorway and trunk roads within 25 km of every route, 38 Overpass queries; `raw/network.graphml` has 136,002 OSM nodes.
  - **Built graph:** 1,472 places and 1,802 road pieces; 93 of 98 chargers are attached (5 are more than 5 km from a motorway or trunk road).
  - **New column:** `edges.csv` now says which trips' corridors each piece belongs to.
- **Temperatures** (`data/temperature/era5.py`):
  - **Download:** ERA5 for 16–29.5° N, 35.5–50.5° E, July and January 2025. Copernicus kept the January request queued for 4 h.
  - **Days and table length:** the same two days as T08 (2025-07-23, 2025-01-12), now 72 h long, because a long trip leaving at 23:00 can run 48 h.
  - **Check:** on T08's area and hours the new tables equal T08's, except 53 of 44,400 values that differ by 0.1 °C (rounding).
  - **Edge cells:** 14 road pieces of the Hail → Tabuk motorway reach 29.9° N, just north of the downloaded area. They use the nearest edge cell; only Riyadh → Tabuk uses them, and it is impossible anyway.

### Two fixes to the graph

1. **Charger places on divided highways.** In OSM each carriageway of a motorway is a separate one-way road. T09 put a charger place on one OSM node, so on one carriageway only. In the new build, Zalim landed on the carriageway the road from Riyadh does not use, so Riyadh → Jeddah without Tesla's planned sites became impossible: the road from Riyadh passed Zalim without touching it, and the first crossing was 200 km on. T09's graph had it right by luck, because of the order of `chargers.csv`. **Now a charger place holds every OSM node within 300 m of its chargers**, so it is on both carriageways; real stations serve both directions by U-turn. A side effect is that the Riyadh → Jeddah road is 926 km instead of 945. T09's graph could not use the direct Zalim → Makkah road and went through Taif instead.
2. **Each trip on its own corridor.** On the whole 12-trip network, P3's search explored roads to every other city and one Jeddah → Dammam run took hours. Now each trip uses only the road pieces within 25 km of its own OSRM route (`load_graph(trip)`; `corridor=False` gives the whole network). This is what T09 did for Riyadh → Jeddah.

### A faster search that gives the same answers

The long trips with long waits still needed up to 28 million states and more than the laptop's 8 GB.

**Where the states came from.** On Jeddah → Dammam at noon in winter, 5.6 million states were expanded:

| Where | States |
| --- | ---: |
| Charger places | 5,245 (the safe shortcut already worked there) |
| Junctions and road points | 5.6 million |

One place at one clock time was reached with up to **812 different charge levels**, along slightly different routes through the cities' road networks.

**New rule** (`planner.search`, `dominance="safe"`): at a place where the car cannot wait, skip a state if the same place at the **same time** was already reached with at least as much charge. From there only drives follow, and a drive's energy depends only on the clock, so the fuller state can do everything the other can, at the same times. The optimal cost cannot change; only the choice among plans of equal cost may.

| Check | Result |
| --- | --- |
| Jeddah → Dammam, winter, noon | 5.6 million → 38,600 states, 58 s → 3 s, same cost |
| Same check at 00:00 and 06:00, summer and winter | same cost |
| `test_optimality.py` (whole percent and 0.1 %) | pruning changed the optimal cost: 0 |
| `test_counterexample.py`, `test_corridor.py`, `test_real_trip.py` | pass |
| `test_h2_real.py` | A* = UCS 48/48; 97.9 % fewer states (was 99.7 %, because UCS also got much faster); 3 min instead of 17 |
| Real trips against no pruning at all | see "Pruning check on real trips" below |
| All 12 trips (`scenarios.py --jobs 2`) | 5½ minutes |

The report's Method section (§3, "The safe shortcut") now describes the rule.

**Exact skip of impossible departures.** `scenarios.reachable_in_time` is a relaxed version of the trip: the same drives, slots, reserve and real temperatures, but every charge is instant and to 100 %. If even that cannot reach the destination within 48 h, P2 and P3 cannot either. With the new rule it never triggered on the possible trips; it is kept as a cheap guard.

## Results (0.1 % battery steps, start at 90 %, 24 departure hours)

Failed departures out of 24, as summer/winter. A departure fails if there is no plan, or the plan goes below the 10 % reserve under the real temperatures. Nobody strands.

| Trip | km | Case A P1 | A P2 | A P3 | Case B P1 | B P2 | B P3 |
| --- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Dammam → Buraydah | 736 | 24/24 | 19/16 | 0/0 | 24/24 | 19/16 | 0/0 |
| Riyadh → Madinah | 836 | 14/13 | 0/0 | 0/0 | 14/13 | 0/0 | 0/0 |
| Riyadh → Jeddah | 926 | 14/10 | 0/0 | 0/0 | 16/14 | 16/13 | 0/0 |
| Makkah → Buraydah | 934 | 7/3 | 0/0 | 0/0 | 7/3 | 0/0 | 0/0 |
| Madinah → Dammam | 1,232 | 24/24 | 19/18 | 0/0 | 24/24 | 19/18 | 0/0 |
| Jeddah → Dammam | 1,328 | 24/24 | 20/19 | 0/0 | 24/24 | 23/23 | 0/1 |

(Case B = without Tesla's six planned sites. They are all on Riyadh → Jeddah, so cases A and B differ only on the trips that use that road.)

What the table shows:

- **P3 never fails where a plan exists.** Across 6 trips × 2 cases × 2 days × 24 hours = 576 departures, P3 has a safe plan on 575. The one exception is Jeddah → Dammam, case B, winter, leaving at 14:00. P3's search is complete, so no safe plan exists within the 48 h horizon. This trip has two stretches of about 381 km without a DC charger (Zalim → Al Quwayiyah and Riyadh → Dammam), and its other departures wait up to 33 h.
- **The trips to and from Dammam are the strongest evidence.**

  | Planner | On every Dammam trip |
  | --- | --- |
  | P1 (assumes 25 °C) | below the reserve on 24/24 hours, as low as 1.6 % (Dammam → Buraydah, winter) |
  | P2 (no waiting) | finds a plan only for 1–8 of 24 hours |
  | P3 | a safe plan at every hour, by waiting (up to 20 h; on Jeddah → Dammam case B winter up to 33 h) |

  The Riyadh → Dammam stretch has no DC charger for 381 km, close to the car's 397 km best-case range. It can only be crossed when the road is near the energy-best 20–25 °C: at night in summer, and in the warmer hours in winter, when it is not too cold.
- **Riyadh → Madinah and Makkah → Buraydah** behave like Riyadh → Jeddah with all chargers: P1 goes below the reserve on 3–14 of 24 hours; P2 and P3 are always safe and never need to wait.
- **P3 is never slower than P2**, and wherever P2 has a plan it is equally fast (the gate checks this on every run).

### Riyadh → Jeddah compared with T11

| | T11 (T09 graph) | T17 |
| --- | --- | --- |
| Case A, failed P1 hours (summer/winter) | 14/9 | 14/10 |
| Case B, P2 plans (summer/winter) | 9/11 | 8/11 |
| Case B, P3 departures with a wait (summer/winter) | 15/13 | 16/13 |
| Case B, P3 at 14:00 in summer | 16.00 h, waits 6 h at Al Quwayiyah | same; leaves at 22:15 |

The conclusions are unchanged. The small differences come from the graph fixes above (shorter road, both carriageways) and from 0.1 °C rounding in the ERA5 values.

### Gate (`experiments/gate.py`, `results/gate.txt`)

**GATE PASSED:**

- 3,456 runs, no errors, nobody strands.
- P1 has a plan wherever any planner does.
- Every P2 and P3 plan replays safely in exactly the planned time.
- P3 has a plan whenever P2 does and is never slower.
- A rerun reproduces `scenarios_0.1.csv`.
- A* = UCS on 7 real trips, including Jeddah → Dammam (5,196 vs 236,174 states) and Riyadh → Madinah.

### Search speed (`experiments/search_speed.py`, `figures/table_search_speed.tex`)

P3 at 02:00, 08:00, 14:00 and 20:00, both days, both cases: 16 searches per possible trip, 96 in all. Means per search:

| Trip | UCS states | A* states | Fewer | UCS s | A* s | P3 waits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Riyadh → Jeddah | 29,814 | 1,661 | 94.4 % | 1.61 | 0.10 | 4/16 |
| Jeddah → Dammam | 556,653 | 34,969 | 93.7 % | 31.65 | 1.93 | 14/16 |
| Madinah → Dammam | 411,929 | 19,222 | 95.3 % | 52.58 | 3.02 | 12/16 |
| Riyadh → Madinah | 40,763 | 577 | 98.6 % | 6.25 | 0.15 | 0/16 |
| Makkah → Buraydah | 161,381 | 3,021 | 98.1 % | 4.93 | 0.22 | 0/16 |
| Dammam → Buraydah | 68,627 | 6,499 | 90.5 % | 3.13 | 0.24 | 10/16 |
| **All 96** | 211,528 | 10,992 | **94.8 %** | 16.69 | 0.94 | |

A* = UCS cost on all 96. A* is 18× faster overall (1,602 s vs 91 s). T16's table (Riyadh → Jeddah only, on the T09 graph, before the same-time rule) said 85 % fewer states. Both searches changed since then, so the numbers are not directly comparable.

### Sensitivity (`experiments/sensitivity.py`, `figures/fig_sensitivity.pdf`)

This is T16's test on the 6 possible trips: the heat effect on driving energy and charger power at 50 %, 100 % and 150 % of our model. Failed departures are out of 144 (6 trips × 24 hours):

| Case, day | Heat | P1 | P2 | P3 | P3 departures with a wait |
| --- | ---: | ---: | ---: | ---: | ---: |
| A, summer | 50 % | 71 | 30 | 0 | 30 |
| | 100 % | 107 | 58 | 0 | 58 |
| | 150 % | 118 | 70 | **68** | 3 |
| A, winter | any | 98 | 53 | 0 | 53 |
| B, summer | 50 % | 78 | 41 | 0 | 41 |
| | 100 % | 109 | 77 | 0 | 77 |
| | 150 % | 121 | 91 | **68** | 24 |
| B, winter | any | 102 | 70 | 1 | 69 |

What the table shows:

- **At 50 % and 100 %, P3 never fails** (apart from the one Jeddah → Dammam winter departure that has no plan, see above). P1 and P2 fail more as the heat effect grows.
- **Winter does not depend on the heat setting.** The winter day is at most 28.6 °C on the routes, so the charger derating (from 40 °C) never applies and the hot side of the driving model barely matters. The cold side (cabin heating) is not scaled. The results are identical at all three settings.
- **At 150 % in summer, P3 has no plan on 68 departures.** These are all on the Dammam trips:

  | Trip | P3 departures without a plan |
  | --- | --- |
  | Jeddah → Dammam | 24/24 |
  | Madinah → Dammam | 24/24 |
  | Dammam → Buraydah | 20/24 |

  P3's search is complete (it returns the best plan whenever one exists), so this means **no safe plan exists at all**. With 1.5× the heat penalty, even the coolest summer night on the 381 km stretch into Dammam uses too much energy. P1 still "has a plan" there, and it goes below the reserve. P2 fails at least as often as P3 everywhere. On Riyadh → Jeddah, Riyadh → Madinah and Makkah → Buraydah, P3 fails at 0 departures at every heat level, as T16 found for Riyadh → Jeddah.

So the conclusion holds at every heat level: whenever a safe plan exists, P3 finds it. If the heat effect were 1.5× our estimate, the summer Dammam trips would need a charger in the 381 km gap.

Per trip, failed departures P1/P2/P3 (of 24) at 50 / 100 / 150 %:

| Trip | Case | Summer | Winter (any) |
| --- | --- | --- | --- |
| Riyadh → Jeddah | A | 0/0/0, 14/0/0, 18/0/0 | 10/0/0 |
| Riyadh → Jeddah | B | 7/6/0, 16/16/0, 21/21/0 | 14/13/0 |
| Jeddah → Dammam | A | 24/10/0, 24/20/0, 24/24/24 | 24/19/0 |
| Jeddah → Dammam | B | 24/15/0, 24/23/0, 24/24/24 | 24/23/1 |
| Madinah → Dammam | A, B | 24/10/0, 24/19/0, 24/24/24 | 24/18/0 |
| Riyadh → Madinah | A, B | 0/0/0, 14/0/0, 16/0/0 | 13/0/0 |
| Makkah → Buraydah | A, B | 0/0/0, 7/0/0, 12/0/0 | 3/0/0 |
| Dammam → Buraydah | A, B | 23/10/0, 24/19/0, 24/22/20 | 24/16/0 |

### Pruning check on real trips

P3 with the safe shortcut (including the new same-time rule) against the same search with **no pruning at all**, on real trips:

| Trip | Case, day, departure | Cost with pruning | Cost without | States with / without |
| --- | --- | ---: | ---: | ---: |
| Riyadh → Jeddah | A, summer, 14:00 | 600 min | 600 min | 687 / 21,243 |
| Riyadh → Jeddah | B, summer, 14:00 (waits 6 h) | 960 min | 960 min | 3,753 / 1,102,602 |
| Riyadh → Jeddah | B, winter, 20:00 (waits 11.5 h) | 1,290 min | 1,290 min | 6,586 / 2,230,858 |
| Riyadh → Madinah | A, winter, 05:00 | 495 min | 495 min | 464 / 11,914 |
| Makkah → Buraydah | B, summer, 14:00 | 600 min | 600 min | 3,060 / 184,812 |

Same cost every time, so the report's sentence "search with it returned the same answer as search without any pruning, on the random graphs and on the real graph" still holds.

## Files

| File | What |
| --- | --- |
| `data/cities.csv`, `data/trips.csv` | the 10 cities and 12 trips |
| `data/chargers/chargers.py` | routes for all trips, candidates per trip, `checkpoints` command |
| `data/roads/build_graph.py` | network download, two-sided charger places, corridor column |
| `data/temperature/era5.py`, `src/temperature.py` | wider area, 72 h tables |
| `src/roadgraph.py` | `load_graph(trip)` on the trip's corridor; `trips()` |
| `src/planner.py` | same-time pruning at places without waiting |
| `experiments/scenarios.py` | all trips, `--trip`, `--jobs`, impossibility checks, `longest_gap` |
| `experiments/fig_trips.py` | **new** figure and table: all 12 trips (`figures/fig_trips.pdf`, `figures/table_trips.tex`) |
| `experiments/gate.py`, `sensitivity.py`, `search_speed.py` | all trips |
| `experiments/fig_*.py` (T15/T16) | still the Riyadh → Jeddah detail figures, regenerated with the new numbers |

Run everything again:

```bash
python data/roads/build_graph.py build        # after download; needs the ERA5 tables
python experiments/scenarios.py --jobs 2      # about 6 min
python experiments/gate.py                    # about 6 min
python experiments/fig_trips.py               # and the other fig_*.py
python experiments/search_speed.py
python experiments/sensitivity.py
```

## What is left

- Mohammed's review.
- If Turki and Mohammed want the five impossible trips in the comparison: PlugShare screenshots for Makkah → Abha/Jazan, Jeddah → Jazan (coast road), Madinah → Hail and Jeddah/Madinah → Tabuk (see `data/chargers/checkpoints.csv`). Riyadh → Abha and Riyadh → Jazan would also need primary roads in the graph.
- The report has no evaluation section yet. When it is written, `fig_trips.pdf` and `table_trips.tex` are the all-trips results.
