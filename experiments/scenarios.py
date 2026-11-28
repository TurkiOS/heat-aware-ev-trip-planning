"""
The trips of data/trips.csv, each in the two charger cases, side by side.

    python experiments/scenarios.py                       # every trip, 0.1 % battery steps
    python experiments/scenarios.py --trip riyadh-jeddah  # one trip (repeatable)
    python experiments/scenarios.py --battery-step 1
    python experiments/scenarios.py --jobs 2              # 2 processes (up to about 3 GB RAM each)

  Case A, all chargers:          open + coming soon, Tesla's planned sites included
  Case B, without Tesla planned: open + coming soon, Tesla's six planned sites
                                 left out (on Riyadh-Jeddah the 381 km gap
                                 Al Quwayiyah -> Zalim is back)

For each trip, case, ERA5 day (summer, winter) and departure hour (0-23), P1,
P2 and P3 plan the trip and every plan is replayed under the real
temperatures (as in real_trip.py). Every run goes to
experiments/results/scenarios_<step>.csv (one row per trip, case, day, hour
and planner), and a summary is printed.

A trip that cannot be done even at the best temperature with full charges
(a gap between chargers longer than the car's range) has no plan for any
planner at any hour; its searches are skipped (they would explore every state
up to the 48 h horizon) and its rows say "no plan".
"""
import argparse
import csv
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import planner  # noqa: E402
from planner import make_h2  # noqa: E402
from real_trip import B0, drop_tesla_planned, plan_all, verdict  # noqa: E402
from roadgraph import climate, load_graph, trips  # noqa: E402

CASES = {"A": "all chargers", "B": "without Tesla planned"}
DAYS = ("summer", "winter")
COLS = ["trip", "case", "day", "battery_step", "depart_hour", "planner", "planned_h", "replayed_h",
        "lowest_pct", "verdict", "waits", "wait_min", "charges", "states", "seconds"]


def reachable_at_best(g, O, D, b0=B0):
    """Can the car get from O to D at all, ignoring time? Every drive at the
    best temperature (phi = PHI_MIN), a full charge at every charger. If not,
    no planner has a plan at any hour."""
    usable = (100 - planner.RESERVE) * planner.UNIT      # kWh from 100 % down to the reserve
    best = {O: (b0 - planner.RESERVE) * planner.UNIT}    # node -> most kWh above the reserve
    stack = [O]
    while stack:
        u = stack.pop()
        left = usable if u in g.chargers else best[u]
        for v, km, _ in g.edges.get(u, []):
            rest = left - planner.BASE_KWH_PER_KM * km * planner.PHI_MIN
            if rest >= 0 and rest > best.get(v, -1.0):
                best[v] = rest
                stack.append(v)
    return D in best


def reachable_in_time(g, O, D, clim, t0, b0=B0):
    """Can a heat-aware planner (P2, P3) reach D from O within the 48 h
    horizon, under the real temperatures clim? A relaxation of the search:
    the same drives (same battery use, same 15-min slots, same reserve),
    waiting wherever the planner may wait, but charging is instant and always
    to 100 %. Every state a real plan reaches is matched here by the same
    place and time with at least as much battery, so False proves that no
    plan exists (P3's search would otherwise explore every state up to the
    horizon first, which on the long trips takes millions of states)."""
    S, slot = planner.BATTERY_STEPS, planner.SLOT
    last = planner.HORIZON_MIN // slot
    full, floor = 100 * S, planner.RESERVE * S
    best = [dict() for _ in range(last + 1)]          # slot -> {node: most battery}
    best[0][O] = b0 * S
    for k in range(last + 1):
        for u, b in best[k].items():
            if u == D:
                return True
            if u in g.chargers:
                b = full
            t = t0 + k * slot
            if g.can_wait(u) and k < last and b > best[k + 1].get(u, -1):
                best[k + 1][u] = b
            for v, km, mins in g.edges.get(u, []):
                k2 = k + planner.up(mins) // slot
                rest = b - planner.drive_cost(km, mins, t, planner.edge_T(clim, u, v))
                if k2 <= last and rest >= floor and rest > best[k2].get(v, -1):
                    best[k2][v] = rest
    return False


def longest_gap(g, info):
    """The trip's unavoidable gap: over all routes from origin to destination
    that stop only at chargers, the one whose longest leg (road km between two
    stops) is shortest. Returns (km, from, to) of that leg. The trip is
    possible at all only if this leg fits in the car's range."""
    import heapq

    def dist_from(s):
        d, pq = {s: 0.0}, [(0.0, s)]
        while pq:
            x, u = heapq.heappop(pq)
            if x > d[u]:
                continue
            for v, km, _ in g.edges.get(u, []):
                if x + km < d.get(v, float("inf")):
                    d[v] = x + km
                    heapq.heappush(pq, (x + km, v))
        return d

    O, D = info["origin"], info["destination"]
    stops = [O, D] + sorted(g.chargers - {O, D})
    dist = {s: dist_from(s) for s in stops if s != D}
    best, prev, pq = {O: 0.0}, {}, [(0.0, O)]
    while pq:                                       # minimax path over the stops
        m, u = heapq.heappop(pq)
        if m > best[u] or u == D:
            continue
        for v in stops:
            if v != u and v in dist[u] and max(m, dist[u][v]) < best.get(v, float("inf")):
                best[v], prev[v] = max(m, dist[u][v]), u
                heapq.heappush(pq, (best[v], v))
    if D not in best:
        return float("inf"), None, None
    path = [D]
    while path[-1] != O:
        path.append(prev[path[-1]])
    path.reverse()
    return max((dist[a][b], a, b) for a, b in zip(path, path[1:]))


