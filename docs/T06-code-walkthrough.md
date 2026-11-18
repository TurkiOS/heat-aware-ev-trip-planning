# T06 — Code walkthrough: `src/planner.py`

> **Changed since this walkthrough (T11, 2026-11-18):** the battery is now tracked in steps of 0.1 % (`BATTERY_STEPS = 10`), not whole percent. Where this guide says "whole percent", read "battery unit" (1 % / `BATTERY_STEPS`); plans, charge targets and the reserve are still given in percent. Temperatures can also differ by road piece and charger (`Climate`). See [T11-real-corridor.md](T11-real-corridor.md).

A guide to reading the prototype: the state, the actions, h₂, the pruning and the simulator.
Read it next to the code; each section names the functions it covers.

## 1. The model in one paragraph

The planner is an A* search over states `(node, battery %, time)`. The cost is elapsed minutes.
From each state it can drive a road, charge, or wait. Heat enters in two places: driving energy
is multiplied by `phi(T)`, and charging power drops when `T > 35 °C`. Temperature comes from a
function `Tfun(t)` of the clock time, so the same action costs a different amount at different
hours.

## 2. Vehicle and heat constants (top of the file)

| Name | Value | Meaning |
| --- | --- | --- |
| `CAP_KWH` / `UNIT` | 75 kWh / 0.75 kWh | Battery size; energy in 1 % of battery |
| `BASE_KWH_PER_KM` | 0.17 | Energy per km at 20–25 °C |
| `RESERVE` | 10 % | Battery must never go below this |
| `P_MAX_KW` | 150 kW | Fastest charging anywhere, used by h₂ |
| `CHARGE_TARGETS` | 50, 60, …, 100 % | Allowed "charge to" levels |
| `WAITS` | 15, 60, 120 min | Allowed waits (the docstring wrongly says 30/60/120) |
| `SLOT` | 15 min | Drive and charge times are rounded **up** to slots |
| `HORIZON_MIN` | 48 h | No plan may last longer |

