"""T11 check: the three planners on the real Riyadh-Jeddah corridor.

Real graph and chargers (T09/T10), ERA5 summer day (T08) with each road piece
at its own ERA5 cell and each charger at its own cell (planner.Climate).
P1, P2 and P3 each plan the trip leaving at 14:00, and each plan is replayed
in the simulator under the real temperatures. Takes a few seconds.
"""
import _path  # noqa: F401  (puts src/ on the import path)
from planner import (FLAT_25, ZERO_H, Climate, drive_cost, make_h2, search,
                     simulate)
from roadgraph import climate, load_graph

g, info = load_graph()
O, D = info["origin"], info["destination"]
clim = climate(info, "summer")
h = make_h2(g, D)
B0, T0 = 90, 14 * 60

# 1. the climate really differs by place: at 14:00 the road pieces span
#    several degrees between Riyadh, the desert and the coast
at14 = [f(T0) for f in clim.edge_tfun.values()]
print(f"road pieces at 14:00: {min(at14):.1f} to {max(at14):.1f} C")
assert max(at14) - min(at14) > 3

# 2. all three planners produce a plan, and each replays
p1 = search(g, O, D, B0, T0, FLAT_25, h, allow_wait=False, dominance="fifo")
p2 = search(g, O, D, B0, T0, clim, h, allow_wait=False, dominance="fifo")
p3 = search(g, O, D, B0, T0, clim, h, check_consistency=True)
for name, p in [("P1", p1), ("P2", p2), ("P3", p3)]:
    assert p["plan"] is not None, f"{name} found no plan"
    r = simulate(g, p["plan"], O, B0, T0, clim)
    print(f"{name}: planned {p['cost'] / 60:.2f} h, replayed {r['time'] / 60:.2f} h, "
          f"lowest {r['lowest']} %, {'safe' if r['safe'] else 'NOT safe'}")
    assert r["ok"], f"{name} strands the car"
    if name != "P1":            # P2 and P3 plan with the real heat: no surprises
        assert r["safe"] and r["time"] == p["cost"], name
    else:                       # P1 assumed 25 C, so the real trip is slower
        assert r["time"] >= p["cost"]

# 3. P3 is never slower than P2, is optimal (same cost as UCS) and h2 stays
#    consistent with per-place temperatures
assert p3["cost"] <= p2["cost"]
assert p3["violations"] == 0
u3 = search(g, O, D, B0, T0, clim, ZERO_H)
assert u3["cost"] == p3["cost"], (u3["cost"], p3["cost"])

# 4. a Climate whose every place shares one Tfun gives the same answer as
#    passing that Tfun directly (the old behaviour)
one = clim.node_tfun[O]
same = Climate({uv: one for uv in clim.edge_tfun}, {n: one for n in clim.node_tfun})
a = search(g, O, D, B0, T0, one, h)
b = search(g, O, D, B0, T0, same, h)
assert (a["cost"], a["plan"]) == (b["cost"], b["plan"])
drive_cost.cache_clear()
print("ok")
