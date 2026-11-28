# T14 — Gate: all three planners run every hour, summer and winter

**Status:** done (gate passed); the two reviews and the professor questions are still open
**Last updated:** 2026-11-19

> **T17 update (2026-11-24):** the gate now runs all 12 trips (3,456 runs) and passed; see `experiments/results/gate.txt` and [T17](T17-more-trips.md).

## What it is

The check that everything is ready for the experiments (T15 figures, T16 map, table and sensitivity).

**Done when:** all 144 runs finish without errors.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Run P1, P2, P3 for every departure hour (00:00–23:00), summer and winter, and replay every plan | Done: 288 runs (144 in case A), 260 plans, all replayed, no errors |
| 2 | Confirm A* still equals UCS on a few real-corridor trips | Done: 5 of 5 trips, including 3 in case B where P3 waits up to 12 h |
| 3 | Confirm T12 and T13 are reviewed | Not yet: T12 waits for Mohammed's review, T13 for Turki's (both docs say so; Notion shows T12 as Done) |
| 4 | Note anything missing | Below, and in Notion T14 Notes |
| 5 | Add "Questions for the professor" to Grading Essentials and send them | Written below; **not in Notion** (the workspace is out of free blocks) and **not sent** |

## How to run it

```bash
python experiments/gate.py        # about 2.5 minutes; writes experiments/results/gate.txt
```

The gate uses `experiments/scenarios.py` (T11), so its runs are exactly what T15 plots.
It runs both charger cases: **case A** (all chargers, the plan's 144 runs) and **case B** (without Tesla's planned sites, the 385 km gap), so 288 runs in all.

What it checks on every run:

- no errors, and every plan is replayed in the simulator under the real temperatures;
- nobody strands (battery below 0 %);
- P1 (assumes 25 °C) always has a plan;
- P2's and P3's plans, made with the real heat, replay safely in exactly the planned time (the planner and the simulator agree);
- P3 has a plan whenever P2 has one, and is never slower (P3 can do everything P2 can, plus wait);
- the rerun reproduces the committed `experiments/results/scenarios_0.1.csv` (all columns except run time);
- A* = UCS, with no consistency violations, on five real trips, three of them in case B, where P3 waits.

## Results

**Gate passed** (`experiments/results/gate.txt`, 2026-11-19, about 2.5 minutes).

- 288 runs finished, 144 of them in case A. 260 runs have a plan (the 28 without one are P2 in case B, which cannot cross the 385 km gap in daytime). Every plan was replayed.
- No run strands the car. P1 always has a plan. Every P2 and P3 plan replays safely in exactly the planned time. P3 has a plan whenever P2 does and is never slower.
- The rerun gives the committed `scenarios_0.1.csv` exactly (apart from run times), so T15 can plot that file directly.

Per case, day and planner (out of 24 departure hours; the same as T11):

| Case | Day | P1 safe | P1 unsafe | P2 has a plan | P3 has a plan | P3 waits | P3 faster than P2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A all chargers | summer | 10 | 14 | 24 | 24 | 0 | 0 |
| A all chargers | winter | 15 | 9 | 24 | 24 | 0 | 0 |
| B without Tesla planned | summer | 9 | 15 | 9 | 24 | 15 | 0 |
| B without Tesla planned | winter | 11 | 13 | 11 | 24 | 13 | 0 |

A* = UCS on real trips (P3, waiting allowed, 0.1 % steps, 0 consistency violations in every run):

| Case | Day | Leave | A* | UCS | P3 waits |
| --- | --- | --- | --- | --- | --- |
| A | summer | 14:00 | 585 min, 2,067 states | 585 min, 837,097 states | 0 |
| A | winter | 05:00 | 585 min, 2,256 states | 585 min, 888,236 states | 0 |
| B | summer | 02:00 | 600 min, 4,615 states | 600 min, 953,430 states | 0 |
| B | summer | 14:00 | 960 min, 456,262 states | 960 min, 1,648,156 states | 6 h |
| B | winter | 20:00 | 1,320 min, 1,005,996 states | 1,320 min, 2,332,385 states | 12 h |

When P3 has to wait, A* saves far less (2–4 times fewer states instead of about 400 times): h₂ cannot foresee waiting, so it explores every shorter wait first.

## Questions for the professor

Could not be added to Grading Essentials: the Notion workspace has used all its free blocks. Copy them there once there is room, or send them as they are.
**Not sent yet.** Once answered, shift the Schedule dates (T21 and T26 assume Dec 1 and Dec 15).

1. **Presentation:** what date and time is our slot, and how long is the talk (and the questions)?
2. **Report:** what is the deadline and the format? Is the USENIX two-column template with at most 10 pages fine (are references counted?), and do you want the code too?
3. **AI help:** must we acknowledge the use of AI assistants for code and writing, and if so, how and where?

## What is missing

- **Reviews:** T12 (Method) needs Mohammed's review; T13 (h₂ paragraph) needs Turki's. Neither blocks T15 or T16, but both block the report.
- **Professor questions:** not sent. The schedule (T21 Dec 1, T26 Dec 15) is still an assumption.
- **Notion is full:** the workspace has used its free blocks, so no new content can be added there (property changes such as Status and Notes still work).
- **For T15:** the "failure rate" metric needs one definition for P1, P2 and P3. Suggested: a departure hour fails if the planner has no plan, or its plan replays unsafe or stranded. With that, case A summer is 14/24 for P1 and 0/24 for P2 and P3.
