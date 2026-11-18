# T11 — Planners on the real corridor

**Status:** done
**Last updated:** 2026-11-18

## What it is

Moving the three planners from the made-up corridor to the real one.

**Done when:** all three planners produce and replay a real summer Riyadh–Jeddah trip.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Load the real graph (T09), chargers (T10) and temperatures (T08) into the planner | Done: `roadgraph.climate()` gives each road piece and each charger its own ERA5 cell |
| 2 | Keep the tested design: 15-min slots, 1 % battery, targets 50–100 %, waits 15/60/120, waiting only at chargers and the start | Done: unchanged |
| 3 | P1 = 25 °C, no waiting, earliest arrival only; P2 = real heat, no waiting, earliest arrival only; P3 = ours | Done: `experiments/real_trip.py` |
| 4 | Plan one summer trip with each and replay it in the simulator | Done: all three plan and replay, 14:00 and every other hour |
| 5 | Coarsen the steps if a trip takes more than a few minutes | Not needed: each plan takes under 0.1 s |

## What changed in the code

- **`src/planner.py`: `Climate`.** Temperatures can now differ by place. A `Climate` holds one `Tfun` per road piece (used for driving it)
  and one per place (used for charging there). `search`, `successors` and `simulate` take a `Climate` wherever they took a `Tfun`.
  A plain `Tfun` still means one temperature for the whole trip, so P1 (`FLAT_25`), the made-up corridor and all older tests are unchanged.
- **`src/roadgraph.py`: `climate(info, "summer")`.** Builds the `Climate` from T08: each road piece at the ERA5 cell of its midpoint
  (the same cells as `temps_<season>.csv`), each place at the cell of its own position.
  The three `open()` calls now say `encoding="utf-8"`; before, `test_roadgraph.py` and `test_h2_real.py` crashed on Windows.
- **`experiments/real_trip.py`.** Plans Riyadh → Jeddah with P1, P2 and P3 and replays each plan. `--hour`, `--day winter`, `--all-hours`.
- **`tests/test_real_trip.py`** (new): all three plan and replay at 14:00; P2 and P3 replay exactly as planned; P3 ≤ P2; A* = UCS;
  h₂ stays consistent; a `Climate` with one `Tfun` everywhere gives the same plan as that `Tfun`.
- **`tests/test_h2_real.py`** now uses the per-place climate, so T13's evidence is about the model the planners use.
  Still 48/48 A* = UCS, 0 consistency violations, FIFO charging holds; 89,960 vs 8,829,105 states (99 % fewer).
  UCS is slower with per-place temperatures (more cache entries), so the test takes about 4 minutes instead of 1.

## The summer trip (ERA5 2025-07-23, leave Riyadh 14:00, start at 90 %)

Open and coming-soon chargers (with open chargers only there is no plan, see T09).

| Planner | Planned | Replayed in the real heat | Lowest battery | Stops |
| --- | --- | --- | --- | --- |
| P1 (25 °C) | 9.75 h | **10.25 h** | 16 % (safe) | 4 charges: Halaban, Al Humiyat, Zalim, As Sayl As Saghir |
| P2 (heat, no wait) | 10.00 h | 10.00 h | 11 % (safe) | 3 charges: Halaban, Zalim, As Sayl As Saghir |
| P3 (ours) | 10.00 h | 10.00 h | 11 % (safe) | same as P2, no waiting |

At 14:00 the road pieces range from 36.0 to 44.5 °C. P1 expects 25 °C, so it plans charging stops that are too short for the heat
(chargers derate above 40 °C) and arrives 15 min later than it planned, and 15 min later than P3.

**Every departure hour, summer:** all three planners always find a plan and every replay is safe.
P1 replays 15–45 min slower than it planned, and 30 min slower than P3 for departures 08:00–10:00.
P2 and P3 give the same plan at every hour (9.75–10.0 h); **P3 never waits.**
Winter: P1 replays 15 min slower than planned at every hour; P2 = P3, no waiting.

## Why P3 never waits here, and the rounding finding

**With the coming-soon chargers, the longest gap is 230 km** (Zalim → As Sayl As Saghir; Tesla's planned Halaban and Al Humiyat
sites close the 385 km gap). The car covers that at any hour, so waiting cannot help.

**Without Tesla's planned sites** (PlugShare open and coming-soon chargers only), the 385 km gap is back as a 381 km leg on the graph,
Al Quwayiyah → Zalim. Then **no planner finds a plan at any hour, not even P3.** The reason is the rounding, not the heat:

| Leave Al Quwayiyah at | Exact energy | As the planner counts it (each road piece rounded up to 1 %) |
| --- | --- | --- |
| 02:00 | 88.4 % (fits in 90 %) | 94 % |
| 04:00 | 87.8 % (fits) | 93 % |
| 14:00 | 93.4 % (does not fit) | 102 % |

T09 cuts roads into pieces of at most 15 minutes, and `drive_cost` rounds each piece up to a whole percent.
Over the leg's 14 pieces that adds 5–9 percentage points. With exact energy this leg is exactly the paper's case:
impossible in the afternoon, possible at night, so only P3 (by waiting) would find a plan.

This is a design choice for the team, not a bug (rounding up keeps plans safe, and T11 keeps the 1 % battery step). Options:

1. Keep battery in finer steps (say 0.1 %) so rounding adds at most 1.4 points over 14 pieces. The state space grows, but plans now take under 0.1 s.
2. Round each drive's energy up once per leg between chargers instead of once per piece (needs the fractional part in the state).
3. Keep it as is and report the real-corridor result as "with the planned chargers, waiting does not pay".