def run_case(trip, case, g, info, step):
    rows = []
    h = make_h2(g, info["destination"])
    possible = reachable_at_best(g, info["origin"], info["destination"])
    for day in DAYS:
        clim = climate(info, day)
        for hour in range(24):
            planner.drive_cost.cache_clear()       # the caches only grow (memory);
            planner.charge_time.cache_clear()      # results are the same without them
            if possible:
                res = plan_all(g, info, clim, hour * 60, h)
            else:
                res = {n: {"plan": None, "expansions": 0, "seconds": 0.0}
                       for n in ("P1", "P2", "P3")}
            for name, p in res.items():
                row = dict(trip=trip, case=case, day=day, battery_step=step, depart_hour=hour,
                           planner=name, verdict=verdict(p), states=p["expansions"],
                           seconds=round(p["seconds"], 2))
                if p["plan"] is not None:
                    r = p["replay"]
                    row.update(planned_h=round(p["cost"] / 60, 2),
                               replayed_h=round(r["time"] / 60, 2), lowest_pct=r["lowest"],
                               waits=sum(1 for k, _ in p["plan"] if k == "wait"),
                               wait_min=sum(w for k, w in p["plan"] if k == "wait"),
                               charges=sum(1 for k, _ in p["plan"] if k == "charge"))
                rows.append(row)
        print(f"  {trip:<16} case {case}, {day}: "
              f"{'done' if possible else 'no plan possible (a gap between chargers is too long)'}",
              flush=True)
    return rows


def _one(job):
    """One trip and charger case (a worker process for run(jobs > 1))."""
    trip, case, step, heat = job
    planner.set_battery_steps(round(1 / step))
    planner.set_heat_model(**heat)                 # the caller's (sensitivity test)
    planner.drive_cost.cache_clear()               # caches only grow; results unchanged
    planner.charge_time.cache_clear()
    g, info = load_graph(trip)
    if case == "B":
        drop_tesla_planned(g, info)
    return run_case(trip, case, g, info, step)


def run(step, which=None, jobs=1):
    """All runs for the trips in `which` (default: every trip in data/trips.csv),
    in `jobs` processes (the rows come back in the same order either way)."""
    planner.set_battery_steps(round(1 / step))
    heat = dict(hot_penalty_44=planner.HOT_PENALTY_44, derate_start_c=planner.DERATE_START_C,
                derate_full_c=planner.DERATE_FULL_C, derate_min=planner.DERATE_MIN)
    work = [(trip, case, step, heat) for trip in (which or list(trips())) for case in CASES]
    if jobs > 1:
        import multiprocessing
        with multiprocessing.Pool(jobs, maxtasksperchild=1) as pool:   # fresh memory per task
            parts = pool.map(_one, work, chunksize=1)
    else:
        parts = [_one(w) for w in work]
    planner.set_battery_steps(round(1 / step))
    return [r for part in parts for r in part]


def summary(rows):
    print(f"\n{'trip':<16} {'case':<26} {'day':<7} | {'P1 safe':>7} {'P1 unsafe':>9} "
          f"{'P1 no plan':>10} | {'P2 plan':>7} | {'P3 plan':>7} {'P3 waits':>8} | "
          f"{'P3 faster than P2':>17}")
    for trip in dict.fromkeys(r["trip"] for r in rows):
        for case, label in CASES.items():
            for day in DAYS:
                sel = [r for r in rows if r["trip"] == trip and r["case"] == case and r["day"] == day]
                if not sel:
                    continue
                by = {(r["depart_hour"], r["planner"]): r for r in sel}
                p1 = [by[(hr, "P1")]["verdict"] for hr in range(24)]
                p2 = [by[(hr, "P2")] for hr in range(24)]
                p3 = [by[(hr, "P3")] for hr in range(24)]
                faster = sum(1 for a, b in zip(p2, p3) if "planned_h" in a and "planned_h" in b
                             and b["planned_h"] < a["planned_h"])
                print(f"{trip:<16} {case + ' ' + label:<26} {day:<7} | {p1.count('safe'):7d} "
                      f"{sum(v.startswith('unsafe') or v.startswith('STRANDED') for v in p1):9d} "
                      f"{p1.count('no plan'):10d} | {sum('planned_h' in r for r in p2):7d} | "
                      f"{sum('planned_h' in r for r in p3):7d} "
                      f"{sum(bool(r.get('waits')) for r in p3):8d} | {faster:17d}")
    print("(out of 24 departure hours each)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--battery-step", type=float, default=0.1)
    ap.add_argument("--trip", action="append", help="only this trip (repeatable)")
    ap.add_argument("--jobs", type=int, default=1, help="processes (one trip and case each)")
    a = ap.parse_args()
    name = f"scenarios_{a.battery_step:g}" + ("_" + "_".join(a.trip) if a.trip else "")
    out = HERE / "results" / f"{name}.csv"
    out.parent.mkdir(exist_ok=True)
    print(f"{len(a.trip or trips())} trips x 2 charger cases, battery step {a.battery_step:g} %, "
          f"start at {B0} %")
    s = time.time()
    rows = run(a.battery_step, a.trip, a.jobs)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    summary(rows)
    print(f"\nWrote {out.relative_to(HERE.parent)} ({len(rows)} runs, {time.time() - s:.0f} s)")


if __name__ == "__main__":
    main()
