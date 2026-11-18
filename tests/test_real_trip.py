"""T11 check: the three planners on the real Riyadh-Jeddah corridor.

Real graph and chargers (T09/T10), ERA5 summer day (T08) with each road piece
at its own ERA5 cell and each charger at its own cell (planner.Climate),
battery in 0.1 % steps (the planner default). P1, P2 and P3 each plan the
trip leaving at 14:00, and each plan is replayed in the simulator under the
real temperatures, for both charger cases:

  case A: all chargers (open + coming soon, Tesla's planned sites included)
  case B: without Tesla's planned sites (the 385 km gap Al Quwayiyah -> Zalim)

Takes about a minute.
"""
import _path  # noqa: F401  (puts src/ on the import path)
from planner import (FLAT_25, ZERO_H, Climate, make_h2, search, simulate)
from roadgraph import climate, load_graph

TESLA_PLANNED = {"sc10721", "sc10722", "sc11575", "sc11576", "sc11924", "sc12325"}
B0, T0 = 90, 14 * 60

g, info = load_graph()
O, D = info["origin"], info["destination"]
clim = climate(info, "summer")
h = make_h2(g, D)

# 1. the climate really differs by place: at 14:00 the road pieces span
#    several degrees between Riyadh, the desert and the coast
at14 = [f(T0) for f in clim.edge_tfun.values()]
print(f"road pieces at 14:00: {min(at14):.1f} to {max(at14):.1f} C")
assert max(at14) - min(at14) > 3


def three(label):
    p1 = search(g, O, D, B0, T0, FLAT_25, h, allow_wait=False, dominance="fifo")
    p2 = search(g, O, D, B0, T0, clim, h, allow_wait=False, dominance="fifo")
    p3 = search(g, O, D, B0, T0, clim, h, check_consistency=True)
    out = {}
    for name, p in [("P1", p1), ("P2", p2), ("P3", p3)]:
        r = simulate(g, p["plan"], O, B0, T0, clim) if p["plan"] else None
        out[name] = (p, r)
        if r is None:
            print(f"  {label} {name}: no plan")
        else:
            waits = sum(w for k, w in p["plan"] if k == "wait")
            print(f"  {label} {name}: planned {p['cost'] / 60:.2f} h, replayed {r['time'] / 60:.2f} h, "
                  f"lowest {r['lowest']:g} %, {'safe' if r['safe'] else 'NOT safe'}, waits {waits} min")
    return out


# 2. case A: all three plan; P1 (25 C) is unsafe in the real heat; P2 and P3
#    replay exactly as planned and agree (no waiting); A* = UCS; h2 consistent
res = three("case A")
for name in ("P1", "P2", "P3"):
    p, r = res[name]
    assert p["plan"] is not None and r["ok"], name
(p1, r1), (p2, r2), (p3, r3) = res["P1"], res["P2"], res["P3"]
assert not r1["safe"]
assert r2["safe"] and r3["safe"] and r2["time"] == p2["cost"] and r3["time"] == p3["cost"]
assert p3["cost"] == p2["cost"] and not any(k == "wait" for k, _ in p3["plan"])
assert p3["violations"] == 0
assert search(g, O, D, B0, T0, clim, ZERO_H)["cost"] == p3["cost"]

# 3. a Climate whose every place shares one Tfun gives the same answer as
#    passing that Tfun directly (one temperature for the whole trip)
one = clim.node_tfun[O]
same = Climate({uv: one for uv in clim.edge_tfun}, {n: one for n in clim.node_tfun})
a = search(g, O, D, B0, T0, one, h)
b = search(g, O, D, B0, T0, same, h)
assert (a["cost"], a["plan"]) == (b["cost"], b["plan"])

# 4. case B: the no-wait planner finds no plan; ours waits at a charger for
#    the night and replays safely; P1's plan is unsafe
for n in list(info["chargers_at"]):
    info["chargers_at"][n] = [r for r in info["chargers_at"][n] if r["id"] not in TESLA_PLANNED]
    if not info["chargers_at"][n]:
        del info["chargers_at"][n]
g.chargers = set(info["chargers_at"])
g.wait_places = g.chargers | {O}
h = make_h2(g, D)
res = three("case B")
(p1, r1), (p2, r2), (p3, r3) = res["P1"], res["P2"], res["P3"]
assert r1 is not None and not r1["safe"]
assert p2["plan"] is None
assert any(k == "wait" for k, _ in p3["plan"])
assert r3["safe"] and r3["time"] == p3["cost"] and p3["violations"] == 0
print("ok")
