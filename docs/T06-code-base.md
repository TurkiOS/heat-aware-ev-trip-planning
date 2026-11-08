# T06 — Code base

**Status:** done except step 4 (code reading) and step 5 (AI note, if required)
**Last updated:** 2026-11-08

Turki is doing Mohammed's part of this task: the clone-and-run check and the code reading.

## What it is

The project's code base, starting from the working prototype (`planner.py` and three tests).

**Done when:** Mohammed can clone the repo and all three tests pass.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Private GitHub repo with `src/`, `data/`, `experiments/`, `figures/`, `tests/`; add Mohammed | Repo and folders done. Adding Mohammed as a collaborator is still to do (Settings → Collaborators), so he can work in the repo later. |
| 2 | Put `planner.py` in `src/` and the three tests in `tests/` | Done |
| 3 | Run the 300 km example, the 60-graph A* = UCS check and the corridor test | Done; all three pass, also from a fresh clone of the GitHub repo |
| 4 | Read the code: state, actions, h₂, simulator | Turki, with [T06-code-walkthrough.md](T06-code-walkthrough.md); to do |
| 5 | If the course requires it, add a note acknowledging AI help with the prototype | To do: check the course policy |

## What was done

- `src/planner.py`: the prototype, unchanged.
- `tests/test_counterexample.py`, `tests/test_optimality.py`, `tests/test_corridor.py`: the three tests.
  Each imports `tests/_path.py`, which puts `src/` on the import path.
- The counterexample and optimality tests only printed their results, so they could not fail.
  Both now end with `assert` checks; a failed check exits with an error.
- `README.md` has a Tests section with the three commands. Only Python 3 is needed, no packages.
- `LICENSE`: MIT, Turki Alsuhaibani and Mohammed Balkhair.

## Results (2026-11-08)

| Test | Result |
| --- | --- |
| 300 km counterexample | Leaving at 14:00 uses 96% of the battery (too much). The no-wait planner (P2) finds no plan. Ours (P3) waits 5 h, leaves at 19:00 and arrives after 480 min. |
| 60 random graphs | A* cost = UCS cost on 60/60 (51 feasible). Pruning never changed the answer. h₂: 0 overestimates, 0 consistency violations. A* expanded 73% fewer states (8,268 vs 30,447). |
| 950 km corridor, summer (31–46 °C) | P1 (25 °C, no wait): safe 0/24 (13 below reserve, 11 stranded). P2 (heat, no wait): safe 15/24, no plan for departures 07:00–15:00. P3: safe 24/24, waits in exactly those 9 hours. A* 48,934 states vs UCS 540,859. |
| 950 km corridor, winter (12–24 °C) | P1: safe 15/24 (9 below reserve). P2 and P3: safe 24/24, P3 never waits. A* 7,020 states vs UCS 458,680. |

## Notes for the code reading (step 4)

- The `planner.py` docstring says waits are 30/60/120 min, but the code uses `WAITS = [15, 60, 120]`.
- In the corridor, whenever P2 finds a plan it is as fast as P3. Here waiting makes trips possible
  rather than faster; worth stating in the report.
- Road, chargers and temperatures in the corridor test are invented. The real experiments will use
  OpenStreetMap, real chargers and ERA5.

## How to run

```bash
git clone https://github.com/TurkiOS/heat-aware-ev-trip-planning.git
cd heat-aware-ev-trip-planning
python tests/test_counterexample.py
python tests/test_optimality.py
python tests/test_corridor.py
```
