# Task log

One file per project task: what the task is, its steps, what was done and what is left.

| Task | File | Status |
| --- | --- | --- |
| T06 — Code base | [T06-code-base.md](T06-code-base.md), [walkthrough](T06-code-walkthrough.md) | Done except code reading, AI note, adding Mohammed |
| T07 — Heat numbers | [T07-heat-numbers.md](T07-heat-numbers.md) | Done; HBKU page numbers still to add (full text blocked) |
| T08 — Temperatures | [T08-temperatures.md](T08-temperatures.md) | Done: ERA5 2025, summer 2025-07-23, winter 2025-01-12; per-road temperatures in the planner done in T11 |
| T09 — Road graph | [T09-road-graph.md](T09-road-graph.md) | Done: 945 km OSM graph, 72 chargers attached; no plan with open chargers only |
| T10 — Chargers | [T10-chargers.md](T10-chargers.md) | All candidates checked: 89 DC chargers (17 coming soon); attached to T09's graph |
| T11 — Real corridor | [T11-real-corridor.md](T11-real-corridor.md) | Done: P1, P2, P3 plan and replay real trips; battery now in 0.1 % steps; without Tesla's planned sites only P3 has a plan for 15/24 summer departures |
| T12 — Method write-up | [T12-method-writeup.md](T12-method-writeup.md) | Written (report §3, one figure); waiting for Mohammed's review |
| T13 — h₂ correctness | [T13-h2-correctness.md](T13-h2-correctness.md) | Paragraph and full argument written; A* = UCS on the real graph 48/48; waiting for Turki's review |
| T14 — Gate | [T14-gate.md](T14-gate.md) | Gate passed: 288 runs, no errors, A* = UCS on 5 real trips; T12/T13 reviews and professor questions open |
| T16 — Map, search speed, sensitivity | [T16-map-speed-sensitivity.md](T16-map-speed-sensitivity.md) | Done: map of P3's plan (both cases), A* vs UCS on 16 trips (85 % fewer states), conclusion holds at 50 % and 150 % heat effect; shared figure style (`figstyle.py`) |
| T15 — Main figures | [T15-main-figures.md](T15-main-figures.md) | Done: Fig. 2 outcomes (P1 fails 14/24 summer hours, P2 no plan on 15/24 without Tesla's sites, P3 safe at all 96), Fig. 3 trip time, Fig. 4 when P3 waits (summer: always until 22:00). Regenerated in T17 (now 16/24, until 22:15) |
| T17 — More trips | [T17-more-trips.md](T17-more-trips.md) | Done: 6 cities, 6 trips (736–1,328 km); P3 safe on 575/576 departures, P1 unsafe on every Dammam departure, P2 no plan on 16–23 of 24 there; graph fixes, same-time pruning; gate passed. Six trips with no DC charger were dropped in T18 |
| Fig. 1 — Network map | [fig-network-map.md](fig-network-map.md) | Done: the 6 trips' roads, 98 DC chargers (open, coming soon, Tesla planned), stretches of 370+ km without a charger, summer 15:00 temperature |
| All figures | [figures.md](figures.md) | Report order and one-line message per figure; new headline `fig_compare` (safe plans on the six trips: P1 28 %, P2 55 %, P3 99.8 %); revision of every figure; P1–P3 only since T19 |
| T18 — Presentation | [T18-presentation.md](T18-presentation.md) | `presentation/heat_aware_ev_talk.pptx`: 12 timed slides (about 8 min of notes, for a 10-min slot) plus a backup and references, black on white; built by `presentation/build_deck.js`. Also removed the six impossible trips from the whole project |
| T19 — Six trips, P1–P3 only | [T19-six-trips-p1-p3.md](T19-six-trips-p1-p3.md) | Done: merged `main` (Mohammed's figures and report draft) with T18; removed baselines B1/B2; network map, comparison and every figure on the 6 trips; report updated (99.8 % vs 28 % and 55 %; 94.6 % fewer states); gate passed |
| T20 — NeurIPS report | [T20-neurips-report.md](T20-neurips-report.md) | Report moved to the NeurIPS 2026 template (main text 10 pages; appendix with full proofs and how to reproduce; checklist filled in); English simplified; "no plan" claim corrected to "within the 48-hour limit" |

## Template for a new task

Copy this into `docs/Txx-short-name.md` and add a row to the table above.

```markdown
# Txx — Name

**Status:** to do / in progress / done
**Last updated:** YYYY-MM-DD

## What it is

One or two sentences from the plan.

**Done when:** the plan's completion check.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | ... | ... |

## What was done

- ...

## What is left

- ...
```
