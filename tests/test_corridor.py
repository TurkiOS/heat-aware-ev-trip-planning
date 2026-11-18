"""Corridor-scale test: a made-up 950 km Riyadh-Jeddah-like highway.

Nodes every ~25 km, chargers at realistic sparse spacing (one 300 km gap),
plus an alternative road with its own charger. Plans with P1, P2, P3 for every
departure hour, then replays each plan under the real temperatures.
NOTE: road, chargers and temperatures are invented for this feasibility check;
the real project uses OpenStreetMap, real chargers and ERA5.

P1: assumes 25 C, no waiting, keeps only the earliest arrival per place
P2: real hourly heat, no waiting, keeps only the earliest arrival per place
    (the classic "arriving earlier is never worse" assumption)
P3: real hourly heat, may wait at chargers (ours)
"""
import time
import _path  # noqa: F401  (puts src/ on the import path)
from planner import *

# These made-up graphs check the algorithm, not the real model, so they keep
# whole-percent battery steps (0.1 % makes UCS here about 50x slower; the
# 0.1 % run of test_optimality also passes, see docs/T13-h2-correctness.md).
# Pass a step to override, e.g. "python tests/test_optimality.py 0.1".
import sys  # noqa: E402
set_battery_steps(round(1 / float(sys.argv[1])) if len(sys.argv) > 1 else 1)

g = Graph()
main = list(range(0, 951, 25))
if main[-1] != 950:
    main.append(950)
for a, b in zip(main, main[1:]):
    g.add_road(f"km{a}", f"km{b}", b - a)
g.add_road("km575", "alt_town", 110)          # alternative road with a charger
g.add_road("alt_town", "km775", 115)
g.chargers = {f"km{k}" for k in [0, 125, 250, 550, 700, 825]} | {"alt_town"}
START, GOAL, B0 = "km0", "km950", 90
g.wait_places = g.chargers | {START}
h = make_h2(g, GOAL)
print(f"graph: {len(g.nodes())} places, {sum(len(v) for v in g.edges.values())//2} roads, "
      f"{len(g.chargers)} chargers; longest gap between chargers 300 km\n")


def outcome(p, t0, Tfun):
    if p["plan"] is None:
        return "no plan", None
    r = simulate(g, p["plan"], START, B0, t0, Tfun)
    if not r["ok"]:
        return "STRANDED", None
    if not r["safe"]:
        return f"UNSAFE ({r['lowest']}%)", r["time"]
    return "ok", r["time"]


for season, Tfun in [("SUMMER (31-46 C)", diurnal(31, 46)),
                     ("WINTER (12-24 C)", diurnal(12, 24))]:
    print(season)
    print(" dep | P1 (25 C, no wait)       | P2 (heat, no wait)       | P3 ours   | waits | A* states | UCS states")
    tally = {n: {"ok": 0, "unsafe": 0, "stranded": 0, "no plan": 0, "extra": []}
             for n in ["P1", "P2"]}
    a_exp = u_exp = waits = 0
    a_t = u_t = 0.0
    for hour in range(24):
        t0 = hour * 60
        drive_cost.cache_clear(); charge_time.cache_clear()
        p1 = search(g, START, GOAL, B0, t0, FLAT_25, h, allow_wait=False, dominance="fifo")
        p2 = search(g, START, GOAL, B0, t0, Tfun, h, allow_wait=False, dominance="fifo")
        s = time.time(); p3 = search(g, START, GOAL, B0, t0, Tfun, h); a_t += time.time() - s
        s = time.time(); u3 = search(g, START, GOAL, B0, t0, Tfun, ZERO_H); u_t += time.time() - s
        assert p3["cost"] == u3["cost"], (hour, p3["cost"], u3["cost"])
        a_exp += p3["expansions"]; u_exp += u3["expansions"]
        waited = bool(p3["plan"]) and any(k == "wait" for k, _ in p3["plan"])
        waits += waited
        r3 = simulate(g, p3["plan"], START, B0, t0, Tfun) if p3["plan"] else None
        assert r3 is None or r3["safe"]
        row = f" {hour:02d}  |"
        for name, p in [("P1", p1), ("P2", p2)]:
            label, real = outcome(p, t0, Tfun)
            key = ("unsafe" if label.startswith("UNSAFE") else
                   "stranded" if label == "STRANDED" else label)
            tally[name][key] += 1
            if key == "ok":
                tally[name]["extra"].append(real - p3["cost"])
                label = f"ok {real/60:4.1f}h"
            elif real:
                label += f" {real/60:4.1f}h"
            row += f" {label:<24} |"
        row += f" {p3['cost']/60:5.1f}h   | {'yes' if waited else ' - ':^5} | {p3['expansions']:9,} | {u3['expansions']:9,}"
        print(row)
    for name in ["P1", "P2"]:
        t = tally[name]
        avg = sum(t["extra"]) / len(t["extra"]) / 60 if t["extra"] else 0
        print(f"  {name}: safe {t['ok']}/24, unsafe (below 10% reserve) {t['unsafe']}/24, "
              f"stranded {t['stranded']}/24, no plan {t['no plan']}/24; "
              f"when safe, {avg:+.1f} h vs P3")
    print(f"  P3: safe 24/24, waits at a charger in {waits}/24 departure hours")
    print(f"  search effort: A* {a_exp:,} states in {a_t:.2f}s  vs  UCS {u_exp:,} states in {u_t:.2f}s\n")
