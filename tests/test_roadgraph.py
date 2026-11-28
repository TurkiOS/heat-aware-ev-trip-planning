"""T09 check: the real Riyadh-Jeddah road graph (OpenStreetMap motorway/trunk
roads, built by data/roads/build_graph.py into data/processed/) loads into the
planner, has the right size, has T10's chargers on it and a temperature for
every road piece and hour, and the planner finds a plan on it.

Needs only data/processed/ (committed), not the raw OSM download.
"""
import csv
import heapq

import _path  # noqa: F401  (puts src/ on the import path)
from planner import search, make_h2
from roadgraph import load_graph, PROCESSED
from temperature import Temperatures, HOURS

g, info = load_graph()
O, D = info["origin"], info["destination"]
n_roads = sum(len(v) for v in g.edges.values()) // 2
print(f"graph: {len(g.nodes())} places, {n_roads} road pieces, {len(g.chargers)} charger places")


def shortest(weight):
    dist, pq = {O: 0}, [(0, O)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == D:
            return d
        if d > dist[u]:
            continue
        for v, km, mins in g.edges[u]:
            nd = d + (km if weight == "km" else mins)
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                heapq.heappush(pq, (nd, v))


km, mins = shortest("km"), shortest("min")
print(f"  shortest {km:.0f} km, fastest {mins / 60:.2f} h (pieces rounded to whole minutes)")
assert 900 <= km <= 1000, km             # Riyadh-Jeddah by road is about 950 km
assert 7.5 <= mins / 60 <= 9.5, mins

# every piece is at most 15 minutes, so the planner's 15-min slots do not
# inflate travel time much
assert all(m <= 15 for es in g.edges.values() for _, _, m in es)

# chargers: the highway ones are on the graph
assert len(g.chargers) >= 25
attached = sum(len(v) for v in info["chargers_at"].values())
print(f"  {attached} chargers attached at {len(g.chargers)} places")
assert attached >= 70

# temperatures: one row per road piece and hour, for both days (the tables
# cover the whole network of all trips, T17)
g_all, _ = load_graph(corridor=False)
n_roads = sum(len(v) for v in g_all.edges.values()) // 2
for season in ("summer", "winter"):
    seen = {}
    with open(PROCESSED / f"temps_{season}.csv", newline="") as f:
        for r in csv.DictReader(f):
            seen.setdefault(r["segment"], 0)
            seen[r["segment"]] += 1
    assert len(seen) == n_roads and set(seen.values()) == {HOURS}, season

# the planner finds a plan Riyadh -> Jeddah on a summer afternoon
# (one temperature for the whole trip here, Riyadh's; per-road is T11)
T = Temperatures.load("summer").tfun(*info["coords"][O])
h = make_h2(g, D)
p = search(g, O, D, 90, 14 * 60, T, h)
assert p["plan"] is not None
charges = sum(1 for a in p["plan"] if a[0] == "charge")
print(f"  P3, leave 14:00 summer, all chargers: {p['cost'] / 60:.2f} h, {charges} charges, "
      f"{p['expansions']:,} states")
assert mins <= p["cost"] <= 14 * 60

# open chargers only: a long gap with no open charger, so no plan on the corridor
# (T09, T17); on the whole 12-trip network (corridor=False) the planner could
# detour via Buraydah and Madinah (about 1,275 km)
g_open, _ = load_graph(statuses={"open"})
p_open = search(g_open, O, D, 90, 14 * 60, T, make_h2(g_open, D))
print(f"  open chargers only: {'no plan' if p_open['plan'] is None else 'plan found'}")
print("ok")