## Trial: battery in 0.1 % steps (option 1, branch `try-battery-0.1`, 2026-11-18)

`planner.set_battery_steps(10)` keeps the battery in 0.1 % units; `BATTERY_STEPS = 1` (the default) is the old model exactly.
Plans, charge targets, the reserve and results stay in percent. `real_trip.py --battery-step 0.1` uses it, and
`--no-tesla-planned` drops Tesla's six planned sites so the 385 km gap comes back.
(The safe shortcut now keeps a list of (battery, time) per place instead of scanning 0–100 %, which is the same rule but does not slow down with 1,000 battery levels.)

**Without Tesla's planned sites, summer, every departure hour:**

| Leave Riyadh | P1 (25 °C) | P2 (heat, no wait) | P3 (ours) |
| --- | --- | --- | --- |
| 20:00–04:00 | safe, 10 h | 10 h | 10 h, no waiting |
| **05:00–19:00** | **unsafe** (drops below the 10 % reserve) | **no plan** | **safe**: waits, arrives 06:00 the next morning (11–25 h) |

Leaving at 14:00, P3 drives to the Al Quwayiyah charger (km 165), charges to 100 %, **waits 6 h there until 22:00**,
crosses the 381 km leg at night and reaches Zalim with exactly 10.0 %. P1 makes the same leg in the afternoon heat and reaches Zalim with 6.5 %.
This is the paper's case on real roads, chargers and temperatures: only the planner that can wait finds a safe plan.

**With all chargers (Tesla's planned sites included), 0.1 % steps:** P2 = P3 at every hour (9.75–10.0 h, no waiting),
and P1's plan is **unsafe for 14 of 24 departures** (05:00–18:00), arriving at a charger below the reserve. With 1 % steps it was always safe.

**Checks at 0.1 %:** A* = UCS at 14:00 (960 min) and 20:00 (600 min), 0 consistency violations. P3 takes up to 15 s (456,262 states)
when it has to wait, well under the "few minutes" limit, so no coarsening is needed. `tests/test_real_trip.py` checks the 14:00 case.

**Which chargers this needs.** The waiting case uses PlugShare's coming-soon sites at Al Quwayiyah (km 157) and Zalim (one coming soon, one open).
With open chargers only there is still no plan (the 443 km gap is too long at any hour).

## The two charger cases side by side (`experiments/scenarios.py`)

Case A: all chargers (open + coming soon, Tesla's planned sites included). Case B: the same without Tesla's six planned sites,
so the 385 km gap Al Quwayiyah → Zalim is back. Both ERA5 days, every departure hour, battery in 0.1 % steps;
every run is in `experiments/results/scenarios_0.1.csv`.

| Case | Day | P1 safe | P1 unsafe | P2 has a plan | P3 has a plan | P3 waits | P3 faster than P2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A all chargers | summer | 10 | **14** | 24 | 24 | 0 | 0 |
| A all chargers | winter | 15 | 9 | 24 | 24 | 0 | 0 |
| B without Tesla planned | summer | 9 | **15** | **9** | 24 | **15** | 0 |
| B without Tesla planned | winter | 11 | 13 | 11 | 24 | 13 | 0 |

(out of 24 departure hours each). "Unsafe": P1's plan, replayed in the real temperatures, drops below the 10 % reserve; it never strands the car.

- **Case A:** waiting never helps (P2 = P3 at every hour). The heat-aware planners matter because P1, which assumes 25 °C, is unsafe for 14 of 24 summer departures.
- **Case B:** for every hour where P2 has a plan, P3 has the same one; for every hour where P2 has none, P3 still finds a safe plan by waiting at a charger.
  Summer: departures 05:00–19:00 wait for the night (P3 arrives 06:00 the next morning).
  Winter: departures 16:00–05:00 wait for the **warmer** middle of the day, because the model's cold side makes the car use more
  energy at night (φ = 1.08 at 11 °C, cabin heating). That cold side comes from a car with a resistive heater (T07 calls it conservative),
  so the winter effect may be overstated.
- "P3 faster than P2" is 0 everywhere: on this corridor waiting never makes a trip *faster*, it makes trips *possible*. That matches the made-up corridor (T06 notes).

**The same two cases with 1 % steps** (the current default; `scenarios.py --battery-step 1`, `experiments/results/scenarios_1.csv`):

| Case | Day | P1 safe | P1 unsafe | P2 has a plan | P3 has a plan | P3 waits |
| --- | --- | --- | --- | --- | --- | --- |
| A all chargers | summer | 24 | 0 | 24 | 24 | 0 |
| A all chargers | winter | 24 | 0 | 24 | 24 | 0 |
| B without Tesla planned | summer | 0 | 0 | 0 | 0 | 0 |
| B without Tesla planned | winter | 0 | 0 | 0 | 0 | 0 |

With 1 % steps nothing separates the planners: in case A all three are always safe, and in case B nobody finds a plan (the rounding makes the 381 km leg look too long at every hour).
This run took 14 minutes, because in case B every search has to exhaust the 48 h horizon before it reports "no plan".

## Results to reproduce

```bash
python experiments/real_trip.py                  # the table above
python experiments/real_trip.py --all-hours      # every hour, summer
python experiments/real_trip.py --all-hours --day winter
python experiments/real_trip.py --battery-step 0.1 --no-tesla-planned --all-hours   # the trial
python experiments/scenarios.py                  # both charger cases, both days, every hour (about 3 min)
python tests/test_real_trip.py
```

## What is left

- Team decision on the rounding. The 0.1 % trial (above) shows waiting on the real corridor; if adopted, make 0.1 % the default and rerun T13's checks.
