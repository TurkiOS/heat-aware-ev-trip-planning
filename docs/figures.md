# All figures, in report order

**Last updated:** 2026-11-29 (T19: six trips, planners P1–P3 only)

Every figure was redrawn and checked by eye. There is no overlapping text and no clipped labels, every number matches `experiments/results/`, and every figure that shows only Riyadh → Jeddah says so. All figures use one style (`experiments/figstyle.py`): each planner has the same colour, marker and line everywhere, and the figures still read in grey print.

| # | File | Script | What it shows | Main text or appendix |
| --- | --- | --- | --- | --- |
| 1 | `fig_network` | `fig_network.py` | The setting: all roads, 98 chargers, the long stretches without a charger, summer heat ([details](fig-network-map.md)) | main |
| 2 | `fig_compare` | `fig_compare.py` | **The headline: how often each planner gives a safe plan, on all six trips** | main |
| 3 | `fig_outcomes` | `fig_outcomes.py` | Riyadh → Jeddah: which departure hours fail, for each planner | main |
| 4 | `fig_waits` | `fig_waits.py` | Riyadh → Jeddah, case B: when and why P3 waits | main |
| 5b | `fig_trip_time_all` | `fig_trip_time_all.py` | Trip time of every planner on all six trips (summer, all chargers): who arrives when | main or appendix |
| 5 | `fig_trip_time` | `fig_trip_time.py` | Riyadh → Jeddah, summer: what safety costs in time | main or appendix |
| 6 | `fig_map` | `fig_map.py` | One plan on the map (14:00, summer), cases A and B | appendix |
| 7 | `fig_trips` + `table_trips.tex` | `fig_trips.py` | Per trip and season: failed departures, P3's waits | appendix (the table in the main text if space) |
| 8 | `fig_sensitivity` | `sensitivity.py --plot-only` | The result at 50 % and 150 % of our heat model | main or appendix |
| — | `table_search_speed.tex` | `search_speed.py` | A* against uniform-cost search: same answers, 94.6 % fewer states | main |

## Fig. 2 — Ours against the other approaches (new)

![compare](../figures/fig_compare.png)

P1 stands for the planners that ignore the day's heat, and P2 for time-dependent planners that cannot wait. Both run on the same roads, chargers, car and weather as ours, so only the idea differs. Each bar covers one trip's 96 departures (24 hours × 2 days × 2 charger cases).

| Planner | Safe | Below the 10 % reserve | No plan |
| --- | ---: | ---: | ---: |
| P1: ignores the heat | **28 %** (160 / 576) | 416 | 0 |
| P2: heat, no waiting | **55 %** (318 / 576) | 0 | 258 |
| P3: heat + waiting (ours) | **99.8 %** (575 / 576) | 0 | 1 |

- **P1 looks like it always has a plan, but 72 % of its plans break the safety reserve.** On the three Dammam trips that is every departure.
- **P2 is always safe but often has nothing to offer.** On the Dammam trips it has a plan for only 11–27 % of departures.
- **P3 is safe on all of them but one,** and that one departure (Jeddah → Dammam, case B, winter, 14:00) has no safe plan at all. P3 finds a plan whenever one exists (T13).
- **The safety does not cost speed:** wherever P2 has a plan, P3's is exactly as fast (318 of 318). The time P3 adds is waiting, and only where nothing else is safe.

## T19: six trips, P1–P3 only (2026-11-29)

- **Trips.** The six trips with no DC charger for longer than the car's range (to Abha, Jazan, Tabuk and Hail) were dropped from the whole project in T18, so every figure now shows the six trips that give results. On these six, every result is the same as before.
- **Planners.** The realistic-driver baselines B1 ("fill up") and B2 ("travel at night") were removed with `baselines.py` and `baselines_0.1.csv`; the comparison is P1, P2 and P3 only.

| Figure | Change |
| --- | --- |
| `fig_compare` | three panels (P1, P2, P3) instead of five |
| `fig_network` | six trips and cities; the map is the ERA5 box of the six trips, so there is no "outside the temperature data" grey |
| `fig_trips` | the six trips only (no impossible rows) |
| `fig_sensitivity` | the * note says the summer Dammam trips *almost* never have a safe plan at 150 % (P3 finds one on 8 of 144 departures) |
| all | redrawn; `FIG_MONO=1` also writes black-and-white copies to `figures/mono/` for the slides |

