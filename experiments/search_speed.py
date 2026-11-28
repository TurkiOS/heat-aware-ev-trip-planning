"""
T16 search-speed table: states explored and runtime, UCS vs A* (h2), on the
same real trips.

    python experiments/search_speed.py                       # every possible trip
    python experiments/search_speed.py --trip riyadh-jeddah  # one trip (repeatable)

Searches: P3 (real heat, waiting allowed, 0.1 % battery steps) leaving with
90 % at 02:00, 08:00, 14:00 and 20:00, on the summer and the winter ERA5
day, in both charger cases (T11): 16 per trip, on every trip of
data/trips.csv that is possible at all (T17; an impossible trip has no plan
and both searches would explore everything up to the 48 h horizon). UCS is
the same search with h = 0. Both use the same safe shortcut, so the only
difference is the heuristic. A* must return the same cost on every search.

Writes experiments/results/search_speed.csv (one row per search) and
figures/table_search_speed.tex (the report table, one row per trip).
"""
import argparse
import csv
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
import planner  # noqa: E402
from planner import ZERO_H, make_h2, search  # noqa: E402
from real_trip import B0, drop_tesla_planned  # noqa: E402
from roadgraph import climate, load_graph, trips  # noqa: E402
from scenarios import reachable_at_best  # noqa: E402

HOURS = [2, 8, 14, 20]
CASES = {"A": "all chargers", "B": "without Tesla planned"}


def timed(*args, **kw):
    s = time.perf_counter()
    p = search(*args, **kw)
    return p, time.perf_counter() - s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trip", action="append", help="only this trip (repeatable)")
    a = ap.parse_args()
    planner.set_battery_steps(10)
    rows, skipped = [], []
    for trip in a.trip or list(trips()):
        for case in CASES:
            g, info = load_graph(trip)
            if case == "B":
                drop_tesla_planned(g, info)
            O, D = info["origin"], info["destination"]
            if not reachable_at_best(g, O, D):
                skipped.append(f"{trip} case {case}")
                continue
            h = make_h2(g, D)
            for day in ("summer", "winter"):
                clim = climate(info, day)
                for hour in HOURS:
                    a_, ta = timed(g, O, D, B0, hour * 60, clim, h)
                    u, tu = timed(g, O, D, B0, hour * 60, clim, ZERO_H)
                    assert a_["cost"] == u["cost"], (trip, case, day, hour, a_["cost"], u["cost"])
                    waits = sum(w for k, w in a_["plan"] if k == "wait") if a_["plan"] else 0
                    rows.append(dict(trip=trip, case=case, day=day, depart_hour=hour,
                                     cost_min=a_["cost"], wait_min=waits,
                                     astar_states=a_["expansions"], ucs_states=u["expansions"],
                                     astar_s=round(ta, 3), ucs_s=round(tu, 3)))
                    r = rows[-1]
                    print(f"{trip:<16} {case} {day:6s} {hour:02d}:00  {str(r['cost_min']):>5} min  "
                          f"waits {waits:4d} min | A* {r['astar_states']:>10,} states {ta:6.2f} s | "
                          f"UCS {r['ucs_states']:>10,} states {tu:6.2f} s", flush=True)
    if skipped:
        print("skipped (no plan possible): " + ", ".join(skipped))
    out = HERE / "results" / "search_speed.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # report table: one row per trip (both cases, both days, 4 departure hours: 16 searches)
    lines = [r"\begin{tabular}{lrrrrr}", r"\toprule",
             r"Trip & \multicolumn{2}{c}{States explored} & Fewer & "
             r"\multicolumn{2}{c}{Runtime (s)} \\",
             r" & UCS & A* & & UCS & A* \\", r"\midrule"]
    print(f"\n{'trip':<16} | {'UCS states':>11} {'A* states':>10} {'fewer':>6} | "
          f"{'UCS s':>6} {'A* s':>6} | P3 waits")
    for trip in dict.fromkeys(r["trip"] for r in rows):
        sel = [r for r in rows if r["trip"] == trip]
        us = statistics.mean(r["ucs_states"] for r in sel)
        as_ = statistics.mean(r["astar_states"] for r in sel)
        ut = statistics.mean(r["ucs_s"] for r in sel)
        at = statistics.mean(r["astar_s"] for r in sel)
        nw = sum(r["wait_min"] > 0 for r in sel)
        fewer = 100 * (1 - as_ / us)
        print(f"{trip:<16} | {us:11,.0f} {as_:10,.0f} {fewer:5.1f}% | "
              f"{ut:6.2f} {at:6.2f} | {nw}/{len(sel)}")
        name = trip.replace("-", "--").title()          # riyadh-jeddah -> Riyadh--Jeddah
        lines.append(f"{name} & {us:,.0f} & {as_:,.0f} & {fewer:.1f}\\% & "
                     f"{ut:.2f} & {at:.2f} \\\\".replace(",", "{,}"))
    tot_u = sum(r["ucs_states"] for r in rows)
    tot_a = sum(r["astar_states"] for r in rows)
    lines += [r"\midrule",
              f"All & {statistics.mean(r['ucs_states'] for r in rows):,.0f} & "
              f"{statistics.mean(r['astar_states'] for r in rows):,.0f} & "
              f"{100 * (1 - tot_a / tot_u):.1f}\\% & "
              f"{statistics.mean(r['ucs_s'] for r in rows):.2f} & "
              f"{statistics.mean(r['astar_s'] for r in rows):.2f} \\\\".replace(",", "{,}"),
              r"\bottomrule", r"\end{tabular}"]
    print(f"\nall {len(rows)} searches: A* = UCS cost on every one; states UCS {tot_u:,} vs A* "
          f"{tot_a:,} ({100 * (1 - tot_a / tot_u):.1f}% fewer); runtime UCS "
          f"{sum(r['ucs_s'] for r in rows):.1f} s vs A* {sum(r['astar_s'] for r in rows):.1f} s")
    tex = ROOT / "figures" / "table_search_speed.tex"
    tex.write_text("% generated by experiments/search_speed.py; means over both charger cases, "
                   "both ERA5 days and departures "
                   + ", ".join(f"{h:02d}:00" for h in HOURS) + "\n" + "\n".join(lines) + "\n",
                   encoding="utf-8")
    print("wrote", out.relative_to(ROOT), "and", tex.relative_to(ROOT))


if __name__ == "__main__":
    main()
