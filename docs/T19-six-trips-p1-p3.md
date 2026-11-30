# T19 — Six trips and P1–P3 only, everywhere

**Status:** done; waiting for Mohammed's review
**Last updated:** 2026-11-29

## What it is

Mohammed's `figures-revision` work (on `main`) was built on T17, so it still had the 12 trips and added two realistic-driver baselines, B1 ("fill up") and B2 ("travel at night"). Turki decided the project keeps only:

- the six trips that give results (T18 removed the six with no DC charger), and
- the three planners P1, P2 and P3.

**Done when:** no code, result, figure, doc, report text or slide uses the removed trips or B1/B2; every number in the report matches `experiments/results/`; the gate passes.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Branch `T19-six-trips-p1-p3` from `main`, merge `T18-presentation` (the 6-trip data and the slides) | Done; conflicts only in `docs/README.md` and the figure files (all redrawn) |
| 2 | Remove B1/B2: `experiments/baselines.py`, `results/baselines_0.1.csv`, their colours in `figstyle.py`, their panels in `fig_compare.py` | Done |
| 3 | `fig_network.py` for six trips: the map is the ERA5 box of the six trips; files read as UTF-8 (they failed on Windows) | Done |
| 4 | Redraw every figure, in colour and black and white (`FIG_MONO=1`) | Done |
| 5 | Rerun the scenarios on an idle laptop (fair runtimes) and the search-speed table | Done |
| 6 | Report: abstract, contributions, setup, results, discussion, conclusion | Done |
| 7 | Docs (`figures.md`, `fig-network-map.md`, T15, T17, READMEs) and the slides | Done |
| 8 | Gate | Done |
| 9 | Slides: the report's figures (in colour) and the report's content, checked slide by slide (see T18) | Done |

## What changed in the report (`report/main.tex`)

- **Trips:** "12 trips between 10 cities, six impossible" is now "six long intercity trips between six cities, 736–1,328 km". The network figure, its caption, the road graph (694 places, 926 road pieces) and the charger candidates (163) follow.
- **Planners:** B1 and B2 are gone from the planner list, the outcome table, the results ("Are heat-blind planners a straw man?"), the trip-time bullets, the discussion, the limitations and the conclusion. The headline is now 99.8 % (ours) against 28 % (P1) and 55 % (P2).
- **Numbers rerun on the six-trip graph:**
  - search-speed table: same answers on all 96 searches, 94.6 % fewer states (was 94.8 % on the 12-trip graph);
  - runtimes: P3 median 0.12 s, at most 6.7 s; P1 and P2 at most 0.17 s;
  - the same-time pruning example: Jeddah → Dammam, winter, noon, 3.3 million → 32,600 states (was 5.6 million → 38,600 on the 12-trip graph), same cost.
- Every other number in the report (575/576, 28 %, 55 %, 72 % below the reserve, the waits, the trip-time comparisons, the sensitivity test) is unchanged, because the results on the six trips are identical.

## Why the reruns

The results on the six trips did not change; only the run times and state counts did. The first rerun (T18) shared the laptop with other jobs and was 2–3× slower than usual, so its times were not fair. The scenarios were rerun alone (302 s, every result field identical to T18's) and the search-speed table too.

## What is left

- Mohammed's review. The B1/B2 analysis (the "straw man" answer) is in git history (`main`, commit `b60e7d8`) if we want it back.