**`phi(T)`** is a piecewise-linear energy multiplier (sourced in T07, see
[T07-heat-numbers.md](T07-heat-numbers.md)): 1.0 at 20–25 °C, 1.037 at 35 °C, 1.064 at 40 °C,
1.085 at 44 °C, 1.117 at 50 °C, and 1.089 at 10 °C, 1.177 at 0 °C in the cold.
(The prototype's placeholder had 1.30 at 45 °C.)

**`charge_power(b, T)`** is 150 kW below 80 %, then tapers linearly to 40 kW at 100 %.
It is multiplied by `charger_derate(T)`: 1.0 up to 40 °C, falling linearly to 0.51 at 50 °C.
`set_heat_model(...)` changes these numbers for the sensitivity test and clears the caches.

**`diurnal(t_min, t_max)`** builds `Tfun`: a smooth daily curve, coolest at 05:00 and hottest at
15:00. Time is minutes since midnight of day 0, so `t = 27*60` means 03:00 the next day.
`FLAT_25` is a constant 25 °C, used by planner P1.

## 3. The state

`(node, b, t)`: where the car is, battery as a whole percent, and clock time in minutes.

- Battery is an integer, and energy use is rounded **up** to whole percents. Rounding always
  goes the safe way, so the planner never promises more range than the model gives.
- In the tests, departures are on the hour and every step is a multiple of 15 min, so `t` is
  always on a 15-minute slot. The pruning in section 6 depends on this, so keep departure times
  on a slot in new experiments too.

## 4. The actions: `successors()`

| Action | Allowed when | New state | Cost |
| --- | --- | --- | --- |
| `("drive", v)` | `b − used ≥ RESERVE` | `(v, b − used, t + up(mins))` | `up(mins)` |
| `("charge", target)` | at a charger and `target > b` | `(node, target, t + dt)` | `dt = up(charge_time(...))` |
| `("wait", w)` | `allow_wait` and `g.can_wait(node)` | `(node, b, t + w)` | `w` |

Every action is dropped if it would end past the 48 h horizon. Without that limit, a trip with
no plan would loop through drive and charge forever.

- **`drive_cost(km, mins, t_start, Tfun)`** splits the drive into 5-minute pieces, averages
  `phi` over the temperatures the car actually meets, and converts kWh to whole percents
  (rounded up). Leaving at 14:00 and leaving at 21:00 cost different amounts.
- **`charge_time(b_from, b_to, t_start, Tfun)`** adds up the time for each 1 % using the power at
  that battery level and the temperature at that moment.
- Roads are driven at 110 km/h (`Graph.add_road`), so driving time does not depend on heat;
  only energy does.
- Waiting is allowed at chargers by default. `g.wait_places` can widen it; the corridor test
  also allows waiting at the start.

The goal test is `node == goal and b >= RESERVE`, checked when a state is **expanded**, not when
it is generated. That is what makes A* return the optimal cost.

## 5. The heuristic h₂: `make_h2()`

```
h2(v, b) = D(v) + max(0, Emin(v) − (b − RESERVE)·UNIT) / P_MAX_KW · 60
```

- `D(v)`: the least driving time from `v` to the goal, found by Dijkstra backwards from the goal.
- `Emin(v)`: the least energy from `v` to the goal at the best possible temperature (`PHI_MIN = 1.0`),
  found the same way.
- The second term is the energy the car is short of, charged at the fastest power anywhere.

**Why it never overestimates (admissible).** Any real plan drives at least `D(v)` minutes, because
road times are fixed and only get rounded up. It needs at least `Emin(v)` kWh, because no hour
is cheaper than `phi = 1.0`. Whatever the battery cannot cover above the reserve must be charged,
and charging is never faster than 150 kW.

**Why it is consistent** (h never drops by more than the step cost), action by action:
- *Wait:* `h` does not change, and the cost is `w ≥ 0`.
- *Charge:* `h` drops by at most `(target − b)·UNIT / 150 kW`, and the real charge takes at least
  that long because power never exceeds 150 kW.
- *Drive:* `D` drops by at most the road's minutes, which is no more than `up(mins)`. The energy
  term cannot drop, because the battery falls by at least the edge's minimum energy.

The optimality test checks both properties on every step of 60 random graphs: 0 violations.

## 6. The search and pruning: `search()`

Standard A* with a heap ordered by `f = g + h`. With `h = ZERO_H` it is uniform-cost search
(UCS). It returns the cost, the plan (a list of actions), and how many states it expanded.

**Dominance pruning** keeps the search small. A state `(node, b, t)` is skipped if the same place
was already expanded at an earlier or equal time with **at least as much** battery.

- `"safe"` (the default when waiting is allowed): prunes only at places where waiting is
  allowed. There, the earlier visit can wait until time `t` and be at least as well off, so
  nothing is lost. States reached *by* waiting are never pruned, because they are how the earlier
  visit carries on. The optimality test checks this against search with no pruning at all
  (`dominance=False`): the answer never changed.
- `"fifo"`: prunes everywhere. This is the classic "arriving earlier is never worse" assumption
  (the FIFO property). It is used for the P2 baseline and **can miss plans in the heat**, which is
  exactly what the 300 km counterexample shows.
- `False`: no pruning; used only to check the other two.

## 7. The three planners

| Planner | Temperature | Waiting | Call |
| --- | --- | --- | --- |
| P1 | 25 °C all day | no | `search(..., FLAT_25, h, allow_wait=False, dominance="fifo")` |
| P2 | real hourly | no | `search(..., Tfun, h, allow_wait=False, dominance="fifo")` |
| P3 (ours) | real hourly | yes | `search(..., Tfun, h)` |

## 8. The simulator: `simulate()`

Replays a plan under the **real** temperatures, starting at the real departure time. It recomputes
each drive's energy and each charge's time at the moment they actually happen. It reports:

- `ok = False` (stranded) if the battery goes below 0 %;
- `safe = False` if it ever goes below the 10 % reserve;
- `time`, the real trip time, and `lowest`, the lowest battery seen.

This is how P1 is judged: P1 plans as if it were 25 °C, and the simulator shows what happens in
the actual heat (in summer: never safe, stranded in 11 of 24 departure hours).

## 9. Things to know before changing the code

- `drive_cost` and `charge_time` are cached with `Tfun` as part of the key. The tests call
  `cache_clear()` between runs to keep memory down; do the same in new experiment scripts.
- `charge` to a target is only offered if `target > b`, and only the six targets in
  `CHARGE_TARGETS`. Finer targets give better plans but a bigger search.
- The corridor test's road, chargers and temperatures are invented. The real experiments will use
  OpenStreetMap roads, real chargers and ERA5 temperatures.

## 10. Check yourself

1. Why does the 300 km counterexample have no plan without waiting, but one with waiting?
2. Why is it safe to prune at a charger but not at a plain road node?
3. Why does h₂ use `PHI_MIN` and `P_MAX_KW` rather than the real temperature?
4. Why is the goal checked when a state is expanded, not when it is generated?
5. What would change if waits were 30/60/120 min, as the docstring says, instead of 15/60/120?

Answers: (1) from a full battery the car may use at most 90 %; leaving at 14:00 uses 96 %, but
after waiting 5 h it leaves at 19:00 in cooler air and fits;
(2) at a charger the earlier visit can wait until the later time, while on a plain road it cannot;
(3) to stay a lower bound at every hour; (4) otherwise A* could return a costlier plan found first;
(5) a waiting car could no longer reach every 15-minute slot, so "safe" pruning could lose plans.
