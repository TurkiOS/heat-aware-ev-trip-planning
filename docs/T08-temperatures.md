# T08 — Temperatures (ERA5)

**Status:** done
**Last updated:** 2026-11-13

## What it is

The real hourly air temperatures along Riyadh–Jeddah, for one very hot July day and one January day.

**Done when:** the planner can look up T(segment, hour) for both days.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Register on the Copernicus Climate Data Store, accept the ERA5 licence, install `cdsapi` | Done (Mohammed's account; key in `.cdsapirc` at the repo root, gitignored) |
| 2 | Request ERA5 hourly 2 m temperature for July and January | Done: all of July 2025 and January 2025, 21–27° N, 38.5–47.5° E (also covers Taif and Madinah) |
| 3 | Nearest grid cell to each road segment's midpoint, every hour, in °C | Done: `src/temperature.py` (nearest 0.25° cell, linear between hours) |
| 4 | Save a table and a function the planner can call | Done: `data/temperature/era5_<date>.csv`, `days.csv`; `Temperatures.load("summer").tfun(lat, lon)`. The per-segment table `data/processed/temps_<season>.csv` is written by T09's build. |

## Files

| File | What it is |
| --- | --- |
| `data/temperature/era5.py` | `download` (needs `.cdsapirc`) and `build` (picks the days, writes the tables) |
| `data/temperature/raw/` | The two monthly ERA5 downloads (gitignored; `download` fetches them again) |
| `data/temperature/era5_<date>.csv` | One per day: every grid cell × 48 local hours (`date, local_hour, lat, lon, t_c`) |
| `data/temperature/days.csv` | Which day is `summer` and which is `winter`, with their corridor ranges |
| `src/temperature.py` | Loader and lookup for the planner (standard library only) |
| `tests/test_temperature.py` | Checks both days load, values are plausible, local time is right, and a cell's `Tfun` works in `drive_cost` |

## Choices

- **Year 2025.** It is the latest full year in ERA5. All of July and January was downloaded, so T16 can pick other days.
- **Days:** `summer` is the July day with the highest corridor-average daily maximum (a very hot day, as the plan asks).
  `winter` is the median January day by corridor-average daily mean (a typical winter day).
  "Corridor" means the OSRM route from T10, sampled every 10 km.
- **Local time.** ERA5 is in UTC. Saudi Arabia is UTC+3 with no daylight saving, so `local_hour` 0 is 00:00 Saudi time (21:00 UTC the day before).
- **48 hours per day.** That day and the next, because a trip that starts in the evening or waits for the night runs past midnight.
  The planner's horizon is 48 h.
- **Nearest cell, no spatial interpolation.** ERA5 is 0.25° (about 28 km). Road pieces are about 25 km (T09), so each piece gets its own cell.

## Results

Built from ERA5 2025 with `python data/temperature/era5.py build --year 2025`:

| Season | Day | Route cells, that day | Corridor mean | Hottest / coolest hour (local) |
| --- | --- | --- | --- | --- |
| summer | 2025-07-23 | 26.5 .. 44.5 °C | 36.4 °C | 15:00 / 06:00 |
| winter | 2025-01-12 | 10.9 .. 27.9 °C | 17.3 °C | 14:00 / 23:00 |

The first 24 hours at three places:

| Place | Summer | Winter |
| --- | --- | --- |
| Riyadh | 29.0 .. 44.2 °C (hottest 16:00) | 11.7 .. 16.9 °C |
| Jeddah | 30.9 .. 37.3 °C (hottest 13:00) | 20.9 .. 26.6 °C |
| Taif road (21.6 N, 40.3 E) | 29.5 .. 37.7 °C (hottest 13:00) | 14.1 .. 22.2 °C |

Jeddah is on the coast, so it changes least between seasons (48 h mean 33.9 vs 24.8 °C).
With Riyadh's summer cell, 100 km at 14:00 uses 25% of the battery (`drive_cost`).
`tests/test_temperature.py` passes, and the three earlier tests still pass.

## Licence and credit

ERA5: Hersbach et al. (2020), doi:10.24381/cds.adbb2d47, via the Copernicus Climate Data Store.
The report must say "Contains modified Copernicus Climate Change Service information 2025" (the licence's attribution line).

## What is left

- Using a different temperature on each road piece in the planner. Today `search` takes one `Tfun` for the whole trip.
  T11 must pass the temperature of each road (from `temps_<season>.csv` or `Temperatures.tfun(mid_lat, mid_lon)`) into `drive_cost`, and the charger's cell into `charge_time`.