## What changed in this revision

| Figure | Change |
| --- | --- |
| `fig_compare` | **new**: the "ours against the others" figure |
| `fig_network` | new earlier today ([fig-network-map.md](fig-network-map.md)) |
| `fig_trip_time` | Case A has its own zoomed scale (9:45–10:15). On the shared 0–26 h scale the three lines were indistinguishable. The note "P2 and P3 are safe at no extra time" was no longer true on the T17 graph. It now says what the data shows: P1 is 15 min faster only at the five hours where its plan goes below the reserve. |
| `fig_outcomes`, `fig_waits` | Say "Riyadh → Jeddah", now that there are 12 trips. Fig. 4: grid lines no longer cut through the bars, and the "waits end" labels no longer touch the temperature curve. |
| `fig_sensitivity` | P3's rise at 150 % in summer is marked with *: no safe plan exists there (the summer Dammam trips), so it is not a P3 failure. Without the mark, it read as "P3 fails as often as P2". |
| `fig_map`, `fig_trips` | Checked, no change needed |

## Final-report check (2026-11-27)

Every figure was opened and read as a reviewer would. Fixes:

| Figure | Change |
| --- | --- |
| `fig_network` | The ERA5 download covers a box (16.5–29.6° N, 35.3–50.6° E), so the temperature stopped at a hard edge that looked like a drawing error. The parts of Saudi Arabia outside the box are now light grey, with a legend entry. The legend moved under the map, so it no longer covers the north-east. The Hail label no longer touches the dashed line. |
| `fig_trip_time` | Bold "Riyadh → Jeddah" title, as in Figs. 3–4. Both y labels now say "trip time", with units. |
| `fig_trip_time_all` | Less empty space between the legend and the panels. |
| `fig_trips` | A gap separates the six possible trips from the six impossible ones. "1055" is now "1,055". |
| `fig_sensitivity` | The y label is one line ("failed departures (%)"). The x label sits closer to the axis. |
| `fig_map` | Titles say "10 h" and "16 h" instead of "10.00 h" and "16.00 h". City names have a white outline, so "Jeddah" is readable over the roads. |
| `fig_compare`, `fig_outcomes`, `fig_waits` | Checked, no change needed |

## Run them all

```bash
for f in fig_network fig_compare fig_outcomes fig_trip_time fig_trip_time_all fig_map fig_trips; do .venv/bin/python experiments/$f.py; done
.venv/bin/python experiments/fig_waits.py              # about 1.5 min (reruns P3 for case B)
.venv/bin/python experiments/sensitivity.py --plot-only
```

## Trip time on all six trips (`fig_trip_time_all`, new)

![trip time all](../figures/fig_trip_time_all.png)

Summer day, all chargers, one panel per trip, all on one 0–35 h scale. Over all 575 departures where P3 has a plan (both days, both charger cases):

| Comparison | Result |
| --- | --- |
| P3 vs P2 | identical arrival time at all 318 departures where P2 has a plan; P3 waits only where P2 has none (257 departures) |
| P1 arrives earlier than P3 | 335 departures, **every one below the reserve**: by up to 30 min where P3 does not wait (78), by a median of 12 h where P3 waits for the cool night (257) |
| P1 arrives later than P3 | 21 departures, by up to 15 min |
| P1's promised arrival time | wrong on 248 departures: it arrives up to 45 min later than it planned, because it charges in heat it ignored. P2 and P3 arrive exactly when they planned (in our model) |

- **Top row (chargers close together):** all three take about the same time, and P2 and P3 are on the same line.
- **Bottom row (the 381 km stretch into or out of Dammam):** P3 waits for the night and takes up to about 33 h. P1 takes 7.5–14 h but goes below the reserve at every hour. P2 has a plan only at the few cool hours.
- **Waiting never shortens a trip in our results.** It turns a trip that is impossible now into a safe one later.
