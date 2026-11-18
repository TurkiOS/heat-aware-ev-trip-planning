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

# 5. battery in 0.1 % steps, the two charger cases, leaving at 14:00 in summer
import planner  # noqa: E402
planner.set_battery_steps(10)

#    Case A, all chargers: P1's plan drops below the reserve in the real heat;
#    P2 and P3 find the same safe plan, without waiting.
p1 = search(g, O, D, B0, T0, FLAT_25, h, allow_wait=False, dominance="fifo")
p2 = search(g, O, D, B0, T0, clim, h, allow_wait=False, dominance="fifo")
p3 = search(g, O, D, B0, T0, clim, h)
r1 = simulate(g, p1["plan"], O, B0, T0, clim)
print(f"0.1 % steps, case A (all chargers): P1 lowest {r1['lowest']} %, "
      f"P2 {p2['cost'] / 60:.2f} h, P3 {p3['cost'] / 60:.2f} h")
assert r1["ok"] and not r1["safe"]
assert p2["cost"] == p3["cost"] and not any(k == "wait" for k, _ in p3["plan"])

#    Case B, without Tesla's planned sites: the 385 km gap (Al Quwayiyah ->
#    Zalim) is back. The no-wait planner finds no plan; ours waits at a
#    charger for the night (about 15 s).
TESLA_PLANNED = {"sc10721", "sc10722", "sc11575", "sc11576", "sc11924", "sc12325"}
for n in list(info["chargers_at"]):
    info["chargers_at"][n] = [r for r in info["chargers_at"][n] if r["id"] not in TESLA_PLANNED]
    if not info["chargers_at"][n]:
        del info["chargers_at"][n]
g.chargers = set(info["chargers_at"])
g.wait_places = g.chargers | {O}
h = make_h2(g, D)
p2 = search(g, O, D, B0, T0, clim, h, allow_wait=False, dominance="fifo")
p3 = search(g, O, D, B0, T0, clim, h, check_consistency=True)
r3 = simulate(g, p3["plan"], O, B0, T0, clim)
waits = [w for k, w in p3["plan"] if k == "wait"]
print(f"0.1 % steps, case B (without Tesla planned): P2 {'no plan' if p2['plan'] is None else p2['cost']}, "
      f"P3 {p3['cost'] / 60:.2f} h with {sum(waits)} min of waiting, lowest {r3['lowest']} %")
assert p2["plan"] is None
assert waits and r3["safe"] and r3["time"] == p3["cost"] and p3["violations"] == 0
planner.set_battery_steps(1)
print("ok")
