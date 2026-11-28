# T09 — Road graph (OpenStreetMap)

**Status:** done
**Last updated:** 2026-11-13

> **T17 update (2026-11-24):** the graph now covers all 12 trips of `data/trips.csv` and each trip is planned on its own corridor. Charger places now sit on both carriageways of a divided highway (T09 reached Zalim on the right side by luck), so Riyadh → Jeddah is 926 km by road (the direct Zalim → Makkah road; T09 went via Taif). With open chargers only, Riyadh → Jeddah still has no plan on its corridor. Numbers below are T09's; see [T17](T17-more-trips.md).

## What it is

The real Riyadh–Jeddah roads as the planner's graph, with T10's chargers on it and a T08 temperature for every road piece.

**Done when:** the planner loads the graph and finds a plan from Riyadh to Jeddah on it.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Download motorway and trunk roads near the route from OSM (osmnx) | Done: one Overpass query, 25 km around T10's OSRM route |
| 2 | Simplify to a graph between the places that matter (origin, destination, chargers) | Done: `data/roads/build_graph.py build` |
| 3 | Cut roads into pieces of at most 15 minutes, with a midpoint for temperatures | Done |
| 4 | Attach T10's chargers (T10 step 5) | Done: 72 of 89 chargers, at 31 places |
| 5 | Write files the planner reads, and a loader | Done: `data/processed/*.csv`, `src/roadgraph.py` |

## Files

| File | What it is |
| --- | --- |
| `data/roads/build_graph.py` | `download` (OSM, needs osmnx) and `build` (writes `data/processed/`). How the graph is simplified is in its docstring. |
| `data/roads/raw/` | The OSM download (gitignored, 24 MB; `download` fetches it again) |
| `data/processed/nodes.csv` | `node_id, lat, lon, kind` (origin, destination, charger, waypoint) |
| `data/processed/edges.csv` | Each road piece once: `u, v, km, minutes, mid_lat, mid_lon, highway, name` |
| `data/processed/chargers_on_graph.csv` | `chargers.csv` plus `node_id` and `node_km` (distance to that node) |
| `data/processed/temps_summer.csv`, `temps_winter.csv` | `segment` (`u\|v`), `local_hour` (0–47), `t_c`: T08's cell at each piece's midpoint |
| `src/roadgraph.py` | `load_graph(statuses=...)` → the planner's `Graph` plus coordinates, midpoints and chargers per node. Standard library only. |
| `tests/test_roadgraph.py` | Size, piece length, chargers, temperature tables, and a plan with and without the coming-soon chargers |

## Choices

- **Motorway and trunk roads only (and their links).** These are the intercity roads. Smaller roads would make the graph much larger and only matter for city chargers.
- **Chargers within 5 km of such a road are attached; chargers within 5 km of each other share one place.**
  A city's many chargers would otherwise become many short roads, and each road is rounded up to a 15-minute slot.
- **Pieces of at most 15 minutes.** The planner rounds every road up to 15 minutes, so a piece just under 15 minutes loses little time.
  Each piece also gets its own temperature.
- **Drive times from OSM speed limits**, else 120 km/h motorway, 100 trunk, 60 / 50 for links.
- **Waiting is allowed only at chargers and the origin** (as before). Waypoints are just points on the road.

## Results

| | |
| --- | --- |
| Graph | 400 places (origin, destination, 31 charger places, 367 waypoints), 580 road pieces |
| Shortest route | 945 km (OSRM: 948 km) |
| Fastest route | 8.07 h of driving (8.25 h in 15-minute slots) |
| Chargers | 72 of 89 attached. Not attached: 14 off the corridor (Qassim, Madinah, Highway 65, Route 10), which the graph does not cover, and 3 city sites 6–9 km from a motorway or trunk road |

The planner (P3, start at 90%, one temperature for the whole trip: Riyadh's cell):

| Leave at | Summer (2025-07-23) | Winter (2025-01-12) |
| --- | --- | --- |
| 02:00 | 9.75 h, 4 charges | 9.75 h, 4 charges |
| 08:00 | 10.0 h, 4 charges | 9.75 h, 4 charges |
| 14:00 | 10.0 h, 3 charges | 9.75 h, 4 charges |
| 20:00 | 9.75 h, 4 charges | 9.75 h, 4 charges |

No waiting in any of these. A* expands about 2,700 states.

**With open chargers only there is no plan, in summer or winter.** The coming-soon chargers fill a 443 km gap with no open charger, and that is more than the car's range.
So every result on the real graph depends on the coming-soon sites (T10's decision to count them).

## Licence and credit

Road data © OpenStreetMap contributors, ODbL.

## What is left

- ~~T11: give each road piece its own temperature in `drive_cost`, instead of one Tfun for the whole trip.~~ Done in T11 (`roadgraph.climate`).
- If the off-corridor chargers matter (other routes via Qassim or Madinah), widen the download area and rebuild.
