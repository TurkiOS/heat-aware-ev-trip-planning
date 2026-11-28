# T13 — Why A* with h₂ finds the best plan

**Status:** written; waiting for Turki's review
**Last updated:** 2026-11-18

> **T17 update (2026-11-24):** the safe shortcut now also skips, at places without waiting, a state reached at the same place and time with no more charge (never changes the optimal cost). `test_h2_real.py` still gives A* = UCS on 48/48, now with 27,174 vs 1,298,467 states (97.9 % fewer) in 3 min. See [T17](T17-more-trips.md).

## What it is

One paragraph for the report on why A* with h₂ returns the fastest plan. It is supporting evidence, not a contribution.
Below the paragraph are the full argument (for Turki's review) and the checks behind it.

**Done when:** Turki has reviewed it and we both agree.

## The paragraph (for the report)

> **Why the plan is optimal.** The planner's cost is the trip time, and its heuristic is
> h₂(v, b) = D(v) + max(0, E(v) − (b − r)) / P_max, where D(v) is the fastest driving time from v to Jeddah,
> E(v) is the least energy any route from v needs (at the most favourable temperature),
> b − r is the usable battery above the reserve, and P_max is the fastest charging power anywhere, at any temperature.
> Any real plan from v must drive at least D(v), and must charge at least the missing energy E(v) − (b − r) at a power no higher than P_max;
> waiting only adds time. So h₂ never overestimates the remaining time (it is admissible).
> It is also consistent: one step never lowers h₂ by more than that step's time, because driving an edge uses at least as much energy and time as E and D assume for it, and charging adds energy no faster than P_max.
> With a consistent heuristic, A* graph search returns an optimal solution (Russell and Norvig, 2020, Section 3.5.2).
> The planner also skips a state when the same charger was already reached earlier with at least as much battery;
> this keeps optimality because the earlier visit can wait until the later time and then do anything the later one can.
> As a check, A* returned exactly the uniform-cost-search answer on 60 random graphs and on the real Riyadh–Jeddah graph at 48 departure times on both ERA5 days.
> In all of these runs no step broke consistency, and A* expanded 74% fewer states on the random graphs and 99.7% fewer on the real one.
> The plan is optimal within the model's steps: 15-minute time slots, battery in 0.1% steps, charge targets of 50–100% in steps of 10, waits of 15, 60 or 120 minutes, and a 48-hour horizon.

Reference: S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Pearson, 2020, Section 3.5.2 (A* search: admissible and consistent heuristics).
**Check:** if the course uses a different textbook, swap the reference. The argument does not change.

## The full argument (for review)

Notation, all from `src/planner.py`:

- State (v, b, t): place, battery %, time in minutes. Cost = elapsed time.
- Goal: reach the destination with b ≥ r = `RESERVE` (10%). Every drive must also leave b ≥ r.
- D(v) = fastest driving time from v to the goal (reverse Dijkstra on edge minutes).
- E(v) = least driving energy from v to the goal, in kWh, with every edge at `BASE_KWH_PER_KM × km × PHI_MIN`.
  This route may differ from the fastest one, and that is fine (see below).
- h₂(v, b) = D(v) + max(0, E(v) − (b − r)·U) / P_max × 60, with U = 0.75 kWh per percent and P_max = `P_MAX_KW` = 150 kW (`make_h2`).

**1. h₂ is admissible (never overestimates).** Take any plan from (v, b, t) to the goal.
Its time is driving time + charging time + waiting time.

- *Driving:* the plan drives some route from v to the goal. Each edge is charged `up(minutes)` ≥ minutes, so driving time ≥ D(v).
- *Charging:* driving an edge uses `ceil(BASE × km × avg φ / (U / S))` battery units of 1/S percent (S = `BATTERY_STEPS` = 10, so 0.1 %), and avg φ ≥ `PHI_MIN` (φ is a piecewise-linear table, so its minimum over the table is its minimum anywhere).
  So the route uses at least E(v) kWh. The plan starts with (b − r)·U usable kWh and must end at or above the reserve, so it must charge at least E(v) − (b − r)·U kWh.
  `charge_power(b, T)` = vehicle taper × charger derating, both ≤ 1 × P_max, and `charge_time` and `up` only round up. So charging time ≥ that energy / P_max.
- *Waiting* is ≥ 0.

The driving bound and the charging bound hold for the same plan, so their sum is a lower bound on its time. That sum is h₂.
If the goal cannot be reached from v at all, D(v) = ∞ and h₂ = ∞, which is also correct.

**2. h₂ is consistent.** For every step s → s′ with time c, h₂(s) ≤ c + h₂(s′):

- *Drive* u → v, using e% of battery and c = `up(minutes)`:
  D(u) ≤ minutes + D(v) ≤ c + D(v) (Dijkstra).
  E(u) ≤ e_lb + E(v), where e_lb ≤ e·U is that edge's energy at `PHI_MIN`.
  So the missing energy at v, E(v) − (b − e − r)·U, is at least E(u) − (b − r)·U, the missing energy at u. The charging term never drops after a drive.
- *Charge* from b to b′ in c minutes: D is unchanged, and the missing energy drops by at most (b′ − b)·U, which takes at least (b′ − b)·U / P_max of charging. That is ≤ c.
- *Wait* c minutes: h₂ is unchanged and c > 0.

`tests/test_optimality.py` and `tests/test_h2_real.py` check this inequality on every step generated (`check_consistency=True`).

**3. A* is then optimal.** `search` is A* graph search with a closed set. It stops when it *expands* a goal state, not when it generates one.
All step costs are positive (at least one 15-minute slot), and there are finitely many states (48 h horizon, 0.1 % battery steps, 15-minute slots).
A consistent heuristic makes f non-decreasing along every path, so the first goal state expanded has the least cost (Russell and Norvig, 2020, Section 3.5.2).

**4. The pruning keeps optimality.** With waiting allowed, `search` skips a state (v, b, t) at a wait place (a charger or the origin)
if it already expanded (v, b*, t*) with b* ≥ b and t* ≤ t (`dominance="safe"`). Any plan from the skipped state can be copied from the kept one at no extra time:

- First wait t − t* (a multiple of 15, so 15-minute waits reach it exactly). Now the copy is at (v, b*, t).
- *Drive:* same edge, same start time, so the same energy and time; the battery stays ≥ the original's.
- *Charge to X:* if b* ≥ X, wait instead for the same number of minutes (this is a charger, so waiting is allowed).
  If b* < X, charge from b* to X. This finishes no later than the original, which first has to charge from b to b*, as long as charging is FIFO (starting later never finishes earlier).
  Then wait the difference.
- *Wait:* the same.

FIFO holds when a 1% charging step never gets shorter by more than the time that passed, which needs the temperature to change slowly.
On the real data it holds at every charger, both days, every 5 minutes, at every battery %. `tests/test_h2_real.py` checks it.
The copy reaches the goal at the same time with at least as much battery, so the best cost is unchanged.
States reached by waiting are never pruned, so the copy itself is not cut off.

**Two things the code relies on (the tests cover both):**

- Every charger must be a wait place (`g.wait_places ⊇ g.chargers`). `load_graph` and the tests set wait places = chargers + origin.
- h₂ must be rebuilt (`make_h2`) after `set_heat_model()` if the change could lower `PHI_MIN`. Today `PHI_MIN` = 1.0 at 20–25 °C for any hot penalty ≥ 0, so T16's sensitivity runs are safe.

**What "optimal" does not cover.** The plan is the best one *in the model*: 15-minute slots (each edge and charge rounded up), battery in 0.1 % steps, charge targets 50, 60, …, 100%, waits of 15, 60 or 120 minutes, the 48 h horizon, and the φ and charging numbers from T07.
A finer model (any charge target, any wait) could find a slightly faster real trip.
Baseline P2's `dominance="fifo"` pruning is *not* safe in heat, on purpose: it is the classic "arriving earlier is never worse" assumption we compare against.

## Evidence

| Check | Where | Result |
| --- | --- | --- |
| A* cost = UCS cost, 60 random graphs, random heat days | `tests/test_optimality.py` (whole percent) and `tests/test_optimality.py 0.1` | Both: 60/60, 0 consistency violations, 0 overestimates at the start, pruning changed the cost 0 times. 74% fewer states at 0.1 % (8,084 vs 31,029), 76% at whole percent |
| A* cost = UCS cost on the real graph (T09), ERA5 summer and winter (T08), every departure hour | `tests/test_h2_real.py` | 48/48, 0 consistency violations; 99.7% fewer states (109,822 vs 40,558,655). Rerun 2026-11-18 with 0.1 % battery steps and per-road-piece temperatures (T11); 17 min |
| Pruning off vs on, real graph | `tests/test_h2_real.py` | same cost at every hour tested |
| Charging is FIFO at every charger, both days | `tests/test_h2_real.py` | holds everywhere |

## What is left

- Turki reviews the paragraph and the argument (Notion T13).
- Confirm the course textbook for the reference.
